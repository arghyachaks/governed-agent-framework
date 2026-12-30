# Mapping and sources

GAF is independent. It is not endorsed by OWASP, NIST or the Cloud Security Alliance. The mappings show where each control relates to their guidance; they do not mean these bodies require GAF.

Where a mapping says "addresses", the control is GAF's own practical response to a named risk, not text taken from the source.

## OWASP Top 10 for Agentic Applications (2026)

| Risk | GAF controls |
|---|---|
| ASI01 Agent Goal Hijack | GAF-09, GAF-15 |
| ASI02 Tool Misuse and Exploitation | GAF-03, GAF-10 |
| ASI03 Identity and Privilege Abuse | GAF-01, GAF-04 |
| ASI04 Agentic Supply Chain Vulnerabilities | GAF-10 |
| ASI05 Unexpected Code Execution | GAF-07 |
| ASI06 Memory and Context Poisoning | GAF-09 |
| ASI07 Insecure Inter-Agent Communication | GAF-11 |
| ASI08 Cascading Failures | GAF-12, GAF-13 (addresses) |
| ASI09 Human-Agent Trust Exploitation | GAF-08, GAF-17 |
| ASI10 Rogue Agents | GAF-05 |

## NIST SI RMF 2.0 (initial public draft, NIST SP 2400-101 ipd, December 2026)

Page numbers refer to the printed page numbers of the initial public draft.

| Reference | GAF controls |
|---|---|
| GOVERN 1.6 Inventory of SI systems | GAF-14 |
| GOVERN 3.2 Roles for human-SI configurations and oversight (p. 28) | GAF-01, GAF-16 |
| MAP 2.2 Protocols for human-in-the-loop oversight (p. 30) | GAF-02, GAF-08 |
| MAP 4.1 Risks of SI system components | GAF-10 |
| MEASURE 2.4 Monitoring in production | GAF-06 |
| MEASURE 3.3 Feedback, appeal and override (p. 33) | GAF-17 |
| MANAGE 1.1 Authorisation and re-authorisation | GAF-18 |
| MANAGE 2.4 Supersede, disengage or deactivate | GAF-05 |
| Section 3.3 Agentic systems: scope constraints, traceable logging, permission controls | GAF-04, GAF-06, GAF-15 |
| Appendix A Separation of verification from test (pp. 36–37) | GAF-01 |

## Cloud Security Alliance

Research note "NIST SI RMF 2.0 Draft: The Agent Gap and What to Comment" (December 2026), which lists agent-related gaps in the NIST draft.

| Gap named in the note | GAF controls |
|---|---|
| Inventory of agents and their reach | GAF-14 |
| Delegated authority | GAF-16 |
| Oversight thresholds | GAF-02 |
| Tool and connector risk | GAF-10 |
| Action-level traceability and identity | GAF-04, GAF-06 |
| Re-authorisation triggers | GAF-18 |
| Runtime containment | GAF-05 |
| Multi-agent interaction | GAF-11, GAF-13 |

## OWASP Agent Control Standard

The Agent Control Standard defines how a separate Guardian Agent checks an agent's next action and permits, denies or modifies it before it runs. GAF-03 follows this pattern.

## Links

- OWASP Top 10 for Agentic Applications: https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications/
- OWASP Agent Control Standard: https://github.com/GenAI-Security-Project/agent-control-standard
- NIST SI RMF 2.0 draft: https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.2400-101.ipd.pdf
- CSA research note: https://labs.cloudsecurityalliance.org/research/csa-research-note-nist-si-rmf-2-draft-comments-20261212-csa/
