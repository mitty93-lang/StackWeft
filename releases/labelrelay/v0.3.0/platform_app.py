"""Local classification workspace; explicit human decisions only."""
import argparse, base64, binascii, csv, hashlib, io, json, os, secrets, sqlite3, sys, zipfile
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from xml.etree.ElementTree import Element, SubElement, tostring
MAX_BODY=32*1024*1024
MAX_ASSET=8*1024*1024
ATTRIBUTION="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
class Invalid(ValueError): pass
class Conflict(Invalid): pass
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True)
def jd(x):return json.loads(x)
def string(x,limit,name):
    if not isinstance(x,str) or not x.strip() or len(x)>limit:raise Invalid(f"Invalid {name}")
    return x
def image_type(b):
    if b.startswith(b'\x89PNG\r\n\x1a\n') and b[12:16]==b'IHDR':return "png","image/png"
    if b.startswith(b'\xff\xd8\xff') and b.endswith(b'\xff\xd9'):return "jpg","image/jpeg"
    if b.startswith((b'GIF87a',b'GIF89a')):return "gif","image/gif"
    if len(b)>=12 and b[:4]==b'RIFF' and b[8:12]==b'WEBP':return "webp","image/webp"
    raise Invalid("Unsupported raster signature; PNG/JPEG/GIF/WebP only")
