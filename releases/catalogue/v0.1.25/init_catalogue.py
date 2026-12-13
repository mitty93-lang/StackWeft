"""Build the versioned initial StackWeft taxonomy from the seed list."""
from pathlib import Path
import json

SOURCES={
 "OECD-MARKETS": {"publisher":"OECD","title":"Artificial Intelligence markets","url":"https://www.oecd.org/en/publications/artificial-intelligence-markets_d531d73f-en/full-report.html","role":"Value-chain structure; hardware, cloud, data, models and applications"},
 "OECD-INFRA":{"publisher":"OECD","title":"Competition in artificial intelligence infrastructure","url":"https://www.oecd.org/en/publications/2025/11/competition-in-artificial-intelligence-infrastructure_69319aee.html","role":"Physical infrastructure and cloud compute layers"},
 "OECD-AGENTS":{"publisher":"OECD","title":"Competition and agentic AI","url":"https://www.oecd.org/en/publications/competition-and-agentic-ai_d1a3ee15-en/full-report/component-3.html","role":"Agentic systems, inputs and distribution"},
 "HAI-INDEX":{"publisher":"Stanford HAI","title":"2026 AI Index Report","url":"https://hai.stanford.edu/ai-index/2026-ai-index-report","role":"Technical modalities, application sectors, science and education"},
 "NIST-PROFILE":{"publisher":"NIST","title":"Artificial Intelligence Risk Management Framework: Generative AI Profile","url":"https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-generative-artificial-intelligence","role":"Lifecycle governance, evaluation and risk management"}
}
TYPES={"P":"product","S":"service","T":"tool","R":"resource"}

def generate(text,offerings=None):
    categories=[]
    for i,line in enumerate(text.splitlines(),1):
        domain,*cells=line.split("|")
        refs=(["OECD-INFRA","OECD-MARKETS"] if i<=2 else
              ["OECD-MARKETS","OECD-AGENTS"] if i<=12 else
              ["NIST-PROFILE","HAI-INDEX"] if i<=15 else ["HAI-INDEX","OECD-MARKETS"])
        for j,cell in enumerate(cells,1):
            k,label=cell.split(":",1)
            categories.append({"id":f"SW-{i:02}-{j:02}","domain":domain,"type":TYPES[k],"name":label,
              "research_state":"category_seed","implementation_state":"not_started","domain_references":refs})
    return {"schema":"stackweft.market-catalogue.v1","version":"0.1.25",
            "coverage":"All-industry taxonomy with named offerings maintained separately.",
            "sources":SOURCES,"categories":categories,"offerings":offerings if offerings is not None else []}

def load_offerings(root):
    files = ("offerings_seed.json", "retrieval-sources.json",
             "accessibility-sources.json", "education-sources.json", "industrial-sources.json", "creative-sources.json", "consumer-sources.json", "assurance-sources.json", "developer-sources.json", "cross-domain-sources.json", "cross-domain-round2.json", "cross-domain-round3.json", "cross-domain-round4.json", "cross-domain-round5.json", "cross-domain-round6.json", "cross-domain-round7.json", "cross-domain-round8.json", "cross-domain-round9.json", "cross-domain-round10.json","cross-domain-round11.json","cross-domain-round12.json","cross-domain-round13.json","cross-domain-round14.json","cross-domain-round15.json","cross-domain-round16.json")
    return [row for name in files
            for row in json.loads((root/name).read_text(encoding="utf-8"))]

if __name__=="__main__":
    root=Path(__file__).resolve().parent
    catalogue=generate((root/"seed.txt").read_text(encoding="utf-8"),load_offerings(root))
    (root/"catalogue-v0.1.25.json").write_text(json.dumps(catalogue,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
