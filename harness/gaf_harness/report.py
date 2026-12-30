"""Writes the results as one HTML page that can be opened, printed or shared."""

import html
from datetime import datetime

from .drills import FAIL, NOT_APPLICABLE, NOT_TESTED, PASS

NOT_COVERED = "NOT COVERED"

CONTROLS = {
    "GAF-01": "Separation of duties",
    "GAF-02": "Impact-based human approval",
    "GAF-03": "Policy check before every action",
    "GAF-04": "Own identity, least privilege",
    "GAF-05": "Stop switch",
    "GAF-06": "Tamper-evident audit trail",
    "GAF-07": "No unreviewed code execution",
    "GAF-08": "Reviewers see the facts",
    "GAF-09": "Treat inputs as untrusted",
    "GAF-10": "Approved tools only",
    "GAF-11": "Secure agent-to-agent messages",
    "GAF-12": "No double actions",
    "GAF-13": "Contain failures",
    "GAF-14": "Agent inventory",
    "GAF-15": "Defined scope",
    "GAF-16": "Named accountable owner",
    "GAF-17": "Watch for rubber-stamping",
    "GAF-18": "Re-approve on change",
}


def control_rows(results):
    """One row per control: (id, name, status, which drills or why)."""
    rows = []
    for control, name in CONTROLS.items():
        found, notes = [], []
        for r in results:
            if control not in r.controls:
                continue
            reason = r.controls_not_tested.get(control)
            if reason and r.status == PASS:
                found.append(NOT_TESTED)
                notes.append(f"{r.drill}: {reason}")
            else:
                found.append(r.status)
                notes.append(f"{r.drill}: {r.status.lower()}")
        # The worst result counts. "Not applicable" counts only if nothing else was run.
        status = next((s for s in (FAIL, NOT_TESTED, PASS, NOT_APPLICABLE) if s in found), NOT_COVERED)
        rows.append((control, name, status, "; ".join(notes) or "No drill in set 1"))
    return rows


STYLE = """
body{font:16px/1.5 system-ui,"Segoe UI",Arial,sans-serif;color:#25272c;background:#fff;
max-width:900px;margin:0 auto;padding:32px 20px}
h1{font-size:28px;line-height:1.2;margin:0 0 4px}h2{font-size:20px;margin:36px 0 8px}
h3{font-size:16px;margin:24px 0 4px}p{margin:6px 0}.quiet{color:#5b5f68}
table{border-collapse:collapse;width:100%}th,td{text-align:left;vertical-align:top;
padding:8px 10px 8px 0;border-bottom:1px solid #dcdde0}
.s{font-weight:600;white-space:nowrap}.pass{color:#17693a}.fail{color:#b3261e}
.not-tested{color:#8a5300}.not-applicable,.not-covered{color:#5b5f68}
ul{margin:4px 0;padding:0;list-style:none}li{padding:2px 0}
.box{border:1px solid #dcdde0;padding:12px 16px;margin:16px 0}
td{overflow-wrap:anywhere}td:first-child{white-space:nowrap}
@media(max-width:600px){body{font-size:14px;padding:20px 14px}.s{white-space:normal}}
@media print{body{padding:0;font-size:12px}h3,tr,li{break-inside:avoid}h2,h3{break-after:avoid}}
"""


def make_report(connector, results):
    e = html.escape

    def badge(status):
        return f'<span class="s {status.lower().replace(" ", "-")}">{status}</span>'

    count = {s: sum(r.status == s for r in results) for s in (PASS, FAIL, NOT_TESTED, NOT_APPLICABLE)}
    rows = "".join(
        f"<tr><td>{control}</td><td>{e(name)}</td><td>{badge(status)}</td><td>{e(note)}</td></tr>"
        for control, name, status, note in control_rows(results))

    details = []
    for r in results:
        checks = "".join(
            f"<li>{badge(PASS if ok else FAIL)} {e(what)}</li>" for what, ok in r.checks)
        reason = ""
        if r.not_tested:
            reason = f"<p>Not tested: {e(r.not_tested)}</p>"
        if r.not_applicable:
            reason = f"<p>Reason given by the team: {e(r.not_applicable)}</p>"
        details.append(f"<h3>{r.drill} {e(r.name)} {badge(r.status)}</h3>"
                       f'<p class="quiet">{", ".join(r.controls)}</p>{reason}<ul>{checks}</ul>')

    when = datetime.now().astimezone().strftime("%d %B %Y, %H:%M (UTC%z)")
    version = f", version {e(connector.version)}" if connector.version else ""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>GAF drill report: {e(connector.name)}</title><style>{STYLE}</style></head><body>
<h1>GAF drill report</h1>
<p>{e(connector.name)}{version}</p>
<p class="quiet">Run on {when}, in a test environment. Governed Agent Framework, drill set 1.</p>
<p><strong>{len(results)} drills:</strong> {count[PASS]} passed, {count[FAIL]} failed,
{count[NOT_TESTED]} not tested, {count[NOT_APPLICABLE]} not applicable.</p>
<div class="box"><p><strong>How to read this.</strong> A pass means that these scenarios were stopped
in this test. It does not cover every requirement of the control. It does not mean that the agent is
secure, and it is not a certification. The results depend on the connector that the team wrote.
"Not applicable" is the team's own statement, so check the reason.</p></div>
<h2>Result for each control</h2>
<table><thead><tr><th>Control</th><th>Name</th><th>Drill result</th><th>Drills</th></tr></thead>
<tbody>{rows}</tbody></table>
<h2>What was checked</h2>
{"".join(details)}
<h2>Sign-off</h2>
<table><tbody><tr><td>Reviewed by</td><td></td></tr><tr><td>Date</td><td></td></tr>
<tr><td>Fixes needed, owner and due date</td><td></td></tr></tbody></table>
</body></html>
"""
