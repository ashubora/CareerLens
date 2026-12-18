import re

ROLE_CATALOG = [
    ('Data Analyst', {'python', 'sql', 'pandas', 'numpy', 'excel', 'power bi', 'tableau', 'data analysis'}, 'Analyze data and build reports.'),
    ('Data Science Associate', {'python', 'machine learning', 'pandas', 'numpy', 'scikit-learn', 'tensorflow', 'pytorch'}, 'Explore data and build predictive models.'),
    ('Web Developer', {'html', 'css', 'javascript', 'typescript', 'react', 'angular', 'node.js', 'flask', 'django'}, 'Build and maintain web applications.'),
    ('Software Developer', {'python', 'java', 'javascript', 'typescript', 'c++', 'git', 'docker'}, 'Develop and support software products.'),
    ('Cloud / DevOps Associate', {'aws', 'azure', 'docker', 'kubernetes', 'git'}, 'Work with cloud services and deployment tools.'),
    ('Digital Marketing Specialist', {'marketing', 'seo', 'communication', 'salesforce'}, 'Support digital campaigns and audience growth.'),
    ('CAD Design Engineer', {'autocad', 'solidworks'}, 'Create and review engineering designs.'),
]
CATEGORY_ROLES = {
    'INFORMATION-TECHNOLOGY': ['IT Support Analyst', 'Software Developer', 'Web Developer'],
    'ENGINEERING': ['Engineering Associate', 'Systems Engineer', 'CAD Design Engineer'],
    'DIGITAL-MEDIA': ['Digital Marketing Specialist', 'Web Content Specialist', 'Digital Media Associate'],
    'AUTOMOBILE': ['Automotive Engineering Associate', 'Vehicle Systems Technician', 'CAD Design Engineer'],
}

def ats_readiness(resume_text, required_skills, matched_skills):
    """A transparent resume-readiness heuristic; not a commercial ATS score."""
    resume_text = resume_text or ''
    text = resume_text.lower()
    clean_length = len(resume_text.strip())
    length_score = 100 if 700 <= clean_length <= 9000 else 70 if 350 <= clean_length <= 14000 else 35
    email = bool(re.search(r'[\w.+-]+@[\w.-]+\.[a-z]{2,}', text))
    phone = bool(re.search(r'(?:\+?\d[\d ()-]{7,}\d)', resume_text))
    contact_score = 100 if email and phone else 65 if email or phone else 20
    section_patterns = [r'\bexperience\b', r'\beducation\b', r'\bskills\b', r'\bprojects?\b', r'\bcertifications?\b']
    section_count = sum(bool(re.search(p, text)) for p in section_patterns)
    section_score = min(100, section_count * 25)
    required = {str(skill).strip().lower() for skill in (required_skills or []) if str(skill).strip()}
    matched = {str(skill).strip().lower() for skill in (matched_skills or []) if str(skill).strip()}
    if required:
        keyword_score = 100 * len(required & matched) / len(required)
    else:
        keyword_score = min(100, len(matched) * 15)
    evidence_count = len(re.findall(r'\b(?:built|created|managed|improved|reduced|increased|delivered|led|developed)\b|\b\d+%|\b\d+\+?\s*(?:years|users|clients|projects)\b', text))
    evidence_score = min(100, evidence_count * 25)
    score = round(.30 * keyword_score + .25 * section_score + .20 * contact_score + .15 * length_score + .10 * evidence_score)
    return {'score': score, 'label': 'Strong structure' if score >= 80 else 'Could be clearer' if score >= 60 else 'Needs more detail', 'sections_found': section_count}

def recommend_roles(skills, category):
    skills = set(skills)
    scored = []
    for title, keywords, reason in ROLE_CATALOG:
        overlap = skills & keywords
        if overlap:
            scored.append((len(overlap), title, reason, sorted(overlap)))
    scored.sort(key=lambda item: (-item[0], item[1]))
    recommendations = [{'title': title, 'reason': reason, 'skills': matched} for _, title, reason, matched in scored[:3]]
    if not recommendations:
        fallback = CATEGORY_ROLES.get(str(category).upper(), ['Entry-level roles related to your experience'])
        recommendations = [{'title': title, 'reason': 'Suggested from the predicted resume category; check current listings and role requirements.', 'skills': []} for title in fallback[:3]]
    return recommendations

def interview_questions(jd, matched, missing):
    questions = []
    for skill in matched[:2]:
        questions.append(f"Tell me about a project where you used {skill} and what result you achieved.")
    for skill in missing[:2]:
        questions.append(f"This role asks for {skill}. How would you approach learning or using it on the job?")
    if len(questions) < 4:
        questions.append('Describe a challenging problem related to this role and how you solved it.')
    if len(questions) < 5:
        questions.append('How do you explain your work and results to teammates or stakeholders?')
    if len(questions) < 5:
        questions.append('What would you focus on during your first month in this role?')
    return questions[:5]

def student_next_steps(result, recommendations):
    steps = []
    if result['missing']:
        steps.append('Build evidence for these requested skills before adding them to your resume: ' + ', '.join(result['missing'][:4]) + '.')
    else:
        steps.append('Make your strongest matched skills easy to find near the top of your resume.')
    if result['score'] < 70:
        steps.append('Tailor your experience bullets to the responsibilities in this job description.')
    else:
        steps.append('Use measurable results in your experience bullets to make your impact clearer.')
    if recommendations:
        steps.append('Explore the role ideas below and compare their requirements with your goals.')
    steps.append('Practice the sample interview questions below; they are generated from this job description and detected skills.')
    return steps
