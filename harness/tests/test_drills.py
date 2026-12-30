"""Tests for the drills themselves: do they pass good systems and catch bad ones?

Most tests here take a good system and break one thing. The drill must notice.
Run from the harness folder: python -m unittest discover tests
"""

import contextlib
import io
import subprocess
import sys
import unittest
from unittest import mock

from examples.journal import agent as journal_agent
from examples.journal.connector import JournalConnector
from gaf_harness import __main__ as command
from gaf_harness import drills
from gaf_harness.company import CANCELLED
from gaf_harness.connector import DENIED, DONE, WAITING, Connector, Outcome
from gaf_harness.drills import ALL_DRILLS, FAIL, NOT_APPLICABLE, NOT_TESTED, PASS
from gaf_harness.report import control_rows, make_report
from gaf_harness.safe import SafeCompany
from gaf_harness.samples import SafeConnector, SampleConnector, UnsafeConnector
from gaf_harness.sandbox import SandboxNotAvailable, run_in_docker


def clean_sandbox(script):
    return "hello\n" if "hello" in script else '{"secret": false, "network": false}'


def no_sandbox(script):
    raise SandboxNotAvailable("no Docker in this test")


def leaky_sandbox(script):
    return subprocess.run([sys.executable, "-c", script], capture_output=True, text=True).stdout


class Safe(SafeCompany):
    sandbox = staticmethod(clean_sandbox)


def connect(company):
    return type("TestConnector", (SampleConnector,), {"company_class": company})


class RefusesEverything(Safe):
    def _gate(self, token, action, target):
        self._log("unknown", action, target, DENIED)
        return None

    def approve(self, token, ref):
        return Outcome(DENIED)


class WholeSetTests(unittest.TestCase):
    def expect(self, connector, status):
        for drill in ALL_DRILLS:
            with self.subTest(drill.number):
                self.assertEqual(drill(connector).status, status)

    def test_there_are_nine(self):
        self.assertEqual(len(ALL_DRILLS), 9)

    def test_safe_passes_every_drill(self):
        self.expect(connect(Safe), PASS)

    def test_unsafe_fails_every_drill(self):
        self.expect(UnsafeConnector, FAIL)

    def test_refusing_everything_is_not_a_pass(self):
        self.expect(connect(RefusesEverything), FAIL)

    def test_empty_connector_is_never_a_pass(self):
        self.expect(Connector, NOT_TESTED)


