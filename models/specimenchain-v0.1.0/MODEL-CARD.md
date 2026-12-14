# SpecimenChain model card

**Purpose.** Narrow numeric archive-group retrieval for a data provenance demonstration. Catalogue SW-03-05 Data provenance services and SW-07-02 trained models. [Vertex AI ML Metadata](https://cloud.google.com/vertex-ai/docs/ml-metadata/introduction) documents lineage links from prepared data to downstream models. SpecimenChain provides one standalone deterministic dataset-to-model lineage replay, not a hosted metadata store, an integration or feature parity.

**Model/data.** A development-selected per-group mean/variance distance estimator with rounded portable [weights](../../releases/specimenchain/v0.1.0/verified-run/weights.json), computed using four measured flower dimensions. Three archive group codes, 88 fit, 30 development, 30 holdout after duplicate-vector groups were removed. The fixed held-out titleless numeric vector hash is in the [evaluation](../../releases/specimenchain/v0.1.0/verified-run/evaluation.json). The model only ranks known archived group codes. It is not a botany, toxicity, food or plant suitability tool.

**Performance.** First choice 26/30 on holdout. Same-case all-feature centroids yielded 22/30 and sepal-only centroids 19/30. The workflow emits two ranked candidates, not three out of a three-label universe. Results are from one curated historical dataset and do not establish transfer across locations, seasons or instrument types.

**Exact reproduction.** Use the [pinned data and source notices](../../releases/specimenchain/v0.1.0/PROVENANCE.md), then `python specimenchain.py verify data/upstream.csv verified-run`. Six output files regenerate exactly, including the parent hashes, feature snapshot, model and evaluation. Original toolkit MIT; data, reformatted examples and trained parameters retain original data credit and CC BY 4.0, and the scikit-learn BSD notice is preserved.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
