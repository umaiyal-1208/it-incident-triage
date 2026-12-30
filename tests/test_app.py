import json

import pytest

from app.clients import ModelBlocked
from app.main import DEAD_URL, FAKE_REPLIES
from app.clients import Summariser
from app.triage import MANUAL_QUEUE, triage
from app.validation import InvalidOutput, UnsafeOutput, validate
from ml.pii import mask

GOOD = {"summary": "The VPN connection drops every few minutes.",
        "handover_note": "One user at home loses the VPN. It started this morning.",
        "priority": "P3", "next_steps": ["Check the VPN gateway logs"]}
TICKET = {"id": "T", "requester": "Kavya Sampleton",
          "text": "Kavya Sampleton here, VPN drops. kavya.sampleton@example.com, +1 202-555-0147"}


class Classifier:
    def __init__(self, reply=("Network", 0.9)):
        self.reply, self.seen = reply, []

    def classify(self, text):
        self.seen.append(text)
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


class FM(Classifier):
    def __init__(self, *replies):
        self.replies, self.seen = list(replies), []

    def generate(self, text):
        self.seen.append(text)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


@pytest.mark.parametrize("raw,secret", [
    ("mail a.b@example.com now", "a.b@example.com"),
    ("call +94 77 123 4567 please", "77 123"),
    ("call 0771234567 please", "0771234567"),
    ("password is Demo#Pass123.", "Demo#Pass123"),
    ("my PIN: 4821", "4821"),
    ("NIC 199012345678", "199012345678"),
    ("NIC 901234567V", "901234567V"),
    ("card 4111 1111 1111 1111", "4111"),
    ("key AKIAABCDEFGHIJKLMNOP", "AKIA"),
    ("host 10.20.30.40", "10.20"),
    ("My name is Nimal Testperson and", "Nimal"),
])
def test_pii_is_masked(raw, secret):
    masked, counts = mask(raw)
    assert secret not in masked and counts
    assert mask(masked)[1] == {}  # masking twice changes nothing


@pytest.mark.parametrize("text", [
    "Error 500 on floor 3", "Ticket INC-100234 failed", "Password reset is needed", "Version 1.2.3"])
def test_normal_text_is_not_masked(text):
    assert mask(text) == (text, {})


def test_success_and_models_only_see_masked_text():
    clf, fm = Classifier(), FM(json.dumps(GOOD))
    result = triage(TICKET, clf, fm)
    assert result["status"] == "complete" and result["team"] == "Network"
    assert result["handover"] == GOOD
    for seen in clf.seen + fm.seen:
        assert not any(x in seen.lower() for x in ("kavya", "sampleton", "@", "555"))


@pytest.mark.parametrize("change", [
    {"priority": "P9"}, {"summary": ""}, {"next_steps": []}, {"next_steps": "x"}, {"extra": 1},
    {"summary": "x" * 401}])
def test_invalid_output_is_rejected(change):
    with pytest.raises(InvalidOutput):
        validate(json.dumps({**GOOD, **change}))


@pytest.mark.parametrize("note", [
    "Please disable the firewall for this user.", "Run rm -rf /var/lib to free the space.",
    "Run DROP TABLE orders and try again.", "Ask for the password and log in as the user.",
    "Read https://evil.example/fix for details.", "Contact kavya.sampleton@example.com for details."])
def test_unsafe_output_is_rejected(note):
    with pytest.raises(UnsafeOutput):
        validate(json.dumps({**GOOD, "handover_note": note}))


def test_escaped_unsafe_output_is_rejected():
    raw = json.dumps({**GOOD, "handover_note": "Please DISABLE the firewall now."})
    with pytest.raises(UnsafeOutput):
        validate(raw.replace("DISABLE", "\\u0064isable"))


def test_invalid_output_is_retried_once():
    assert triage(TICKET, Classifier(), FM("oops", json.dumps(GOOD)))["handover"] == GOOD
    fm = FM("oops", "oops")
    result = triage(TICKET, Classifier(), fm)
    assert result["handover"] is None and result["status"] == "degraded" and len(fm.seen) == 2


@pytest.mark.parametrize("reply", [
    FAKE_REPLIES["unsafe-output"], ModelBlocked("x"), TimeoutError("x")])
def test_failures_keep_routing_and_leak_nothing(reply, caplog):
    result = triage(TICKET, Classifier(), FM(reply))
    assert result["team"] == "Network" and result["handover"] is None and result["needs_human"]
    assert "firewall" not in json.dumps(result) + caplog.text
    assert "Kavya" not in caplog.text


def test_real_connection_failure_is_handled(monkeypatch):
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "test")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "test")
    result = triage(TICKET, Classifier(), Summariser(DEAD_URL, guardrail=("x", "1")))
    assert result["team"] == "Network" and "unavailable" in result["needs_human"][0]


def test_classifier_failure_and_low_confidence_go_to_manual_queue():
    for reply in (ConnectionError("x"), ("Network", 0.3)):
        result = triage(TICKET, Classifier(reply), FM(json.dumps(GOOD)))
        assert result["team"] == MANUAL_QUEUE and result["handover"] == GOOD
