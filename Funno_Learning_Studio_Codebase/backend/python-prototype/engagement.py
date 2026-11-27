from pathlib import Path

import joblib

MODEL_PATH = Path(__file__).parent / "ml" / "engagement.joblib"


def classify_engagement(attendance, assessment, participation):
    values = {
        "attendance": attendance,
        "assessment": assessment,
        "participation": participation,
    }

    missing = [
        name
        for name, value in values.items()
        if value is None
    ]

    if missing:
        return {
            "score": None,
            "state": "Insufficient Data",
            "recommendation": (
                "Record the missing measures before "
                "interpreting engagement."
            ),
            "evidence": "Missing: " + ", ".join(missing),
            "mode": "insufficient data",
        }

    if MODEL_PATH.exists():
        model = joblib.load(MODEL_PATH)
        row = [[
            float(attendance),
            float(assessment),
            float(participation),
        ]]
        state = str(model.predict(row)[0])
        score = None
        mode = "trained scikit-learn model"
    else:
        score = (
            attendance * 0.30
            + assessment * 0.30
            + participation * 0.40
        )

        if score >= 80:
            state = "High"
        elif score >= 60:
            state = "Moderate"
        else:
            state = "Low"

        mode = "weighted demo rule, not trained ML"

    advice = {
        "High": "Offer an advanced activity or group discussion.",
        "Moderate": "Provide revision quizzes and practice exercises.",
        "Low": "Consider a teacher check-in and targeted support.",
    }

    features = {
        "Attendance": attendance,
        "Assessment": assessment,
        "Participation": participation,
    }
    lowest = min(features, key=features.get)

    return {
        "score": round(score, 2) if score is not None else None,
        "state": state,
        "recommendation": advice.get(
            state,
            "Review this result with the teacher.",
        ),
        "evidence": (
            f"{lowest} is the lowest recorded feature at "
            f"{features[lowest]}%. Review other evidence as well."
        ),
        "mode": mode,
    }