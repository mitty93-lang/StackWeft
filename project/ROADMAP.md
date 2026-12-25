# StackWeft roadmap

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Published work

[Current catalogue and rates tool](../releases/catalogue/v0.1.29/README.md) · [Measured implementation coverage](../publication/implementation-coverage-current.json) · [Model registry](../models/index.json) · [Release history](../publication/index.json).

The catalogue is a map of named market offerings. A first-party workflow with tests can qualify an exact increment. An increment does not mark a whole catalogue category complete.

## Development queue

The objective is usable industry capabilities, not a release count. Group complementary increments around one real user workflow when that moves a catalogue objective closer to an integrated release. A release receipt records verified work, not a new product by itself. Record whether work is market research, a reusable component, a qualified artifact/model, or a completed defined product scope. A docs-only change and a re-publication of previously built work are not fresh R&D.

For models, publish complete loadable weights, a runnable user-facing entry point, authentic rights-cleared inputs, a documented held-out split, and a comparison with a relevant baseline. Preserve failed results as experiments; do not count them as qualified model releases. Claim frontier performance only for a named capability with reproducible comparative results on equivalent tasks.

## Next integrated milestone: local model serving (SW-09-07)

**Status: verified for the defined offline batch variant by [LocalBatch v0.1.0](../releases/localbatch/v0.1.0/README.md).** [Receipt](../publication/paired-cycle-20261215T1605Z.json) · [Native parity evidence](../releases/localbatch/v0.1.0/evidence/workflow-receipt.json) · [Performance measurements](../releases/localbatch/v0.1.0/evidence/performance-receipt.json). The integrated release reuses two previously registered models; the model registry does not gain another entry.

