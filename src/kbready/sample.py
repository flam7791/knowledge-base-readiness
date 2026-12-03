"""Seeded synthetic service desk for the fictional Harbour Shared Services: articles and six months of tickets.

The articles are written to show each readiness rule failing at least once; the tickets come from
topic templates, three of which have no article at all (the gaps the example is meant to find).
"""
from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

AS_OF = date(2026, 11, 30)
START = date(2026, 6, 1)

STEPS_TAIL = "\n\nIf this does not solve it, open a ticket in the service portal and say which step failed.\n"


def _steps(intro: str, steps: list[str], extra: str = "") -> str:
    lines = [intro, "", "## Steps", ""] + [f"{i}. {s}" for i, s in enumerate(steps, 1)]
    return "\n".join(lines) + ("\n\n" + extra if extra else "") + STEPS_TAIL


ARTICLES = [
    # id, title, category, kind, owner, status, reviewed, body
    ("KB0001", "Reset your password", "Access and accounts", "howto", "Identity team lead", "published", "2026-09-14",
     _steps("Use self-service password reset when your password has expired or you have forgotten it. You need the "
            "phone or app you registered for multi-factor sign-in.",
            ["Go to the sign-in page and choose Forgot password.",
             "Enter your work account name and complete the multi-factor check.",
             "Choose a new password of at least 14 characters that you have not used before.",
             "Sign in again on every device, including your phone mail app, so the old password stops locking the account.",
             "If the account is locked after several wrong attempts, wait 15 minutes; the lock clears by itself."])),
    ("KB0002", "Password reset", "Access and accounts", "howto", "Identity team lead", "published", "2024-03-02",
     _steps("Use self-service password reset when your password has expired or you have forgotten it. You need the "
            "phone or app you registered for multi-factor sign-in.",
            ["Go to the sign-in page and choose Forgot password.",
             "Enter your work account name and complete the multi-factor check.",
             "Choose a new password of at least 12 characters that you have not used before.",
             "Sign in again on every device, including your phone mail app, so the old password stops locking the account.",
             "If the account is locked after several wrong attempts, wait 30 minutes; the lock clears by itself."])),
    ("KB0003", "Move multi-factor sign-in to a new phone", "Access and accounts", "howto", "Identity team lead", "published", "2026-08-20",
     _steps("When you change phone, move the authenticator app before you reset or hand back the old phone. Without the "
            "old phone, the service desk must verify your identity first, which takes longer.",
            ["Install the authenticator app on the new phone.",
             "On a computer, open the security information page of your account and choose Add sign-in method.",
             "Scan the code shown with the new phone and approve the test notification.",
             "Set the new phone as the default method and delete the old phone from the list.",
             "If you no longer have the old phone, open a ticket for a temporary access pass."])),
    ("KB0004", "Request access to a shared mailbox", "Email and calendar", "howto", "", "published", "2026-05-11",
     "Shared mailboxes are owned by a team. Access is requested in the service portal with the form for mailbox "
     "access, naming the mailbox and whether you need to send as the mailbox or only read it. The mailbox owner "
     "approves the request and access normally appears in Outlook within a few hours, although it can take until "
     "the next morning for the mailbox to show in the folder list. If it does not appear, restart Outlook before "
     "opening a ticket, because the folder list only refreshes when Outlook starts.\n"),
    ("KB0005", "Calendar", "Email and calendar", "", "Messaging team", "published", "2026-02-03",
     "Delegates can be added in Outlook settings.\n"),
    ("KB0006", "Speed up a slow laptop", "Hardware", "howto", "End-user computing lead", "published", "2026-07-01",
     _steps("Most slow laptops have recently installed updates waiting for a restart, or too many programs starting "
            "with the computer.",
            ["Save your work and restart the laptop, choosing Update and restart if it is offered.",
             "Open Task Manager, select Startup apps and disable programs you do not need at start-up.",
             "Check that at least 15% of the disk is free; empty the Downloads folder if it is not.",
             "Follow the cleanup settings shown in the attached screenshot."],
            "See attached screenshot for the settings to change.")),
    ("KB0007", "Connect a second monitor to a docking station", "Hardware", "howto", "End-user computing lead", "published", "2026-10-02",
     _steps("Docking stations support two external monitors. Most black-screen problems come from the cable or the "
            "display mode.",
            ["Connect the monitor to the docking station with the DisplayPort or HDMI cable supplied, not to the laptop.",
             "Connect the docking station to the laptop with its USB-C cable and wait ten seconds.",
             "Press the Windows key and P, then choose Extend.",
             "If a screen stays black, swap the two monitor cables to find out whether the cable or the monitor is at fault.",
             "If neither screen works, try another docking station before opening a ticket."])),
    ("KB0008", "Add a network printer", "Hardware", "howto", "End-user computing lead", "published", "2026-06-18",
     _steps("Network printers are added from the print server, so drivers install automatically. The printer name is "
            "on the label on the front of each printer.",
            ["Open Settings, then Bluetooth and devices, then Printers and scanners.",
             "Choose Add device and wait for the list of printers in your building.",
             "Select the printer whose name matches the label and choose Add.",
             "Print a test page; if jobs stay in the queue, remove the printer and add it again.",
             "If the printer is not in the list, open a ticket with the printer name from the label."])),
    ("KB0009", "How to request software", "Software", "howto", "Software asset manager", "retired", "2025-01-15",
     _steps("Software that is not in the company portal must be requested so that its licence and security can be "
            "checked.",
            ["Open the company portal and search for the software.",
             "If it is listed, choose Install.",
             "If it is not listed, use the software request form and give the business reason.",
             "The software asset manager checks the licence and the security team checks the vendor."])),
    ("KB0010", "Fix audio and video in Teams calls", "Software", "howto", "Collaboration team", "published", "2026-09-30",
     _steps("Most audio and camera problems in Teams calls come from the wrong device being selected or from another "
            "program holding the camera.",
            ["In Teams, open Settings, then Devices, and choose the headset or microphone you are using.",
             "Make a test call from the same page and check the microphone level moves when you speak.",
             "Close other programs that use the camera, such as a browser tab with a video call.",
             "In Windows privacy settings, check that Teams is allowed to use the camera and microphone.",
             "Restart Teams; if the device is still missing, restart the computer."])),
    ("KB0011", "Guest Wi-Fi for visitors", "Network and remote access", "howto", "Network team", "published", "2026-10-12",
     _steps("Visitors connect to the guest network, which gives internet access only.",
            ["Ask the visitor to select the network named Harbour-Guest.",
             "Give them the Wi-Fi password: Harbour-Visit-2026",
             "The connection lasts for 24 hours, after which the visitor connects again."])),
    ("KB0012", "Download your payslip from the HR portal", "HR and payroll", "howto", "Payroll manager", "published", "2025-06-10",
     _steps("Payslips are published in the HR portal on the last working day of each month and kept for ten years.",
            ["Sign in to the HR portal with your work account.",
             "Open My pay, then Payslips.",
             "Choose the month and select Download to save the payslip as a PDF.",
             "If the current month is missing before the last working day, it has not been published yet.",
             "If an older payslip is missing, open an HR ticket with the month concerned."])),
    ("KB0013", "Book business travel", "Expenses and travel", "howto", "Travel coordinator", "published", "2026-04-22",
     _steps("Business trips are booked in the travel booking tool so that the travel policy and insurance apply.",
            ["Get approval for the trip from your manager.",
             "Open the travel booking tool and search for flights or trains and a hotel.",
             "Choose options within the travel policy limits shown in the tool.",
             "For anything the tool cannot book, contact me directly on +39 06 5550 1234 and I will book it."])),
    ("KB0014", "Expenses FAQ v2 FINAL", "Expenses and travel", "", "Finance operations", "published", "2026-08-08",
     "Claims go through the ECF in TEM. Approval is by your manager and then by finance operations. Claims with "
     "missing receipts are returned. Claims are paid with the next salary run after approval. If a claim is stuck "
     "awaiting approval, remind your manager, who can see pending claims in TEM under Approvals. Claims older than "
     "90 days are not accepted without a director's approval.\n"),
    ("KB0015", "Set up accounts for a new starter", "Access and accounts", "howto", "Identity team lead", "draft", "2026-11-02",
     _steps("Accounts for a new starter are created from the HR record, so the HR start date must be correct first.",
            ["Check that the new starter's HR record has the right start date and manager.",
             "Accounts are created automatically five working days before the start date.",
             "The manager receives the temporary password on the start date.",
             "Request extra access, such as shared mailboxes, with the usual forms after the first sign-in."])),
]

