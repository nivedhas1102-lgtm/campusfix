from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.utils import secure_filename
from pathlib import Path
from datetime import datetime
import sqlite3, os, re
app=Flask(__name__); app.secret_key=os.environ.get("SECRET_KEY","change-this-before-deploying")
BASE=Path(__file__).resolve().parent; UP=BASE/"static"/"uploads"; UP.mkdir(exist_ok=True)
DB=BASE/"campusfix.db"; CATS=["Classroom","Laboratory","Restroom","Drinking Water","Electrical","Accessibility","Other"]
STATUSES=["Submitted","In Progress","Resolved","Rejected"]
def conn():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def init():
 with conn() as c:
  c.execute("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT,email TEXT UNIQUE,password TEXT,role TEXT)")
  c.execute("""CREATE TABLE IF NOT EXISTS issues(id INTEGER PRIMARY KEY,title TEXT,description TEXT,category TEXT,location TEXT,priority TEXT,status TEXT,photo TEXT,resolution TEXT,created TEXT,user_id INTEGER)""")
  if not c.execute("SELECT count(*) FROM users").fetchone()[0]:
   c.execute("INSERT INTO users(name,email,password,role) VALUES('Campus Admin','admin@campusfix.demo','admin123','admin')")
   c.execute("INSERT INTO users(name,email,password,role) VALUES('Demo Student','student@campusfix.demo','student123','student')")
def priority(cat,text):
 t=text.lower()
 if any(w in t for w in ["fire","smoke","electric shock","sparking","exposed wire","injury","trapped"]): return "Emergency"
 if cat=="Accessibility" or any(w in t for w in ["broken","leak","unsafe","blocked","overflow","no water"]): return "High"
 if cat in ["Electrical","Drinking Water","Restroom"]: return "Medium"
 return "Low"
def upload(f,prefix):
 if f and f.filename and f.filename.rsplit(".",1)[-1].lower() in {"png","jpg","jpeg","webp"}:
  name=secure_filename(prefix+"_"+datetime.now().strftime("%Y%m%d%H%M%S%f")+"."+f.filename.rsplit(".",1)[-1].lower()); f.save(UP/name); return name
 return None
def signed(fn):
 from functools import wraps
 @wraps(fn)
 def w(*a,**k):
  if not session.get("uid"): return redirect(url_for("login"))
  return fn(*a,**k)
 return w
def admin(fn):
 from functools import wraps
 @wraps(fn)
 def w(*a,**k):
  if session.get("role")!="admin": flash("Admin access required.","error"); return redirect(url_for("index"))
  return fn(*a,**k)
 return w
@app.route("/")
def index():
 with conn() as c:
  stats={k:c.execute(q).fetchone()[0] for k,q in {"total":"SELECT count(*) FROM issues","open":"SELECT count(*) FROM issues WHERE status IN ('Submitted','In Progress')","resolved":"SELECT count(*) FROM issues WHERE status='Resolved'","urgent":"SELECT count(*) FROM issues WHERE priority='Emergency' AND status!='Resolved'"}.items()}
  recent=c.execute("SELECT issues.*,users.name reporter FROM issues JOIN users ON users.id=issues.user_id ORDER BY issues.id DESC LIMIT 6").fetchall()
 return render_template("index.html",stats=stats,recent=recent)
@app.route("/register",methods=["GET","POST"])
def register():
 if request.method=="POST":
  try:
   with conn() as c: c.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,'student')",(request.form["name"].strip(),request.form["email"].lower().strip(),request.form["password"]))
   flash("Account created. Please sign in.","success"); return redirect(url_for("login"))
  except sqlite3.IntegrityError: flash("Email already registered.","error")
 return render_template("register.html")
@app.route("/login",methods=["GET","POST"])
def login():
 if request.method=="POST":
  with conn() as c: u=c.execute("SELECT * FROM users WHERE email=? AND password=?",(request.form["email"].lower().strip(),request.form["password"])).fetchone()
  if u:
   session.clear(); session.update(uid=u["id"],name=u["name"],role=u["role"])
   return redirect(url_for("admin_page" if u["role"]=="admin" else "index"))
  flash("Incorrect email or password.","error")
 return render_template("login.html")