The catalogue lists [KServe](https://kserve.github.io/website/) (SWO-0013) and [Hugging Face Text Embeddings Inference](https://huggingface.co/docs/text-embeddings-inference/index) (SWO-0385) under model-serving infrastructure. The first target is the single-workstation, offline batch-serving variant. It does not cover managed hosting, distributed inference, arbitrary third-party code or vendor parity.

A local ML engineer should be able to install one release, register two supported model types, check the data and weights against their published digests, run a real inference job, then restart, promote or roll back versions and inspect the resulting receipts. Reuse the verified patterns from [WeightVault](../releases/weightvault/v0.1.0/README.md), [GateSpool](../releases/gatespool/v0.1.0/README.md) and [InteropMint](../releases/interopmint/v0.1.0/README.md). Those are separate components, not the integrated release.

**Acceptance evidence**

1. From a clean extract, one documented workflow registers two supported data-only model formats and processes at least one rights-cleared held-out batch per model. All outputs match their independent native runners within the threshold documented before testing; any categorical differences fail. The user receives saved output, pinned model versions and exact receipts.
2. Restart preserves job history and active model versions. Promote and roll back both models, with the next complete job using the expected version and the receipt retaining the original version record.
3. Exercise a corrupt weight file, wrong input shape, unsupported model schema and interrupted job. Failed input produces no successful receipt or partial result. Restart or retry has a tested deterministic recovery path. The verifier does not execute arbitrary source, fetch remote artifacts or need network privileges.
4. Report cold and warm throughput, p50/p95 latency and peak memory on the same documented machine and held-out batches for the integrated path and both native runners. Report model performance separately against an appropriate baseline; deployment success is not model superiority.
5. Download one immutable public archive, verify its digest, execute both successful workflows and the negative cases from extraction, and pass the stock verifier and hosted CI at the exact publication commit.

Use the [R&D sequence](rd-procedure.md), [model release standard](model-release-standard.md) and [failure ledger](../FAILURE-LEDGER.md). Retain existing release history and evidence.

[LocalBatch Delivery Desk v0.1.0](../releases/localbatch-delivery/v0.1.0/README.md) extends the completed offline SW-09-07 workflow with exact result delivery and read-only recovery. Offline pinned batch result delivery with exact source-aligned CSV/JSONL and receipt-bound, read-only post-commit recovery. Four integrated and six preserved native tests passed; all 4,213 fixed native scoring rows matched independent replay. No distributed serving or new model training.

- **SW-09-07** [LocalBatch Recipient Workbench v0.1.0](../releases/localbatch-recipient/v0.1.0/README.md) Offline recipient-side validation of pinned delivered result packets, exact source-row and model provenance reconciliation, explicit selection and independently verifiable HTML/CSV/JSONL review export. Seven native tests passed; all 4,213 prior fixed rows and five source groups matched; six independently selected rows reproduced. No models, original datasets, recipient outputs, scoring or remote service included.

- **SW-03-04** [RightsPin Desk v0.1.0](../releases/rightspin-desk/v0.1.0/README.md) Offline fictional metadata declaration version and review desk: pinned local snapshots, explicit manual review marks, added/removed/changed comparisons, stale-version hold, and deterministic HTML/CSV/JSON report replay. Six native subprocess tests and independent two-revision CLI checks passed. No consent, legal clearance, personal records, registry queries or vendor parity.

- **SW-05-06** [PairFoundry Review v0.1.0](../releases/pairfoundry-review/v0.1.0/README.md) Offline fictional pairwise manual review workflow: independent logical review slots, opposite panel display, explicit disagreement adjudication, tie/skip omission, family-separated dataset export and immutable verification. Five native tests and independently authored five-case CLI matched. No actual users, target content, model training, inference, hosted service or vendor parity.

- **SW-13-05** [SuiteMill Studio v0.1.0](../releases/suitemill-studio/v0.1.0/README.md) Offline fictional numeric multi-run test campaign with pinned baseline and candidate plans, absolute requirements and paired per-case/group change comparison, complete report and deterministic verification. Six native tests and separate eight-row exact CLI comparison passed. No model execution, real data, training or provider actions.

- **SW-11-05** [IndicatorGraph Workbench v0.1.0](../releases/indicatorgraph-workbench/v0.1.0/README.md) Offline fictional museum metadata graph with typed authored links, explicit proposal/review/withdrawal, bounded local path traversal, independent verification and deterministic GraphML/JSON/CSV/HTML export. Five native tests, 735 packaged path comparisons and separate native six-node fixture. No real people/targets, network, vendor service, model execution or training.

- **SW-20-05** [LessonWeave Planner v0.1.0](../releases/lessonweave-planner/v0.1.0/README.md) Offline fictional curriculum planning with authored activities, prerequisite order, required coverage, duration budgets, explicit revision review and separate learner/teacher edition verification. Four native tests, 325 independent curriculum permutations and separate authored CLI case. No real learners, model execution, grading, training or provider.

- **SW-04-05** [SyntaxWeft Editor v0.1.0](../releases/syntaxweft-editor/v0.1.0/README.md) Offline fictional CoNLL-U structural annotation editor, source and line/token/field exact correction, preserved unselected bytes, explicit revision review and deterministic output verification. Five native tests, seven independent patch subset controls and separate actual CLI case passed. No actual corpus, personal data, linguistic accuracy claim, model execution or provider action.


- [GalleryRoute DocStudio v0.1.0](../releases/galleryroute-docstudio/v0.1.0/README.md) Offline authored fictional documentation-gallery layout, ordered inclusion and exclusion, local link closure, explicit revision review, navigable static HTML and search index. Five native tests, 15 independent closure subsets, separate CLI gallery with 10 parsed local links, deterministic archive. No real records, model execution or external provider.


- [ContextParcel Workbench v0.1.0](../releases/contextparcel-workbench/v0.1.0/README.md) Offline fictional document section assembly using required reservation and explicit optional choices under an exact byte budget, citations, omission reasons and review-reset/replay. Four native tests, seven budget boundaries, separate 698-byte independent selection witness and exact archive. No actual records, model/provider or external operation.


- [ShiftPanel FormStudio v0.1.0](../releases/shiftpanel-formstudio/v0.1.0/README.md) Offline authored fictional typed integer and choice arithmetic worksheet with standalone local HTML, exact native Python and generated JS receipt replay, explicit manual copy and stale-result clearing. Three tests, 125 packaged reference comparisons, 50 independent Node DOM harness witnesses. No arbitrary code inputs, real records, network, model/provider or browser qualification claim.


- [SpotLedger Classroom v0.1.0](../releases/spotledger-classroom/v0.1.0/README.md) Offline fictional bead probability classroom worksheet, pinned answer and separate reveal, two authored submissions and exact arithmetic comparison against a constant baseline. Four tests, 2,002 independent probability checks plus separate fictional seven-bead replay. No actual learner, model, forecast, real selection, asset or provider operation.

- [CoursePulse Coverage Desk v0.1.0](../releases/coursepulse-coverage-desk/v0.1.0/README.md) Offline fictional aggregate classroom weekly coverage, complete zero versus missing values, exact source-revision comparisons, manual review marks and verified CSV/HTML evidence replay. Four native tests, 128 exhaustive presence masks and separate 42-entry revision comparison. No actual learner tracking or forecasting.

- [LabelLink Classroom v0.1.0](../releases/labellink-classroom/v0.1.0/README.md) Offline fictional classroom worksheet with explicit readonly field-label and hint relationships before and after authored changes; separate answer key and native static rule comparison. Five native tests, 81 relationship combinations and 162 additional multicontrol page witnesses. No arbitrary HTML input, actual data, network or conformance claim.

- [PaperIndex Classroom v0.1.0](../releases/paperindex-classroom/v0.1.0/README.md) Offline fictional authored bibliography topic index with explicitly assigned membership or omission, retained-separate title collision review and source-bound replay. Six native tests, 432 exact topic memberships and 112 rejected conflicting assignments, independently verified collision omission repair. No actual records, automated deduplication, model or network.

- [ConcordanceCards Studio v0.1.0](../releases/concordancecards-studio/v0.1.0/README.md) Fictional classroom lexical concordance worksheet: fixed authored passages and token queries, any versus all-with-multiplicity and contiguous phrase, exact ordinal positions, separate teacher key and source-pinned replay. Four native tests and 3,472 reference classifications, independent token-position and inert markup checks. No real corpus, semantic search, ranking, model or network.

- [CoverTiles Classroom Studio v0.1.0](../releases/covertiles-classroom/v0.1.0/README.md) Invented classroom finite color-tile set arithmetic: two authored sets, disjoint membership categories and blank/nonblank counts, coordinate witnesses and literal worksheet and answer replay. Four native tests, 1,296 independent finite-set checks and 576 additional exact cell witnesses. No document, redaction, image, actual data, security or network operation.

- [LogicCards Classroom v0.1.0](../releases/logiccards-classroom/v0.1.0/README.md) Offline fictional classroom Boolean expressions using A-D, AND/OR and parentheses, expanded conjunctions, full truth-table equivalence and separate learner/teacher packet with exact replay. Five native tests, 3,072 builder truth witnesses and 256 independent rows; exact pure parser fragments and rights verified. No actual licensing or policy decisions, operational security, actual records, model or network.

- [LuminanceCards Classroom v0.1.0](../releases/luminancecards-classroom/v0.1.0/README.md) Invented numeric sRGB classroom cards: exact raw channel mean, modeled relative luminance to twelve decimal places, comparison of displayed decimal relations, separate worksheet and key. Five native tests, 512 builder Decimal references and 729 separate high-precision checks across both transfer-threshold sides. Exact pure source fragments and original rights; no real image/rendering, compliance/contrast decision, actual records, optimization or network.

- [ParallelOrder Classroom v0.1.0](../releases/parallelorder-classroom/v0.1.0/README.md) Invented paired six text panels A–F with fixed IDs and authored order; distinguish moved rows from literal changed-cell text, separate learner worksheet and key. Five native tests, 6,912 builder cell comparisons and 1,152 move witnesses; 5,184 separate literal comparisons and 864 position references. Exact pure fragments and original rights; no actual translation/corpus/records, model, extraction, routing or network.

- [WordLayers Classroom v0.1.0](../releases/wordlayers-classroom/v0.1.0/README.md) Invented nested symbolic word layers and authored Boolean flags, all/shown literal text and whitespace word counts including ancestor flags, separate worksheet and answer key. Five native tests, 128 builder masks/256 views and 864 separately authored multilayer cases. Exact pure original fragments and rights, no actual document/HTML/parser, accessibility conformance or privacy/security mechanism, real records or network.

- [MultiplicityCards Classroom v0.1.0](../releases/multiplicitycards-classroom/v0.1.0/README.md) Invented A–D number-card sequence frequency, singleton/repeated kinds, repeated membership versus extra copies, separate literal worksheet/key. Five native tests, 5,461 builder toy sequences and 512 separate ordered/reverse counting references. Exact one-line pure arithmetic and original custom grant; no actual records, deduplication/removal, selection, data/policy enforcement, storage or network.

- [TitleMark Classroom v0.1.0](../releases/titlemark-classroom/v0.1.0/README.md) Fictional authored line-card title marker candidates, fallback positions and exact selected text, with separate literal worksheet and key. Five native tests, 512 builder cases and 6,561 independent lexical combinations. Exact pure original title function and upstream rights; no actual documents, parser, routing, model, rendering or network.

- [DistanceBand Classroom v0.1.0](../releases/distanceband-classroom/v0.1.0/README.md) Fictional authored dyadic number cards with center, radius and probe; exact endpoints, displacement, absolute distance and inside/boundary/outside classification, including zero radius; separate literal worksheet and key. Five native tests, 2,601 builder scaled integer references and 924 independent eighth-unit comparisons. Exact pure arithmetic expression and original rights; no real tolerance policy, test campaigns, model, actual data or optimization.

- [TokenPattern Classroom v0.1.0](../releases/tokenpattern-classroom/v0.1.0/README.md) Fictional bounded printable ASCII line cards, token shapes, exact span positions, fixed lexical word/prefix/line-marker omission reasons and counts; separate literal worksheet/key. Five native tests, 126 builder lexical scanner cases and 470 independent literal scanner witnesses. Exact pure original fragments and original rights; no actual documents, parser, model, training, routing, corpus or network.

- [OrdinalShapes Classroom v0.1.0](../releases/ordinalshapes-classroom/v0.1.0/README.md) Fictional ASCII digit/dot/hyphen cards, single/span/subindex/other classification, explicit increasing flag, component integer values, literal worksheet and answer key. Five native tests, 3,905 builder character checks and 304 independent notation witnesses. Exact three pure original assignments and rights; no actual annotation data, documents, models, corpus, parser or network.

- [EscapeCards Classroom v0.1.0](../releases/escapecards-classroom/v0.1.0/README.md) Fictional fixed ASCII punctuation and letter/number cards with literal character-prefix transformation, marked positions and exact length arithmetic; separate literal worksheet/key. Five native tests, 838 builder references and 6,859 independent three-character witnesses. Exact original pure clean function and rights; no actual rendering, document processing, actual data, model or security control.

- [TagSet Cards Classroom v0.1.0](../releases/tagsetcards-classroom/v0.1.0/README.md) Fictional restricted letter/digit/space/hyphen marks, pure normalization, invalid positions, duplicate canonical marks and explicit set intersections, differences and union; separate literal worksheet/key. Five native tests, 1,555 builder character scan/set references and 1,536 independent notation and paired list comparisons. Exact original pure functions and rights; no actual vault, notes, metadata, identity, models, ranking or real records.

- [KeyPath Cards Classroom v0.1.0](../releases/keypath-cards-classroom/v0.1.0/README.md) Fictional letter/digit/dot/hyphen marks, case-sensitive one-part versus two-part shape, explicit base and child position witnesses, duplicate and other marks, separate literal worksheet/key. Five native tests, 1,555 builder references and 4,096 independent notation and grouping comparisons. Exact original pure regex assignments and preserved rights; no actual translation, parser, model, corpus or real records.

- [Triplet Cards Classroom v0.1.0](../releases/triplet-cards-classroom/v0.1.0/README.md) Fictional A/B/0/1 paper-symbol rows with one blank per edge, overlapping three-position windows, explicit positions, distinct and repeated counts and total conservation; separate literal worksheet/key. Five native tests, 5,461 builder references and 49,167 independent symbolic window comparisons. Exact original pure expression and rights; no actual corpus, translation, model or real records.

- [Millionth Cards Classroom v0.1.0](../releases/millionth-cards-classroom/v0.1.0/README.md) Fictional bounded decimal strings ±12 with up to eight fractional digits, exact millionfold scale, integrality, signed floor and ceiling bounds on both scales, exact fraction above lower; separate literal worksheet/key. Five native tests, 1,600 builder references and 400 independent exact digit-to-fraction comparisons. Exact original pure arithmetic fragments and rights; no actual measurements, model, runtime or real records.

- [JsonLength Cards Classroom v0.1.0](../releases/jsonlength-cards-classroom/v0.1.0/README.md) Fictional fixed two-string objects with restricted Unicode symbols and escaped characters, exact raw character and UTF-8 counts, Unicode-preserving versus ASCII-escaped JSON lengths and structural overhead; separate literal worksheet/key. Five native tests, 1,221 builder cases and 12,321 independent serialization comparisons. Exact original pure serialization function and preserved rights; no actual records, model or assembly pipeline.

- [OffsetRatio Cards Classroom v0.1.0](../releases/offsetratio-cards-classroom/v0.1.0/README.md) Fictional dimensionless twentieth-fraction pairs, plain ratio versus identical positive offset, exact reduced fractions, signed difference and zero-denominator undefined; separate literal worksheet/key. Five native tests and all 441 independent exact fraction comparisons. Exact original pure arithmetic and preserved rights; no physical color, contrast, accessibility conformance, actual records or model.
