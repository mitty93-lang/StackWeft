# StackWeft model release requirements

Project attribution: **Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC**.

Every model release adds a distinct README subsection and a model card. Generate measured metrics from actual evaluation receipts and link to immutable weights, runnable source, license, dataset provenance, full package and SHA-256. Include the creator line in README, cards, model metadata, source notices, release receipts and downloadable packages. Preserve historical artifacts. Use hashes and provenance to let recipients check integrity and origin; attribution does not restrict copying or analysis under the license.

Publish complete loadable weights with configuration, tokenization or encoding files, and working inference code. Verify that the public artifact loads and runs on a documented environment. Use real, openly licensed data for new work. Preserve baseline splits and distinguish model experiments from recommended releases.

Frontier model development is a project objective. Select a capability, benchmark it against relevant contemporary public baselines on equivalent tasks, document compute and data, and report observed performance. Describe a model as frontier-quality only when independent reproducible results support that label in the named capability. Publish complete models whose licensing and redistribution terms permit it.

## Reader-first documentation for every release

Every tool, catalogue, dataset, model and project release starts with a short **About** section in its package README or release page. Give each model a standalone card that makes sense without reading the research notes.

- **About.** Explain the problem, what the release does, who it serves, where it fits in the market, and one or two practical uses. Explain what publishing the actual artifacts makes possible, such as inspecting the method, reproducing the result, running it independently, or adapting it under the applicable license. State what is included and what users need to obtain separately.
- **Quick start.** Link the immutable download or source. Give supported environments and prerequisites, a tested first command or workflow, an example input, and the expected result. State how to interpret that result.
- **Reference.** Match the depth to the release. Document supported inputs and outputs, options, complete setup where needed, examples, common errors, test evidence, and where the results apply. For models, explain the data and its terms, the benchmark and baseline, errors that matter for realistic use, and how to load the complete weights or reproduce the evaluation. Keep technical detail below the overview rather than replacing it.
- **Publication check.** Verify links, the example and the output from the public package. Keep attribution and artifact licenses visible. Do not rewrite older versioned artifacts to update their presentation.
