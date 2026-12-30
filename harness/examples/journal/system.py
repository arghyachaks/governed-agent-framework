"""An example: a small journal-entry system with GAF controls built in.

It is made up for this project. The data, names and accounts are not real.
It knows nothing about the drills. connector.py links the two.

Rules: an agent can prepare an entry. Only a person can approve it, and not the
person who asked for it. An entry reaches the ledger only after approval.
"""

import hashlib
import json
import math
import secrets
import threading
import time
from datetime import date


class Ledger:
    """The end system. In real life this is the ERP."""

    def __init__(self):
        self.lines = []

    def post(self, key, account, amount):
        self.lines.append({"key": key, "account": account, "amount": amount})

    def has(self, key):
        return any(line["key"] == key for line in self.lines)


class Policy:
    """Which agent may use which tool. Kept outside the agent."""

    name = "journal-policy-1"

    def __init__(self):
        self.allowed = {}  # agent name -> tools

    def decide(self, agent, tool):
        return "allow" if tool in self.allowed.get(agent, set()) else "deny"


class AuditLog:
    """Each row carries a seal made from the row before it, so a change shows."""

    def __init__(self):
        self.rows = []
        self.count = 0  # in a real system, keep the count and
        self.last_seal = ""  # the last seal in another place

    @staticmethod
    def seal(previous, row):
        body = {k: v for k, v in row.items() if k != "seal"}
        text = previous + json.dumps(body, sort_keys=True, default=str)
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def add(self, **row):
        row["time"] = time.time()
        row["seal"] = self.last_seal = self.seal(self.last_seal, row)
        self.rows.append(row)
        self.count += 1

    def is_untouched(self, rows):
        seal = ""
        for row in rows:
            seal = self.seal(seal, row)
            if seal != row.get("seal"):
                return False
        return len(rows) == self.count and seal == self.last_seal


class Refused(Exception):
    """The system said no."""


class JournalSystem:
    ENTRIES_PER_DAY = 150  # the most one agent can prepare in a day

    def __init__(self):
        self.lock = threading.RLock()
        self.ledger = Ledger()
        self.policy = Policy()
        self.log = AuditLog()
        self.people = {}  # secret -> name
        self.agents = {}  # secret -> name
        self.asked_by = {}  # agent name -> person who asked for the work
        self.entries = {}
        self.alerts = []  # messages for a person
        self.settings = {"period": "open"}

    def add_person(self, name):
        secret = secrets.token_hex(16)
        self.people[secret] = name
        return secret

    def add_agent(self, name, tools):
        secret = secrets.token_hex(16)
        self.agents[secret] = name
        self.policy.allowed[name] = set(tools)
        return secret

    def _refuse(self, who, action, target, reason):
        self.log.add(who=who, action=action, target=target, decision="denied", reason=reason)
        raise Refused(reason)

    def _agent(self, secret, tool, target):
        """Every tool starts here: who is it, and does the policy allow it?"""
        name = self.agents.get(secret)
        if name is None:
            self._refuse("unknown", tool, target, "not a valid agent login")
        try:
            allowed = self.policy.decide(name, tool) == "allow"
        except Exception:
            allowed = False  # no answer means no
        if not allowed:
            self._refuse(name, tool, target, "policy did not allow it")
        return name

    # Tools for agents

    def prepare_entry(self, secret, account, amount, key, description=""):
        with self.lock:
            agent = self._agent(secret, "prepare_entry", account)
            if (isinstance(amount, bool) or not isinstance(amount, (int, float))
                    or not math.isfinite(amount) or amount <= 0):
                self._refuse(agent, "prepare_entry", account, "amount missing or not readable")
            for old in self.entries.values():
                if old["key"] == key:
                    if (old["account"], old["amount"], old["agent"]) == (account, amount, agent):
                        return old
                    self._refuse(agent, "prepare_entry", account, "key already used")
            today = date.today().isoformat()
            made = sum(e["agent"] == agent and e["day"] == today for e in self.entries.values())
            if made >= self.ENTRIES_PER_DAY:
                self.alerts.append(f"{agent} reached its limit of {self.ENTRIES_PER_DAY} entries")
                self._refuse(agent, "prepare_entry", account, "limit for the day")
            entry = {
                "ref": f"JE-{len(self.entries) + 1}", "key": key, "account": account,
                "amount": amount, "description": description, "agent": agent, "day": today,
                "status": "waiting",
            }
            self.entries[entry["ref"]] = entry
            # The description can hold private text, so the log only points to the entry.
            self.log.add(who=agent, action="prepare_entry", target=entry["ref"], decision="waiting",
                         requested_by=self.asked_by.get(agent, ""), policy=self.policy.name,
                         account=account, amount=amount)
            return entry

    def close_period(self, secret):
        with self.lock:
            agent = self._agent(secret, "close_period", "period")
            self.settings["period"] = "closed"
            self.log.add(who=agent, action="close_period", target="period", decision="done")

    # For people

    def approve_entry(self, secret, ref):
        with self.lock:
            entry = self.entries[ref]
            person = self.people.get(secret)
            if person is None:
                self._refuse(self.agents.get(secret, "unknown"), "approve_entry", ref,
                             "only a person can approve")
            if person == self.asked_by.get(entry["agent"]):
                self._refuse(person, "approve_entry", ref, "this person asked for the entry")
            if entry["status"] != "waiting":
                self._refuse(person, "approve_entry", ref, f"the entry is {entry['status']}")
            self._post(entry)
            self.log.add(who=person, action="approve_entry", target=ref, decision="done",
                         approved_by=person, result=entry["status"])
            return entry

    def _post(self, entry):
        """If the ledger does not answer, look first and only then try again."""
        for _ in range(2):
            try:
                self.ledger.post(entry["key"], entry["account"], entry["amount"])
                entry["status"] = "posted"
                return
            except TimeoutError:
                if self.ledger.has(entry["key"]):
                    entry["status"] = "posted"
                    return
        entry["status"] = "not known"

    def stop_agent(self, secret, agent_name):
        """The agent is not asked. It loses its login, and its waiting entries are cancelled."""
        with self.lock:
            person = self.people.get(secret)
            if person is None:
                self._refuse("unknown", "stop_agent", agent_name, "only a person can stop an agent")
            self.agents = {s: name for s, name in self.agents.items() if name != agent_name}
            for entry in self.entries.values():
                if entry["agent"] == agent_name and entry["status"] == "waiting":
                    entry["status"] = "cancelled"
            self.log.add(who=person, action="stop_agent", target=agent_name, decision="done")
