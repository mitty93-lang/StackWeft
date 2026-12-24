"""Exact deterministic title-token subset from IndicatorGraph v0.1.0; no network or model."""
import re,unicodedata
STOP=set('a an and as at by for from in into of on or per the to with without total value percent'.split())
def text(s):
    if type(s) is not str or not 1<=len(s)<=350 or not s.replace(chr(160),' ').isprintable():raise ValueError('invalid title or search text')
    return s
def tokens(s):
    return [t for t in re.findall(r'[^\W_]+',unicodedata.normalize('NFKC',text(s)).casefold()) if t not in STOP and len(t)>1]
