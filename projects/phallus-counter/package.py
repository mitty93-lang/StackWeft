"""Build a byte-stable ZIP from the fixed source set."""
import sys
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

FILES = ("LICENSE-SYNTHICSOFT-ATTRIBUTION", "README.md", "SHA256SUMS",
         "example.jsonl", "package.py", "phallus_counter.py", "test_counter.py",
         "counter.js", "build_html.py", "index.template.html", "index.html", "test_counter.js")
ROOT = Path(__file__).resolve().parent

with ZipFile(sys.argv[1], "x") as archive:
    for name in sorted(FILES):
        info = ZipInfo("Phallus Counter/" + name, (1980, 1, 1, 0, 0, 0))
        info.create_system = 3
        info.external_attr = 0o100644 << 16
        archive.writestr(info, (ROOT / name).read_bytes(), ZIP_STORED)
