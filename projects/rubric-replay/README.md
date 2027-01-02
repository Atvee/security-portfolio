# Rubric Replay

An offline, versioned evidence-review workbench for a fictional AI-assisted decision workflow. Unlike a simple score calculator, it distinguishes incomplete evidence from failure, refuses malformed records, explains decisions and re-evaluates the **same evidence** under two rubric versions. The goal is reproducible defensive evaluation, not testing bypasses or attacking a model.

## Design

```text
versioned rubric + workflow-scoped evidence -> strict schema -> evaluator
                                                               |    |
                                                    explanations    +-> version diff
small rubric + partial record -> independent completion oracle (tests)
```

Two mandatory criteria (approval and receipt) represent separately recorded observations. Three weighted criteria (artifact 3, traceability 2, format 1) measure an optional quality score. Mandatory weights are zero; positive integer weights belong only to optional criteria. The v1 threshold is 4/6; v2 raises it to 6/6. Each observation is pass, fail or unknown. Missing observations are unknown. Invalid, duplicate or cross-workflow observations are errors, not unknown.

For a partial record with known weighted passes P and unknown weighted checks U, the lower score is sum(P), upper is sum(P)+sum(U). The implementation:
- rejects if any mandatory fails or upper < threshold;
- approves if every mandatory passes and lower >= threshold;
- otherwise sends the record to review.

This is the all-completions semantics: every admissible completion passes = approve, none passes = reject, otherwise review. The separate oracle enumerates the completions (limited to 12 criteria). The bounds are exact under independent binary completions and nonnegative weights. Decided verdicts persist as unknown observations are resolved; correcting a known observation is not a refinement. Version comparisons retain the identical record, report changed criteria/threshold and include source references, score intervals and mandatory failures/unknowns.

## Reproduce (Python 3.12, standard library)

```sh
python -m unittest discover -s tests -v
python cli.py evaluate fixtures/v1.json fixtures/pending.json
python cli.py evaluate fixtures/v1.json fixtures/complete.json
python cli.py evaluate fixtures/v1.json fixtures/failed.json
python cli.py compare fixtures/v1.json fixtures/v2.json fixtures/complete.json
```

Fixture outcomes: pending receipt → review; matching passing receipt → approve; failed receipt → reject. The comparison changes approve to reject with the same observed score of 5/6. Invalid input exits 2. Valid verdicts are JSON reports rather than process failures.

## Verification results (2027-01-02)

- 12 unit/integration tests passed.
- 243 partial records (3^5) match the independent exhaustive completion oracle: 5 approve, 59 review, 179 reject.
- 1,598 compatible refinements of decided records preserve the original verdict (including unchanged records).
- Schema errors, duplicate keys/evidence, version changes, missing observations, a new mandatory criterion, deterministic ordering and CLI output are covered.

The finite checks do not prove a general theorem for every rubric. The oracle shares typed data definitions with the implementation but applies a different evaluation algorithm. No Lean proof was verified.

## Assurance boundary

All records are synthetic. Source references are identifiers, not authenticated provenance. The workbench validates workflow association and schema; it does not certify whether an observation is true. Rubric IDs must retain the same meaning across versions for comparison to be meaningful. Real labels can be correlated, sources unreliable, and score weights subjective; the independent completion model is a declared abstraction, not an empirical model of AI quality. The evaluator never calls a model or performs any external action.

## Independent challenge

Add a third rubric whose threshold stays the same but introduces a mandatory retention observation. Explain the effect of missing evidence and compare the same record under both rubrics. Then formulate (and, with a Lean toolchain, prove) a theorem for general finite rubrics: a decided outcome remains decided under an information refinement that only resolves unknown observations.

Built with AI assistance as an educational portfolio lab; independent authorship or verification by the portfolio owner is not claimed.
