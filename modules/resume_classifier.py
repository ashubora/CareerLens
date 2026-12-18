import re, joblib
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.pipeline import Pipeline
MODEL = Path(__file__).resolve().parent.parent / 'ml_models' / 'resume_classifier.pkl'
def predict(text):
    if not MODEL.exists(): return {'category':'Unclassified','confidence':None,'model_status':'Train a classifier using dataset/resume_dataset_all.csv to enable category predictions.'}
    model = joblib.load(MODEL)
    category = model.predict([text])[0]
    confidence = None
    if hasattr(model, 'decision_function'):
        scores = model.decision_function([text])
        if getattr(scores,'ndim',1)==1:
            import numpy as np
            p=np.exp(scores-scores.max()); confidence=float((p/p.sum()).max())
        else:
            import numpy as np
            p=np.exp(scores[0]-scores[0].max()); confidence=float((p/p.sum()).max())
    return {'category':str(category),'confidence':confidence,'model_status':'Trained TF-IDF + LinearSVC model.'}
