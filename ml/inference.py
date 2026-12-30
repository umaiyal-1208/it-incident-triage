"""Request handler that runs inside the SageMaker scikit-learn serving container."""
import json
import os

import joblib

MAX_CHARS = 5000


def model_fn(model_dir):
    return joblib.load(os.path.join(model_dir, "model.joblib"))


def input_fn(body, content_type):
    if content_type != "application/json":
        raise ValueError("Content type must be application/json")
    text = json.loads(body).get("text")
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_CHARS:
        raise ValueError(f"'text' must be a non-empty string of at most {MAX_CHARS} characters")
    return text


def predict_fn(text, model):
    probabilities = model.predict_proba([text])[0]
    scores = {str(c): round(float(p), 4) for c, p in zip(model.classes_, probabilities)}
    team = max(scores, key=scores.get)
    return {"team": team, "confidence": scores[team], "scores": scores}


def output_fn(prediction, accept):
    return json.dumps(prediction), "application/json"
