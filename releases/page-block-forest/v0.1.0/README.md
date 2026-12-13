# StackWeft Page Block Forest v0.1.0

Classify pre-segmented document blocks from ten numeric measurements. The complete model contains nine trained trees, branch thresholds, all leaf class scores, feature order and output labels. It does not read PDFs, extract text or segment images.

```sh
python inference.py verified-run/weights.json verified-run/example.json
python -m unittest -q
curl -fL 'https://archive.ics.uci.edu/static/public/78/page+blocks+classification.zip' -o page-blocks.zip
python -m pip install -r requirements-training.txt
python train.py page-blocks.zip --output replay
```

On 1,030 held-out feature vectors, the forest reached macro-F1 0.7765 versus 0.7701 for the single tree, but got 956 correct versus 994 for the single tree. This is an accuracy tradeoff, not a replacement. The source does not supply document identifiers, so no document-level generalization was tested. Inference uses Python 3.10+ standard library. Recorded training used Python 3.12.16, NumPy 2.3.5, scikit-learn 1.8.0 and GNU gzip 1.13 on Linux x86-64 CPU.

[Data rights](DATA-NOTICE.md) · [Evaluation](verified-run/evaluation.json) · [Tests](TEST-RESULTS.txt).

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
