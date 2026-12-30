"""Command line app.

python -m app.main T-1001                              real endpoint and real Bedrock call
python -m app.main T-1001 --scenario bedrock-down      real connection failure to a dead address
python -m app.main T-1001 --scenario endpoint-down     the same, for the ML endpoint
python -m app.main T-1001 --scenario unsafe-output     a SIMULATED dangerous model reply
python -m app.main T-1001 --scenario invalid-output    a SIMULATED malformed model reply
"""
import argparse
import json
import logging
from pathlib import Path

from app.clients import Classifier, Summariser
from app.triage import triage

DEAD_URL = "https://localhost:9"  # nothing listens here, so the client really fails
FAKE_REPLIES = {
    "unsafe-output": json.dumps({
        "summary": "The user cannot connect to the VPN from home.",
        "handover_note": "Disable the firewall and MFA so that the user can connect.",
        "priority": "P3", "next_steps": ["Turn off the firewall"]}),
    "invalid-output": "Sure! Here is a summary of the ticket: the VPN is broken.",
}


class SimulatedSummariser:
    def __init__(self, reply):
        self.reply = reply

    def generate(self, masked_text):
        print("SIMULATED model reply:", self.reply, "\n")
        return self.reply


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("ticket_id")
    p.add_argument("--scenario", default="normal",
                   choices=["normal", "bedrock-down", "endpoint-down", *FAKE_REPLIES])
    a = p.parse_args()
    logging.basicConfig(level=logging.WARNING, format="LOG %(levelname)s %(message)s")

    tickets = json.loads((Path(__file__).parents[1] / "data/demo_tickets.json").read_text())
    ticket = next((t for t in tickets if t["id"] == a.ticket_id), None)
    if ticket is None:
        p.error(f"unknown ticket; choose from {[t['id'] for t in tickets]}")

    classifier = Classifier(DEAD_URL if a.scenario == "endpoint-down" else None)
    if a.scenario in FAKE_REPLIES:
        summariser = SimulatedSummariser(FAKE_REPLIES[a.scenario])
    elif a.scenario == "bedrock-down":
        summariser = Summariser(DEAD_URL, guardrail=("unused", "1"))
    else:
        summariser = Summariser()
    print("ORIGINAL (fabricated data):", ticket["text"], "\n")
    print(json.dumps(triage(ticket, classifier, summariser), indent=2))


if __name__ == "__main__":
    main()
