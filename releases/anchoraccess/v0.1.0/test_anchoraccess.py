import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from anchoraccess import audit,compare
from replay_w3c import PINS,EXPECT
H=Path(__file__).parent
def audit_text(x):return audit(x.encode(),'example.html')
def rules(x):return audit_text(x)['counts']
def invoke(*args):return subprocess.run([sys.executable,'-B',str(H/'anchoraccess.py'),*map(str,args)],capture_output=True)
class AuditTests(unittest.TestCase):
    def test_label_candidates_and_defaults(self):
        self.assertEqual(rules('<label for=x>Name</label><input id=x><label>Message<textarea></textarea></label><input type=submit><button><img alt="Open"></button>'),{})
    def test_unlabeled_inputs_and_icon_buttons(self):
        self.assertEqual(rules('<input placeholder="Guess"><label>Display<input><input></label><button></button><input type=image><input type=hidden>'),
                         {'missing-input-name':3,'missing-button-name':2})
    def test_fragments_and_references(self):
        first='<div id="chapter one"></div><a href="#chapter%20one">Chapter</a><button aria-label=Yes aria-describedby="tip tip"></button>'
        self.assertEqual(rules(first),{'broken-reference':1})
        self.assertEqual(rules(first+'<p id=tip>Read me</p>'),{})
    def test_duplicate_ambiguous_id(self):
        self.assertEqual(rules('<div id=z></div><div id=z></div><a href=#z>go</a>'),{'duplicate-id':2,'broken-reference':1})
    def test_bad_explicit_target_and_decoration(self):
        self.assertEqual(rules('<label for=z>Name</label><p id=z>No control</p><img alt=""><img hidden><img>'),{'label-target':1,'missing-image-alt':1})
    def test_first_duplicate_attribute_and_hidden_text(self):
        self.assertEqual(rules('<a href=path><span hidden>hidden</span></a><input aria-label="real label" aria-label="ignored">'),{'missing-link-name':1})
    def test_multiset_and_line_shift(self):
        before=audit_text('<img><img>');after=audit_text('\n<img><img><img>')
        d=compare(before,after)
        self.assertEqual(d['introduced'][0]['count'],1);self.assertEqual(d['resolved'],[]);self.assertEqual(d['retained'],2)
    def test_actual_audit_and_compare_gate(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t)/'page.html';b=Path(t)/'baseline.json'
            h.write_text('<img alt="Visible scene">')
            q=invoke('audit',h,'--gate');self.assertEqual(q.returncode,0,q.stderr);b.write_bytes(q.stdout)
            h.write_text('<img>')
            for args in [('audit',h,'--gate'),('compare',b,h,'--gate')]:
                q=invoke(*args);self.assertEqual(q.returncode,1,q.stderr);self.assertTrue(q.stdout)
            h.write_text('<img alt="Visible scene">')
            q=invoke('compare',b,h,'--gate');self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(json.loads(q.stdout)['introduced'],[])
    def test_corrupt_counts_and_invalid_utf8(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t)/'page.html';b=Path(t)/'baseline.json'
            h.write_text('<img>')
            data=json.loads(invoke('audit',h).stdout);data['counts']={}
            b.write_text(json.dumps(data))
            q=invoke('compare',b,h,'--gate');self.assertEqual(q.returncode,2);self.assertFalse(q.stdout)
            h.write_bytes(b'\xff');q=invoke('audit',h,'--gate');self.assertEqual(q.returncode,2);self.assertFalse(q.stdout)
    def test_pinned_evidence_contract(self):
        q=json.loads((H/'W3C-EVIDENCE.json').read_text())
        self.assertEqual(q['source_sha256'],list(PINS));self.assertEqual(q['before'],EXPECT)
        self.assertEqual(sum(EXPECT.values()),q['resolved']);self.assertEqual(q['after'],{})
        self.assertEqual(q['reversed_introduced'],q['resolved'])
