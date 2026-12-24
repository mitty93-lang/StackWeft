# Source and use

Kahraman, H., Colak, I., and Sagiroglu, S. (2009). User Knowledge Modeling. UCI Machine Learning Repository. [DOI 10.24432/C5231X](https://doi.org/10.24432/C5231X), [archive card](https://archive.ics.uci.edu/dataset/257/user+knowledge+modeling). Licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Exact source: https://archive.ics.uci.edu/static/public/257/user%2Bknowledge%2Bmodeling.zip

Archive SHA-256: `26c0181d7f519582372ef5c09c533f809cdfb872bb0ad89f3f80cbcc1aecb2a7`. Train from the published workbook's `Training_Data` and `Test_Data` sheets, using `xlrd==2.0.1` to read the original `.xls`. The original data describe study behavior and performance on educational materials about DC electrical machines. Their reported goal exam score (PEG) is our measured target, while workbook-generated knowledge labels (UNS) are excluded. We use only scaled study times and repetition for goal/related material (STG, SCG, STR) and related-material exam performance (LPR) as inputs. We do not assert that input fields were available before the goal exam in every record or that any association is causal.

The package includes 20 reformatted numeric rows from the public workbook as demonstration data, organized into two example groups of 10. Those example cohorts are display groupings, not published class rosters or natural study sections. No names, personal IDs or original workbook are shipped. The repackaged measured rows and learned weights retain original CC BY 4.0 attribution. The reader's own later outcome file is joined only at the cohort level and the minimum group size is a release rule, not proof of anonymity.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
