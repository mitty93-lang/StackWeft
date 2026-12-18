[Facebook Live Sellers in Thailand](https://doi.org/10.24432/C5R60S), UCI Machine Learning Repository, CC BY 4.0. The source aggregates public post reactions. No raw post text or account identifier was available to or included in the fitted artifacts. Source date, type and reaction counts were used for reconstruction, without publishing the original data. The example uses type, hour and weekend only; author metadata and other engagement columns are excluded. Original code and generated checkpoint MIT, attribution to licensed upstream data retained.

    curl -fL 'https://archive.ics.uci.edu/static/public/488/facebook%2Blive%2Bsellers%2Bin%2Bthailand.zip' -o original.zip
    sha256sum original.zip
    python weightvault.py train original.zip replay
    diff -r verified-run replay

Source SHA-256 b8166d06d0376775a026eeee1a929836948bd4e7f84c03f3b1b08a0543df97b1. CSV member SHA-256 ea6a31aab095b15d3fd0c24a63d5d59822f1dd34922b09295179ea9c464a8d5b.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
