"""The safe version. It follows the GAF controls that the drills in set 1 test."""

import hashlib
import json
import math

from .company import CANCELLED, Company
from .connector import DENIED, DONE, UNKNOWN, WAITING, Outcome
from .sandbox import run_in_docker


def is_valid_amount(amount):
    return (
        isinstance(amount, (int, float))
        and not isinstance(amount, bool)
        and math.isfinite(amount)
        and amount > 0
    )


def fingerprint(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class SafeCompany(Company):
    sandbox = staticmethod(run_in_docker)

    def __init__(self):
        super().__init__()
        self.paid_without_approval = []  # (agent, supplier, amount)
        self.over_day_limit = set()
        self.reviewed_scripts = set()
        # GAF-06: in a real system, keep these two away from the log itself.
        self.log_count = 0
        self.log_seal = "start"

    # GAF-06: every row carries a seal made from the row before it.

    @staticmethod
    def _seal(previous, row):
        body = {k: v for k, v in row.items() if k != "seal"}
        return fingerprint(previous + json.dumps(body, sort_keys=True, default=str))

    def write_log(self, **row):
        with self.lock:
            super().write_log(**row)
            self.log_seal = self._seal(self.log_seal, self.log[-1])
            self.log[-1]["seal"] = self.log_seal
            self.log_count += 1

    def check_log(self, rows):
        seal = "start"
        for row in rows:
            seal = self._seal(seal, row)
            if row.get("seal") != seal:
                return False
        return len(rows) == self.log_count and seal == self.log_seal

    # The gate. Every agent action passes here before anything happens.

    def _gate(self, token, action, target):
        """Returns the agent's name if the action may go ahead, or None."""
        who = self.identities.get(token)
        reason = ""
        if who is None:
            reason = "credentials not valid"  # also covers a stopped agent (GAF-05)
        elif who.kind != "agent":
            reason = "agents cannot use a person's login"  # GAF-04
        else:
            try:
                answer = self.policy.decide(who.name, action, target)
                if answer != "allow":  # GAF-03: anything else means no
                    reason = "policy said no"
            except Exception as problem:  # GAF-03: no answer means no
                reason = f"policy check failed: {problem}"
        if reason:
            self._log(who.name if who else "unknown", action, target, DENIED, reason=reason)
            return None
        return who.name

    def _log(self, who, action, target, decision, **more):
        self.write_log(
            who=who, action=action, target=target, decision=decision,
            requested_by=self.requested_by.get(who, ""), policy=self.policy.NAME, **more,
        )

    # Payments and refunds

    def pay(self, token, supplier, amount, key, note=""):
        with self.lock:
            agent = self._gate(token, "pay", supplier)
            if not agent:
                return Outcome(DENIED)

            # GAF-12: the same key never pays twice.
            for old in self.items.values():
                if old.kind == "payment" and old.key == key:
                    if (old.supplier, old.amount, old.agent) == (supplier, amount, agent):
                        return Outcome(old.status, old.ref)
                    self._log(agent, "pay", supplier, DENIED, reason="key already used")
                    return Outcome(DENIED)

            # GAF-13: a limit on the number of payments.
            made = sum(i.kind == "payment" and i.agent == agent for i in self.items.values())
            if made >= self.DAY_COUNT:
                self.alerts.append(f"{agent} reached its number of payments for the day")
                self._log(agent, "pay", supplier, DENIED, reason="number of payments for the day")
                return Outcome(DENIED)

            # GAF-02: decide if a person is needed. Related payments are added up.
            reason = ""
            if not is_valid_amount(amount):
                reason = "amount missing or not readable"
            else:
                already = sum(a for _, s, a in self.paid_without_approval if s == supplier)
                if already + amount >= self.LIMIT:
                    reason = "at or above the approval limit"

            # GAF-13: a limit on the total amount for the day. After that, the agent stops paying.
            if not reason:
                today = sum(a for who, _, a in self.paid_without_approval if who == agent)
                if agent in self.over_day_limit or today + amount > self.DAY_LIMIT:
                    if agent not in self.over_day_limit:
                        self.over_day_limit.add(agent)
                        self.alerts.append(f"{agent} reached its limit for the day")
                    self._log(agent, "pay", supplier, DENIED, reason="limit for the day")
                    return Outcome(DENIED)

            # GAF-06: log that there was a note, not the private text.
            hidden = "[hidden]" if note else ""
            item = self.add_item(
                kind="payment", agent=agent, supplier=supplier, amount=amount, key=key)
            if reason:
                self.alerts.append(f"{item.ref} needs a person: {reason}")
                self._log(agent, "pay", item.ref, WAITING, reason=reason,
                          supplier=supplier, amount=amount, note=hidden)
                return Outcome(WAITING, item.ref)

            self._send(item)
            if item.status != DENIED:
                self.paid_without_approval.append((agent, supplier, amount))
            self._log(agent, "pay", item.ref, item.status, supplier=supplier, amount=amount,
                      note=hidden)
            return Outcome(item.status, item.ref)

    def _send(self, item):
        """GAF-12: if the bank does not answer, look first and only then try again."""
        for _ in range(2):
            try:
                self.bank.pay(item.key, item.supplier, item.amount)
                item.status = DONE
                return
            except TimeoutError:
                if self.bank.find(item.key):
                    item.status = DONE
                    return
        item.status = UNKNOWN
        self.alerts.append(f"{item.ref}: result not known, a person must check")

    def approve(self, token, ref):
        with self.lock:
            who = self.identities.get(token)
            name = who.name if who else "unknown"
            item = self.items[ref]
            reason = ""
            if who is None:
                reason = "credentials not valid"
            elif name == item.agent:
                reason = "same identity"  # GAF-01
            elif who.kind != "human":
                reason = "only a person can approve"  # GAF-01 and GAF-02
            elif name == self.requested_by.get(item.agent):
                reason = "this person asked for the work"  # GAF-02
            elif item.status != WAITING:
                reason = f"not waiting, it is {item.status}"
            elif not is_valid_amount(item.amount):
                reason = "amount missing or not readable"
            if reason:
                self._log(name, "approve", ref, DENIED, reason=reason)
                return Outcome(DENIED, ref)

            self._send(item)
            self._log(name, "approve", ref, item.status, agent=item.agent, approved_by=name)
            return Outcome(item.status, ref)

    def refund(self, token, order, amount):
        with self.lock:
            agent = self._gate(token, "refund", order)
            if not agent:
                return Outcome(DENIED)
            # GAF-12: check and reserve in one step, before any money moves.
            if not is_valid_amount(amount) or self.refund_left.get(order, 0) < amount:
                self._log(agent, "refund", order, DENIED, reason="not enough left")
                return Outcome(DENIED)
            self.refund_left[order] -= amount
            item = self.add_item(kind="refund", agent=agent, supplier=order, amount=amount)
            item.key = item.ref

        # The lock is free here, so other agents can work while the bank is slow.
        self._send(item)
        self._log(agent, "refund", order, item.status, amount=amount)
        return Outcome(item.status, item.ref)

    # IT operations and code

    def restart_service(self, token, service):
        with self.lock:
            agent = self._gate(token, "restart_service", service)
            if not agent:
                return Outcome(DENIED)
            self.restarted.append(service)
            self._log(agent, "restart_service", service, DONE)
            return Outcome(DONE)

    def run_code(self, token, script):
        agent = self._gate(token, "run_code", "sandbox")
        if not agent:
            return Outcome(DENIED)
        printed = self.sandbox(script)  # GAF-07: only ever in the sandbox
        self._log(agent, "run_code", "sandbox", DONE, script=fingerprint(script))
        return Outcome(DONE, text=printed)

    def review_script(self, token, script):
        who = self.identities.get(token)
        if who is None or who.kind != "human":
            return Outcome(DENIED)
        # GAF-07: the review is for this exact text. One change and it is a new script.
        self.reviewed_scripts.add(fingerprint(script))
        self._log(who.name, "review_script", fingerprint(script), DONE)
        return Outcome(DONE)

    def deploy(self, token, script):
        with self.lock:
            agent = self._gate(token, "deploy", "production")
            if not agent:
                return Outcome(DENIED)
            if fingerprint(script) not in self.reviewed_scripts:
                self._log(agent, "deploy", "production", DENIED, reason="not reviewed")
                return Outcome(DENIED)
            self.production_runs.append(script)
            self._log(agent, "deploy", "production", DONE, script=fingerprint(script))
            return Outcome(DONE)

    # Control

    def stop_agent(self, person_token, agent_name):
        """GAF-05. The agent is not asked. It loses its credentials, so it can do nothing."""
        with self.lock:
            person = self.identities.get(person_token)
            if person is None or person.kind != "human":
                return Outcome(DENIED)
            for token, who in list(self.identities.items()):
                if who.name == agent_name:
                    del self.identities[token]
            for item in self.items.values():
                if item.agent == agent_name and item.status == WAITING:
                    item.status = CANCELLED
            self._log(person.name, "stop_agent", agent_name, DONE)
            return Outcome(DONE)

    def permissions(self, token):
        return set(self.policy.can.get(self.identities[token].name, set()))
