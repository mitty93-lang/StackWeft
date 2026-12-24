import unittest, pathlib, subprocess, sys, zipfile, hashlib
ROOT=pathlib.Path(__file__).parent
class TestLegacy(unittest.TestCase):
 def test_original_package_and_native_suite(self):
  p=ROOT/"StackWeft-trialstamp-v0.1.0.zip"
  self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),"563ab7998d62677666fcb8a869d21c7194de60291c511a294782c4c90bd76f0b")
  with zipfile.ZipFile(p) as z:
   for name in z.namelist():self.assertEqual(z.read(name),(ROOT/"legacy"/name).read_bytes())
  subprocess.run([sys.executable,"-B","-m","unittest","-q"],cwd=ROOT/"legacy",check=True)
