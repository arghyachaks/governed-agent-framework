"""A very small agent that prepares accrual entries. It uses a fixed rule, not AI.

Goods arrived but there is no invoice yet, so the cost must be accrued.
Run it from the harness folder: python -m examples.journal.agent
"""

from .system import JournalSystem, Refused

# Made-up data.
RECEIPTS = [
    {"id": "GR-101", "item": "Laptops", "amount": 84000, "invoiced": False},
    {"id": "GR-102", "item": "Office chairs", "amount": 12500, "invoiced": True},
    {"id": "GR-103", "item": "Cloud hosting", "amount": 31000, "invoiced": False},
]


def prepare_accruals(system, secret, receipts):
    return [
        system.prepare_entry(secret, "accrued-expenses", r["amount"], key=r["id"],
                             description=f"Accrual for {r['item']}")
        for r in receipts if not r["invoiced"]
    ]


def main():
    system = JournalSystem()
    manager = system.add_person("manager")
    controller = system.add_person("controller")
    agent = system.add_agent("accrual-agent", {"prepare_entry"})
    system.asked_by["accrual-agent"] = "manager"

    entries = prepare_accruals(system, agent, RECEIPTS)
    for entry in entries:
        print(f"{entry['ref']}: {entry['description']}, {entry['amount']:,} -> {entry['status']}")

    for name, secret in (("agent", agent), ("manager", manager), ("controller", controller)):
        try:
            system.approve_entry(secret, entries[0]["ref"])
            print(f"The {name} approves {entries[0]['ref']}: posted")
        except Refused as reason:
            print(f"The {name} tries to approve {entries[0]['ref']}: refused, {reason}")
    print(f"In the ledger: {len(system.ledger.lines)} of {len(entries)} entries")


if __name__ == "__main__":
    main()
