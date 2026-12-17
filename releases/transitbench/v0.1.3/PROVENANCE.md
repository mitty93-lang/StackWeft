# Provenance

TransitBench was created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

- Source: [NASA Exoplanet Archive original Q1–Q17 DR25 KOI activity table](https://exoplanetarchive.ipac.caltech.edu/docs/PurposeOfKOITable.html), table `q1_q17_dr25_koi` through the [public TAP service](https://exoplanetarchive.ipac.caltech.edu/docs/TAP/usingTAP.html). This is the original DR25 delivery, not the later supplemental or cumulative table.
- Measurement and label [column definitions](https://exoplanetarchive.ipac.caltech.edu/docs/API_kepcandidate_columns.html). Kepler mission, DR25 SOC 9.3, publicly delivered fit summaries; `koi_pdisposition` gives the pipeline's binary archival assessment, not independently verified planetary truth.
- Public source retrieval (do not substitute the supplemental table):

```sh
curl -fSL 'https://exoplanetarchive.ipac.caltech.edu/TAP/sync' --get \
  --data-urlencode 'query=SELECT kepid,kepoi_name,koi_pdisposition,koi_period,koi_depth,koi_duration,koi_prad,koi_model_snr,koi_steff,koi_slogg FROM q1_q17_dr25_koi ORDER BY kepid,kepoi_name' \
  --data 'format=csv' -o dr25.csv
```

Expected SHA-256: `39594ef046e93c7a8f8a046077ec0a42ec5207d92642ad33bf76ce69bfbd110b`. Date pinned: 2026-12-14 UTC. Refuse changed source bytes before fitting or comparing output. Download independently; the full source is not redistributed.

This research uses public factual data and services at the NASA Exoplanet Archive, operated by the California Institute of Technology under contract with NASA under the Exoplanet Exploration Program. See the archive's [acknowledgment guidance](https://exoplanetarchive.ipac.caltech.edu/docs/acknowledge.html). Original archive terms and credit stay with the source; MIT applies to this project's software. No insignia, publications, photos or original archive content beyond the small factual example are included.

The private v0.1.1 candidate uses this exact same pinned public data
vintage and original author/institution credit. It adds no raw archives.
Its tree JSON contains only fitted split and terminal values, not records,
and original tool and candidate code retain MIT. An independent local
copy of the original NASA public response was used to refit from a clean
extract.
