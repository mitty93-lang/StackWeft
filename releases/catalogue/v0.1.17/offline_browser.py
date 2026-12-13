"""Build an offline searchable StackWeft catalogue from a validated snapshot.
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
"""
import argparse
import base64
import hashlib
from html import escape
import json
from pathlib import Path
import sys


ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
SCRIPT=r"""
const d=document, q=d.querySelector("#search"), domain=d.querySelector("#domain"),
 type=d.querySelector("#kind"), mode=d.querySelector("#named"), status=d.querySelector("#result");
const groups=[...d.querySelectorAll("article")].map(a=>({
 a, search:a.textContent.toLowerCase(), domain:a.dataset.domain, type:a.dataset.kind, named:a.dataset.named
}));
function update(){
 const terms=q.value.toLowerCase().trim().split(/\s+/).filter(Boolean).slice(0,20);
 let count=0;
 for(const x of groups){
  const show=(!domain.value||x.domain===domain.value)&&(!type.value||x.type===type.value)
   &&(!mode.value||x.named===mode.value)&&terms.every(t=>x.search.includes(t));
  x.a.hidden=!show;
  if(show)count++;
 }
 status.textContent=count+" of "+groups.length+" categories shown";
}
for(const field of [q,domain,type,mode])field.addEventListener("input",update);
d.querySelector("#filters").addEventListener("reset",()=>setTimeout(update,0));
update();
"""
STYLE=r"""
*{box-sizing:border-box}body{margin:0;background:#eef3f6;color:#1c2633;font:1rem system-ui,sans-serif}
header,main,footer{max-width:75rem;margin:auto;padding:1.25rem}header{background:#10233b;color:#fff;border-bottom:5px solid #37b6a8}
h1{margin-top:0}h2{margin:.2em 0;font-size:1.18rem}p{line-height:1.55}
form{display:grid;grid-template-columns:repeat(auto-fit,minmax(10rem,1fr));gap:.8rem;align-items:end}
label{display:grid;gap:.3rem;font-weight:650}input,select,button{font:inherit;padding:.6rem;background:#fff;color:#172a3e;border:1px solid #47586b;border-radius:.3rem;min-width:0}
a{color:#075a83}a:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #d06e00;outline-offset:2px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,20rem),1fr));gap:1rem;align-items:start}
article{background:white;padding:1rem;border-radius:.5rem;border:1px solid #8094a4;overflow-wrap:anywhere}article[hidden]{display:none}
.meta{color:#405670;font-size:.9rem}li{margin:.5rem 0}footer{border-top:1px solid #8094a4}
"""


def make(d,checksum):
    lookup={c["id"]:[] for c in d["categories"]}
    for o in d["offerings"]:
        for cid in o["category_ids"]:
            lookup[cid].append(o)
    def options(values):
        return '<option value="">All</option>'+''.join(
            f'<option>{escape(v)}</option>' for v in sorted(set(values)))
    dom=options(c["domain"] for c in d["categories"])
    kinds=options(c["type"] for c in d["categories"])
    cards=[]
    for c in sorted(d["categories"],key=lambda c:c["id"]):
        k=escape(c["id"]);domain=escape(c["domain"]);kind=escape(c["type"])
        sources=[]
        for o in sorted(lookup[c["id"]],key=lambda o:(o["name"].casefold(),o["id"])):
            url=escape(o.get("capability_sources",{}).get(c["id"],o["source_url"]),quote=True)
            sources.append(f'<li><a href="{url}" rel="noreferrer">{escape(o["name"])}</a> · {escape(o["provider"])} '
                           f'<span class="meta">({escape(o["id"])} · observed {escape(o["observed_on"])})</span></li>')
        content="<ul>"+"".join(sources)+"</ul>" if sources else "<p>No named offering recorded.</p>"
        cards.append(f'<article id="{k}" data-domain="{domain}" data-kind="{kind}" data-named="{str(bool(sources)).lower()}">'
                     f'<p class="meta">{domain} · {kind} · {k}</p><h2>{escape(c["name"])}</h2>{content}</article>')
    fmt=lambda s:base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()
    return (f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'sha256-{fmt(SCRIPT)}'; style-src 'sha256-{fmt(STYLE)}'; base-uri 'none'; form-action 'none'">
<title>StackWeft Market Browser</title><style>{STYLE}</style></head>
<body><header><h1>StackWeft Market Browser</h1><p>Explore AI products, tools, services, and resources using a local snapshot. No account or connection is needed to browse the catalogue.</p></header>
<main><form id="filters"><label>Search names and providers<input id="search" type="search" maxlength="200"></label>
<label>Market domain<select id="domain">{dom}</select></label><label>Category type<select id="kind">{kinds}</select></label>
<label>Named coverage<select id="named"><option value="">All</option><option value="true">Has a listing</option><option value="false">No listing recorded</option></select></label>
<button type="reset">Reset filters</button></form>
<p id="result" role="status">{len(cards)} categories</p><noscript><p>Filters require JavaScript. All categories are shown below; use your browser’s find command.</p></noscript>
<section class="cards" aria-label="Categories">'''+ "".join(cards)+f'''</section></main>
<footer><p>Catalogue v{escape(d["version"])} · {len(d["offerings"])} named offerings · {ATTR}</p>
<p>Catalogue SHA-256: <code>{checksum}</code></p></footer><script>{SCRIPT}</script></body></html>\n''')


def main():
    print(ATTR,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    p.add_argument("--catalogue",type=Path,default=Path(__file__).with_name("catalogue-v0.1.17.json"))
    a=p.parse_args()
    try:
        with a.catalogue.open("rb") as stream:
            raw=stream.read(8*1024*1024+1)
        if len(raw)>8*1024*1024:raise ValueError("catalogue exceeds 8 MiB")
        # Verify that the bytes fingerprinted are also the bytes parsed.
        from stackweft import unique,validate
        d=validate(json.loads(raw,object_pairs_hook=unique))
        page=make(d,hashlib.sha256(raw).hexdigest())
        with a.output.open("xb") as f:f.write(page.encode("utf-8"))
    except (OSError,ValueError,TypeError,RecursionError) as err:
        p.exit(2,f"{err}\n")


if __name__=="__main__":
    main()