class Workspace:
    def __init__(self,path):
        self.path=Path(path)
        with self.db() as c:
            c.executescript("""CREATE TABLE IF NOT EXISTS projects(id INTEGER PRIMARY KEY,name TEXT NOT NULL UNIQUE,kind TEXT NOT NULL,labels TEXT NOT NULL,multi INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY,project INTEGER REFERENCES projects(id),external_id TEXT NOT NULL,value TEXT NOT NULL,asset BLOB,mime TEXT,state TEXT NOT NULL DEFAULT 'pending',choices TEXT NOT NULL DEFAULT '[]',revision INTEGER NOT NULL DEFAULT 0,UNIQUE(project,external_id));
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,task INTEGER REFERENCES tasks(id),revision INTEGER NOT NULL,action TEXT NOT NULL,state TEXT NOT NULL,choices TEXT NOT NULL,note TEXT NOT NULL,UNIQUE(task,revision));""")
    @contextmanager
    def db(self):
        c=sqlite3.connect(self.path,timeout=10);c.row_factory=sqlite3.Row;c.execute("PRAGMA foreign_keys=ON")
        try:
            with c:yield c
        finally:c.close()
    def create(self,name,kind,labels,multi=False):
        name=string(name,100,"name")
        if kind not in ("text","image"):raise Invalid("Choose text or image")
        if not isinstance(labels,list) or not 2<=len(labels)<=100:raise Invalid("Provide 2–100 labels")
        labels=[string(x,100,"label").strip() for x in labels]
        if len(set(labels))!=len(labels):raise Invalid("Duplicate labels")
        if not isinstance(multi,bool):raise Invalid("multi must be boolean")
        try:
            with self.db() as c:return c.execute("INSERT INTO projects(name,kind,labels,multi) VALUES(?,?,?,?)",(name,kind,js(labels),multi)).lastrowid
        except sqlite3.IntegrityError as e:raise Conflict("Project already exists") from e
    def project(self,c,p):
        r=c.execute("SELECT * FROM projects WHERE id=?",(p,)).fetchone()
        if not r:raise Invalid("Unknown project")
        d=dict(r);d["labels"]=jd(d["labels"]);d["multi"]=bool(d["multi"]);return d
    def projects(self):
        with self.db() as c:
            out=[]
            for r in c.execute("SELECT id FROM projects ORDER BY id"):
                p=self.project(c,r[0]);counts={s:0 for s in ("pending","skipped","labeled","reviewed")}
                counts.update(dict(c.execute("SELECT state,count(*) FROM tasks WHERE project=? GROUP BY state",(r[0],))))
                p["counts"]=counts;out.append(p)
            return out
    def import_rows(self,p,rows):
        if not isinstance(rows,list) or not 1<=len(rows)<=10000:raise Invalid("Expected 1–10000 task objects")
        with self.db() as c:
            c.execute("BEGIN IMMEDIATE");proj=self.project(c,p)
            for i,r in enumerate(rows):
                if not isinstance(r,dict):raise Invalid("Each task must be an object")
                # Interchange accepts Label Studio's data object, but imports no annotations.
                data=r.get("data",r)
                if not isinstance(data,dict):raise Invalid("Invalid data object")
                ext=string(str(r.get("id",secrets.token_hex(12))),200,"task id")
                raw=None;mime=None
                if proj["kind"]=="text":value=string(data.get("text"),200000,"text")
                else:
                    value=string(data.get("name","image"),200,"image name")
                    payload=data.get("image_base64")
                    if not isinstance(payload,str) or len(payload)>MAX_ASSET*4//3+8:raise Invalid("Invalid or oversized image")
                    try:raw=base64.b64decode(payload,validate=True)
                    except (ValueError,binascii.Error) as e:raise Invalid("Invalid base64") from e
                    if len(raw)>MAX_ASSET:raise Invalid("Oversized image")
                    _,mime=image_type(raw)
                try:c.execute("INSERT INTO tasks(project,external_id,value,asset,mime) VALUES(?,?,?,?,?)",(p,ext,value,raw,mime))
                except sqlite3.IntegrityError as e:raise Conflict("Duplicate task id; import rolled back") from e
        return len(rows)
    def tasks(self,p,state="all",limit=100,offset=0):
        if state not in ("all","pending","skipped","labeled","reviewed"):raise Invalid("Invalid state filter")
        if not 1<=limit<=500 or offset<0:raise Invalid("Invalid pagination")
        with self.db() as c:
            proj=self.project(c,p);q="SELECT id,external_id,value,mime,state,choices,revision FROM tasks WHERE project=?";args=[p]
            if state!="all":q+=" AND state=?";args.append(state)
            total=c.execute("SELECT count(*) FROM ("+q+")",args).fetchone()[0]
            rows=[dict(r) for r in c.execute(q+" ORDER BY id LIMIT ? OFFSET ?",args+[limit,offset])]
            for r in rows:r["choices"]=jd(r["choices"])
            return dict(project=proj,total=total,tasks=rows)
    def act(self,p,t,revision,action,choices=None,note=""):
        if type(revision) is not int or revision<0:raise Invalid("Expected revision is required")
        if not isinstance(note,str) or len(note)>2000:raise Invalid("Review note too long")
        with self.db() as c:
            c.execute("BEGIN IMMEDIATE");proj=self.project(c,p)
            row=c.execute("SELECT * FROM tasks WHERE id=? AND project=?",(t,p)).fetchone()
            if not row:raise Invalid("Unknown task")
            if row["revision"]!=revision:raise Conflict("Task changed; reload before deciding")
            old=row["state"]
            if action=="label":
                if old not in ("pending","skipped","labeled","reviewed"):raise Invalid("Invalid transition")
                if not isinstance(choices,list) or not choices or not all(isinstance(x,str) for x in choices) or len(set(choices))!=len(choices) or any(x not in proj["labels"] for x in choices) or (not proj["multi"] and len(choices)!=1):raise Invalid("Invalid choices")
                state="labeled";choice=js([x for x in proj["labels"] if x in choices])
            elif action=="skip" and old in ("pending","skipped"):state="skipped";choice="[]"
            elif action=="review" and old=="labeled":state="reviewed";choice=row["choices"]
            elif action=="reopen" and old!="pending":state="pending";choice="[]"
            else:raise Invalid("Invalid transition")
            c.execute("UPDATE tasks SET state=?,choices=?,revision=revision+1 WHERE id=?",(state,choice,t))
            c.execute("INSERT INTO events(task,revision,action,state,choices,note) VALUES(?,?,?,?,?,?)",(t,revision+1,action,state,choice,note))
            return revision+1
    def history(self,p,t):
        with self.db() as c:
            self.project(c,p)
            if not c.execute("SELECT 1 FROM tasks WHERE id=? AND project=?",(t,p)).fetchone():raise Invalid("Unknown task")
            rows=[dict(r) for r in c.execute("SELECT revision,action,state,choices,note FROM events WHERE task=? ORDER BY revision",(t,))]
            for r in rows:r["choices"]=jd(r["choices"])
            return rows
    def asset(self,p,t):
        with self.db() as c:
            r=c.execute("SELECT mime,asset FROM tasks WHERE project=? AND id=?",(p,t)).fetchone()
            if not r or r["asset"] is None:raise Invalid("Image not found")
            return r["mime"],r["asset"]
    def export(self,p,complete=False,fmt="zip"):
        # Snapshot read transaction ensures labels, history and assets refer to one revision.
        with self.db() as c:
            c.execute("BEGIN");proj=self.project(c,p)
            rows=list(c.execute("SELECT * FROM tasks WHERE project=? ORDER BY id",(p,)))
            if complete and (not rows or any(r["state"]!="reviewed" for r in rows)):raise Conflict("Complete export requires all tasks reviewed")
            exported=[];assets={};simple=[];events=[]
            for r in rows:
                choice=jd(r["choices"]);key=proj["kind"]
                value=r["value"]
                if key=="image":
                    ext,_=image_type(r["asset"]);value=f"assets/{r['id']}.{ext}";assets[value]=r["asset"]
                simple.append({"task_id":r["id"],"external_id":r["external_id"],"state":r["state"],"choices":choice,"data":value,"revision":r["revision"]})
                annotation=[] if r["state"] not in ("labeled","reviewed") else [{"result":[{"from_name":"class","to_name":key,"type":"choices","value":{"choices":choice}}]}]
                exported.append({"id":r["id"],"data":{key:value},"annotations":annotation})
                for e in c.execute("SELECT revision,action,state,choices,note FROM events WHERE task=? ORDER BY revision",(r["id"],)):events.append({"task_id":r["id"],**dict(e),"choices":jd(e["choices"])})
            if fmt=="csv":
                s=io.StringIO(newline="");w=csv.DictWriter(s,fieldnames=["task_id","external_id","state","choices","data","revision"]);w.writeheader()
                for r in simple:
                    item={**r,"choices":js(r["choices"])}
                    # Preserve spreadsheet safety: treat potentially executable leading chars as literal.
                    for k in ("external_id","data"):
                        if item[k].lstrip().startswith(("=","+","-","@","\t","\r")):item[k]="'"+item[k]
                    w.writerow(item)
                return s.getvalue().encode()
            if fmt!="zip":raise Invalid("Format must be zip or csv")
            root=Element("View");SubElement(root,"Text" if proj["kind"]=="text" else "Image",name=proj["kind"],value="$"+proj["kind"])
            control=SubElement(root,"Choices",name="class",toName=proj["kind"],choice="multiple" if proj["multi"] else "single")
            for label in proj["labels"]:SubElement(control,"Choice",value=label)
            files={**assets,"label-studio-tasks.json":js(exported).encode(),"label-studio-config.xml":tostring(root,encoding="utf-8"),"workspace.json":js({"project":proj,"tasks":simple,"events":events,"complete":complete,"attribution":ATTRIBUTION}).encode()}
            files["SHA256SUMS"]="".join(f"{hashlib.sha256(b).hexdigest()}  {n}\n" for n,b in sorted(files.items())).encode()
            out=io.BytesIO()
            with zipfile.ZipFile(out,"w") as z:
                for n,b in sorted(files.items()):
                    info=zipfile.ZipInfo(n,(1980,1,1,0,0,0));info.external_attr=0o100644<<16;info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,b)
            return out.getvalue()
