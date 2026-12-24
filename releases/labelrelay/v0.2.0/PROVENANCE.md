# Source and rerun

Ethem Alpaydin and Fevzi Alimoglu (1998), Pen-Based Recognition of Handwritten Digits, UCI Machine Learning Repository, DOI [10.24432/C5MG6K](https://doi.org/10.24432/C5MG6K), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Numeric measurements come from recorded pen input. Complete upstream archive not redistributed. Twelve real normalized coordinate vectors and eight example reference labels are included with this attribution. They are ordered for demonstration and converted to JSON. Neither participant IDs nor behavioral identity scoring is included.

    curl -fL 'https://archive.ics.uci.edu/static/public/81/pen%2Bbased%2Brecognition%2Bof%2Bhandwritten%2Bdigits.zip' -o pendigits.zip
    sha256sum pendigits.zip
    python labelrelay.py train pendigits.zip reproduced
    diff -r verified-run reproduced

Exact archive SHA-256 1e02bea023613c2b11c9492f6f34caf975420455934f3527d270cee9a1f03b64, 1,668,118 bytes. Only pendigits.tra and pendigits.tes are consumed; their exact hashes are in the evaluation. Original software and its fitted model artifacts are MIT; upstream data retains CC BY 4.0.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
