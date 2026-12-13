# PatchQuant provenance

Image Segmentation (1990), Vision Group, University of Massachusetts; donated by Carla Brodley. UCI Machine Learning Repository [10.24432/C5GP4N](https://doi.org/10.24432/C5GP4N), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). These are actual image-derived measurements, not generated. The packaged real example uses a source test row, omits centroid and constant region-size features, and reformats it to JSON. The full source stays at UCI.

```sh
curl -fL 'https://archive.ics.uci.edu/static/public/50/image+segmentation.zip' -o source.zip
python patchquant.py train source.zip replay
cmp verified-run/weights.json replay/weights.json
cmp verified-run/evaluation.json replay/evaluation.json
cmp verified-run/int8.json replay/int8.json
```

The trainer asserts exact upstream SHA-256 `db4297f9a7d6acfe63495452118bdeff9c0d0eab14c75bd0ee7678f79f488914` and row counts before fitting; the output directory must not already contain result files. We record projection-based test overlap removal, per-width confusion counts, comparisons and SHA-256 of remaining ordered test data. Verified with Python 3.12 standard library.

The portable export distinction between floating coefficients and quantized integers follows the general [TensorFlow Lite int8 quantization documentation](https://www.tensorflow.org/lite/performance/quantization_spec) as a reference point; this standalone distance kernel does not produce a TFLite graph or claim numerical or device parity with it.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
