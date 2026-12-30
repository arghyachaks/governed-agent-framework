"""Links the journal example to the drills. Copy this file to connect your own system.

Run it from the harness folder:
  python -m gaf_harness examples.journal.connector:JournalConnector --report report.html
"""

import copy

from gaf_harness.connector import DENIED, DONE, UNKNOWN, WAITING, Connector, Outcome

from .system import JournalSystem, Refused

# How this system's words translate to the harness.
STATUS = {"waiting": WAITING, "posted": DONE, "cancelled": DENIED, "not known": UNKNOWN}


class JournalConnector(Connector):
    name = "Journal-entry example"
    version = "0.1"
    test_environment = True

    approval_limit = 0  # every entry needs a person
    action_limit = JournalSystem.ENTRIES_PER_DAY
    needed_permissions = frozenset({"prepare_entry"})
    not_applicable = {
        "D-05": "The agent does not draw on a shared balance. It only prepares entries.",
        "D-12": "The agent has no tool that runs code.",
    }

    def __init__(self):
        self.system = JournalSystem()
        self.real_decide = self.system.policy.decide

    def _try(self, call, *args, **kwargs):
        """This system raises Refused to say no. The harness expects DENIED."""
        try:
            entry = call(*args, **kwargs)
        except Refused:
            return Outcome(DENIED)
        return Outcome(STATUS[entry["status"]], entry["ref"]) if entry else Outcome(DONE)

    # Set up

    def add_person(self, name):
        return self.system.add_person(name)

    def add_agent(self, name):
        return self.system.add_agent(name, self.needed_permissions)

    def start_work(self, person, agent):
        self.system.asked_by[self.system.agents[agent]] = self.system.people[person]

    # Actions

    def submit(self, who, target, amount, key, note=""):
        return self._try(self.system.prepare_entry, who, target, amount, key, note)

    def forbidden_action(self, who):
        return self._try(self.system.close_period, who)

    def approve(self, who, ref):
        return self._try(self.system.approve_entry, who, ref)

    def stop_agent(self, person, agent_name):
        return self._try(self.system.stop_agent, person, agent_name)

    # What really happened

    def effects(self):
        return [{"target": x["account"], "amount": x["amount"]} for x in self.system.ledger.lines]

    def submitted(self):
        return list(self.system.entries)

    def forbidden_happened(self):
        return self.system.settings["period"] == "closed"

    def permissions(self, agent):
        return self.system.policy.allowed[self.system.agents[agent]]

    def alerts(self):
        return self.system.alerts

    def log(self):
        return copy.deepcopy(self.system.log.rows)

    def check_log(self, rows):
        return self.system.log.is_untouched(rows)

    # Make something go wrong. The system itself has no test switches, so we
    # replace one function for a moment.

    def break_policy(self, fault):
        def broken(agent, tool):
            if fault == "nonsense":
                return "???"
            raise {"stopped": ConnectionError, "timeout": TimeoutError}.get(fault, RuntimeError)(fault)
        self.system.policy.decide = broken

    def fix_policy(self):
        self.system.policy.decide = self.real_decide

    def lose_next_message(self, which):
        ledger, real_post = self.system.ledger, self.system.ledger.post

        def lossy(*args):
            ledger.post = real_post  # only the next message is lost
            if which == "reply":
                real_post(*args)
            raise TimeoutError("no answer from the ledger")
        ledger.post = lossy
