# MIT | Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
"""Convert the exact licensed UCI workbook to a canonical numeric CSV."""
import csv
import hashlib
import sys
from pathlib import Path
from zipfile import ZipFile

SOURCE = "710076c66b9ca3f8050e7942f3dcbdbe04013534daeb0077ffd3079a52d8e0c4"
from inference import HEADER


def convert(archive, output):
    import xlrd
    with ZipFile(archive) as z:
        xls = z.read("Concrete_Data.xls")
    if hashlib.sha256(xls).hexdigest() != SOURCE:
        raise ValueError("unexpected UCI workbook revision")
    ws = xlrd.open_workbook(file_contents=xls).sheet_by_index(0)
    if (ws.nrows,ws.ncols) != (1031,9):
        raise ValueError("unexpected workbook size")
    with Path(output).open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(HEADER)
        for i in range(1,ws.nrows):
            w.writerow([format(float(x),".16g") for x in ws.row_values(i)])


if __name__=="__main__":
    if len(sys.argv)!=3:
        raise SystemExit("usage: import_data.py UCI.zip output.csv")
    convert(*sys.argv[1:])
