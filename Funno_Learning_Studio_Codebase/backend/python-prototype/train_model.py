import argparse
import csv
from collections import Counter
from pathlib import Path

import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split

FEATURES = ["attendance", "assessment", "participation"]
LABEL = "label"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_path")
    args = parser.parse_args()

    with open(args.csv_path, newline="", encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file))

    required = FEATURES + [LABEL]

    if not rows or any(column not in rows[0] for column in required):
        raise SystemExit(
            "CSV must have attendance, assessment, participation, label columns."
        )

    if len(rows) < 10:
        raise SystemExit(
            "Use at least 10 labelled rows; more representative examples are needed."
        )

    X = []
    y = []

    for row in rows:
        try:
            features = [float(row[name]) for name in FEATURES]
        except (TypeError, ValueError):
            raise SystemExit(
                "The three feature columns must contain numbers from 0 to 100."
            )

        if any(value < 0 or value > 100 for value in features):
            raise SystemExit("Feature values must be between 0 and 100.")

        X.append(features)
        y.append(row[LABEL].strip())

    if any(label == "" for label in y):
        raise SystemExit("Every row needs an engagement label.")

    counts = Counter(y)
    if len(counts) < 2 or min(counts.values()) < 2:
        raise SystemExit(
            "Each category needs at least two labelled examples."
        )

    class_count = len(counts)
    test_count = max(class_count, round(len(y) * 0.25))

    if test_count >= len(y):
        raise SystemExit("Add more labelled rows for a train/test split.")

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=test_count,
        random_state=42,
        stratify=y,
    )

    model = RandomForestClassifier(
        n_estimators=200,
        random_state=42,
        class_weight="balanced",
    )
    model.fit(X_train, y_train)

    predictions = model.predict(X_test)
    accuracy = accuracy_score(y_test, predictions)

    majority_label = Counter(y_train).most_common(1)[0][0]
    baseline = sum(label == majority_label for label in y_test) / len(y_test)

    print(f"Test rows: {len(y_test)}")
    print(f"Model accuracy: {accuracy:.3f}")
    print(f"Majority-class baseline: {baseline:.3f}")
    print(classification_report(y_test, predictions, zero_division=0))

    output = Path(__file__).parent / "ml" / "engagement.joblib"
    output.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, output)
    print(f"Saved trained model to: {output}")


if __name__ == "__main__":
    main()