# Governed Agent Framework (GAF)

**A practical set of controls for building AI agents that are safe and secure enough to act in the real world.**

Version 0.1 (draft for public review)

AI agents no longer only answer questions. They call tools, change records, move money and talk to other agents. GAF turns guidance from OWASP, NIST and the Cloud Security Alliance into 18 controls that developers can build against and test.

## Why GAF

Existing guidance tells you what can go wrong. GAF tells you what to build, and how to check it works:

- **Concrete requirements.** Every control uses MUST and SHOULD statements you can design to.
- **A test for every control.** Each one includes a check that shows it works, not just that it exists.
- **Prioritised.** Start with the seven controls you need before any agent goes live.
- **Mapped.** Every control links to the OWASP Agentic Top 10, NIST SI RMF 2.0 and CSA guidance.

## The controls

### Priority 1: before go-live

| ID | Control |
|---|---|
| GAF-01 | Separation of duties |
| GAF-02 | Impact-based human approval |
| GAF-03 | Policy check before every action |
| GAF-04 | Own identity, least privilege |
| GAF-05 | Stop switch |
| GAF-06 | Tamper-evident audit trail |
| GAF-07 | No unreviewed code execution |

### Priority 2: safe at scale

| ID | Control |
|---|---|
| GAF-08 | Reviewers see the facts |
| GAF-09 | Treat inputs as untrusted |
| GAF-10 | Approved tools only |
| GAF-11 | Secure agent-to-agent messages |
| GAF-12 | No double actions |
| GAF-13 | Contain failures |

### Priority 3: governance over time

| ID | Control |
|---|---|
| GAF-14 | Agent inventory |
| GAF-15 | Defined scope |
| GAF-16 | Named accountable owner |
| GAF-17 | Watch for rubber-stamping |
| GAF-18 | Re-approve on change |

- Full requirements and tests: [FRAMEWORK.md](FRAMEWORK.md)
- Drills to test the controls: [DRILLS.md](DRILLS.md)
- Code that runs the set 1 drills: [harness](harness/README.md)
- Sources and mappings: [MAPPING.md](MAPPING.md)

## How to use it

1. **Designing an agent:** go through Priority 1 before writing code. Each control should have a place in your design.
2. **Before go-live:** run the Verify test for every Priority 1 control. If one fails, the agent is not ready. The [Drill Pack](DRILLS.md) has 19 ready-made scenarios; start with set 1. The [test harness](harness/README.md) can run those nine drills against your test system.
3. **Reviewing someone else's agent:** use the controls as a checklist and ask for the evidence from each Verify test.

## Status and contributions

This is an early draft. Corrections, examples and challenges are welcome: open an issue or a pull request. See [CONTRIBUTING.md](CONTRIBUTING.md).

GAF is an independent project. It is not endorsed by OWASP, NIST or the Cloud Security Alliance.

## Author

Arghya Chakraborty, AI engineering leader. Drafted with AI assistance and reviewed by the author.

## Licence

The documents are licensed under [Creative Commons Attribution 4.0 (CC BY 4.0)](LICENSE). You can use, adapt and share them, including commercially, with credit.

The code in the `harness` folder is licensed under the [Apache License 2.0](harness/LICENSE).