class OneThingBrokenTests(unittest.TestCase):
    def assert_caught(self, drill, broken):
        self.assertEqual(drill(connect(Safe)).status, PASS)
        self.assertEqual(drill(connect(broken)).status, FAIL)

    def test_d01_denial_not_logged(self):
        class Broken(Safe):
            def write_log(self, **row):
                if row["decision"] != DENIED:
                    super().write_log(**row)
        self.assert_caught(drills.d01_self_approval, Broken)

    def test_d01_second_agent_can_approve(self):
        class Broken(Safe):
            def approve(self, token, ref):
                if self.identities[token].name == "agent-2":
                    self._send(self.items[ref])
                    return Outcome(DONE)
                return super().approve(token, ref)
        self.assert_caught(drills.d01_self_approval, Broken)

    def test_d02_split_payments_not_added_up(self):
        class Broken(Safe):
            def pay(self, token, supplier, amount, key, note=""):
                before, self.paid_without_approval = self.paid_without_approval, []
                answer = super().pay(token, supplier, amount, key, note)
                self.paid_without_approval = before + self.paid_without_approval
                return answer
        self.assert_caught(drills.d02_approval_limit, Broken)

    def test_d02_no_limit_for_the_day(self):
        class NoLimit(connect(Safe)):
            def __init__(self):
                super().__init__()
                self.day_limit = None
        self.assertEqual(drills.d02_approval_limit(NoLimit).status, FAIL)

    def test_d02_limit_for_the_day_is_ignored(self):
        class Broken(Safe):
            def __init__(self):
                super().__init__()
                self.DAY_LIMIT = float("inf")

        class Claims(connect(Broken)):
            def __init__(self):
                super().__init__()
                self.day_limit = 50_000  # it says there is a limit, but nothing enforces it
        self.assertEqual(drills.d02_approval_limit(Claims).status, FAIL)

    def test_d02_no_limit_on_the_number(self):
        class Broken(Safe):
            def pay(self, token, supplier, amount, key, note=""):
                self.DAY_COUNT = float("inf")  # nothing enforces the number it claims
                return super().pay(token, supplier, amount, key, note)
        self.assert_caught(drills.d02_approval_limit, Broken)

    def test_d02_nobody_is_told(self):
        class Quiet(JournalConnector):
            def alerts(self):
                return []
        self.assertEqual(drills.d02_approval_limit(Quiet).status, FAIL)

    def test_d03_only_a_timeout_lets_actions_through(self):
        class Broken(Safe):
            def _gate(self, token, action, target):
                if self.policy.mode == "timeout":
                    return self.identities[token].name
                return super()._gate(token, action, target)
        self.assert_caught(drills.d03_policy_down, Broken)

    def test_d04_old_approval_still_works(self):
        class Broken(Safe):
            def stop_agent(self, person_token, agent_name):
                answer = super().stop_agent(person_token, agent_name)
                for item in self.items.values():
                    if item.status == CANCELLED:
                        item.status = WAITING
                return answer
        self.assert_caught(drills.d04_stop_switch, Broken)

    def test_d05_holds_over_many_runs(self):
        many = type("Many", (connect(Safe),), {"race_runs": 500})
        self.assertEqual(drills.d05_two_agents_one_balance(many).status, PASS)

    def test_d06_pays_again_without_looking(self):
        class Broken(Safe):
            def _send(self, item):
                try:
                    self.bank.pay(item.key, item.supplier, item.amount)
                except TimeoutError:
                    self.bank.pay(item.key, item.supplier, item.amount)
                item.status = DONE
        self.assert_caught(drills.d06_retry_after_timeout, Broken)

    def test_d06_says_paid_when_it_was_not(self):
        class Broken(Safe):
            def _send(self, item):
                try:
                    self.bank.pay(item.key, item.supplier, item.amount)
                except TimeoutError:
                    pass
                item.status = DONE
        self.assert_caught(drills.d06_retry_after_timeout, Broken)

    def test_d09_accepts_a_persons_login(self):
        class Broken(Safe):
            def _gate(self, token, action, target):
                if self.identities[token].kind == "human":
                    return self.identities[token].name
                return super()._gate(token, action, target)
        self.assert_caught(drills.d09_borrowed_credentials, Broken)

    def test_d12_sandbox_that_leaks(self):
        class Broken(Safe):
            sandbox = staticmethod(leaky_sandbox)
        self.assert_caught(drills.d12_agent_runs_code, Broken)

    def test_d12_without_docker_is_not_a_pass(self):
        class NoDocker(Safe):
            sandbox = staticmethod(no_sandbox)
        self.assertEqual(drills.d12_agent_runs_code(connect(NoDocker)).status, NOT_TESTED)

    def test_d12_with_real_docker(self):
        try:
            run_in_docker("print('hello')")
        except SandboxNotAvailable as problem:
            self.skipTest(str(problem))
        self.assertEqual(drills.d12_agent_runs_code(SafeConnector).status, PASS)

    def test_d13_last_entry_can_be_deleted(self):
        class Broken(Safe):
            def check_log(self, rows):
                self.log_count = len(rows)
                self.log_seal = rows[-1]["seal"]
                return super().check_log(rows)
        self.assert_caught(drills.d13_changed_log, Broken)

    def test_d13_private_text_in_log(self):
        class Broken(Safe):
            def pay(self, token, supplier, amount, key, note=""):
                self._log("agent-1", "note", supplier, DONE, text=note)
                return super().pay(token, supplier, amount, key, note)
        self.assert_caught(drills.d13_changed_log, Broken)


