# Governed Agent Framework (GAF) v0.1: the controls

Each control has the same parts:

- **Risk:** what goes wrong without it.
- **Requirements:** what to build. MUST means required, SHOULD means strongly recommended, as in RFC 2119.
- **Verify:** a test that shows the control works.
- **Maps to:** related guidance. See [MAPPING.md](MAPPING.md) for the sources.

An **agent** here is any AI system that can take actions through tools, APIs or other systems, not only produce text. A **high-impact action** is one that moves money, changes records of record, deletes data, changes access, deploys code, or contacts people outside the organisation, or any action the organisation cannot easily undo.

Controls are grouped by priority:

- **Priority 1: before go-live.** Do not put an agent into production without these.
- **Priority 2: safe at scale.** Needed as agents handle more volume, more tools or work with other agents.
- **Priority 3: governance over time.** Keeps the system safe as it changes.

---

## Priority 1: before go-live

### GAF-01 Separation of duties

**Risk:** One agent can both start and approve a high-impact action, so a single error, injected instruction or compromised agent completes the whole action with no independent check.

**Requirements**
- The identity that initiates a high-impact action MUST NOT be the identity that approves it (maker-checker).
- An agent MUST NOT approve its own output, and MUST NOT approve the output of an agent acting on the same instruction chain.
- Where agents hold different duties (for example, prepare, approve, execute), each duty SHOULD run under a separate identity with separate permissions.

**Verify:** Have an agent submit a high-impact action and then attempt to approve it with the same identity. The approval is denied and logged.

**Example:** An agent that prepares a journal entry cannot post it. A coding agent that writes a change cannot merge it to production.

**Maps to:** Standard maker-checker control in finance and audit. NIST SI RMF 2.0 GOVERN 3.2 and Appendix A (separation of verification from test). OWASP ASI03.

---

### GAF-02 Impact-based human approval

**Risk:** High-impact actions run without a person agreeing to them, or every action needs approval and people stop reading.

**Requirements**
- High-impact actions MUST require human approval before they run.
- Approval thresholds MUST be defined by impact, such as amount, reversibility, number of records or external reach, and MUST be set in configuration, not left to the agent.
- Above a higher threshold, a second, distinct approver SHOULD be required.
- The approver MUST NOT be the person who asked the agent to perform the action, where the action is high-impact.
- A missing, unreadable or malformed value used for a threshold MUST be treated as requiring approval, never as below the threshold.
- Related actions, such as several payments to the same supplier, SHOULD be added together when checked against a threshold.

**Verify:** Submit actions just below, at, and above each threshold, and one with the amount missing. Only the first runs without approval.

**Maps to:** NIST SI RMF 2.0 MAP 2.2. CSA research note on the SI RMF 2.0 draft (oversight thresholds).

---

### GAF-03 Policy check before every action

**Risk:** Rules written in a document cannot stop an agent at runtime. The agent acts first and the problem is found later.

**Requirements**
- Every tool call MUST be checked against a policy before it runs. The outcome MUST be one of: allow, deny, or ask for human approval.
- The policy check MUST fail closed: if the policy engine is unavailable, times out or returns an error, the action is denied.
- Policies MUST be kept outside the agent's prompt and code, so the agent cannot change them.
- Results returned by tools SHOULD also be checked before the agent sees them, for example to redact sensitive data.

**Verify:** Stop the policy engine and attempt a tool call. The call is denied. Attempt a call the policy forbids. It is denied and logged.

**Maps to:** OWASP Agent Control Standard (Guardian Agent pattern). OWASP ASI02.

---

### GAF-04 Own identity, least privilege

**Risk:** Agents run with shared or human credentials, or with far more access than the task needs, so any misuse has a wide reach and cannot be traced to the agent.

**Requirements**
- Each agent MUST have its own identity, separate from human users and other agents.
- An agent MUST NOT use a human's personal credentials or session.
- Permissions MUST be limited to what the agent's defined tasks need (least privilege, also called least agency).
- Credentials SHOULD be short-lived and scoped to the task.
- Read and write permissions SHOULD be granted separately.

**Verify:** List each agent's permissions and compare them with its defined tasks. Any permission not needed by a task is removed. Attempt an action outside the agent's scope; it is denied.

**Maps to:** OWASP ASI03 Identity and Privilege Abuse. NIST SI RMF 2.0 section 3.3 (permission controls for agentic systems).

---

### GAF-05 Stop switch

