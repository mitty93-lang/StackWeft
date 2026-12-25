"""Generate original fictional reading notes via the exact native notebook implementation."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'native'))
from notebook import modify,export
from shelfthread import entry
p=Path(sys.argv[1]);p.mkdir(exist_ok=False)
db=p/'notes.sqlite'
for ident,title,body in [('cloud','Cloud sketches','A fictional student observes three cloud shapes and records their differences.'),('pond','Pond observations','A fictional student compares ripples on a quiet pond and writes a question.'),('unused','Unselected example','This intentionally unselected note must not appear in the guide.')]:
 modify(db,entry(ident,title,body,['nature']),None)
export(db,['cloud','pond','unused'],p/'notes.json')
