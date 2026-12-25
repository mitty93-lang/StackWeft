import re

TOKEN=re.compile(r'[a-z][a-z0-9_]{2,29}')

STOP=set('that this with from using which these their have learn scikit example shows given demonstrate used when than will what your with more can see data also such they are the and for our one not each'.split())

def clean(x):
    x=re.sub(r'https?://\S+',' ',x)
    x=re.sub(r'(?m)^\s*\.\. .*$',' ',x)
    return [w for w in TOKEN.findall(x.casefold()) if w not in STOP and not w.startswith('plot_')]
