"""Create the cleaned 19-category dataset used to train CareerLens."""
from pathlib import Path

import pandas as pd

from category_config import EXCLUDED_CATEGORIES


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "dataset" / "resume_dataset_all.csv"
OUTPUT = ROOT / "dataset" / "resume_dataset_19_categories.csv"


def main():
    if not SOURCE.exists():
        raise SystemExit(f"Source dataset not found: {SOURCE}")

    df = pd.read_csv(SOURCE)
    required = {"ID", "Resume_str", "Category"}
    missing = required.difference(df.columns)
    if missing:
        raise SystemExit(f"Missing required columns: {', '.join(sorted(missing))}")

    df = df.dropna(subset=["Resume_str", "Category"]).copy()
    df["Resume_str"] = df["Resume_str"].astype(str).str.strip()
    df["Category"] = df["Category"].astype(str).str.strip()
    df = df[(df["Resume_str"] != "") & (df["Category"] != "")]
    df = df[~df["Category"].isin(EXCLUDED_CATEGORIES)]
    df = df.drop_duplicates(subset=["Resume_str"], keep="first")
    df = df.reset_index(drop=True)

    # Keep the source schema (including Resume_html when present) for compatibility.
    df.to_csv(OUTPUT, index=False, encoding="utf-8")
    print(f"Saved {len(df)} resumes in {df['Category'].nunique()} categories: {OUTPUT}")
    print("Category counts:")
    print(df["Category"].value_counts().to_string())


if __name__ == "__main__":
    main()
