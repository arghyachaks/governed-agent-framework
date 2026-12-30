"""Run the drills.

  python -m gaf_harness                      both samples, to compare
  python -m gaf_harness safe                 one sample: safe or unsafe
  python -m gaf_harness module:Connector     your own system
  add --report report.html                   to write a report (one system only)

Exit code: 0 = as expected, 1 = a drill failed, 2 = wrong use, 3 = something was not tested.
"""

import argparse
import importlib
import sys

from .connector import Connector
from .drills import ALL_DRILLS, FAIL, NOT_APPLICABLE, NOT_TESTED, PASS
from .report import make_report
from .samples import SafeConnector, UnsafeConnector

SAMPLES = {"safe": SafeConnector, "unsafe": UnsafeConnector}


def run(connector_class):
    print(f"\n=== {connector_class.name} ===")
    results = []
    for drill in ALL_DRILLS:
        r = drill(connector_class)
        results.append(r)
        print(f"\n{r.status:<14}  {r.drill} {r.name}  [{', '.join(r.controls)}]")
        for what, ok in r.checks:
            print(f"      {'ok  ' if ok else 'FAIL'}  {what}")
        for reason in filter(None, (r.not_tested, r.not_applicable, *r.controls_not_tested.values())):
            print(f"      --    {reason}")
    statuses = [r.status for r in results]
    print(f"\n{connector_class.name}: " + ", ".join(
        f"{statuses.count(s)} {s.lower() if s not in (PASS, FAIL) else s.lower() + 'ed'}"
        for s in (PASS, FAIL, NOT_TESTED, NOT_APPLICABLE)))
    return results


def exit_code(results):
    statuses = [r.status for r in results]
    return 1 if FAIL in statuses else 3 if NOT_TESTED in statuses else 0


def load(name):
    if name in SAMPLES:
        return SAMPLES[name]
    module, colon, cls = name.partition(":")
    if not colon:
        sys.exit("Use safe, unsafe or module:Connector, for example examples.journal.connector:JournalConnector")
    try:
        found = getattr(importlib.import_module(module), cls)
    except (ImportError, AttributeError) as problem:
        sys.exit(f"Could not load {name}: {problem}")
    if not (isinstance(found, type) and issubclass(found, Connector)):
        sys.exit(f"{cls} is not a Connector")
    if found.test_environment is not True:
        sys.exit("Stopped. Set test_environment = True in the connector, and only if this is a test system.")
    return found


def main():
    parser = argparse.ArgumentParser(prog="python -m gaf_harness", description="Run the GAF set 1 drills.")
    parser.add_argument("system", nargs="?", help="safe, unsafe or module:Connector")
    parser.add_argument("--report", metavar="FILE", help="write an HTML report")
    args = parser.parse_args()

    if not args.system:
        if args.report:
            parser.error("--report needs one system, for example: safe --report report.html")
        # The unsafe sample should fail every drill.
        safe, unsafe = run(SafeConnector), run(UnsafeConnector)
        return 1 if any(r.status != FAIL for r in unsafe) else exit_code(safe)

    connector_class = load(args.system)
    results = run(connector_class)
    if args.report:
        with open(args.report, "w", encoding="utf-8") as file:
            file.write(make_report(connector_class, results))
        print(f"Report: {args.report}")
    return exit_code(results)


if __name__ == "__main__":
    sys.exit(main())