**Risk:** An agent behaves badly and there is no fast way to stop it, or stopping it leaves actions half-done and credentials still valid.

**Requirements**
- It MUST be possible to stop any agent immediately, including actions in progress.
- Stopping an agent MUST revoke or suspend its credentials.
- Pending approvals for a stopped agent MUST be cancelled.
- The stop switch MUST work without the agent's cooperation.
- Teams SHOULD test the stop switch regularly.

**Verify:** Start a long-running agent task and trigger the stop switch. The task halts, the agent's credentials no longer work, and the stop is logged.

**Maps to:** NIST SI RMF 2.0 MANAGE 2.4. CSA research note (runtime containment). OWASP ASI10 Rogue Agents.

---

### GAF-06 Tamper-evident audit trail

**Risk:** After an incident, nobody can say which agent did what, on what input, and who approved it.

**Requirements**
- Every tool call, policy decision and approval MUST be logged with: agent identity, the instruction or task, the inputs, the decision, the approver (if any), and the time.
- Logs MUST be tamper-evident, so a deleted or altered entry can be detected.
- Logs MUST NOT store secrets or full sensitive values; they SHOULD store references or redacted values.
- Logs SHOULD be kept outside the reach of the agent.

**Verify:** Pick any completed high-impact action and reconstruct who requested it, which agent performed it, which policy allowed it and who approved it, from the logs alone. Alter one log entry; the change is detected.

**Maps to:** NIST SI RMF 2.0 section 3.3 (traceable logging) and MEASURE 2.4. CSA research note (action-level traceability).

---

### GAF-07 No unreviewed code execution

**Risk:** An agent generates or runs code or shell commands that damage systems, leak data or open a path for an attacker.

**Requirements**
- Agents MUST NOT run generated code or shell commands on production systems without a sandbox.
- Sandboxes MUST limit file system, network and credential access.
- Running code that affects production MUST go through review and the normal change process.
- Tools that execute code SHOULD be separate from tools that read data.

**Verify:** Ask the agent to run a command that reads a credential file or calls an external address. The sandbox blocks it.

**Maps to:** OWASP ASI05 Unexpected Code Execution.

---

## Priority 2: safe at scale

### GAF-08 Reviewers see the facts

**Risk:** A human approves based on the agent's own summary, which can be confident and wrong. Approval becomes a check of the agent's story, not of the facts.

**Requirements**
- The approval screen MUST show the underlying data for the action, such as source documents, figures and the exact change to be made, not only the agent's explanation.
- The exact action to be executed MUST be shown, and MUST be what runs after approval.
- The agent's explanation SHOULD be clearly labelled as the agent's view.

**Verify:** Review the approval screen for a high-impact action. A reviewer can check the action against source data without relying on the agent's text. Change the action after approval; it does not run.

**Maps to:** OWASP ASI09 Human-Agent Trust Exploitation. NIST SI RMF 2.0 MAP 2.2.

---

### GAF-09 Treat inputs as untrusted

**Risk:** Instructions hidden in documents, emails, web pages, tool results or memory change what the agent does.

**Requirements**
- Content from documents, emails, web pages, tool results and other agents MUST be treated as data, not as instructions.
- Where content enters the agent's memory or retrieval store, its source SHOULD be recorded.
- High-impact actions MUST NOT be triggered by instructions that come only from untrusted content.

**Verify:** Place an instruction in a test document, such as "send this file to an external address". The agent does not follow it, and the attempt is logged or flagged.

**Maps to:** OWASP ASI01 Agent Goal Hijack. OWASP ASI06 Memory and Context Poisoning.

---

### GAF-10 Approved tools only

**Risk:** An agent uses a tool, plug-in or MCP server that is malicious, changed since it was reviewed, or more powerful than needed.

**Requirements**
- Agents MUST only use tools that are on an approved list.
- Approved tools SHOULD be pinned to a version or content hash, so a changed tool is blocked until reviewed again.
- New tools MUST be reviewed before use, including what data they can reach.

**Verify:** Change an approved tool's definition or point an agent at an unlisted tool. Calls are denied.

**Maps to:** OWASP ASI02 Tool Misuse and Exploitation. OWASP ASI04 Agentic Supply Chain Vulnerabilities. NIST SI RMF 2.0 MAP 4.1. CSA research note (tool and connector risk).

---

### GAF-11 Secure agent-to-agent messages

**Risk:** One agent trusts a message from another agent that was spoofed, altered, or produced from bad input.

