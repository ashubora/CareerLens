import re
from pathlib import Path
from pypdf import PdfReader

def extract_pdf(path):
    reader = PdfReader(str(path))
    text = '\n'.join(page.extract_text() or '' for page in reader.pages)
    if len(text.strip()) < 20:
        raise ValueError('This PDF has no extractable text. Please upload a text-based PDF.')
    return re.sub(r'[ \t]+', ' ', text).strip()

def identity(text):
    email = next(iter(re.findall(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}', text)), '')
    first = next((x.strip() for x in text.splitlines() if x.strip()), '')[:100]
    return first, email
