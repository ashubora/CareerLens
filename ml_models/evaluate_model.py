"""Evaluate the saved resume classifier on a fixed real-resume holdout set.

Run from the project root:
    python ml_models/evaluate_model.py

Uses the same preprocessing and stratified split seed as train_model.py. Any
synthetic augmentation is absent from this holdout, so the report measures
performance on the original dataset's real records.
"""
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split
from category_config import EXCLUDED_CATEGORIES


ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "dataset" / "resume_dataset_all.csv"
MODEL = ROOT / "ml_models" / "resume_classifier.pkl"
REPORT = ROOT / "reports" / "model_accuracy.txt"


def main():
    if not DATA.exists():
        raise SystemExit(f"Dataset not found: {DATA}")
    if not MODEL.exists():
        raise SystemExit(f"Trained model not found: {MODEL}. Run ml_models/train_model.py first.")

    df = pd.read_csv(DATA).dropna(subset=["Resume_str", "Category"]).copy()
    df["Resume_str"] = df["Resume_str"].astype(str).str.strip()
    df["Category"] = df["Category"].astype(str).str.strip()
    df = df[(df["Resume_str"] != "") & (df["Category"] != "")]
    df = df[~df["Category"].isin(EXCLUDED_CATEGORIES)]
    df = df.drop_duplicates(subset=["Resume_str"])

    _, X_test, _, y_test = train_test_split(
        df["Resume_str"],
        df["Category"],
        test_size=0.2,
        random_state=42,
        stratify=df["Category"],
    )
    model = joblib.load(MODEL)
    predictions = model.predict(X_test)

    accuracy = accuracy_score(y_test, predictions)
    macro_f1 = f1_score(y_test, predictions, average="macro", zero_division=0)
    report = classification_report(y_test, predictions, zero_division=0)
    output = (
        "CareerLens resume category model evaluation\n"
        "Evaluation set: fixed 20% stratified holdout from the original dataset\n"
        f"Excluded categories: {', '.join(sorted(EXCLUDED_CATEGORIES))}\n"
        f"Holdout records: {len(y_test)}\n"
        f"Accuracy: {accuracy:.4f} ({accuracy * 100:.2f}%)\n"
        f"Macro F1: {macro_f1:.4f}\n\n"
        "Per-category precision, recall, F1, and support:\n"
        f"{report}"
    )

    print(output)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(output, encoding="utf-8")
    print(f"Saved evaluation report to: {REPORT}")


if __name__ == "__main__":
    main()

