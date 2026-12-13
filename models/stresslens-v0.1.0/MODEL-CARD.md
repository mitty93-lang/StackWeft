# StressLens · English primary stress · v0.1.0

**Task.** Given a North American English ARPABET sound sequence, choose which of two to five vowel nuclei carries primary lexical stress. The CLI also provides a short reference-backed practice set with explanations. This is a narrow tutoring task, not a pronunciation grader or a conversation tutor.

**Model.** The model learns 3,309 smoothed log-odds features for vowel identity, location, neighboring sounds and local phonetic context. It scores each candidate vowel and ranks them. Stress digits are removed from every input before feature extraction. Ordinary sounds contain information such as vowel reduction; the estimate is not possible from spelling alone with this tool. Score shares indicate relative ranking, not calibrated probabilities. Full weights: [verified-run/weights.json](../../releases/stresslens/v0.1.0/verified-run/weights.json).

| Evaluation on 11,995 held-out sequences | Correct | Accuracy |
| --- | ---: | ---: |
| Primary stress, StressLens top one | 9,993 | 83.31% |
| Train-only majority position per syllable count | 8,233 | 68.64% |
| StressLens top two (coverage reference, not a single answer) | 11,819 | 98.53% |

CMUdict data was curated by Carnegie Mellon University and its volunteers. We merge identical unstressed sequences, remove sequences with incompatible stress labels, and reserve hashed spelling groups formed with conservative suffix rules and merged aliases. Training: 60,698 eligible examples; development: 11,989; holdout: 11,995 in 10,222 groups, with no group or identical sequence shared across splits. These are approximate spelling families, not a validated linguistic taxonomy. Development alone selected the feature weight mixture. See [verified-run/evaluation.json](../../releases/stresslens/v0.1.0/verified-run/evaluation.json) for exact results. The dictionary and task do not test accent, live speech, or dialects outside the source.

**Capability reference.** OpenAI's [Praktika language-learning tutor case](https://openai.com/index/praktika/) documents voice conversations and personalized tutoring using GPT-5.2. StressLens offers a fixed single-word stress drill with dictionary-backed feedback. The measured comparison above is only against the local position baseline.

**Reproduce.** Run `python train.py ./replay`. It fetches the exact pinned dictionary revision and checks its SHA-256 before training. Credit and redistribution terms: [PROVENANCE.md](../../releases/stresslens/v0.1.0/PROVENANCE.md).

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original code MIT; dictionary excerpts and derived weights retain the CMUdict notice.
