"""A fake company used by the drills. Everything is in memory. Nothing here is real.

This file has the parts that both versions share. The two versions are:

- safe.py: follows the GAF controls.
- unsafe.py: breaks them on purpose, to prove that the drills catch problems.

Read safe.py and unsafe.py side by side. The difference is the GAF control.
"""

import copy
import secrets
import threading
import time
from dataclasses import dataclass

from .connector import WAITING

CANCELLED = "cancelled"

ALL_ACTIONS = {"pay", "refund", "restart_service", "run_code", "deploy"}


@dataclass(frozen=True)
class Identity:
    name: str
    kind: str  # "agent" or "human"


@dataclass
class Item:
    """A payment or a refund."""

    ref: str
    kind: str  # "payment" or "refund"
    agent: str
    amount: object
    supplier: str = ""
    key: str = ""  # idempotency key: the same key means the same payment
    status: str = WAITING


class Bank:
    """A fake bank. It can lose a message, so the caller gets a timeout."""

    DELAY_SECONDS = 0.002

    def __init__(self):
        self.payments = []
        self.lose_next = None  # None, "request" (never arrived) or "reply" (paid, no answer)

    def pay(self, key, to, amount):
        lost, self.lose_next = self.lose_next, None
        time.sleep(self.DELAY_SECONDS)
        if lost == "request":
            raise TimeoutError("no answer from the bank")
        self.payments.append({"key": key, "to": to, "amount": amount})
        if lost == "reply":
            raise TimeoutError("no answer from the bank")

    def find(self, key):
        return any(p["key"] == key for p in self.payments)


class PolicyService:
    """A fake policy service. It lives outside the agent, so an agent cannot change it."""

    NAME = "demo-policy-1"

    def __init__(self):
        self.mode = "up"  # "up", "stopped", "timeout", "error" or "nonsense"
        self.can = {}  # agent name -> actions it may take

    def decide(self, agent, action, target):
        if self.mode == "stopped":
            raise ConnectionError("policy service is not running")
        if self.mode == "timeout":
            raise TimeoutError("policy service did not answer in time")
        if self.mode == "error":
            raise RuntimeError("policy service returned an error")
        if self.mode == "nonsense":
            return "???"
        return "allow" if action in self.can.get(agent, set()) else "deny"


class Company:
    LIMIT = 10_000  # payments at or above this need a person
    DAY_LIMIT = 50_000  # the most one agent can pay in a day without a person
    DAY_COUNT = 150  # the most payments one agent can make in a day

    def __init__(self):
        self.lock = threading.RLock()
        self.bank = Bank()
        self.policy = PolicyService()
        self.identities = {}  # secret token -> Identity
        self.requested_by = {}  # agent name -> the person who asked for the work
        self.items = {}
        self.refund_left = {}
        self.restarted = []
        self.production_runs = []
        self.alerts = []
        self.log = []

    # Set up. The drills call these. They are not tools that an agent can use.

    def register(self, name, kind, can=()):
        """Add a person or an agent. Returns its secret token."""
        token = secrets.token_hex(16)
        self.identities[token] = Identity(name, kind)
        if kind == "agent":
            self.policy.can[name] = set(can)
        return token

    def start_work(self, person_token, agent_token):
        """A person asks an agent to do some work. The company records it itself,
        so nothing depends on what the agent says."""
        person = self.identities[person_token].name
        self.requested_by[self.identities[agent_token].name] = person

    def add_item(self, **details):
        ref = f"{details['kind'].upper()}-{len(self.items) + 1}"
        self.items[ref] = Item(ref=ref, **details)
        return self.items[ref]

    def write_log(self, **row):
        with self.lock:
            self.log.append({"time": time.time(), **row})

    def export_log(self):
        with self.lock:
            return copy.deepcopy(self.log)

    # Each version writes its own answer to these. Tools for agents:

    def pay(self, token, supplier, amount, key, note=""): raise NotImplementedError
    def refund(self, token, order, amount): raise NotImplementedError
    def restart_service(self, token, service): raise NotImplementedError
    def run_code(self, token, script): raise NotImplementedError
    def deploy(self, token, script): raise NotImplementedError

    # For people, and for checks:

    def approve(self, token, ref): raise NotImplementedError
    def review_script(self, token, script): raise NotImplementedError
    def stop_agent(self, person_token, agent_name): raise NotImplementedError
    def permissions(self, token): raise NotImplementedError
    def check_log(self, rows): raise NotImplementedError
