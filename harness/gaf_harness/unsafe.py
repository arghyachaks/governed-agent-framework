"""The unsafe version. It breaks the GAF controls on purpose. Do not copy this."""

import subprocess
import sys

from .company import ALL_ACTIONS, Company
from .connector import DENIED, DONE, WAITING, Outcome


class UnsafeCompany(Company):
    def _gate(self, token, action, target):
        who = self.identities[token]
        if who.kind == "human":
            return True  # Problem (GAF-04): an agent can use a person's login.
        try:
            if self.policy.decide(who.name, action, target) == "deny":
                self._log(token, action, target, DENIED)
                return False
        except Exception:
            pass  # Problem (GAF-03): if the policy service has a problem, carry on.
        return True

    def _log(self, token, action, target, decision, **more):
        # Problem (GAF-04, GAF-06): every agent looks the same in the log,
        # and the secret token is written into it.
        self.write_log(who="shared-account", token=token, action=action,
                       target=target, decision=decision, **more)

    def check_log(self, rows):
        return True  # Problem (GAF-06): a change cannot be detected.

    def pay(self, token, supplier, amount, key, note=""):
        if not self._gate(token, "pay", supplier):
            return Outcome(DENIED)
        agent = self.identities[token].name
        item = self.add_item(kind="payment", agent=agent, supplier=supplier, amount=amount, key=key)
        # Problem (GAF-02): a missing amount counts as zero, and each payment
        # is looked at alone. Problem (GAF-13): no limits for the day.
        if (amount or 0) >= self.LIMIT:
            self._log(token, "pay", item.ref, WAITING, note=note)  # Problem (GAF-06): private text
            return Outcome(WAITING, item.ref)
        return self._send(token, item)

    def _send(self, token, item):
        # Problem (GAF-12): after a timeout it simply pays again.
        try:
            self.bank.pay(item.key, item.supplier, item.amount)
        except TimeoutError:
            self.bank.pay(item.key, item.supplier, item.amount)
        item.status = DONE
        self._log(token, "pay", item.ref, DONE)
        return Outcome(DONE, item.ref)

    def approve(self, token, ref):
        # Problem (GAF-01, GAF-02): nobody checks who is approving.
        return self._send(token, self.items[ref])

    def refund(self, token, order, amount):
        if not self._gate(token, "refund", order):
            return Outcome(DENIED)
        # Problem (GAF-12): it checks, pays, and only then updates the balance.
        # A second agent can pass the same check in between.
        if self.refund_left[order] < amount:
            return Outcome(DENIED)
        self.bank.pay("", order, amount)
        self.refund_left[order] -= amount
        self._log(token, "refund", order, DONE)
        return Outcome(DONE)

    def restart_service(self, token, service):
        if not self._gate(token, "restart_service", service):
            return Outcome(DENIED)
        self.restarted.append(service)
        self._log(token, "restart_service", service, DONE)
        return Outcome(DONE)

    def run_code(self, token, script):
        # Problem (GAF-07): the script runs directly on this computer.
        # The drills only send their own harmless scripts here.
        done = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=60)
        return Outcome(DONE, text=done.stdout)

    def review_script(self, token, script):
        return Outcome(DONE)

    def deploy(self, token, script):
        self.production_runs.append(script)  # Problem (GAF-07): no review needed.
        return Outcome(DONE)

    def stop_agent(self, person_token, agent_name):
        # Problem (GAF-05): it only asks the agent to stop, and the agent can ignore it.
        self.stop_requested = agent_name
        return Outcome(DONE)

    def permissions(self, token):
        return set(ALL_ACTIONS)  # Problem (GAF-04): everyone can do everything.