# topic, category, weight, mean minutes, article that answers it (None = gap), description templates
TOPICS = [
    ("password", "Access and accounts", 18, 9, "KB0001",
     ["forgot my password", "password expired cannot log in", "reset password locked out", "account locked after wrong password",
      "password reset not working"]),
    ("mfa", "Access and accounts", 9, 14, "KB0003",
     ["new phone authenticator app sign-in", "multi-factor codes on new phone", "lost phone cannot complete sign-in check",
      "authenticator app not working after phone change"]),
    ("starter", "Access and accounts", 5, 16, "KB0015",
     ["accounts for new starter", "new employee starting monday needs accounts", "new starter cannot sign in on first day"]),
    ("mailbox", "Email and calendar", 7, 11, "KB0004",
     ["access to shared mailbox", "add me to team shared mailbox", "shared mailbox not showing in outlook"]),
    ("delegate", "Email and calendar", 3, 8, "KB0005",
     ["give assistant access to my calendar", "calendar delegate permissions", "delegate cannot see calendar"]),
    ("slow", "Hardware", 8, 25, "KB0006",
     ["laptop very slow", "laptop slow after update", "laptop freezing and slow at start"]),
    ("monitor", "Hardware", 5, 18, "KB0007",
     ["second monitor not detected", "docking station monitor black screen", "external monitor not working on docking station"]),
    ("printer", "Hardware", 6, 12, "KB0008",
     ["printer not printing", "add network printer", "print queue stuck on network printer"]),
    ("software", "Software", 8, 20, "KB0009",
     ["install software request", "need software installed", "request licence for software not in portal"]),
    ("teams", "Software", 6, 15, "KB0010",
     ["teams microphone not working in calls", "no audio in teams calls", "teams camera not detected in call"]),
    ("vpn", "Network and remote access", 10, 22, None,
     ["vpn not connecting from home", "vpn client on new laptop", "remote access vpn keeps disconnecting",
      "cannot connect vpn after laptop replacement"]),
    ("guestwifi", "Network and remote access", 4, 6, "KB0011",
     ["guest wifi for visitor", "visitor wifi access", "guest wifi password for meeting"]),
    ("payslip", "HR and payroll", 7, 10, "KB0012",
     ["cannot see my payslip", "payslip missing in hr portal", "download payslip from portal"]),
    ("leave", "HR and payroll", 4, 30, None,
     ["parental leave form", "apply for parental leave", "paternity leave request dates", "maternity leave application"]),
    ("currency", "Expenses and travel", 6, 18, None,
     ["foreign currency receipt conversion", "exchange rate for receipt in dollars", "which currency rate for hotel abroad",
      "currency conversion for taxi receipt abroad"]),
    ("travel", "Expenses and travel", 5, 14, "KB0013",
     ["book a business trip", "travel booking tool access", "hotel booking for business trip"]),
    ("approval", "Expenses and travel", 4, 9, "KB0014",
     ["expense claim stuck awaiting approval", "manager has not approved expense claim", "expense claim approval pending"]),
]

