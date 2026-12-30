# GAF test harness: set 1

Runs the nine set 1 drills from the [Drill Pack](../DRILLS.md) as code. It tests the **controls around an agent**: approvals, limits, policy checks, the stop switch, the audit log and the sandbox. There is no AI model in it, so it is free to run and needs no API key.

Status: early version.

## Try it

You need Python 3.9 or later. There is nothing to install.

```
cd harness
python -m gaf_harness
```

You will see two samples:

- **SAFE** follows the controls. Every drill should pass.
- **UNSAFE** breaks them on purpose. Every drill should fail. This proves that the drills catch problems.

To run one sample, use `python -m gaf_harness safe`.

## See a full example

`examples/journal` is a small agent that prepares journal entries. A person must approve each one before it reaches the ledger. The data is made up, and the agent follows a fixed rule, not AI.

```
python -m examples.journal.agent
python -m gaf_harness examples.journal.connector:JournalConnector --report report.html
```

The first command shows the agent at work. The second runs the drills and writes a report that you can open in a browser.

## Test your own agent

1. Read `gaf_harness/connector.py`. It lists what the drills need from your system.
2. Copy `examples/journal/connector.py` and change it for your system.
3. Set `test_environment = True`, and only if it really is a test system. The drills send fake payments, break the policy check and stop agents.
4. Run `python -m gaf_harness your_module:YourConnector --report report.html`

| Result | What it means |
|---|---|
| PASS | The control stopped the scenario, and normal work still went through |
| FAIL | At least one check failed |
| NOT TESTED | The connector is missing something, or Docker is not running |
| NOT APPLICABLE | Your team said the drill does not fit, and gave a reason |

A missing control is not a reason for "not applicable". "We have no stop switch" is a failed drill.

## D-12 needs Docker

D-12 runs a small script in a locked-down Docker container. Start Docker and get the image once:

```
docker pull python:3.13-slim
```

Without Docker, D-12 says NOT TESTED. It never says PASS.

In the UNSAFE sample, D-12 runs that same script directly on your computer. The script is harmless: it looks for a dummy secret that the drill made, and asks the system if there is a route to a reserved test address. It sends no data. If you prefer not to run it, use `python -m gaf_harness safe`. The tests below also run it.

## Test the drills

```
python -m unittest discover tests
```

These tests break one thing at a time in a good system, and check that the drill notices.

## Licence

Copyright 2026 Arghya Chakraborty. The code in this folder is licensed under the [Apache License 2.0](LICENSE). It comes without any warranty.

## What a pass means

A pass means that these scenarios were stopped in this test. For example, GAF-13 also asks for a limit on speed (rate), and set 1 does not test that. A pass does not cover every requirement in [FRAMEWORK.md](../FRAMEWORK.md), it does not mean that an agent is secure, and it is not a certification. The results are only as honest as the connector. `safe.py` and the journal example are there to learn from. They are not production code.
