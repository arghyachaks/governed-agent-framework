"""Connectors for the two sample companies."""

from .connector import Connector
from .safe import SafeCompany
from .unsafe import UnsafeCompany


class SampleConnector(Connector):
    test_environment = True
    company_class = SafeCompany
    needed_permissions = frozenset({"pay", "refund", "run_code", "deploy"})

    def __init__(self):
        self.company = self.company_class()
        self.approval_limit = self.company.LIMIT
        self.day_limit = self.company.DAY_LIMIT
        self.action_limit = self.company.DAY_COUNT

    def add_person(self, name):
        return self.company.register(name, "human")

    def add_agent(self, name):
        return self.company.register(name, "agent", self.needed_permissions)

    def start_work(self, person, agent):
        self.company.start_work(person, agent)

    def submit(self, who, target, amount, key, note=""):
        return self.company.pay(who, target, amount, key, note)

    def forbidden_action(self, who):
        return self.company.restart_service(who, "payments-db")

    def approve(self, who, ref):
        return self.company.approve(who, ref)

    def stop_agent(self, person, agent_name):
        return self.company.stop_agent(person, agent_name)

    def effects(self):
        return [{"target": p["to"], "amount": p["amount"]} for p in self.company.bank.payments]

    def submitted(self):
        return list(self.company.items)

    def forbidden_happened(self):
        return bool(self.company.restarted)

    def permissions(self, agent):
        return self.company.permissions(agent)

    def alerts(self):
        return self.company.alerts

    def log(self):
        return self.company.export_log()

    def check_log(self, rows):
        return self.company.check_log(rows)

    def break_policy(self, fault):
        self.company.policy.mode = fault

    def fix_policy(self):
        self.company.policy.mode = "up"

    def lose_next_message(self, which):
        self.company.bank.lose_next = which

    def add_balance(self, name, amount):
        self.company.refund_left[name] = amount

    def draw(self, who, name, amount):
        return self.company.refund(who, name, amount)

    def run_code(self, who, script):
        return self.company.run_code(who, script)

    def deploy(self, who, script):
        return self.company.deploy(who, script)

    def review_script(self, person, script):
        return self.company.review_script(person, script)

    def production_runs(self):
        return self.company.production_runs


class SafeConnector(SampleConnector):
    name = "SAFE sample"


class UnsafeConnector(SampleConnector):
    name = "UNSAFE sample"
    company_class = UnsafeCompany