def serve(ws,port):
    token=secrets.token_urlsafe(32)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def reply(self,status,data,ctype="application/json",download=None):
            if not isinstance(data,bytes):data=js(data).encode()
            self.send_response(status);self.send_header("Content-Type",ctype)
            self.send_header("Content-Length",str(len(data)));self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff");self.send_header("X-Frame-Options","DENY")
            self.send_header("Referrer-Policy","no-referrer")
            self.send_header("Content-Security-Policy","default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            if download:self.send_header("Content-Disposition",f'attachment; filename="{download}"')
            self.end_headers();self.wfile.write(data)
        def check(self,post):
            if self.headers.get("Host")!=f"127.0.0.1:{self.server.server_port}":raise Invalid("Loopback Host required")
            if post and (self.headers.get("Origin")!=f"http://127.0.0.1:{self.server.server_port}" or not secrets.compare_digest(self.headers.get("X-Workspace-Token",""),token)):raise Invalid("Invalid local request token")
        def handle_request(self,post):
            try:
                self.check(post)
                u=urlsplit(self.path);path=u.path;query=parse_qs(u.query)
                if not post and path in ("/","/app.js","/style.css"):
                    f=Path(__file__).with_name({"/":"index.html","/app.js":"app.js","/style.css":"style.css"}[path])
                    b=f.read_bytes()
                    if path=="/":b=b.replace(b"__TOKEN__",token.encode())
                    return self.reply(200,b,{"/":"text/html; charset=utf-8","/app.js":"text/javascript; charset=utf-8","/style.css":"text/css; charset=utf-8"}[path])
                if post:
                    if self.headers.get("Content-Type")!="application/json":raise Invalid("JSON expected")
                    size=int(self.headers.get("Content-Length","0"))
                    if not 0<size<=MAX_BODY:raise Invalid("Invalid body size")
                    d=jd(self.rfile.read(size))
                    if not isinstance(d,dict):raise Invalid("JSON object expected")
                    if path=="/api/create":return self.reply(200,{"id":ws.create(d["name"],d["kind"],d["labels"],d.get("multi",False))})
                    if path=="/api/import":return self.reply(200,{"imported":ws.import_rows(int(d["project"]),d["rows"])})
                    if path=="/api/action":return self.reply(200,{"revision":ws.act(int(d["project"]),int(d["task"]),d["revision"],d["action"],d.get("choices"),d.get("note",""))})
                else:
                    if path=="/api/projects":return self.reply(200,ws.projects())
                    p=lambda:int(query["project"][0]);t=lambda:int(query["task"][0])
                    if path=="/api/tasks":return self.reply(200,ws.tasks(p(),query.get("state",["all"])[0],int(query.get("limit",[100])[0]),int(query.get("offset",[0])[0])))
                    if path=="/api/history":return self.reply(200,ws.history(p(),t()))
                    if path=="/api/asset":
                        mime,b=ws.asset(p(),t());return self.reply(200,b,mime)
                    if path=="/api/export":
                        fmt=query.get("format",["zip"])[0]
                        b=ws.export(p(),query.get("complete",["0"])[0]=="1",fmt)
                        return self.reply(200,b,"application/zip" if fmt=="zip" else "text/csv; charset=utf-8","labels."+fmt)
                self.reply(404,{"error":"Not found"})
            except Conflict as e:self.reply(409,{"error":str(e)})
            except (Invalid,KeyError,TypeError,ValueError) as e:self.reply(400,{"error":str(e)})
        def do_GET(self):self.handle_request(False)
        def do_POST(self):self.handle_request(True)
    http=ThreadingHTTPServer(("127.0.0.1",port),Handler)
    print(f"LabelRelay Platform {ATTRIBUTION}\nhttp://127.0.0.1:{http.server_port}",flush=True)
    try:http.serve_forever()
    finally:http.server_close()
def main():
    p=argparse.ArgumentParser(description="Local classification workspace")
    p.add_argument("--db",default="labelrelay.sqlite");s=p.add_subparsers(dest="command",required=True)
    q=s.add_parser("serve");q.add_argument("--port",type=int,default=8781)
    q=s.add_parser("create");q.add_argument("name");q.add_argument("kind",choices=["text","image"]);q.add_argument("labels",nargs="+");q.add_argument("--multi",action="store_true")
    s.add_parser("projects")
    q=s.add_parser("import");q.add_argument("project",type=int);q.add_argument("file",type=Path)
    q=s.add_parser("tasks");q.add_argument("project",type=int);q.add_argument("--state",default="all");q.add_argument("--offset",type=int,default=0)
    q=s.add_parser("action");q.add_argument("project",type=int);q.add_argument("task",type=int);q.add_argument("revision",type=int);q.add_argument("action",choices=["label","skip","review","reopen"]);q.add_argument("choices",nargs="*");q.add_argument("--note",default="")
    q=s.add_parser("history");q.add_argument("project",type=int);q.add_argument("task",type=int)
    q=s.add_parser("export");q.add_argument("project",type=int);q.add_argument("file",type=Path);q.add_argument("--complete",action="store_true");q.add_argument("--format",choices=["zip","csv"],default="zip")
    a=p.parse_args();ws=Workspace(a.db)
    try:
        if a.command=="serve":serve(ws,a.port);return
        if a.command=="create":out=ws.create(a.name,a.kind,a.labels,a.multi)
        elif a.command=="projects":out=ws.projects()
        elif a.command=="import":
            if a.file.stat().st_size>MAX_BODY:raise Invalid("Import exceeds 32 MiB")
            if a.file.suffix.lower()==".csv":
                with a.file.open(encoding="utf-8-sig",newline="") as f:rows=list(csv.DictReader(f))
            else:rows=jd(a.file.read_text(encoding="utf-8"))
            out=ws.import_rows(a.project,rows)
        elif a.command=="tasks":out=ws.tasks(a.project,a.state,offset=a.offset)
        elif a.command=="action":out=ws.act(a.project,a.task,a.revision,a.action,a.choices,a.note)
        elif a.command=="history":out=ws.history(a.project,a.task)
        elif a.command=="export":
            data=ws.export(a.project,a.complete,a.format)
            with a.file.open("xb") as f:f.write(data)
            out={"sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data),"file":str(a.file)}
        print(js(out))
    except (Invalid,OSError,ValueError) as e:p.exit(2,str(e)+"\n")
if __name__=="__main__":main()
