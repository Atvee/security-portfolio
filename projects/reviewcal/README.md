# ReviewCal

An offline evaluation-quality lab: audit how a fictional AI reviewer balances mistaken accept/reject decisions against coverage when confidence thresholds change. It consumes only prerecorded synthetic labels and decisions; no model calls, attack payloads, accounts, network requests or automated red teaming. AI-assisted portfolio exercise.

## Specification
Each row has a unique ID, reviewed ground-truth label (pass/fail), reviewer label (pass/fail/abstain), confidence in [0,1], and an evidence slice. At threshold t, an explicit abstention always abstains; confidence below t converts other decisions to abstentions. Coverage = decisions / all rows; selective error = errors / decisions, undefined at zero coverage. False accepts and false rejects have all fail-truth and all pass-truth rows as denominators, respectively. Always show counts so a low rate cannot hide reduced coverage. Wilson's interval upper endpoint is illustrative under independent Bernoulli observations, not a guarantee for clustered data or a threshold tuned on this sample.

## Reproduce
```sh
python3 reviewcal.py example.json
python3 -m unittest -v
```
The eight synthetic records at t=0 yield 7 decisions, 3 errors, 2 false accepts, 1 false reject and 87.5% coverage. At t=.75 there are 5 decisions and 1 error; t=.9 gives 3 decisions and 1 error. Increasing confidence can increase selective error, as the latter two thresholds show. The outputs also report metrics by slice, including undefined values as JSON null. Eight unit tests cover these cases and validation. Python 3.10+ standard library.

## Boundaries and learning
Synthetic truth is supplied, not independently labeled; a large real benchmark requires data governance, blinded double labeling, a held-out sample and appropriate uncertainty accounting. A threshold is not a security control and this demonstration is not evidence of production reviewer performance. Independent exercise: add a holdout fixture with a different slice mix. Precommit a coverage floor and a maximum upper error bound, then explain why no threshold may be defensible on very small samples.