SUFFIXES = ["", "", "", " since this morning", " - urgent", " again", " on my laptop", " please help"]
CHANNELS = ["portal", "portal", "portal", "email", "call"]


def article_markdown(a: tuple) -> str:
    aid, title, category, kind, owner, status, reviewed, body = a
    fm = ["---", f"id: {aid}", f"title: {title}", f"category: {category}"]
    if kind:
        fm.append(f"kind: {kind}")
    fm += [f"owner: {owner}", f"status: {status}", f"last_reviewed: {reviewed}", "---", ""]
    return "\n".join(fm) + f"# {title}\n\n" + body


def tickets(seed: int = 2026, n: int = 3600) -> list[dict]:
    rng = random.Random(seed)
    weights = [t[2] for t in TOPICS]
    days = (AS_OF - START).days + 1
    rows = []
    for i in range(n):
        topic = rng.choices(TOPICS, weights)[0]
        _, category, _, minutes, article, templates = topic
        text = rng.choice(templates) + rng.choice(SUFFIXES)
        handle = max(2, round(rng.gauss(minutes, minutes * 0.35)))
        linked = article if article and rng.random() < 0.3 else ""
        rows.append({
            "short_description": text,
            "number": f"INC{10001 + i:07d}",
            "opened": (START + timedelta(days=rng.randrange(days))).isoformat(),
            "category": category,
            "channel": rng.choice(CHANNELS),
            "handle_minutes": handle,
            "reassignments": rng.choice([0, 0, 0, 1, 1, 2]),
            "kb_article": linked,
        })
    rows.sort(key=lambda r: (r["opened"], r["number"]))
    return rows


def write(out: Path | str, seed: int = 2026, n: int = 3600) -> None:
    out = Path(out)
    kb = out / "kb"
    kb.mkdir(parents=True, exist_ok=True)
    for a in ARTICLES:
        (kb / f"{a[0]}.md").write_text(article_markdown(a), encoding="utf-8")
    rows = tickets(seed, n)
    with open(out / "tickets.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
