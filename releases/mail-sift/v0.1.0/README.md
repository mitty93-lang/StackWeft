# MailSift v0.1.0

MailSift labels precomputed email feature rows for spam review. It gives researchers and mail-system maintainers an inspectable baseline on UCI's historical Spambase benchmark. The public package includes complete weights, dependency-free inference and a reproduction script.

## Quick start

Extract the ZIP and run Python 3.10+:

```sh
python inference.py verified-run/example.json
```

The program prints a JSON object with `spam_score` and `review_as_spam`. See [model card](MODEL-CARD.md) for the feature contract, benchmark, training and reproduction commands. The input is a 57-element JSON array of precomputed features, not raw mail.

**Project attribution:** Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
