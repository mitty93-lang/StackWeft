# PathShelf model card

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Version 0.1.0.

The model scores possible related-reading links for a specific Malay Wikipedia origin using observed public aggregate link transitions. The complete JSON profiles store up to 14 allowed article candidates per covered origin with counts. A pooled profile fits January and February and a recent profile fits February over the January-fixed origin list. An optional global prior was tested in February; unsmoothed weighting won and was frozen before March. The curated export verifies review evidence against the selected profile and requires explicit human selection.

January, February and March input archives contain 159,879, 157,481 and 143,368 rows before filtering. Select 300 January origins with at least five recorded outgoing links; 297 had recorded transitions in March. The held-out score counts the published transition volume whose next article was among the five predicted links and can weight heavily-read pages more strongly than others. Pooled top-five 161,438/282,415; February only 162,234; January only 157,739; global popularity 2,511. Source and period limits are explicit. No browsing histories, tracking, background requests, live updates, personalization, discovered latent interests, or content-quality judgment.

To reproduce, download exactly the three [provenance inputs](PROVENANCE.md) into one directory, then run `python pathshelf.py train SOURCES replay`. Diff each of the eight generated JSON files with [verified-run](verified-run/). Both [pooled](verified-run/weights.json) and [recent](verified-run/recent-weights.json) weights are complete. See [evaluation](verified-run/evaluation.json) and [notice](NOTICE).
