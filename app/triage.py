"""The triage workflow: mask -> classify -> summarise -> validate -> safe result."""
import logging

from app.clients import ModelBlocked
from app.validation import InvalidOutput, UnsafeOutput, validate
from ml.pii import contains_pii, mask

log = logging.getLogger("triage")
MANUAL_QUEUE = "Service Desk (manual routing)"
MIN_CONFIDENCE = 0.50
MAX_TICKET_CHARS = 4000


def triage(ticket, classifier, summariser):
    """Always return a usable result. Logs hold reasons only, never ticket text or model output."""
    text = ticket.get("text", "")
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_TICKET_CHARS:
        raise ValueError(f"Ticket text must be 1 to {MAX_TICKET_CHARS} characters")
    names = [ticket["requester"]] if ticket.get("requester") else []
    masked, counts = mask(text, names)
    result = {"ticket_id": ticket.get("id"), "masked_text": masked, "pii_masked": counts,
              "team": MANUAL_QUEUE, "confidence": None, "handover": None,
              "status": "complete", "needs_human": []}

    if contains_pii(masked, names):  # fail closed: send nothing if masking was incomplete
        result["needs_human"].append("masking could not be verified; no model was called")
        result["status"] = "degraded"
        return result

    try:
        team, confidence = classifier.classify(masked)
        result["confidence"] = confidence
        if confidence >= MIN_CONFIDENCE:
            result["team"] = team
        else:
            result["needs_human"].append(f"low routing confidence (best guess: {team})")
    except Exception as error:  # any dependency failure must leave the ticket routable
        log.warning("classifier unavailable: %s", type(error).__name__)
        result["needs_human"].append("classifier unavailable; route manually")

    result["handover"], problem = _handover(masked, names, summariser)
    if problem:
        result["needs_human"].append(problem)
    if result["needs_human"]:
        result["status"] = "degraded"
    return result


def _handover(masked, names, summariser):
    for attempt in (1, 2):
        try:
            return validate(summariser.generate(masked), names), None
        except InvalidOutput as error:
            log.warning("invalid model output (attempt %d): %s", attempt, error)
        except UnsafeOutput as error:
            log.warning("unsafe model output withheld: %s", error)
            return None, "AI summary withheld: failed safety check; write it manually"
        except ModelBlocked:
            log.warning("guardrail intervened")
            return None, "AI summary withheld: blocked by guardrail; write it manually"
        except Exception as error:
            log.warning("foundation model unavailable: %s", type(error).__name__)
            return None, "AI summary unavailable; write it manually"
    return None, "AI summary withheld: invalid format twice; write it manually"
