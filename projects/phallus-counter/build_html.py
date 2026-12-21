"""Generate the standalone HTML from the exact canonical JS adapter."""
from pathlib import Path
ROOT=Path(__file__).resolve().parent
template=(ROOT/"index.template.html").read_text(encoding="utf-8")
script=(ROOT/"counter.js").read_text(encoding="utf-8")
assert template.count("/* INLINE_COUNTER */")==1 and "</script" not in script.lower()
(ROOT/"index.html").write_text(template.replace("/* INLINE_COUNTER */",script),encoding="utf-8")
