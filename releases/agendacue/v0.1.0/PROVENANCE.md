# Data attribution and repeatable fit

AMI Consortium, AMI Meeting Corpus, **AMI public manual annotations v1.6.2** ([download and license](https://groups.inf.ed.ac.uk/ami/download/), [dataset description](https://groups.inf.ed.ac.uk/ami/corpus/)), Creative Commons Attribution 4.0 International, https://creativecommons.org/licenses/by/4.0/.

The first-party file is https://groups.inf.ed.ac.uk/ami/AMICorpusAnnotations/ami_public_manual_1.6.2.zip. The first-party host timed out during preparation. The exact input used is the openly published, repackaged manual annotation ZIP at [this immutable public mirror](https://huggingface.co/datasets/FluidInference/ami-corpus-mirror/resolve/722d8891643e1e4dc62cfd0d198fa05a1646c3cc/annotations/ami_public_manual_1.6.2.zip). SHA-256: `56e29112cd89cfba76fbf8f10215eb245cc89b0d3d27355ba14b406a7ea7776c`. Do not expect the original publisher archive to have an identical packaging digest.

The program reads documented XML dialogue-act labels and timed word spans for the three designated scenario ID groups; it joins their words in annotation order, selects annotated request categories, and ignores acts with no timed words or no one unambiguous label. The published examples are six short transformed CC BY 4.0 utterances from the held-out set. They are selected to demonstrate queue behavior, not estimate accuracy. Original XML, participant biographies, video and audio are not bundled. Evaluation contains only family IDs, aggregate counts, and split digests. The published feature vocabulary is fixed, not mined from names or open transcript text.

With the exact source ZIP locally, from the extracted release directory:
```sh
python agendacue.py fit ami_public_manual_1.6.2.zip reproduced
```
Compare all five files in `reproduced` byte for byte with `verified-run`, and compare the outer source ZIP before reusing that input. Original implementation and weights MIT; transformed data CC BY 4.0. Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
