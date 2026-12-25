import re

def title(doc):
    lines=[x.strip() for x in doc.splitlines()]
    for i in range(len(lines)-1):
        x,n=lines[i:i+2]
        if x and not x.startswith(('.',':')) and re.fullmatch(r'[=\-]{3,}',n):return x
    return next((x for x in lines if x and not x.startswith(('.',':','='))), '')
