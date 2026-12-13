import http.client,json,subprocess,sys,threading,unittest,select
from pathlib import Path
from market_api import Service,Snapshot

CAT=Path(__file__).parent/"catalogue-v0.1.25.json"


class MarketTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service=Service(0,Snapshot(CAT.read_bytes()))
        cls.thread=threading.Thread(target=cls.service.serve_forever,daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.service.shutdown();cls.service.server_close();cls.thread.join()

    def request(self,path,headers=None,method="GET",port=None):
        c=http.client.HTTPConnection("127.0.0.1",port or self.service.server_port,timeout=5)
        try:
            c.request(method,path,headers=headers or {})
            r=c.getresponse()
            return r.status,dict(r.getheaders()),r.read()
        finally:c.close()

    def test_snapshot_counts(self):
        code,_,b=self.request("/v1/catalogue");j=json.loads(b)
        self.assertEqual(code,200)
        self.assertEqual((j["domains"],j["categories"],j["named_offerings"]),(30,181,556))

    def test_citations_and_filters(self):
        b=json.loads(self.request("/v1/offerings?category=SW-27-06&provider=NIST%20and%20Lafayette%20Group")[2])
        self.assertEqual(b["results"][0]["matching_category_sources"],{"SW-27-06":"https://asapsdata.nist.gov/"})

    def test_cursor_keeps_exact_count(self):
        rows=[];link="/v1/offerings?limit=79"
        while link:
            result=json.loads(self.request(link)[2]);rows.extend(r["id"] for r in result["results"])
            link="/v1/offerings?limit=79&after="+result["next"] if result["next"] else None
        self.assertEqual(len(set(rows)),556)
        self.assertEqual(rows,sorted(rows))

    def test_reject_malformed_and_scope(self):
        for target in ("/v1/offerings?limit=201","/v1/offerings?limit=2&limit=3",
                       "/v1/categories?after=SWO-0001","/v1/categories?domain=bogus",
                       "/v1/categories?provider=NIST","/v1/offerings?type=bogus"):
            with self.subTest(target=target):self.assertEqual(self.request(target)[0],400)
        self.assertEqual(self.request("/other")[0],404)

    def test_cache_and_head(self):
        status,headers,body=self.request("/v1/catalogue")
        self.assertEqual(len(body),int(headers["Content-Length"]))
        self.assertEqual(self.request("/v1/catalogue",{"If-None-Match":headers["ETag"]})[0],304)
        code,h,b=self.request("/v1/catalogue",method="HEAD")
        self.assertEqual((code,b,h["ETag"]),(200,b"",headers["ETag"]))

    def test_local_binding_checks(self):
        self.assertEqual(self.request("/v1/catalogue",{"Host":"not-local.test"})[0],403)
        self.assertEqual(self.request("/v1/catalogue",{"Origin":"https://not-local.test"})[0],403)

    def test_record_types_and_new_round(self):
        data=json.loads(CAT.read_text()); info={c["id"]:c for c in data["categories"]}
        recent=data["offerings"][-30:]
        self.assertEqual(len({info[o["category_ids"][0]]["domain"] for o in recent}),30)
        self.assertEqual({info[o["category_ids"][0]]["type"] for o in recent},{"product","resource","service","tool"})

    def test_actual_cli_process(self):
        with subprocess.Popen([sys.executable,"market_api.py",str(CAT),"--port","0"],stdout=subprocess.PIPE) as p:
            try:
                self.assertTrue(select.select([p.stdout],[],[],5)[0])
                port=int(p.stdout.readline().decode().split(":")[-1])
                self.assertEqual(self.request("/v1/catalogue",port=port)[0],200)
            finally:p.terminate()
