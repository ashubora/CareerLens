import importlib.util
import subprocess
import sys
from pathlib import Path

# Install missing packages before importing the application dependencies.
_REQUIRED_MODULES = ("flask", "flask_sqlalchemy", "pypdf", "sklearn", "joblib", "pandas", "matplotlib")
if any(importlib.util.find_spec(module) is None for module in _REQUIRED_MODULES):
    print("Installing project dependencies for the first run...")
    subprocess.check_call([
        sys.executable, "-m", "pip", "install", "-r",
        str(Path(__file__).with_name("requirements.txt")),
    ])

from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory, Response
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash
from werkzeug.utils import secure_filename
from pathlib import Path
from functools import wraps
import uuid, zipfile, io, csv, os
import tempfile
from config import *
from modules.resume_parser import extract_pdf, identity
from modules.resume_classifier import predict
from modules.job_matcher import analyze
from modules.student_insights import ats_readiness, recommend_roles, interview_questions, student_next_steps

app=Flask(__name__); app.config.from_object('config'); app.config['TEMPLATES_AUTO_RELOAD']=True; app.secret_key=SECRET_KEY
db=SQLAlchemy(app)

@app.context_processor
def provide_template_defaults():
 # Keep analysis pages renderable if an alternate route omits optional ATS data.
 return {'ats': None}

class User(db.Model):
 id=db.Column(db.Integer,primary_key=True); name=db.Column(db.String(120),nullable=False); email=db.Column(db.String(160),unique=True,nullable=False); password=db.Column(db.String(255),nullable=False); role=db.Column(db.String(20),nullable=False)
class Resume(db.Model):
 id=db.Column(db.Integer,primary_key=True); owner_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False); filename=db.Column(db.String(255),nullable=False); stored=db.Column(db.String(255),nullable=False); text=db.Column(db.Text,nullable=False)
class Job(db.Model):
 id=db.Column(db.Integer,primary_key=True); recruiter_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False); title=db.Column(db.String(180),nullable=False); description=db.Column(db.Text,nullable=False); required=db.Column(db.Text,default=''); preferred=db.Column(db.Text,default=''); min_experience=db.Column(db.Integer,default=0); education=db.Column(db.String(180),default='')
class Analysis(db.Model):
 id=db.Column(db.Integer,primary_key=True); user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False); job_id=db.Column(db.Integer,db.ForeignKey('job.id')); resume_id=db.Column(db.Integer,db.ForeignKey('resume.id')); candidate=db.Column(db.String(180)); email=db.Column(db.String(180)); category=db.Column(db.String(100)); score=db.Column(db.Float); matched=db.Column(db.Text); missing=db.Column(db.Text); detail=db.Column(db.Text); status=db.Column(db.String(30),default='Under Review')

def open_portal(role):
 portal_users=session.get('portal_users',{})
 user_id=portal_users.get(role)
 user=db.session.get(User,user_id) if user_id else None
 if user and user.role!=role: user=None
 if user is None:
  user=User(name=f'{role.title()} workspace',email=f'{role}-{uuid.uuid4().hex}@local.demo',password=generate_password_hash(uuid.uuid4().hex),role=role)
  db.session.add(user); db.session.commit()
  portal_users[role]=user.id
  session['portal_users']=portal_users
 session.update(uid=user.id,role=role,name=user.name)
 return user
def login_required(fn):
 @wraps(fn)
 def w(*a,**kw):
  if not session.get('uid'): open_portal('student')
  return fn(*a,**kw)
 return w
def role_required(role):
 def deco(fn):
  @wraps(fn)
  def w(*a,**kw):
   open_portal(role)
   return fn(*a,**kw)
  return w
 return deco
def current(): return db.session.get(User,session['uid'])
def save_pdf(file):
 if not file or not file.filename.lower().endswith('.pdf'): raise ValueError('Upload a PDF file.')
 name=secure_filename(file.filename)
 stored=uuid.uuid4().hex+'.pdf'; path=Path(UPLOAD_FOLDER)/stored; path.parent.mkdir(parents=True,exist_ok=True); file.save(path)
 try: txt=extract_pdf(path)
 except Exception: path.unlink(missing_ok=True); raise
 resume=Resume(owner_id=session['uid'],filename=name,stored=stored,text=txt); db.session.add(resume); db.session.flush(); return resume
@app.route('/')
def home(): return render_template('index.html')
@app.route('/register',methods=['GET','POST'])
@app.route('/login',methods=['GET','POST'])
def no_auth_redirect(): return redirect(url_for('dashboard'))
@app.route('/logout')
def logout(): session.clear(); return redirect(url_for('home'))
@app.route('/dashboard')
@login_required
def dashboard(): return student() if session['role']=='student' else recruiter()
@app.route('/student')
@role_required('student')
def student():
 return render_template('student.html')
