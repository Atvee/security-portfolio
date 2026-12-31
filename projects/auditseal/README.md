# AuditSeal — anchored audit-log verification

**Problem:** A sequence of linked hashes establishes internal integrity, but a reviewer also needs an independently retained checkpoint to know which log was expected. This Python CLI verifies a small, synthetic log against that checkpoint.

## Run (Python 3.9+; no dependencies)

From this directory:

```sh
python -m unittest -v
python auditseal.py records.json checkpoint.json
```

Expected CLI output: `PASS: verified against supplied checkpoint`. Exit code 0 is valid, 2 is invalid or unreadable.

## Method

- Start from a fixed zero hash; verify each record's schema, sequence number and preceding digest.
- Recompute SHA-256 over domain-separated, canonical JSON containing the sequence, event and previous digest.
- Compare the record count and final digest with the trusted checkpoint.
- Reject duplicate JSON keys to avoid ambiguity.

## Validation

Eight unit tests passed in the development environment on 2026-12-31: valid and empty logs; changed content; missing and reordered records; wrong anchor; duplicate keys; wrong type. The CLI passed against the included synthetic fixture.

## Limitations

The checkpoint must be retained separately through a trusted process. A hash chain does not authenticate the event author, demonstrate event truth, supply confidentiality, or establish when an event occurred. It cannot establish integrity when the reference itself is untrusted. This is a small educational format, not a production audit-log or standardized JSON canonicalization system.

## Independent practice

Explain why checking only adjacent hashes would be insufficient. Add a test for an invalid checkpoint schema and verify the CLI returns 2 on that fixture. Record your test results independently.

AI-assisted educational prototype; no claim of production deployment or independent user validation.
