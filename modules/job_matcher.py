from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from modules.skill_extractor import extract_skills
import re
DEFAULT_WEIGHTS={'skills':.40,'semantic':.25,'experience':.20,'education':.10,'keywords':.05}
def analyze(resume, jd, required='', preferred='', min_experience=0, education=''):
    skills=extract_skills(resume); req=extract_skills((required+' '+jd)); pref=extract_skills(preferred)
    matched=sorted(set(skills)&set(req)); missing=sorted(set(req)-set(skills))
    skill_score=len(matched)/len(req) if req else 0
    try: semantic=float(cosine_similarity(TfidfVectorizer(stop_words='english').fit_transform([resume,jd]))[0,1])
    except ValueError: semantic=0.0
    years=[int(x) for x in re.findall(r'(\d{1,2})\s*\+?\s*(?:years|yrs)',resume.lower())]
    actual=max(years,default=0)
    exp_score=min(actual/max(int(min_experience),1),1) if min_experience else (1 if actual else .5)
    edu_terms=['phd','master','bachelor','b.tech','b.e.','mba','degree']
    edu_match=bool(education and any(x in resume.lower() for x in education.lower().split() if len(x)>2)) if education else any(x in resume.lower() for x in edu_terms)
    keyword_score=len(set(extract_skills(jd))&set(skills))/max(len(set(extract_skills(jd))),1)
    weights=DEFAULT_WEIGHTS.copy()
    raw=weights['skills']*skill_score+weights['semantic']*semantic+weights['experience']*exp_score+weights['education']*(1 if edu_match else 0)+weights['keywords']*keyword_score
    suggestions=[]
    if missing: suggestions.append('Consider adding relevant experience or evidence for: '+', '.join(missing))
    if min_experience and actual<min_experience: suggestions.append(f'Job requests {min_experience}+ years; resume indicates about {actual}.')
    if not edu_match: suggestions.append('Make relevant education and qualifications explicit.')
    if not suggestions: suggestions.append('Resume aligns well with the supplied job description; quantify achievements where possible.')
    return {'score':round(raw*100,1),'skills':skills,'required_skills':sorted(req),'matched':matched,'missing':missing,'semantic':round(semantic*100,1),'experience_years':actual,'education_match':edu_match,'suggestions':suggestions,'weights':weights}
