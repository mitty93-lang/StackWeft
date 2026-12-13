"""MarketRelay: a read-only localhost API for the StackWeft market catalogue."""
import argparse
from collections import defaultdict
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import re
from urllib.parse import parse_qs, urlsplit

from stackweft import unique,validate

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.market-relay.v1"
CURSOR=re.compile(r"(?:SW-\d{2}-\d{2}|SWO-\d{4,8})",re.ASCII)
MAX=16*1024*1024


def encoded(d):
    return (json.dumps(d,ensure_ascii=True,sort_keys=True,separators=(",",":"))+"\n").encode()


class Snapshot:
    def __init__(self,raw):
        if len(raw)>MAX:raise ValueError("Catalogue exceeds 16 MiB.")
        self.doc=validate(json.loads(raw,object_pairs_hook=unique))
        self.hash=sha256(raw).hexdigest()
        self.categories={r["id"]:r for r in self.doc["categories"]}
        self.offerings={r["id"]:r for r in self.doc["offerings"]}
        self.counts=defaultdict(int)
        for r in self.offerings.values():
            for cat in r["category_ids"]:self.counts[cat]+=1
        self.groups={c["domain"].casefold():c["domain"] for c in self.categories.values()}
        self.types={c["type"] for c in self.categories.values()}

    def metadata(self):
        return dict(schema=SCHEMA,version=self.doc["version"],source_sha256=self.hash,
                    domains=len(self.groups),categories=len(self.categories),named_offerings=len(self.offerings),
                    attribution=ATTR)

    def query(self,endpoint,params):
        allowed={"limit","after","domain","type"}
        if endpoint=="offerings":allowed|={"category","provider"}
        if set(params)-allowed:raise ValueError("Unsupported query key.")
        limit=params.get("limit","30")
        if not re.fullmatch(r"[1-9][0-9]{0,2}",limit) or int(limit)>200:raise ValueError("Limit must be from 1 to 200.")
        limit=int(limit)
        after=params.get("after","")
        if after and (not CURSOR.fullmatch(after) or after not in (self.offerings if endpoint=="offerings" else self.categories)):
            raise ValueError("Invalid cursor for this endpoint.")
        domain=params.get("domain")
        if domain is not None:
            domain=domain.casefold()
            if domain not in self.groups:raise ValueError("Unrecognized domain.")
        kind=params.get("type")
        if kind is not None and kind not in self.types:raise ValueError("Unrecognized category type.")
        cat=params.get("category")
        if cat is not None and cat not in self.categories:raise ValueError("Unrecognized category ID.")
        wanted={cid for cid,c in self.categories.items() if (cat is None or cat==cid) and
                        (domain is None or domain==c["domain"].casefold()) and (kind is None or kind==c["type"])}
        # Numeric order keeps SWO identifiers monotonically ordered after the four-digit range.
        order=lambda k: tuple(int(p) for p in k.split("-")[1:])
        cut=order(after) if after else ()
        rows=[]
        provider=params.get("provider")
        if endpoint=="categories":
            for k in sorted(wanted,key=order):
                if order(k)<=cut:continue
                rows.append({**self.categories[k],"named_offerings":self.counts[k]})
                if len(rows)>limit:break
        else:
            for k in sorted(self.offerings,key=order):
                if order(k)<=cut:continue
                r=self.offerings[k]
                if provider is not None and r["provider"].casefold()!=provider.casefold():continue
                matched=sorted(wanted.intersection(r["category_ids"]),key=order)
                if not matched:continue
                citations={k:r.get("capability_sources",{}).get(k,r["source_url"]) for k in matched}
                rows.append({"id":r["id"],"offering":r["name"],"provider":r["provider"],
                             "observed_on":r["observed_on"],"matching_category_sources":citations})
                if len(rows)>limit:break
        follow=rows[limit-1]["id"] if len(rows)>limit else None
        return {"source_sha256":self.hash,"results":rows[:limit],"next":follow}


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(6)
        super().setup()

    def log_message(self,*_):pass

    def reply(self,code,obj,conditional=False):
        b=encoded(obj)
        tag='"'+sha256(b).hexdigest()+'"' if conditional else None
        if tag and self.headers.get("If-None-Match")==tag:code=304;b=b""
        self.send_response(code)
        self.send_header("Content-Type","application/json; charset=utf-8")
        if code!=304:self.send_header("Content-Length",str(len(b)))
        self.send_header("Connection","close")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cache-Control","private, no-cache" if tag else "no-store")
        if tag:self.send_header("ETag",tag)
        self.end_headers()
        if self.command!="HEAD":self.wfile.write(b)

    def do_GET(self):
        port=self.server.server_port
        if self.headers.get_all("Host") not in ([f"127.0.0.1:{port}"],[f"localhost:{port}"]) or self.headers.get("Origin") is not None:
            self.reply(403,{"error":"Direct localhost clients only."});return
        if len(self.path)>2048:
            self.reply(414,{"error":"Request URI too long."});return
        try:
            req=urlsplit(self.path)
            if req.netloc or req.scheme or req.fragment:raise ValueError("Invalid request target.")
            if req.path=="/v1/catalogue" and not req.query:
                self.reply(200,self.server.snapshot.metadata(),True);return
            if req.path not in ("/v1/categories","/v1/offerings"):
                self.reply(404,{"error":"Route not found."});return
            params=parse_qs(req.query,strict_parsing=True,keep_blank_values=True,max_num_fields=6)
            if any(len(v)!=1 or not v[0] or len(v[0])>120 for v in params.values()):
                raise ValueError("Each query key requires one nonempty value.")
            result=self.server.snapshot.query(req.path.split("/")[-1],{k:v[0] for k,v in params.items()})
            self.reply(200,result,True)
        except ValueError as e:self.reply(400,{"error":str(e)})

    do_HEAD=do_GET


class Service(HTTPServer):
    def __init__(self,port,snapshot):
        self.snapshot=snapshot
        super().__init__(("127.0.0.1",port),Handler)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("catalogue",type=Path);p.add_argument("--port",type=int,default=8775)
    a=p.parse_args()
    try:
        with a.catalogue.open("rb") as f:snapshot=Snapshot(f.read(MAX+1))
        with Service(a.port,snapshot) as server:
            print(f"MarketRelay listening on http://127.0.0.1:{server.server_port}",flush=True)
            server.serve_forever()
    except KeyboardInterrupt:return
    except (OSError,ValueError,KeyError,TypeError,RecursionError) as e:p.exit(2,"market-relay: "+str(e)+"\n")


if __name__=="__main__":
    main()
