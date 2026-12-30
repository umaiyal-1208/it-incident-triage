"""Generate the synthetic ticket dataset. Every name, e-mail and phone number is fabricated.

Usage: python scripts/generate_data.py   (deterministic: same seed, same file)
"""
import csv
import random
from pathlib import Path

SEED = 42
ROWS_PER_SCENARIO = 12
MISROUTED_RATE = 0.03  # real queues contain some wrongly labelled tickets

SCENARIOS = {
    "Network": [
        "VPN connection drops every few minutes", "Cannot connect to the office Wi-Fi",
        "Network is very slow in the branch office", "DNS is not resolving internal host names",
        "Switch on floor 3 is offline and the network is down", "High packet loss on the WAN link to the branch",
        "Firewall is blocking traffic to the partner network", "VPN client cannot reach the gateway",
        "Wi-Fi signal is weak and the connection drops in the meeting room", "Router reboot caused a network outage at the branch",
        "Network latency is high between the two offices", "No internet connection on the wired LAN port",
        "Firewall rule change stopped the VPN traffic", "DHCP is not giving an IP address on the office network",
        "Wi-Fi connection fails for guests in the office", "DNS lookup is slow over the VPN connection",
    ],
    "Database": [
        "SQL query is running very slowly on the reporting database", "Database server is out of storage for the transaction log",
        "Deadlocks reported on the orders table", "Nightly database backup failed",
        "Replication lag on the standby database", "Database connection pool is exhausted",
        "Index is missing on the customer table and the query times out", "Restore of the database backup did not complete",
        "SQL error when inserting rows into the invoice table", "Database replication has stopped",
        "Stored procedure returns duplicate rows from the table", "Tablespace is full on the production database",
        "Query on the orders table causes blocking locks", "SQL agent backup job failed overnight",
        "Schema migration left the database table locked", "Slow query after the database index rebuild",
    ],
    "Application": [
        "Payroll application crashes when opening a report", "Web portal shows error 500 after the new release",
        "Mobile app freezes on the payment screen", "Export button in the finance application does nothing",
        "Application page is blank after the update", "HR portal shows an error when submitting a leave form",
        "The app crashes on start after the latest release", "Report screen in the CRM application shows wrong totals",
        "Invoice form in the portal does not save", "Search feature in the web application returns an error page",
        "New release broke the checkout page on the web portal", "Application shows a bug in the date field on the form",
        "Dashboard page in the app does not load after the update", "Finance portal throws an error when exporting a report",
        "Upload feature in the mobile app crashes", "CRM application screen freezes when saving a form",
    ],
    "Access Management": [
        "Password reset is needed for a locked account", "New starter needs access to the shared finance folder",
        "MFA code is not accepted at login", "Account is locked after too many login attempts",
        "User needs permission to the HR group", "Leaver account must be disabled today",
        "Password expired and the user cannot log in", "MFA device was lost and the user needs a login reset",
        "Role change requires new access permission", "Access denied when opening the shared folder",
        "Single sign-on login fails for one user account", "Contractor account needs an access extension",
        "User was removed from the permission group by mistake", "Locked account after a password change",
        "Request for admin permission on a shared mailbox", "New user account cannot log in with MFA",
    ],
    "Hardware": [
        "Laptop screen is cracked", "Printer on floor 2 has a paper jam",
        "Laptop battery does not charge", "Docking station does not detect the monitor",
        "Keyboard keys are stuck on the laptop", "Desktop computer does not power on",
        "Monitor is flickering", "Printer prints blank pages",
        "Laptop fan is loud and the device overheats", "Mouse and keyboard are not detected by the docking station",
        "Laptop charger is broken", "Headset microphone is broken",
        "Printer is out of toner and shows a paper tray fault", "Desktop hard drive makes a clicking noise",
        "Laptop does not power on after a liquid spill", "Second monitor stays black when plugged into the laptop",
    ],
}
OPENERS = ["", "Hi team, ", "Urgent: ", "Good morning. ", "Hello, "]
IMPACTS = [
    "This affects the whole team.", "Only one person is affected.", "It started this morning.",
    "We have a client deadline today.", "It has happened twice this week.", "Please help as soon as possible.",
    "It worked fine yesterday.", "There is no workaround.",
]
FIRST = ["Nimal", "Kavya", "Arjun", "Dilini", "Ruwan", "Sahan", "Meera", "Tharushi", "Imran", "Priya"]
LAST = ["Testperson", "Sampleton", "Demosinghe", "Mockwell", "Fakeratne", "Examplar"]


def main():
    rng = random.Random(SEED)
    teams = list(SCENARIOS)
    rows = []
    for team, scenarios in SCENARIOS.items():
        for s_no, scenario in enumerate(scenarios):
            for _ in range(ROWS_PER_SCENARIO):
                first, last = rng.choice(FIRST), rng.choice(LAST)
                text = f"{rng.choice(OPENERS)}{scenario}. {' '.join(rng.sample(IMPACTS, 2))}"
                if rng.random() < 0.4:
                    # example.com and 555-01xx are reserved for fictional use
                    text += (f" Contact me at {first.lower()}.{last.lower()}@example.com"
                             f" or +1 202-555-01{rng.randrange(100):02d}.")
                label = team
                if rng.random() < MISROUTED_RATE:
                    label = rng.choice([t for t in teams if t != team])
                rows.append([f"{team[:3].upper()}-{s_no:02d}", text, label])
    rng.shuffle(rows)
    out = Path(__file__).resolve().parents[1] / "data" / "tickets.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["scenario_id", "text", "team"])
        w.writerows(rows)
    print(f"Wrote {len(rows)} synthetic tickets to {out}")


if __name__ == "__main__":
    main()
