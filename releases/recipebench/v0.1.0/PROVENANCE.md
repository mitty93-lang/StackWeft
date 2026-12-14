# RecipeBench provenance

Margarida Cardoso (2013), [Wholesale customers](https://doi.org/10.24432/C5030X), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Historical wholesale distributor spending measurements. RecipeBench uses the six annual spend columns, recasts a retained measurement row as JSON, and fits the recorded Channel rather than the archive's default Region target. The original file is not bundled.

```sh
curl -fL 'https://archive.ics.uci.edu/static/public/292/wholesale+customers.zip' -o upstream.zip
python recipebench.py train upstream.zip replay
diff -r verified-run replay
```

Pinned ZIP SHA-256: 647e6a61683ed23f48c7b04e1e2be78835eca8758b32267603fc42a1479dbfb8. Verified with Python 3.12 standard library.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
