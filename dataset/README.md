# CareerLens Dataset Guide

This guide explains which CSV files are included in the project and how they relate to the resume classifier. The CSV files are useful for faculty review and reproducibility; the running website uses the saved model file instead.

## Main classifier data

| File | Records | Labels | Purpose |
|---|---:|---:|---|
| `resume_dataset_all.csv` | 2,484 source rows | 24 original categories | Original source dataset. Kept unchanged so the filtering process can be reproduced. |
| `resume_dataset_19_categories.csv` | 2,108 cleaned resumes | 19 categories | Filtered dataset used by the current training script. Missing/empty rows, duplicate resume text, and five excluded categories were removed. |
| `resume_dataset.csv` | 370 rows | 4 categories | Earlier technology subset; not used by the current classifier. |

The current classifier excludes `BPO`, `CONSULTANT`, `APPAREL`, `ARTS`, and `AUTOMOBILE`. The exclusion list is documented in `ml_models/category_config.py`.

## Separate matching dataset and experiment

| File | Records | Purpose |
|---|---:|---|
| `resume_data.csv` | 9,544 rows | Resume/job matching data with a `matched_score` field. It is not labeled with the 19 resume categories and is not used to train the current classifier. |
| `resume_data_category_augmentation.csv` | 1,920 generated rows | Experimental weak labels mapped from job titles. It did not improve holdout accuracy, so the current trainer does not use it. |

`resume_data.csv` contains an address field. Avoid displaying personal details in a presentation or sharing the raw file beyond the intended faculty review.

## What runs the website?

- `ml_models/resume_classifier.pkl` is the trained TF-IDF + LinearSVC classifier used for category predictions.
- `ml_models/train_model.py` trains from `resume_dataset_19_categories.csv`.
- `ml_models/prepare_filtered_dataset.py` recreates that filtered CSV from `resume_dataset_all.csv`.
- `ml_models/evaluate_model.py` evaluates the saved classifier against a fixed holdout from the original dataset, excluding the same five categories.

For faculty review, show the original dataset, the filtered training dataset, and `reports/model_accuracy.txt` together. The original file is retained as the source; the filtered file is the model's actual training input.
