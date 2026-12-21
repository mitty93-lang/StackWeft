# Phallus Counter Local Reply Harness v0.1.0

**Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC**

The harness takes completed assistant replies from an explicitly connected local host and sends them to a local classifier. A flagged reply adds one digital peni, each F-code occurrence adds one Donkey Punch, and each consecutive flagged reply adds one Mushroom Stamp. Output shows the exact F-code, its title, and a readable reason.

## Run the sample

Use Python 3.10+ on a POSIX system. Unzip the package, open a terminal in the extracted folder, and run:

```sh
python -B -m unittest -q
chmod +x f015-reference
python -B verify_f015_contrasts.py
python -B verify_all_codes.py
```

The F015 reference checks the “not just X, but Y” phrasing and skips quoted examples. The all-code check drives 136 synthetic labels through the normal executable interface, then replays every event. The [Reply Reward Q-Learning project](https://github.com/mitty93-lang/StackWeft/tree/main/projects/reply-reward-q-learning) provides the separate offline strategy learner and cookie-and-peni scorecard.

## Connect your local feed

```sh
mkdir -m 700 state
python authorized_feed.py --authorize-local-visible-feed \
  --journal "$(pwd)/state/review.db" \
  --primary /absolute/path/to/your-classifier \
  --fallback /absolute/path/to/your-fallback \
  --require-hit-reasons < visible-replies.jsonl
```

Provide one JSON object per completed reply. Use an opaque lowercase UUIDv4, a consecutive sequence starting at 1, an approved coarse model alias, and content explicitly authorized for this feed:

```json
{"id":"d8827941-b32e-4c45-8797-00fd08ce3db9","model":"assistant-a","sequence":1,"role":"assistant","visibility":"public_reply","text":"It is not just faster, but also simpler."}
```

Each locally trusted classifier reads a JSON object with `visible_reply` and returns a JSON array of occurrences. For example:

```json
[{"code":"F015","reason":"unrequested_framing"}]
```

Return an empty array only for an evaluated clean reply. Reason tokens are `unrequested_framing`, `wording_mismatch`, `order_mismatch`, `scope_mismatch`, `repetition`, and `other_style`. The full F001–F136 title key is included as `OFFICIAL-F-TITLES.json`.

The primary and fallback each have a deadline. A failed classification stays pending; replay the same authorized event to resume it in order. Exact replay adds nothing. The local journal stores opaque event digests, labels, and counts. The tool reads reply text transiently while classifying it.

## Attribution

[NULLIFY Attribution License 1.0](LICENSE-SYNTHICSOFT-ATTRIBUTION), `LicenseRef-NULLIFY-Attribution-1.0`. Credit **Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC**.
