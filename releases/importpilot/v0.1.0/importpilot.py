"""Review or stage a pinned Python import migration without executing it."""
import argparse, ast, difflib, hashlib, keyword, os, re, sys, tempfile
from pathlib import Path

ID = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
def digest(data):
    return hashlib.sha256(data).hexdigest()

def rewrite(src, old, new):
    if old == new or any(not ID.fullmatch(n) or keyword.iskeyword(n) for n in (old,new)):
        raise ValueError("distinct simple absolute Python module names required")
    text = src.decode("utf-8")
    tree = ast.parse(text)
    offsets = [0]
    for line in re.findall(rb"[^\r\n]*(?:\r\n|\n|\r|$)", src):
        offsets.append(offsets[-1] + len(line))
    def at(row,col):
        return offsets[row-1] + col
    changes = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fun=node.func
            if ((isinstance(fun,ast.Name) and fun.id in ("__import__","import_module"))
                    or (isinstance(fun,ast.Attribute) and fun.attr=="import_module")):
                raise ValueError("dynamic import needs direct review")
        if isinstance(node,ast.Import):
            for alias in node.names:
                if alias.name.startswith(old+"."):
                    raise ValueError("nested import needs direct review")
                if alias.name==old:
                    i=at(alias.lineno,alias.col_offset)
                    j=i+len(old)
                    if src[i:j]!=old.encode():
                        raise ValueError("unrecognized import spelling")
                    changes.append((i,j,(new if alias.asname else new+" as "+old).encode()))
        if isinstance(node,ast.ImportFrom) and node.module and (
            node.module==old or node.module.startswith(old+".")
        ):
            if node.level or node.module!=old or any(a.name=="*" for a in node.names):
                raise ValueError("relative, nested or wildcard import needs direct review")
            i=at(node.lineno,node.col_offset)
            j=at(node.end_lineno,node.end_col_offset)
            match=re.match(rb"from[ \t]+("+old.encode()+rb")[ \t]+import\b",src[i:j])
            if not match:
                raise ValueError("unrecognized from-import formatting")
            a,b=match.span(1)
            changes.append((i+a,i+b,new.encode()))
    if not changes:
        raise ValueError("no exact supported module imports")
    out=src
    for i,j,replacement in sorted(changes,reverse=True):
        out=out[:i]+replacement+out[j:]
    ast.parse(out.decode("utf-8"))
    return out,len(changes)

def add_file(path,raw):
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent,prefix=".importpilot-",delete=False) as target:
            tmp=Path(target.name)
            target.write(raw)
            target.flush()
            os.fsync(target.fileno())
        os.link(tmp,path)
    finally:
        if tmp is not None: tmp.unlink(missing_ok=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path);p.add_argument("old");p.add_argument("new")
    p.add_argument("--sha256",required=True);p.add_argument("--out",type=Path)
    a=p.parse_args()
    try:
        if a.source.is_symlink() or not a.source.is_file():
            raise ValueError("expected regular source")
        with a.source.open("rb") as f: src=f.read(2_000_001)
        if len(src)>2_000_000 or digest(src)!=a.sha256:
            raise ValueError("source size or SHA-256 mismatch")
        out,num=rewrite(src,a.old,a.new)
        if a.out is not None: add_file(a.out,out)
        else:
            sys.stdout.writelines(difflib.unified_diff(src.decode().splitlines(keepends=True),
                out.decode().splitlines(keepends=True),fromfile="before",tofile="candidate"))
        print(f"{num} changed imports; candidate SHA-256 {digest(out)}",file=sys.stderr)
        return 0
    except (ValueError,SyntaxError,UnicodeError,OSError,RecursionError) as e:
        print(f"ImportPilot: {e}",file=sys.stderr)
        return 2

if __name__=="__main__": raise SystemExit(main())
