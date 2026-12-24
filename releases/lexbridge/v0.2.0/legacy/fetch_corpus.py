"""Download first-party MPL 2.0 Firefox source pairs by immutable commit."""
import concurrent.futures,hashlib,json,urllib.request,zipfile
from pathlib import Path
PINS={'en':'a5f12639758c21705cce5a3291f7861703bb42f2','de':'3b8b172d86378ccef7c2748a4b7bc24859a0f7c1'}
ROOT={'en':'https://raw.githubusercontent.com/mozilla-l10n/firefox-l10n-source/','de':'https://raw.githubusercontent.com/mozilla-l10n/firefox-l10n/'}
B='browser/browser/'
G='toolkit/toolkit/global/'
A='toolkit/toolkit/about/'
GROUPS={
'train': [B+x+'.ftl' for x in 'appmenu browser browserContext downloads customizeMode editBookmarkOverlay places sync tabContextMenu tabbrowser unifiedExtensions'.split()]+[G+x+'.ftl' for x in 'commonDialog dialog handlerDialog textActions videocontrols wizard'.split()]+[B+'preferences/preferences.ftl'],
'development':[B+x+'.ftl' for x in 'sidebar sidebarMenu customizeMode aboutPrivateBrowsing search'.split() if x!='customizeMode']+[G+x+'.ftl' for x in 'notification popupnotification profileSelection'.split()]+[A+'aboutProfiles.ftl'],
'test':[B+x+'.ftl' for x in 'menubar panelUI toolbarContextMenu firefoxView screenshots'.split()]+[A+x+'.ftl' for x in 'aboutAddons aboutReader aboutSupport'.split()]}
def main():
 import argparse
 q=argparse.ArgumentParser();q.add_argument('archive',type=Path);a=q.parse_args()
 def fetch(item):
    lang,p=item
    u=ROOT[lang]+PINS[lang]+'/'+('de/' if lang=='de' else '')+p
    b=urllib.request.urlopen(u,timeout=25).read(150000)
    if len(b)>=150000 or b'Mozilla Public' not in b[:650]:raise ValueError('unchecked source header or size '+u)
    return lang+'/'+p,b,u
 paths=[x for s in GROUPS.values() for x in s]
 assert len(paths)==len(set(paths))
 with concurrent.futures.ThreadPoolExecutor(max_workers=9) as ex:
    items=list(ex.map(fetch,[(lang,p) for lang in PINS for p in paths]))
 meta={'groups':GROUPS,'pins':PINS,'files':{p:{'url':u,'sha256':hashlib.sha256(b).hexdigest()} for p,b,u in items}}
 with zipfile.ZipFile(a.archive,'x') as z:
    def add(p,b):
        i=zipfile.ZipInfo(p,(2026,12,14,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,b,compresslevel=9)
    add('SOURCE-MANIFEST.json',(json.dumps(meta,sort_keys=True,indent=2)+'\n').encode())
    for p,b,_ in sorted(items):add(p,b)
 print(hashlib.sha256(a.archive.read_bytes()).hexdigest(),a.archive.stat().st_size,len(items))
if __name__=='__main__':main()
