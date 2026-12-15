# Corpus and exact training replay

Larson, Stefan, and colleagues (2019), [An Evaluation Dataset for Intent Classification and Out-of-Scope Prediction](https://aclanthology.org/D19-1131/), CLINC. Human crowdworkers supplied utterances. Use the [original source](https://github.com/clinc/oos-eval) and [CC BY 3.0 license](https://creativecommons.org/licenses/by/3.0/). Four published held-out examples and the learned vocabulary derive from that corpus; the original software is MIT. Original dataset license text is included as LICENSE-CLINC. Full corpus is fetched separately.

    curl -fL https://raw.githubusercontent.com/clinc/oos-eval/828f8093932c8fe6ca7936c3d2e52903b1c523de/data/data_full.json -o data_full.json
    python deskphrase.py train data_full.json replay
    diff -r verified-run replay

Corpus SHA-256: 36923c3705a59e08fe9c3883d8bc2dd966ef93e22cb78ac41171782a698d56e0. Upstream license SHA-256: e6bc9e9c474700b708f568bac9e5a8a9bcb2b1dad53442f5ba449fcb848b8e76. Negative neighboring intents: alarm, cancel, reminder, timezone, calendar and smart_home, plus dedicated CLINC OOS records. Runtime grammar does not change the fitted weights.