@app.route('/analyze',methods=['POST'])
@role_required('student')
def student_analyze():
 path=None
 try:
  uploaded=request.files.get('resume')
  if not uploaded or not uploaded.filename.lower().endswith('.pdf'): raise ValueError('Upload a PDF file.')
  with tempfile.NamedTemporaryFile(suffix='.pdf',delete=False) as temp_file:
   path=Path(temp_file.name)
  uploaded.save(path)
  resume_text=extract_pdf(path)
  jd=request.form.get('jd','').strip()
  if len(jd)<30: raise ValueError('Paste a complete job description (at least 30 characters).')
  result=analyze(resume_text,jd,request.form.get('skills',''),request.form.get('preferred',''),int(request.form.get('experience') or 0),request.form.get('education',''))
  cat=predict(resume_text)
  ats=ats_readiness(resume_text,result['required_skills'],result['matched'])
  roles=recommend_roles(result['skills'],cat['category'])
  questions=interview_questions(jd,result['matched'],result['missing'])
  next_steps=student_next_steps(result,roles)
  return render_template('analysis.html',result=result,cat=cat,ats=ats,roles=roles,questions=questions,next_steps=next_steps)
 except Exception:
  app.logger.exception('Student resume analysis failed')
  flash('Could not analyze this PDF. Please use a text-based PDF and try again.','error')
  return redirect(url_for('student'))
 finally:
  if path is not None: path.unlink(missing_ok=True)
@app.route('/recruiter')
@role_required('recruiter')
def recruiter():
 jobs=Job.query.filter_by(recruiter_id=session['uid']).order_by(Job.id.desc()).all(); records=Analysis.query.filter_by(user_id=session['uid']).order_by(Analysis.score.desc()).all()
 return render_template('recruiter.html',jobs=jobs,records=records,avg=round(sum(x.score or 0 for x in records)/len(records),1) if records else 0)
@app.route('/jobs',methods=['POST'])
@role_required('recruiter')
def create_job():
 j=Job(recruiter_id=session['uid'],title=request.form.get('title','').strip(),description=request.form.get('description','').strip(),required=request.form.get('required',''),preferred=request.form.get('preferred',''),min_experience=int(request.form.get('experience') or 0),education=request.form.get('education',''))
 if not j.title or len(j.description)<30: flash('Add a title and a full job description.','error')
 else: db.session.add(j); db.session.commit(); flash('Job created.','success')
 return redirect(url_for('recruiter'))
@app.route('/screen/<int:job_id>',methods=['POST'])
@role_required('recruiter')
def screen(job_id):
 job=Job.query.filter_by(id=job_id,recruiter_id=session['uid']).first_or_404(); files=[]
 for f in request.files.getlist('files'):
  if f.filename.lower().endswith('.pdf'): files.append(f)
 for z in request.files.getlist('archives'):
  if not z.filename.lower().endswith('.zip'): continue
  try:
   with zipfile.ZipFile(z) as archive:
    items=[i for i in archive.infolist() if not i.is_dir() and i.filename.lower().endswith('.pdf') and not i.filename.startswith(('/','\\')) and '..' not in Path(i.filename).parts]
    if len(items)>100: flash('ZIP skipped: maximum 100 PDFs per archive.','error'); continue
    for item in items:
     if item.file_size>10*1024*1024: continue
     data=archive.read(item)
     from werkzeug.datastructures import FileStorage
     files.append(FileStorage(stream=io.BytesIO(data),filename=Path(item.filename).name))
  except Exception: flash('One ZIP could not be read and was skipped.','error')
 success=0
 for f in files:
  try:
   resume=save_pdf(f); name,email=identity(resume.text)
   if email and Analysis.query.filter_by(user_id=session['uid'],job_id=job.id,email=email).first(): continue
   result=analyze(resume.text,job.description,job.required,job.preferred,job.min_experience,job.education); cat=predict(resume.text)
   a=Analysis(user_id=session['uid'],job_id=job.id,resume_id=resume.id,candidate=name,email=email,category=cat['category'],score=result['score'],matched=', '.join(result['matched']),missing=', '.join(result['missing']),detail=str({**result,'classification':cat})); db.session.add(a); success+=1
  except Exception: continue
 db.session.commit(); flash(f'Analyzed {success} resume(s). Invalid and duplicate files were skipped.','success'); return redirect(url_for('recruiter'))
@app.route('/candidate/<int:analysis_id>')
@role_required('recruiter')
def candidate(analysis_id):
 a=Analysis.query.filter_by(id=analysis_id,user_id=session['uid']).first_or_404(); resume=db.session.get(Resume,a.resume_id)
 return render_template('candidate.html',a=a,resume=resume)
@app.route('/status/<int:analysis_id>',methods=['POST'])
@role_required('recruiter')
def status(analysis_id):
 a=Analysis.query.filter_by(id=analysis_id,user_id=session['uid']).first_or_404(); a.status=request.form.get('status','Under Review'); db.session.commit(); return redirect(url_for('recruiter'))
@app.route('/download/<int:resume_id>')
@login_required
def download(resume_id):
 r=Resume.query.get_or_404(resume_id)
 a=Analysis.query.filter_by(resume_id=resume_id,user_id=session['uid']).first()
 if r.owner_id!=session['uid'] and not(session['role']=='recruiter' and a): return 'Forbidden',403
 return send_from_directory(UPLOAD_FOLDER,r.stored,as_attachment=True,download_name=r.filename)
@app.route('/export')
@role_required('recruiter')
def export():
 rows=Analysis.query.filter_by(user_id=session['uid']).order_by(Analysis.score.desc()).all(); out=io.StringIO(); w=csv.writer(out); w.writerow(['Rank','Candidate','Email','Category','Score','Matched skills','Missing skills','Status'])
 for n,a in enumerate(rows,1): w.writerow([n,a.candidate,a.email,a.category,a.score,a.matched,a.missing,a.status])
 return Response(out.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=candidate_rankings.csv'})
with app.app_context(): db.create_all()
if __name__=='__main__': app.run(host='127.0.0.1',port=5000,debug=False)