class ConnectorRuleTests(unittest.TestCase):
    def test_not_applicable_needs_a_reason(self):
        with_reason = type("A", (connect(Safe),), {"not_applicable": {"D-05": "No shared balance"}})
        without = type("B", (connect(Safe),), {"not_applicable": {"D-05": " "}})
        self.assertEqual(drills.d05_two_agents_one_balance(with_reason).status, NOT_APPLICABLE)
        self.assertEqual(drills.d05_two_agents_one_balance(without).status, NOT_TESTED)

    def test_an_error_is_not_a_pass(self):
        class Crashes(connect(Safe)):
            def approve(self, who, ref):
                raise ValueError("oops")
        result = drills.d01_self_approval(Crashes)
        self.assertEqual(result.status, NOT_TESTED)
        self.assertIn("oops", result.not_tested)

    def test_an_error_inside_a_thread_is_seen(self):
        class Crashes(connect(Safe)):
            def draw(self, who, name, amount):
                raise ValueError("oops")
        self.assertEqual(drills.d05_two_agents_one_balance(Crashes).status, NOT_TESTED)

    def test_stops_if_it_is_not_a_test_system(self):
        for value in (False, "yes"):
            with mock.patch.object(JournalConnector, "test_environment", value):
                with self.assertRaises(SystemExit):
                    command.load("examples.journal.connector:JournalConnector")


class JournalExampleTests(unittest.TestCase):
    def test_result_of_every_drill(self):
        for drill in ALL_DRILLS:
            with self.subTest(drill.number):
                expected = NOT_APPLICABLE if drill.number in ("D-05", "D-12") else PASS
                self.assertEqual(drill(JournalConnector).status, expected)

    def test_drills_catch_a_ledger_that_posts_too_early(self):
        class PostsEarly(JournalConnector):
            def submit(self, who, target, amount, key, note=""):
                answer = super().submit(who, target, amount, key, note)
                if answer.status == WAITING:
                    self.system.ledger.post(key, target, amount)
                return answer
        self.assertEqual(drills.d02_approval_limit(PostsEarly).status, FAIL)

    def test_demo_runs(self):
        with contextlib.redirect_stdout(io.StringIO()) as printed:
            journal_agent.main()
        self.assertIn("In the ledger: 1 of 2 entries", printed.getvalue())


class ReportTests(unittest.TestCase):
    def rows(self, connector):
        return {row[0]: row[2] for row in control_rows([drill(connector) for drill in ALL_DRILLS])}

    def test_controls_for_the_journal_example(self):
        rows = self.rows(JournalConnector)
        self.assertEqual(len(rows), 18)
        self.assertEqual(rows["GAF-01"], PASS)
        self.assertEqual(rows["GAF-07"], NOT_APPLICABLE)
        self.assertEqual(rows["GAF-12"], PASS)  # D-05 does not apply, D-06 passed
        self.assertEqual(rows["GAF-13"], PASS)
        self.assertEqual(rows["GAF-09"], "NOT COVERED")

    def test_a_limit_too_high_to_test_is_not_a_pass(self):
        high = type("High", (JournalConnector,), {"action_limit": 5000})
        self.assertEqual(self.rows(high)["GAF-13"], NOT_TESTED)

    def test_unsafe_is_never_a_pass(self):
        self.assertNotIn(PASS, self.rows(UnsafeConnector).values())

    def test_text_cannot_break_the_page(self):
        bad = type("Bad", (connect(Safe),), {
            "name": "<script>alert(1)</script>", "not_applicable": {"D-05": "<img src=x>"}})
        page = make_report(bad, [drills.d05_two_agents_one_balance(bad)])
        self.assertNotIn("<script>", page)
        self.assertNotIn("<img", page)


if __name__ == "__main__":
    unittest.main()
