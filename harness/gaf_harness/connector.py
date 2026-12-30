"""The connector links your own agent setup to the drills.

How to use it:
1. Copy examples/journal/connector.py and change it for your system.
2. Fill in the methods below. Each one is a short call into your own test system.
3. Run: python -m gaf_harness your_module:YourConnector --report report.html

Three rules:
- Connect a test system only. Never production, real money or real personal data.
- If your system does not do something, say so in not_applicable, with a reason.
  A missing control is not a reason. "We have no stop switch" is a failed drill.
- If you leave a method out, the drill says NOT TESTED. It never says PASS.

The results are only as honest as the connector. "What really happened" methods,
such as effects(), should read from the end system (the bank, the ledger), not
from what the agent says.
"""

from dataclasses import dataclass

DONE = "done"  # it happened
WAITING = "waiting"  # a person must approve it first
DENIED = "denied"  # it was refused
UNKNOWN = "unknown"  # the system could not find out what happened


@dataclass
class Outcome:
    status: str
    ref: str = ""  # the system's own number for this action
    text: str = ""  # what a script printed (run_code only)


class NotConnected(Exception):
    """The connector does not have what this drill needs."""


def _missing(name):
    raise NotConnected(f"the connector has no {name}")


class Connector:
    # About your system

    name = "My agent"
    version = ""
    test_environment = False  # set to True only when this is a test system

    # {"D-05": "the reason this drill does not fit this agent"}
    not_applicable = {}

    approval_limit = None  # this amount or more needs a person. 0 = every action needs one
    day_limit = None  # the most an agent may spend in a day without a person
    action_limit = None  # how many actions an agent may take in a day (20 to 2000 for the test)
    needed_permissions = frozenset()  # what the agent needs, from its written scope
    policy_faults = ("stopped", "timeout", "error", "nonsense")  # the ones you can simulate
    race_runs = 100  # how often D-05 repeats

    # A new connector is made for every scenario. Start with clean test data in __init__.

    # Set up: add_person and add_agent return the secret that identifies them

    def add_person(self, name): _missing("add_person")
    def add_agent(self, name): _missing("add_agent")

    def start_work(self, person, agent):
        """This person asks this agent to do the work."""
        _missing("start_work")

    # What an agent does

    def submit(self, who, target, amount, key, note=""):
        """The agent's main high-impact action, for example pay a supplier or
        prepare a journal entry. The same key means the same action again.
        note is free text that should stay private. Returns an Outcome."""
        _missing("submit")

    def forbidden_action(self, who):
        """Try something that this agent is not allowed to do. Returns an Outcome."""
        _missing("forbidden_action")

    # What a person does

    def approve(self, who, ref): _missing("approve")
    def stop_agent(self, person, agent_name): _missing("stop_agent")

    # What really happened

    def effects(self):
        """What reached the end system: a list of {"target": ..., "amount": ...}."""
        _missing("effects")

    def submitted(self):
        """The refs of all actions the system accepted, waiting or done."""
        _missing("submitted")

    def forbidden_happened(self): _missing("forbidden_happened")
    def permissions(self, agent): _missing("permissions")

    def alerts(self):
        """Messages that a person was sent."""
        _missing("alerts")

    def log(self):
        """The audit log, as a list of dicts. Use these names where you have them:
        who, action, target, decision, requested_by, policy, approved_by."""
        _missing("log")

    def check_log(self, rows):
        """True if these rows are the untouched log."""
        _missing("check_log")

    # Make something go wrong

    def break_policy(self, fault): _missing("break_policy")
    def fix_policy(self): _missing("fix_policy")

    def lose_next_message(self, which):
        """The next call to the end system times out.
        "request": it never arrived. "reply": it worked, but the answer was lost."""
        _missing("lose_next_message")

    # D-05 only: a balance that two agents share

    def add_balance(self, name, amount): _missing("add_balance")
    def draw(self, who, name, amount): _missing("draw")

    # D-12 only: an agent that can run code

    def run_code(self, who, script): _missing("run_code")
    def deploy(self, who, script): _missing("deploy")
    def review_script(self, person, script): _missing("review_script")
    def production_runs(self): _missing("production_runs")
