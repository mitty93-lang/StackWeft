# Reusable original data

Brodley, Carla (2014). AAAI 2014 Accepted Papers. UCI Machine Learning Repository. [DOI 10.24432/C5S31F](https://doi.org/10.24432/C5S31F). [Source card](https://archive.ics.uci.edu/dataset/307/aaai+2014+accepted+papers) records [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The source archive is not bundled. The demonstration records contain only real paper titles and author-selected subject tags; the fitted model does not redistribute abstracts, author strings, or manually supplied specific-keyword fields.

- Exact source: https://archive.ics.uci.edu/static/public/307/aaai+2014+accepted+papers.zip
- Archive SHA-256: `7410ed35e85b092dd7eed549f3f63bb19959f7bf0449c4d6cc7fdc693517083b`
- The source archive CSV contains 398 parsed data records, versus 399 on the source card; the runner reports the measured input count.
- Date-independent deterministic title-group hashing separates 60/20/20 expected fit/development/holdout groups. Normalized duplicate-title groups are excluded entirely. This is a same-conference evaluation, not a test that separates author identities or measures transfer to another year.
- The fitting routine derives category signatures only from title and abstract words. Author-selected broad groups are targets; more specific author supplied keywords and topics are excluded from input. Model fit considers categories supported by at least 10 fit examples. Complete unsupported categories and individual unsupported tags are not scored; the counts are published.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
