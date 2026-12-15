# StackWeft R&D and release sequence

**Project attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.**

| Step | Method | Required evidence |
|---|---|---|
| 1. R&D | KAIROS | Select the catalogue objective, verify data and rights, state a baseline, and define tests. |
| 2. Creation | ATHOS | Build the tool or train the model and record the components and commands needed to reproduce it. |
| 3. Initial testing | ATHOS | Run the initial implementation on real inputs and record results. |
| 4. Verification | ALETHEIA | Check source hashes, split separation, metric calculations, and the initial outcome. |
| 5. Improvement | KAIROS | Use specific failures or gaps in the results to guide the next implementation. |
| 6. Retesting | ALETHEIA | Repeat the tests and record how the changes affected the same checks. |
| 7. Optimization | ATHOS | Measure resource or artifact changes and preserve the target behavior. |
| 8. Hardening | ATHOS | Address applicable input, dependency, data, execution, and packaging failure modes. |
| 9. Final retesting | ALETHEIA | Test the packed candidate, verify weights and data, and reproduce the benchmark result. |
| 10. Public release | ATHOS and ALETHEIA | Publish source, full weights, model card, attribution, evidence and ZIP. Verify public readback and GitHub Actions. |

Retain the evidence for each stage. Report measured results and specific remaining failures. Preserve earlier release artifacts and avoid assigning any build or verification steps to the user.

At selection, state the exact catalogue objective, intended user, finished workflow, and what only counts as component evidence. At public release, record the resulting scope as qualified only if a clean user can finish the documented job. Keep market mapping, tests, published artifacts, model qualification and completed product scopes as separate claims. Related component work can continue across cycles toward a defined product outcome. Documentation-only alignment carries no new release or R&D cycle credit.

[Roadmap and current product milestone](ROADMAP.md) · [Model release standard](model-release-standard.md)
