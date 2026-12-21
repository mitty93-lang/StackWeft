# Reply Reward Q-Learning v0.3.0

**Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC**

Give a local reply harness a way to learn which response strategy to choose from explicit outcomes. A success earns a digital chocolate-chip cookie (+1); a failure stays a digital peni eaten (−1), as in the [Phallus Counter](https://github.com/mitty93-lang/StackWeft/tree/projects/phallus-counter/projects/phallus-counter). Both outcomes stay visible. Those rewards update the policy's scores. The next choice uses the updated scores.

## Try it in a minute

Use Python 3.10+ and unpack [Reply-Reward-Q-Learning-0.3.0.zip](Reply-Reward-Q-Learning-0.3.0.zip). There are no third-party Python dependencies, network calls, or accounts.

```sh
python demo.py
python -B -m unittest -v
```

The demo creates a temporary database. Watch the first penalty move the policy away from a direct answer in a learning scenario; then watch cookies raise the score of a worked example. The final scorecard shows cookies, penalties, and which strategy it would choose next.

## Connect a harness

1. Map the request to an allowlisted state: `quick_fact`, `learning`, or `procedure`.
2. Request a strategy. Supply `--allow` to restrict which strategies the host permits for that turn.
3. After the host confirms the outcome, send one feedback record. Keep the same random opaque identifier if you retry delivery.
4. Request a strategy for the next turn. The SQLite database preserves the learned scores when the process restarts.

```sh
python reward_policy.py --db policy.sqlite choose learning
python reward_policy.py --db policy.sqlite learn < feedback.jsonl
python reward_policy.py --db policy.sqlite choose learning --allow direct example
```

A feedback file contains one JSON object per line. This example marks an explanation by example as a success:

```json
{"id":"00000000000000000000000000000001","state":"learning","action":"example","outcome":"success","next_state":null,"terminal":true}
```

Use a different random ID for each real outcome. Set `terminal` to false and give `next_state` for a continuing interaction. Unscored replies stay outside training. The same feedback record is safe to resend; a reused ID with different data is rejected. Keep the local database in a directory that only the operator can access.

## Wire the local reply harness into the learner

The ZIP includes the exact Local Reply Harness v0.1.0 ZIP. Extract it into a separate folder. The bridge runs on POSIX and reads the harness's private SQLite journal without modifying it. Store the learner database in an owner-only directory (for example, `mkdir -m 700 state`).

For each completed reply, the host supplies the strategy it actually used along with the harness's original opaque event ID and sequence. A scored F-code hit becomes a penalty. A scored clean reply earns a cookie once the host confirms success. Pending replies earn neither. Replaying a strategy receipt cannot award another cookie or penalty.

Example `strategy-receipts.jsonl` row:

```json
{"reply_id":"d8827941-b32e-4c45-8797-00fd08ce3db9","sequence":1,"state":"learning","action":"example","confirm_success":true}
```

```sh
python feedback_bridge.py --journal state/review.db --policy state/policy.sqlite --scorecard scorecard.html < strategy-receipts.jsonl
python reward_policy.py --db state/policy.sqlite choose learning
```

Run the full local check using the unzip location as the argument:

```sh
python verify_bridge.py ./local-reply-harness
```

It sends a raw synthetic reply through the native harness, transfers the penalty to the Q database, and checks that the next strategy changes. It then checks positive feedback, duplicate handling, the waiting state, and the generated scorecard.

## Open the cookie-and-peni scorecard

```sh
python reward_policy.py --db policy.sqlite learn --scorecard scorecard.html < feedback.jsonl
python reward_policy.py --db policy.sqlite score --html scorecard.html
```

Open `scorecard.html` locally. It shows little chocolate-chip cookies, digital peni eaten, every strategy’s current Q-value and the next preferred action for each state. The scorecard is generated from the same saved database that chooses the strategies, so replaying a feedback record changes neither the counts nor the choices. The generated HTML is a snapshot; regenerate it whenever you want a new view. It contains no IDs, chat text, scripts, or remote assets.

## What the policy learns

The policy scores three reply strategies: `direct`, `example`, and `steps`. It applies tabular Q-learning: `Q ← Q + α × (reward + γ × max(next Q) − Q)`. The learning rate α is 0.25 and discount γ is 0.50. A terminal reply has no next-state value. The default choice takes the best allowed strategy. Optional `--epsilon` enables exploration among the actions the host permits.

The program learns strategy selection from supplied outcomes. It does not judge reply contents, attach itself to a chat, change any underlying model weights, or override host permissions. The database stores allowlisted labels, opaque feedback IDs, and learned values. Do not send chat text, prompts, scores from private tools, or credentials.

## Verification

Five automated tests cover positive and negative rewards, the nonterminal update against a hand calculation, duplicate and conflicting feedback, malformed inputs, allowed actions, and persistence through the native CLI. In 600 synthetic selections across three fixed scenarios, the learned policy chose the scripted best action 600 times versus 200 for the initial policy. This verifies the implementation against a known target; it does not measure quality on real conversations.

## License

First-party code is released under [NULLIFY Attribution License 1.0](LICENSE-SYNTHICSOFT-ATTRIBUTION), `LicenseRef-NULLIFY-Attribution-1.0`. Credit: **Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC**.

## Historical reference and attribution

[Jarvis2](https://github.com/abtzpro/Jarvis2/tree/6ed85591af68c4ad8d074c3804395818b242a58e), created by **Adam Rivers and Hello Security LLC**, is an earlier reinforcement-learning project. Its DQN example trains on a Gym task; its [original license](https://github.com/abtzpro/Jarvis2/blob/6ed85591af68c4ad8d074c3804395818b242a58e/LICENSE) limits permitted use. This package credits the earlier work and ships independently written tabular Q-learning code for reply strategy selection. No Jarvis2 source or dependencies are bundled.