@app.route("/logout")
def logout(): session.clear(); return redirect(url_for("index"))
@app.route("/report",methods=["GET","POST"])
@signed
def report():
 if request.method=="POST":
  title=request.form["title"].strip(); desc=request.form["description"].strip(); cat=request.form["category"]; loc=request.form["location"].strip()
  if not title or not desc or not loc or cat not in CATS: flash("Complete all required fields.","error"); return redirect(url_for("report"))
  duplicate=None; words=set(re.findall(r"[a-z0-9]+",title.lower()))
  with conn() as c:
   for old in c.execute("SELECT id,title FROM issues WHERE location=? AND category=? AND status!='Resolved'",(loc,cat)):
    other=set(re.findall(r"[a-z0-9]+",old["title"].lower()))
    if words and other and len(words&other)/len(words|other)>=.55: duplicate=old["id"]; break
   p=priority(cat,title+" "+desc); photo=upload(request.files.get("photo"),"issue")
   c.execute("INSERT INTO issues(title,description,category,location,priority,status,photo,created,user_id) VALUES(?,?,?,?,?,'Submitted',?,?,?)",(title,desc,cat,loc,p,photo,datetime.now().strftime("%Y-%m-%d %H:%M"),session["uid"]))
   new=c.execute("SELECT last_insert_rowid()").fetchone()[0]
  if duplicate: flash(f"Possible duplicate of open report #{duplicate}. Your report was still submitted.","warning")
  flash(f"Report #{new} submitted. Suggested priority: {p}.","success"); return redirect(url_for("mine"))
 return render_template("report.html",categories=CATS)
@app.route("/mine")
@signed
def mine():
 with conn() as c: rows=c.execute("SELECT * FROM issues WHERE user_id=? ORDER BY id DESC",(session["uid"],)).fetchall()
 return render_template("issues.html",rows=rows,mine=True)
@app.route("/issues")
def issues():
 with conn() as c: rows=c.execute("SELECT issues.*,users.name reporter FROM issues JOIN users ON users.id=issues.user_id ORDER BY issues.id DESC").fetchall()
 return render_template("issues.html",rows=rows,mine=False)
@app.route("/admin")
@signed
@admin
def admin_page():
 with conn() as c:
  rows=c.execute("SELECT issues.*,users.name reporter FROM issues JOIN users ON users.id=issues.user_id ORDER BY CASE priority WHEN 'Emergency' THEN 1 WHEN 'High' THEN 2 WHEN 'Medium' THEN 3 ELSE 4 END,id DESC").fetchall()
  totals={s:c.execute("SELECT count(*) FROM issues WHERE status=?",(s,)).fetchone()[0] for s in STATUSES}
 return render_template("admin.html",rows=rows,totals=totals,statuses=STATUSES)
@app.route("/update/<int:i>",methods=["POST"])
@signed
@admin
def update(i):
 s=request.form["status"]
 if s in STATUSES:
  proof=upload(request.files.get("proof"),"resolved") if s=="Resolved" else None
  with conn() as c:
   if proof: c.execute("UPDATE issues SET status=?,resolution=? WHERE id=?",(s,proof,i))
   else: c.execute("UPDATE issues SET status=? WHERE id=?",(s,i))
  flash("Issue updated.","success")
 return redirect(url_for("admin_page"))
@app.route("/qr")
def qr():
 try:
  import qrcode
  name="report-qr.png"; qrcode.make(request.url_root.rstrip("/")+"/report").save(UP/name)
 except ImportError: name=None
 return render_template("qr.html",qr=name)
@app.errorhandler(413)
def large(e): flash("Image must be under 5 MB.","error"); return redirect(url_for("report"))
if __name__=="__main__": init(); app.run(debug=True)
