# LessonWeave v0.1.0

LessonWeave helps educators review which parts of a lesson may need more practice. Give it anonymous formative measurements grouped by class or teaching cohort. It shows group averages, a reference from the training data, and a lesson prompt to review. Choose the path yourself, then bring back the group's later exercise scores to check the proposed estimate. Reports contain group averages rather than individual learner results.

## First run

From the unpacked ZIP with Python 3.10+, run the included real-data walkthrough:

```sh
python lessonweave.py plan verified-run/example.json > plan.json
python lessonweave.py review verified-run/example.json plan.json verified-run/example-outcomes.json verified-run/example-choices.json
python -m unittest -v
```

For your own cohort: send a JSON array of objects containing a non-person `cohort` ID and an array named `measurements`, with at least eight rows per group. Each measurement has four [0,1] numeric fields: `goal_study`, `goal_repetition`, `related_study`, and `related_exam`. Make your outcomes file a map from cohort ID to the group's measured normalized outcome scores. Keep the same cohort membership when reviewing; the program checks count and ID, not who took the exercise. Make your choice file a map named `accepted_paths`, with `plan_sha256` set to the exact plan file digest. See the checked-in example choices for paths.

The held-out measured educational exercise had 145 usable records. The trained model averaged 0.2684 absolute score error on the [0,1] scale. The fit median did better (0.2613); a related-score-only model had 0.2781 error. All three are visible. The model is a comparison aid, not a grade, ability label, placement decision, or a claim that one lesson path causes better outcomes.

[Model card](MODEL-CARD.md) · [Source and replay](PROVENANCE.md) · [Rights and credit](NOTICE)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