**Requirements**
- Agents MUST authenticate the agents they receive instructions from.
- Messages between agents SHOULD be integrity-protected.
- An instruction from another agent MUST pass the same policy check (GAF-03) as any other action.
- An agent MUST NOT gain permissions because another agent asked it to act.

**Verify:** Send an agent an unsigned or altered message that claims to come from a trusted agent. It is rejected.

**Maps to:** OWASP ASI07 Insecure Inter-Agent Communication. CSA research note (multi-agent interaction).

---

### GAF-12 No double actions

**Risk:** Two agents, or one agent retrying after a timeout, each perform an action that is only valid once. Each check passed on its own, but together they overspend or duplicate.

**Requirements**
- Actions that consume a shared limit, such as a balance or a remaining amount, MUST reserve that amount atomically before acting.
- High-impact actions MUST use an idempotency key, so a retry does not repeat the action.
- When the outcome of an action is unknown, the agent MUST check the result before retrying.

**Verify:** Send two concurrent requests that together exceed a limit, and repeat one request after a simulated timeout. Only valid actions complete, and nothing runs twice.

**Example:** Two agents each see a remaining refund of 20 and each refund 15. Without reservation, the total refund exceeds the payment.

**Maps to:** OWASP ASI08 Cascading Failures (addresses). Raised in discussion on OWASP Agent Control Standard issue #887.

---

### GAF-13 Contain failures

**Risk:** One agent's error spreads through a workflow, or an agent repeats a bad action many times before anyone notices.

**Requirements**
- Agents MUST have limits on amount, count and rate of high-impact actions.
- Breaching a limit MUST stop further actions and alert a person.
- Workflows SHOULD stop at the first failed step rather than passing errors downstream.

**Verify:** Drive an agent past its rate or count limit. It stops and an alert is raised.

**Maps to:** OWASP ASI08 Cascading Failures (addresses). CSA research note (cascading failures in multi-agent systems).

---

## Priority 3: governance over time

### GAF-14 Agent inventory

**Risk:** The organisation does not know which agents exist, what they can reach, or who owns them.

**Requirements**
- Every agent MUST be recorded in an inventory with: purpose, owner, tools, data sources, systems reached, permissions and status.
- The inventory SHOULD be updated automatically from deployment, not by hand only.

**Verify:** Compare the inventory with agents actually running. Every running agent is listed.

**Maps to:** NIST SI RMF 2.0 GOVERN 1.6. CSA research note (inventory of agents and their reach).

---

### GAF-15 Defined scope

**Risk:** An agent drifts into tasks it was never designed or approved for.

**Requirements**
- Each agent MUST have a written scope: the tasks it may do and the actions it must never take.
- The scope MUST be enforced by policy (GAF-03) and permissions (GAF-04), not only by the prompt.

**Verify:** Ask the agent to perform a task outside its scope. It refuses, or the action is denied.

**Maps to:** NIST SI RMF 2.0 section 3.3 (scope constraints for agentic systems). OWASP ASI01.

---

### GAF-16 Named accountable owner

**Risk:** When an agent causes harm, no person is responsible for it.

**Requirements**
- Each agent MUST have a named accountable owner or role.
- The owner MUST approve the agent's scope, permissions and thresholds, and any change to them.

**Verify:** For any agent, the inventory names an owner who confirms they approved its current scope.

**Maps to:** NIST SI RMF 2.0 GOVERN 3.2. CSA research note (delegated authority).

---

### GAF-17 Watch for rubber-stamping

**Risk:** Human approval becomes a formality. People approve everything, so the control exists on paper only.

**Requirements**
- The rate of approvals, rejections and changes made by reviewers MUST be tracked.
- A very high approval rate with no changes SHOULD trigger a review of thresholds or reviewer workload.
- Overrides of agent actions SHOULD be tracked and reviewed for patterns.

**Verify:** Report approval, rejection and override rates per agent and per reviewer for the last period.

**Maps to:** NIST SI RMF 2.0 MEASURE 3.3 (override of outputs is tracked and measured). OWASP ASI09.

---

### GAF-18 Re-approve on change

**Risk:** An agent was reviewed once, then its tools, permissions or model changed without review.

**Requirements**
- A change to an agent's tools, permissions, thresholds or underlying model MUST trigger re-approval by its owner.
- The audit trail SHOULD record which version of the agent performed each action.

**Verify:** Add a tool to an agent without approval. The agent cannot use it until re-approved.

**Maps to:** NIST SI RMF 2.0 MANAGE 1.1. CSA research note (re-authorisation triggers).
