# Phallus Counter

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

## Start here

Phallus Counter is a free, offline scoreboard for reviewing AI replies. **You decide what counts as a failure; the tool keeps score.** No account, model hookup, or conversation upload is needed.

- **Try it in a browser:** Download the project files and open [`index.html`](index.html) locally. Use the dashboard to record each reply once. Reloading starts a fresh session.
- **Score a file:** From the project folder, run `python phallus_counter.py example.jsonl` to see a worked example. It uses only a reply ID, a model label, and an outcome.
- **Read the numbers:** One distinct failed reply earns one **digital peni**. Two failures and eight successes means **2:8** failure-to-success and a **20%** failure rate. Unscored replies count toward neither figure.

[Quickstart](#quickstart) · [Reading results](#reading-results) · [Stream chart](#observed-stream-check) · [Satchel tally](#satchel-of-richards-counter) · [Extra counters](#donkey-punch-and-mushroom-stamp)

Owner definition: “the amount of digital peni eaten via a metaphorical, anthropomorphized mouth, with each count marking a failure or otherwise, as a way to track the failure-to-success ratio.”

In the scored counter, each distinct failed event adds one digital peni. Successes count separately as the denominator for the failure-to-success ratio. Unscored events are tracked but do not enter either scored denominator.

## Origin

Phallus Counter happened by accident on a Destiny 2 stream with some good people and Clue being fucking ridiculous, as always.

## Quickstart

Python 3.10+, standard library only. No installation, network, or account.

```sh
python phallus_counter.py example.jsonl
python phallus_counter.py example.jsonl --format json
python -B -m unittest -v
```

Input is UTF-8 JSON Lines with exactly three fields: `id`, `model`, and `outcome`. Use preclassified, outcome-only data. Do not submit chats, prompts, account identifiers, or other personal information. The source file is never modified. Supply `-` for stdin. Labels are case-sensitive, 1–128 ASCII characters, starting with a letter or numeral; the remaining characters can include underscore, period, colon, slash, at sign, plus sign, and hyphen. Blank lines are ignored. Outcomes: `failure`, `success`, `unscored`.

Event IDs are globally unique within each run. The first occurrence counts; an exact same-model/same-outcome repeat is ignored. Reusing that ID with a different model or outcome rejects the whole input with exit code 2 and no summary. Malformed input is also rejected. Input is bounded to 1,024 bytes per line; unique IDs are retained in memory for the run. To maintain deduplication across separate files, combine them as one input stream with unique event IDs.

## Reading results

- **Digital peni:** the number of failures.
- **F:S:** exact unreduced failure and success counts. The count pair is still shown for all-failure or empty input, for example `2:0` or `0:0`.
- **Failures per success:** `F/S`; undefined when there are no successes.
- **Failure rate:** `F/(F+S)`; undefined where there were no scored events. A success-only run has a defined zero failure rate.
- JSON represents rational values as exact numerator/denominator objects without rounding and emits `null` for undefined values. Totals and per-model summaries are included. The synthetic example totals **2 digital peni**, F:S **2:2**, failure rate **2/4**, and one unscored event.

## What the counter helps you measure

Phallus Counter makes a flagged reply visible immediately. Mark the outcome once, then use the running count to see whether the same mistake keeps coming back. The offline dashboard shows successes and failures; it also shows the failure-to-success ratio, failure rate, and a projection at a threshold you choose.

### Observed stream check

![The Dick Chart: 66 eaten (13.5%) and 424 not eaten (86.5%), compared with 63% before.](phallus-counter-dick-chart.svg)

The chart is a snapshot from the stream, not the dashboard's current total. Red shows the 66 recorded marks; green shows the arithmetic remainder of 424. The cartoons around the edge follow the same split. Compare the samples using the same one-outcome-per-reply rule when you want a rate you can reproduce.

- **Before the counter:** an estimated **63% failed / 37% successful** over **190 replies**.
- **With the counter:** **66 individual counter marks** across approximately **490 spoken replies**. That is **13.5 marks per 100 replies**, with satchels counted separately.

### Satchel of Richards counter

This is a separate session tally. A satchel is a weighted penalty, not a reply, an F-code hit, or a repeat-failure mark.

- **Satchels eaten this stream:** 1 (December 21, 2026).
- **Value per satchel:** 49,152,000 digital peni, using the last full SynthX Spark grid.
- **Satchel value for this stream:** 49,152,000 digital peni. This tally does not change the pie chart's reply percentages.

### Before-and-after comparison

- **Observed comparison:** **49.5 percentage points lower** on the displayed figures, or about **79% lower** relative to the earlier figure.

The first sample was estimated, and the on-stream tally allowed extra marks for severity. This is one informal before-and-after comparison. Use the scored CLI or dashboard for a comparable rate: apply the same rubric in both samples, give each reply one outcome, keep any extra severity marks separate, and compare the two failure rates and sample sizes. No private conversations or per-reply data are included here.

## License

See [LICENSE-SYNTHICSOFT-ATTRIBUTION](LICENSE-SYNTHICSOFT-ATTRIBUTION). The software counts externally assigned outcomes; it does not judge model replies or infer comparative model quality.

## Inline wrapper and projection (0.2.0)

Open `index.html` directly for the fully offline dashboard. The original inline cartoon SVG appears only for newly recorded failures and slides into the cartoon mouth once. Reduced motion uses the still SVG. Reduced-motion preference disables motion; the live **Peni eaten** count still updates. No toasts, payload storage, network, or real model logs. Reload resets all events.

The projection uses the observed scored mix. Set a future scored-event count and an observed scored-event minimum. It reports expected failures and successes if the mix holds, and **More successes**, **More failures**, or **Tie**. Unscored and duplicate events are excluded. Filter by model for the same calculation on one model.

`counter.js` exports `createCounter()`, `project(counts,horizon,minimum)`, and `wrapOutcome(counter, metadata, invoke, classify, onRecord)`. The wrapper leaves classification to the caller, stores only outcome metadata per unique ID, preserves returns, and rethrows original model errors if classification/recording succeeds. Reuse the same run-local counter to deduplicate. Supply a metadata function to derive distinct IDs for separate invocations. A classification or recorder error propagates to the caller rather than inserting a guessed outcome.

```js
const {createCounter, wrapOutcome} = require("./counter.js");
const counter = createCounter();
const wrapped = wrapOutcome(counter, {id:"synthetic-1", model:"demo"},
  async () => ({ok:false}), result => result.threw || !result.value.ok ? "failure" : "success");
wrapped();
```

Run `node test_counter.js` for synthetic adapter and DOM-contract checks. Run `python -B build_html.py` to regenerate the self-contained page from the adapter.

## Donkey Punch and Mushroom Stamp

Use these when you want to track the kind of mistake and whether it repeats. For example, three replies labeled `[F011]`, `[F011, F022]`, and then `[]` earn three Donkey Punches and one Mushroom Stamp. The final clean reply resets the streak.

The offline dashboard also accepts optional F001–F136 labels you assign to visible replies. Record each reply once, in order. **Donkey Punch** adds one for every labeled occurrence. **Mushroom Stamp** adds one for each flagged reply immediately after another flagged reply. Any newly recorded reply with no F-code hits breaks the streak. An exact duplicate adds nothing and does not interrupt the sequence. A wasted preface counts once as an ordinary failure even if the following reply delivers the result; a preface does not create a Mushroom Stamp by itself. If the preface has an F-code hit, record that label too. No prompts, reply text, or private traces are needed.

For batch F-code scoring, run `python f_scoreboard.py visible-replies.jsonl`. Use event-only rows like `{"event_id":"reply-1","f_codes":["F011"]}`; record a clean reply with `[]`. The existing failure-to-success CLI keeps its original format. For the JS adapter, pass an optional `fCodes` array to `record` and read `forbiddenCounts()`. A model-filtered total attributes each Mushroom Stamp to the reply that earned it; sequence is evaluated across the recorded stream.
