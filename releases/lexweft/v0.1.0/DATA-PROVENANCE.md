# LexWeft data provenance

Corpus: CPython v3.13.11 FAQ and Tutorial, [source commit
627894459a84be3488a1789919679c997056a03c](https://github.com/python/cpython/tree/627894459a84be3488a1789919679c997056a03c/Doc).
See the [included upstream PSF license and historical notices](data/PSF-LICENSE)
and the [CPython license documentation](https://docs.python.org/3/license.html).
Documentation copyright notices and terms are preserved. Project code/model:
MIT; the documentation corpus remains under its upstream terms.

The 18 `data/upstream/*.gz` files expand to unmodified source-document bytes.
`data/upstream/pins.json` binds each file to its plain-text SHA-256. For training,
usable prose is normalized into tutorial paragraph groups and source FAQ
question/answer pairs. For evaluation, actual FAQ headings are treated as query
strings, while the indexed passage is the corresponding answer body with its
question heading omitted. RST comments are removed and consecutive whitespace is
collapsed. Only sections with a question-mark heading and at least eight
filtered answer tokens are eligible. Text fields are limited to 15,000
characters; source line links point to the immutable original headings.
No generated or provider-returned examples were used in training or scoring.

Validation excludes two FAQ files from training (general, design). Held-out
evaluation excludes two different FAQ files from both training and selection
(library, programming). Topic or terminology overlap across these documentation
sections is possible; these scores do not represent an entirely new domain.
