"""Tune and train the CareerLens resume category classifier."""
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.pipeline import Pipeline
from category_config import EXCLUDED_CATEGORIES
from sklearn.svm import LinearSVC


ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "dataset" / "resume_dataset_19_categories.csv"
MODEL_OUT = ROOT / "ml_models" / "resume_classifier.pkl"
REPORTS = ROOT / "reports"


def word_vectorizer(ngram_range=(1, 2), sublinear_tf=False, min_df=1,
                   stop_words="english", max_features=100_000, binary=False):
    return TfidfVectorizer(
        analyzer="word",
        stop_words=stop_words,
        ngram_range=ngram_range,
        max_features=max_features,
        min_df=min_df,
        sublinear_tf=sublinear_tf,
        binary=binary,
    )


def candidates():
    """Compare compact candidate settings selected with training-only CV."""
    configs = [
        ("word_12_C4", word_vectorizer(), 4, None),
        ("word_12_C8", word_vectorizer(), 8, None),
        ("word_13_C4", word_vectorizer(ngram_range=(1, 3), max_features=120_000), 4, None),
        ("word_12_balanced_C8", word_vectorizer(), 8, "balanced"),
    ]
    return [
        (name, Pipeline([("tfidf", vectorizer), ("clf", LinearSVC(C=c, class_weight=weight))]))
        for name, vectorizer, c, weight in configs
    ]


if not DATA.exists():
    raise SystemExit(f"Filtered dataset not found: {DATA}. Run ml_models/prepare_filtered_dataset.py first.")

df = pd.read_csv(DATA).dropna(subset=["Resume_str", "Category"]).copy()
df["Resume_str"] = df["Resume_str"].astype(str).str.strip()
df["Category"] = df["Category"].astype(str).str.strip()
df = df[(df["Resume_str"] != "") & (df["Category"] != "")]
df = df[~df["Category"].isin(EXCLUDED_CATEGORIES)]
df = df.drop_duplicates(subset=["Resume_str"])
if df["Category"].nunique() < 2:
    raise SystemExit("The dataset needs at least two labeled resume categories.")

X = df["Resume_str"]
y = df["Category"]
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)
# The separate resume_data.csv mapping was evaluated but did not improve
# real-resume holdout accuracy, so this production trainer uses labeled source
# resumes only.
cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)
print(f"Excluded categories: {', '.join(sorted(EXCLUDED_CATEGORIES))}")
print(f"Real rows: {len(df)} | Categories: {y.nunique()} | Train: {len(X_train)} | Real holdout: {len(X_test)}")
print("Selecting settings using 3-fold CV on the training portion only.")

results = []
for name, pipeline in candidates():
    scores = cross_validate(
        pipeline,
        X_train,
        y_train,
        cv=cv,
        scoring={"accuracy": "accuracy", "macro_f1": "f1_macro"},
        n_jobs=1,
        error_score="raise",
    )
    accuracy = float(scores["test_accuracy"].mean())
    macro_f1 = float(scores["test_macro_f1"].mean())
    results.append({"name": name, "pipeline": pipeline, "cv_accuracy": accuracy, "cv_macro_f1": macro_f1})
    print(f"{name}: CV accuracy={accuracy:.4f}, macro-F1={macro_f1:.4f}", flush=True)

# Select by cross-validation, with macro-F1 as a tie-breaker; the holdout set is
# used only once at the end for an unbiased final check.
best_result = max(results, key=lambda row: (row["cv_accuracy"], row["cv_macro_f1"]))
best = best_result["pipeline"]
best.fit(X_train, y_train)
prediction = best.predict(X_test)
holdout_accuracy = accuracy_score(y_test, prediction)
holdout_macro_f1 = f1_score(y_test, prediction, average="macro", zero_division=0)

joblib.dump(best, MODEL_OUT)
REPORTS.mkdir(parents=True, exist_ok=True)
(REPORTS / "classification_report.txt").write_text(
    classification_report(y_test, prediction, zero_division=0), encoding="utf-8"
)

labels = best.named_steps["clf"].classes_
cm = confusion_matrix(y_test, prediction, labels=labels)
fig, ax = plt.subplots(figsize=(12, 10))
ax.imshow(cm, cmap="Purples")
ax.set_title("Resume category confusion matrix")
ax.set_xlabel("Predicted")
ax.set_ylabel("Actual")
ax.set_xticks(range(len(labels)), labels, rotation=90)
ax.set_yticks(range(len(labels)), labels)
fig.tight_layout()
fig.savefig(REPORTS / "confusion_matrix.png", dpi=160)
plt.close(fig)

comparison = sorted(results, key=lambda row: (row["cv_accuracy"], row["cv_macro_f1"]), reverse=True)
fig, ax = plt.subplots(figsize=(10, 5))
ax.bar([row["name"] for row in comparison], [row["cv_accuracy"] for row in comparison], color="#6558c9")
ax.set_ylim(0, 1)
ax.set_ylabel("3-fold CV accuracy (training split)")
ax.tick_params(axis="x", labelrotation=55)
fig.tight_layout()
fig.savefig(REPORTS / "model_comparison.png", dpi=160)
plt.close(fig)

lines = [
    f"Selected configuration: {best_result['name']}",
    f"Excluded categories: {', '.join(sorted(EXCLUDED_CATEGORIES))}",
    f"Selection CV accuracy: {best_result['cv_accuracy']:.4f}",
    f"Selection CV macro-F1: {best_result['cv_macro_f1']:.4f}",
    f"Holdout accuracy: {holdout_accuracy:.4f}",
    f"Holdout macro-F1: {holdout_macro_f1:.4f}",
    "",
    "All candidate CV scores:",
]
lines.extend(
    f"{row['name']}: CV accuracy={row['cv_accuracy']:.4f}, CV macro-F1={row['cv_macro_f1']:.4f}"
    for row in comparison
)
(REPORTS / "model_comparison.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

print(f"Selected: {best_result['name']}")
print(f"Holdout accuracy: {holdout_accuracy:.4f}; macro-F1: {holdout_macro_f1:.4f}")
print((REPORTS / "classification_report.txt").read_text(encoding="utf-8"))
