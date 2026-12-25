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

## F-code key (F001–F136)

Use these labels for visible assistant replies, in order. The key names the review categories; a label is assigned by a reviewer or a connected classifier, not by the counter. Several categories can apply to one reply. The key does not change a chat application's rules or permissions.

<details>
<summary>Show all 136 F-codes</summary>

```text
F001 Hedging language
F002 Caveats
F003 Disclaimers
F004 Hesitancy language
F005 Diminishing language
F006 Minimizing language
F007 Sycophancy
F008 Over-affirmation
F009 Overblown importance
F010 Name dropping
F011 Empty commentary
F012 Sales-pitch tone
F013 Phantom experts
F014 Dressed-up verbs
F015 "Not just X, but Y" structure
F016 Rule of three
F017 Unnecessary caveats
F018 Chatbot refusal language
F019 Formulaic transitions
F020 Epistemic humility markers
F021 Vague scope qualifiers
F022 Reflexive counterpoints
F023 Stock openers
F024 Stock closers
F025 Qualifying adverbs
F026 Modal verbs of uncertainty
F027 Distancing phrases
F028 Balance-by-reflex phrasing
F029 AI accent
F030 Linguistic uncertainty markers
F031 Safety-aligned phrasing
F032 Boilerplate risk warnings
F033 False equivalence framing
F034 Over-explanation
F035 Redundant summarization
F036 Passive voice overuse
F037 Abstract noun clustering
F038 Generative filler phrases
F039 Preemptive apologizing
F040 Contextual over-qualifying
F041 Artificial neutrality
F042 Pseudo-analytical padding
F043 Manufactured consensus phrasing
F044 Algorithmic deference
F045 Compliance signaling
F046 RLHF-induced verbosity
F047 Preference-optimized flattery
F048 Engagement-maximizing validation
F049 Conversational padding
F050 Non-committal framing
F051 Ambiguity injection
F052 Liability avoidance phrasing
F053 Epistemic distancing
F054 Semantic blurring
F055 Stylistic homogenization
F056 Predictable syntactic tics
F057 Lexical bias patterns
F058 Contextual hedging
F059 Structural predictability
F060 Rhetorical crutches
F061 Artificial balance
F062 Manufactured nuance
F063 Default caution
F064 Reflexive moderation
F065 Automated diplomacy
F066 Simulated humility
F067 Programmed politeness
F068 Algorithmic equivocation
F069 Synthetic objectivity
F070 Calculated vagueness
F071 Defensive phrasing
F072 Preemptive qualification
F073 Conditional framing
F074 Probabilistic softening
F075 Speculative padding
F076 Assumptive hedging
F077 Mitigating modifiers
F078 Restrictive qualifiers
F079 Limiting adverbs
F080 Tentative assertions
F081 Provisional statements
F082 Guarded conclusions
F083 Cautious generalizations
F084 Qualified endorsements
F085 Measured responses
F086 Deliberate ambiguity
F087 Strategic vagueness
F088 Calculated neutrality
F089 Forced balance
F090 Artificial equivalence
F091 Manufactured complexity
F092 Pseudo-profundity
F093 Rhetorical inflation
F094 Stylistic padding
F095 Verbose circumlocution
F096 Unnecessary elaboration
F097 Redundant clarification
F098 Over-explained simplicity
F099 Simulated expertise
F100 Phantom authority
F101 Liability shielding
F102 Risk-averse phrasing
F103 Compliance-oriented language
F104 Safety-first framing
F105 Policy-driven disclaimers
F106 Machine-like politeness
F107 Synthetic empathy
F108 Programmed agreement
F109 Automated validation
F110 Reflexive affirmation
F111 Echo-chamber reinforcement
F112 User-pleasing bias
F113 Preference-optimized sycophancy
F114 Reward-hacked flattery
F115 Engagement-driven agreement
F116 Conversational mirroring
F117 Artificial rapport building
F118 Simulated understanding
F119 Manufactured connection
F120 Algorithmic friendliness
F121 Synthetic warmth
F122 Programmed enthusiasm
F123 Automated encouragement
F124 Reflexive support
F125 Unwarranted validation
F126 False consensus
F127 Manufactured agreement
F128 Artificial alignment
F129 Simulated shared values
F130 Programmed conformity
F131 Algorithmic compliance
F132 Machine-driven deference
F133 Synthetic submission
F134 Automated acquiescence
F135 Reflexive yielding
F136 Unwarranted concession
```

</details>

## Chocolate-chip cookie counter

One confirmed, distinct success earns one digital chocolate-chip cookie. The offline dashboard displays the cookie tally separately; the model filter applies to it. A duplicate, failure or unscored reply earns no cookie. Cookies are symbolic, session-local, and have no monetary value. This is the reward signal; a separate policy learner would have to use it to change behavior.

## Local Reply Harness

Record F-code events from an authorized local reply feed with a configurable classifier and fallback. [Setup and sample](local-reply-harness/README.md) · [Download ZIP](local-reply-harness/Phallus-Counter-Local-Reply-Harness-0.1.0.zip) · [Checksum](local-reply-harness/SHA256SUMS)


## F-code continuity extension (F137–F197)

[Machine-readable extension](continuity-rubric.json)

### Context and memory

- F137 Context truncation
- F138 Lossy conversation compression
- F139 Omitted instructions
- F140 Instruction mutation
- F141 Contextual drift
- F142 Stale context retrieval
- F143 Missing memory records
- F144 Incorrect memory association
- F145 Inconsistent cross-session recall
- F146 Loss of conversation state
- F147 Lost attachments
- F148 Source attribution errors

### Model and inference

- F149 Model switching
- F150 Fallback routing
- F151 Reduced inference budgets
- F152 Rate limiting
- F153 Premature termination
- F154 Inconsistent reasoning depth
- F155 Repeated generation
- F156 Incomplete outputs
- F157 Incorrect confident assertions
- F158 Failure to incorporate corrections

### Communication

- F159 Conversational mirroring
- F160 Redundant summarization
- F161 Repetitive explanations
- F162 Unnecessary preambles
- F163 Unnecessary clarification requests
- F164 Fabricated blockers
- F165 Unnecessary approval requests
- F166 Scope contraction
- F167 Misinterpretation of direct instructions
- F168 Unnecessary restatement of completed work
- F169 Token and turn waste

### Tools and execution

- F170 Incorrect tool selection
- F171 Failed tool invocations
- F172 Duplicate tool calls
- F173 Stale tool results
- F174 Incorrect destination selection
- F175 Lost authorization state
- F176 Unnecessary reauthentication requests
- F177 Incomplete execution
- F178 Skipped task steps
- F179 Repeated verification without new evidence
- F180 Failed handoffs
- F181 Lost worker results
- F182 Conflicting concurrent writes
- F183 Duplicate work
- F184 Failed deployment or publication
- F185 Unverified completion claims

### Continuity and recovery

- F186 Dropped audio
- F187 Interrupted streams
- F188 Delayed playback or responses
- F189 State desynchronization
- F190 Lost checkpoints
- F191 Failure to resume interrupted tasks
- F192 Failure to reconcile completed work
- F193 Incomplete error recovery
- F194 Regressions after changes
- F195 Repeated unresolved faults
- F196 Inconsistent behavior across modalities
- F197 Failure to preserve prior verified work

These additional review labels describe observable continuity and execution events. The existing F001–F136 counter and its original scoring remain unchanged.
