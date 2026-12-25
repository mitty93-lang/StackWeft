def clean(t):return ' '.join(t.split())

class Node:
    def __init__(self,tag,attrs,line,parent):
        self.tag=tag;self.attrs=attrs;self.line=line;self.parent=parent
        self.children=[]
    @property
    def hidden(self):
        return ('hidden' in self.attrs or self.attrs.get('aria-hidden','').lower()=='true'
                or self.tag in ('script','style','template'))
    def text(self, skip_hidden=True, omit_controls=False):
        if (skip_hidden and self.hidden) or self.tag in ('script','style','template'):
            return ''
        if omit_controls and labelable(self):return ''
        if self.tag=='img': return self.attrs.get('alt','')
        return clean(' '.join(n if isinstance(n,str) else n.text(skip_hidden,omit_controls) for n in self.children))

def labelable(n):
    return n.tag in ('button','meter','output','progress','select','textarea') or (n.tag=='input' and n.attrs.get('type','').lower()!='hidden')
