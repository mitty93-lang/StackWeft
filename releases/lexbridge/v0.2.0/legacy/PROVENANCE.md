# LexBridge provenance and replay

The English source is [mozilla-l10n/firefox-l10n-source](https://github.com/mozilla-l10n/firefox-l10n-source/tree/a5f12639758c21705cce5a3291f7861703bb42f2). The German localization is [mozilla-l10n/firefox-l10n](https://github.com/mozilla-l10n/firefox-l10n/tree/3b8b172d86378ccef7c2748a4b7bc24859a0f7c1/de). Mozilla contributors own the source strings and German translations. The original [Mozilla Public License 2.0](https://www.mozilla.org/MPL/2.0/) covers the Fluent files and their extracted translations. Their complete corresponding original .ftl files, original headers and per-file source URLs/hashes are inside `firefox-string-sources.zip`. The original learning/review code is MIT; the Mozilla corpus is not relicensed.

```sh
python fetch_corpus.py reconstructed-source.zip
python lexbridge.py train reconstructed-source.zip replay
diff -r verified-run replay
```

The source values are genuinely authored UI strings, not synthetic training data. The source archive lists the exact modules used for fit, development and holdout. Case and punctuation are normalized only to match references; original spelling and punctuation are preserved for export. The source and locale commits are independently pinned, so only keys present in both are accepted. Their alignments are not asserted to be the latest deployed UI.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
