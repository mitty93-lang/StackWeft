# CPython sources and replay

The Python Software Foundation and credited CPython contributors published these original tagged sources under the release terms included in [2.7.18](LICENSE-PSF-2.7.18) and [3.10.19](LICENSE-PSF-3.10.19). Original PortStencil code and model coefficients use MIT. Source excerpts retain the upstream license and authorship.

- [CPython v2.7.18](https://github.com/python/cpython/tree/v2.7.18) exact GitHub codeload archive SHA-256 `aa3822dc1615ccaf88352f1c4f2e5687d708be9a45c4c1c93cec64ee123dbec7`.
- [CPython v3.10.19](https://github.com/python/cpython/tree/v3.10.19) exact GitHub codeload archive SHA-256 `f17bfa7f531634cae186e3c1d6a6f48704febeddf86c59a3998bf4e7d128191f`.
- Pattern and parser features come only from identically named `Lib/…/*.py` archive files after blind family partitioning and documented exclusions. No source was executed. Weights and results retain only numeric fixed-marker statistics and provenance; complete upstream files are not redistributed.
- `examples/legacy-source.txt` contains the deindented first matching `cStringIO` import from v2.7.18 `Lib/SocketServer.py` and `xrange(256)` line from `Lib/Cookie.py`. `examples/modern-source.txt` is a source line from v3.10.19 `Lib/socketserver.py`. These short attribution-preserving excerpts are fixtures, not training labels or generated inputs.
- Exact model evidence above uses CPython **3.12.16** to parse and tokenize the input. The exported JSON scorer works on 3.10+; to reproduce exact training use 3.12.16 because Python parser and tokenizer behavior can change between releases.

```sh
curl -fL https://codeload.github.com/python/cpython/tar.gz/refs/tags/v2.7.18 -o v2.7.18.tar.gz
curl -fL https://codeload.github.com/python/cpython/tar.gz/refs/tags/v3.10.19 -o v3.10.19.tar.gz
python portstencil.py fit v2.7.18.tar.gz v3.10.19.tar.gz refit
```

Compare all four fitted JSON outputs to `verified-run`. Validate the CLI scan sample independently with `python portstencil.py scan examples/legacy-source.txt`. Original implementation created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
