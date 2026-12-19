# CareerLens

CareerLens is a Flask web application for resume analysis and recruiter candidate screening. Students can compare a PDF resume with a job description and review matching skills, a resume category prediction, ATS readiness, suggested roles, and interview preparation. Recruiters can create jobs, screen PDF resumes (including PDFs in ZIP archives), review ranked candidates, update application statuses, and export results as CSV.

## Screenshots

### Home page

![CareerLens home page](docs/images/image%20copy%202.png)

### Student portal

![CareerLens student resume analysis portal](docs/images/image%20copy.png)

### Recruiter portal

![CareerLens recruiter dashboard](docs/images/image.png)

## Features

- Extracts text from PDF resumes and compares it with job descriptions and skill requirements.
- Predicts a resume category using a saved TF-IDF and LinearSVC model.
- Provides skill-match results and student recommendations.
- Supports recruiter job creation, bulk resume screening, candidate review, and CSV export.
- Stores application records in a local SQLite database.

## Requirements

- Python 3.10 or newer
- Dependencies listed in `requirements.txt`

## Setup and run

Open a terminal in the project directory and run:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Then open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser. On startup, the application creates the SQLite database at `database/app.db`. The app also checks for missing dependencies at startup and attempts to install them from `requirements.txt`.

## Using the application

1. Open the home page and choose the student or recruiter workspace.
2. In the student workspace, upload a text-based PDF resume and provide a job description to view the analysis.
3. In the recruiter workspace, add a job with its description and requirements, then upload PDF resumes or a ZIP archive of PDFs to screen candidates.
4. Review candidate results, change their status, or download the CSV ranking export.

The login and registration routes currently redirect to the dashboard; the application opens a local demo workspace for each role. It is intended for local demonstration and project review.

## Project structure

```text
app.py                 Flask routes and database models
config.py              Application and SQLite configuration
modules/               PDF parsing, matching, classification, and insights
ml_models/             Model training/evaluation scripts and saved classifier
dataset/               Resume classification and matching CSV datasets
templates/             HTML pages rendered by Flask
static/                CSS and JavaScript assets
sample_data/           Sample recruiter job description and resume archive
reports/               Model evaluation artifacts and project report
database/              Local SQLite database created by the application
uploads/resumes/       Uploaded resume files
requirements.txt       Python package requirements
```

For details about the included datasets and which files are used to train the classifier, see [`dataset/README.md`](dataset/README.md).

## Model notes

The running application loads `ml_models/resume_classifier.pkl`. To retrain or evaluate it, use the scripts in `ml_models/` with the datasets described in `dataset/README.md`.

## Configuration and data

`config.py` sets the local SQLite database path, upload directory, and upload size limit. Set the `SECRET_KEY` environment variable before running in a non-demo environment. The default key is for local development only. Resume files and extracted resume text can contain personal information; handle uploaded resumes and dataset files accordingly.

## License

No license file is currently included in this repository.
