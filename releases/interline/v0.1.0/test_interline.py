import csv,io,json,sqlite3,subprocess,sys,tempfile,unittest,zipfile
from pathlib import Path
H=Path(__file__).parent;SOURCE=H/'ccrta-demo.zip'
def cli(plan,zip_=SOURCE):
    return subprocess.run([sys.executable,'-B',str(H/'interline.py'),str(zip_),str(plan)],capture_output=True,timeout=15)
def timetable_gtfs(t):
    h,m,s=map(int,t.split(':'));return h*3600+m*60+s
class Transfer(unittest.TestCase):
    def test_exact_positive_and_hold(self):
        p=cli(H/'fixture-plan.json');self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(p.stdout,(H/'FIXTURE-RESULT.json').read_bytes())
        p=cli(H/'fixture-hold-plan.json');self.assertEqual(p.returncode,3,p.stderr);self.assertEqual(p.stdout,(H/'HOLD-RESULT.json').read_bytes())
    def test_independent_sql_same_trip_and_wait(self):
        db=sqlite3.connect(':memory:')
        db.executescript('CREATE TABLE trip(id,route,sid);CREATE TABLE st(trip,stop,seq INTEGER,arr INTEGER,dep INTEGER);CREATE TABLE active(sid);')
        with zipfile.ZipFile(SOURCE) as z:
           def rows(n):return list(csv.DictReader(io.TextIOWrapper(z.open(n+'.txt'),encoding='utf-8')))
           db.executemany('INSERT INTO trip VALUES (?,?,?)',[(r['trip_id'],r['route_id'],r['service_id']) for r in rows('trips')])
           db.executemany('INSERT INTO st VALUES (?,?,?,?,?)',[(r['trip_id'],r['stop_id'],int(r['stop_sequence']),timetable_gtfs(r['arrival_time']),timetable_gtfs(r['departure_time'])) for r in rows('stop_times')])
           db.executemany('INSERT INTO active VALUES (?)',[(r['service_id'],) for r in rows('calendar_dates') if r['date']=='20261215' and r['exception_type']=='1'])
        result=db.execute("""SELECT a.trip,c.trip,a.dep,b.arr,c.dep,d.arr,c.dep-b.arr
           FROM st a JOIN st b ON a.trip=b.trip AND a.seq<b.seq
           JOIN trip t ON a.trip=t.id JOIN active x ON x.sid=t.sid
           JOIN st c ON b.stop=c.stop JOIN st d ON c.trip=d.trip AND c.seq<d.seq
           JOIN trip u ON c.trip=u.id JOIN active y ON y.sid=u.sid
           WHERE t.route='28' AND u.route='27' AND a.stop='0:9017' AND b.stop='0:1329' AND d.stop='0:1331'
           AND a.dep BETWEEN 42000 AND 43200 AND c.dep-b.arr BETWEEN 180 AND 1800""").fetchall()
        self.assertEqual(result,[('7_2261035','7_2264997',42600,42748,43321,43350,573)])
    def test_wrong_feed_and_unobserved_date_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
           p=Path(d)/'plan.json';a=json.loads((H/'fixture-plan.json').read_bytes())
           a['windows'][0]['service_date']='20280101';p.write_text(json.dumps(a));r=cli(p)
           self.assertEqual(r.returncode,2);self.assertIn(b'outside witnessed',r.stderr)
           a['feed_sha256']='0'*64;p.write_text(json.dumps(a));r=cli(p)
           self.assertEqual(r.returncode,2);self.assertIn(b'SHA-256',r.stderr)
    def test_duplicate_plan_fields_rejected(self):
        with tempfile.TemporaryDirectory() as d:
           p=Path(d)/'plan.json';r=(H/'fixture-plan.json').read_text().replace('"schema": "interline.plan.v1"','"schema": "a", "schema": "interline.plan.v1"')
           p.write_text(r);o=cli(p);self.assertEqual(o.returncode,2);self.assertIn(b'duplicate plan field',o.stderr)
    def test_time_extended_and_transfer_rules(self):
        from interline import tm,permitted_transfer
        self.assertEqual(tm('25:01:09'),90069)
        a={'route_id':'28','trip_id':'x'};b={'route_id':'27','trip_id':'y'}
        q=[{'from_stop_id':'x','to_stop_id':'y','transfer_type':'2','min_transfer_time':'900'}]
        self.assertEqual(permitted_transfer(q,a,b,'x','y',600),900)
        q[0]['transfer_type']='3';self.assertIsNone(permitted_transfer(q,a,b,'x','y',600))
