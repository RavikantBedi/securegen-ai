"""Regenerate the two-page fictional case with PyMuPDF."""

from pathlib import Path
import pymupdf as pdf

doc = pdf.open()
page = doc.new_page(width=595, height=842)


def color_tuple(code):
    return tuple(v / 255 for v in bytes.fromhex(code.lstrip("#")))


def wrap(body):
    line = ""
    for word in body.split():
        candidate = (line + " " + word).strip()
        if pdf.get_text_length(candidate, fontsize=11) > 496:
            yield line
            line = word
        else:
            line = candidate
    yield line


navy = "#162841"
blue = "#1558A6"


def text(x, y, t, size=11, color=navy, bold=False):
    page.insert_text(
        (x, 842 - y),
        t,
        fontsize=size,
        fontname="hebo" if bold else "helv",
        color=color_tuple(color),
    )


def head(n, t):
    text(
        45,
        788,
        "SECUREGEN    /    INCIDENT REVIEW                                      FICTIONAL CASE    0"
        + str(n),
        10,
        blue,
        True,
    )
    text(45, 736, t, 25, navy, True)
    for y in (715, 65):
        page.draw_line((45, 842 - y), (550, 842 - y), color=color_tuple("#AAC4D7"))
    text(
        45,
        43,
        "EDXSO    /    Assignment 1      +      All times IST      +      Proposed response, no live customer data",
        10,
        blue,
    )


def block(y, title, body):
    text(45, y, title, 13, blue, True)
    for i, line in enumerate(wrap(body)):
        text(45, y - 20 - i * 15, line)
    assert y - 20 - i * 15 > 70


head(1, "A healthy sign-up hid a broken studio")
block(
    686,
    "Executive summary   /   Proposed SEV 1",
    "All generation attempts failed while credits continued to be deducted. The previous version was restored after 230 minutes of known disruption. Billing integrity and total loss of the core action justify the highest priority. Restoration did not resolve the outstanding charges.",
)
text(45, 592, "Friday   /   Confirmed events", 13, blue, True)
for i, (at, event) in enumerate(
    [
        ("10:05", "A new frontend version is deployed manually."),
        (
            "10:20",
            "Sign-ups work. Every Generate Video click fails. Credits are still deducted.",
        ),
        ("12:40", "The first customer complaint arrives through WhatsApp."),
        ("13:30", "A developer finds the frontend calling http://localhost:8000/api."),
        (
            "14:10",
            "The old version is restored manually. 312 failures remain unrefunded.",
        ),
    ]
):
    text(45, 566 - 28 * i, at, 11, blue, True)
    text(105, 566 - 28 * i, event)
block(
    412,
    "Root cause and contributing conditions",
    "The shipped frontend addressed the visitor's own computer instead of the production API. The manual release allowed that destination through. The symptom also shows that a debit could survive a failed action. The exact debit path, underlying storage and existence of a separate billing request are unknown. Preserve the released assets and transaction records to establish that path.",
)
block(
    298,
    "Detection gap   /   140 minutes until complaint",
    "A working registration path cannot prove that Generate reaches its intended destination. Even a healthy API may receive no generation traffic at all. No effective check stopped this release or surfaced the failure before the complaint. Diagnosis took another 50 minutes and manual rollback another 40.",
)
block(
    183,
    "Impact and recovery",
    "312 failed attempts do not imply 312 distinct customers. The number of customers and value of lost credits require a ledger audit. Users lost access to paid work and faced uncertainty about balances. Support workload and loss of trust are plausible business impacts. Confirm restoration with a browser submission, successful worker result and exactly one debit before reopening.",
)
page = doc.new_page(width=595, height=842)
head(2, "Restore balances and prevent recurrence")
block(
    686,
    "Refund procedure   /   Proposed, separate from the demo ledger",
    "Preserve read-only copies of release metadata, edge logs, failed client events, job history and billing records. Inspect the 10:05-14:10 window with a buffer for clock skew and delayed processing. Include debits with no server job. Join by original charge ID, account and request reference. Exclude verified successes and previous reversals. Quarantine uncertain matches for review.",
)
block(
    570,
    "Reconcile before posting",
    "Compare distinct failed attempts to 312 and investigate gaps. Sum eligible charges per account. Have a second reviewer approve a dry run. In one transaction per debit, lock the original row, recheck final status, then insert an equal reversal under a unique original-debit key. Release open holds instead. Record case ID, reviewer and timestamps. Rerun expecting zero new reversals. Compare totals and notify each affected account privately.",
)
text(45, 440, "Corrective actions   /   Deadlines from restoration", 13, blue, True)
for i, (priority, owner, action, test) in enumerate(
    [
        (
            "P0   4h",
            "Billing",
            "Stop debits before success.",
            "Replay failure and duplicate delivery. Require zero failed charges.",
        ),
        (
            "P0   1d",
            "Support + Finance",
            "Complete the approved refund batch.",
            "Match each debit to a reversal or exception and verify a clean rerun.",
        ),
        (
            "P0   1d",
            "Web",
            "Use same-origin routes and reject loopback in release assets.",
            "CI rejects a fixture with the incident URL and accepts the clean build.",
        ),
        (
            "P0   2d",
            "SRE",
            "Run a browser journey every 45 seconds.",
            "Inject a probe-only wrong URL. Require an alert within five minutes.",
        ),
        (
            "P1   3d",
            "Release",
            "Gate promotion on a canary and keep prior images.",
            "Rehearse rollback and confirm existing job history and one new job.",
        ),
        (
            "P1   7d",
            "Data",
            "Alert on ledger discrepancies.",
            "Verify reconciler reports a mismatch in a rollback-only test.",
        ),
    ]
):
    y = 414 - 42 * i
    text(45, y, priority, 10, blue, True)
    text(107, y, owner + "    /    " + action, 10, navy, True)
    text(107, y - 15, test, 10)
block(
    143,
    "Communication and closure",
    "Support should acknowledge disruption immediately, give hourly updates and confirm refunds individually without exposing other users. At day seven, review exceptions, browser alerts and release evidence. Treat delivery of a usable result and correct billing as separate checks.",
)
doc.save(str(Path(__file__).with_suffix(".pdf")))
