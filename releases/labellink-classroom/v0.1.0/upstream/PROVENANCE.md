# Published benchmark

The W3C WAI [Before and After Demonstration](https://www.w3.org/WAI/demos/bad/) is a published educational site with an intentionally inaccessible version and an accessibility retrofit. These are the original WAI files, not generated training examples. No page files are redistributed in the ZIP. Local microcases in the unit suite exercise specific standards rules. This is a deterministic rules tool with no trained weights.

W3C Education and Outreach Working Group, Before and After Demonstration, revision February 20, 2012. W3C copyright/licensing applies to the externally downloaded HTML. Original AnchorAccess code and docs: MIT; Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

```sh
curl -fL https://www.w3.org/WAI/demos/bad/before/survey.html -o before.html
curl -fL https://www.w3.org/WAI/demos/bad/after/survey.html -o after.html
python replay_w3c.py before.html after.html
```

The replay checks both exact source digests and every expected count. On this exact pair, the before page has 24 missing image alt attributes, 13 missing input-name candidates, and 4 missing link-name candidates. The after page has none of these findings, and the gate treats reversal as a regression. This does not generalize to every accessibility barrier in the W3C demo.
