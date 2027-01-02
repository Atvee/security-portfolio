# Settlement Ledger

An offline, integer-minor-unit model of a fictional prefunded settlement service. A trade desk can reserve part of an account, release the reservation, or settle it once. The ledger produces a reproducible audit report and reconciles cash movements against a separately supplied synthetic statement. **No live systems, money or blockchain transactions are involved.**

## Model and design

| Event | Journal legs (asset positive, liability negative) | Preconditions |
|---|---|---|
| fund | cash +a, available −a | positive integer, no order |
| reserve | available +a, held −a | sufficient available balance; unused order ID |
| release | held +a, available −a | matching reserved order, owner and amount |
| settle | held +a, cash −a | matching reserved order, owner and amount |

Orders transition from absent to reserved to exactly one terminal state (settled or released). An exact retry of an already recorded event ID is a no-op; an ID conflict or sequence discontinuity is an error. Validation occurs before mutation. Account quantities and event sequencing use exact integers, not floating point.

```text
JSON events -> ledger.py (state transitions + journal) -> snapshot
                         |                               |
                         +-> reference.py (event totals) |
                                                         v
independent fixture statement -> reconciliation.py -> JSON exception report
```

The independent reference sums funding and settlement events and computes outstanding holds from order states. It has no posting calculations and checks the snapshot of each accepted event sequence. Reconciliation checks individual event references as well as closing balance, so equal totals alone cannot conceal an unrelated reference in the observed statement. No result is discarded as a mere rounding error.

## Reproduce (Python 3.12, standard library)

```sh
python -m unittest discover -s tests -v
python cli.py fixtures/events.json fixtures/statement.json
python cli.py fixtures/events.json fixtures/statement_exception.json
```

Exit 0 = reconciled; 1 = valid statement with exceptions; 2 = malformed input or invariant error. The demo records seven unique events and one exact retry. Closing cash is 1,250 minor units, available balances A=525, B=600, reserved A=125. An independent reference agrees. The exception fixture has exactly the same closing cash but missing e2 and unexpected other.

## Verification results (2027-01-02)

- 12 unit/integration tests passed, including CLI, duplicate and malformed rejection, atomicity of invalid transitions, retry behavior and reconciliation exceptions.
- Bounded exhaustive traversal to depth four of an eight-choice event alphabet: 115 accepted-state visits (including root), 134 rejected transition attempts. Every accepted state was audited and matched the independent reference; every rejected transition preserved the previous state.
- These are bounded executable checks, not machine-checked Lean theorems or a proof of arbitrary histories, currency conversion, economic solvency or implementation refinement.

## Assumptions and limitations

Single currency, zero opening balance, full reservation release/settlement only, one process, trusted ordered synthetic input, no fees or clearing delay. The in-memory journal is not durable storage, immutable evidence, authorization enforcement or authenticated external statement verification. Account and order identities are fixture strings, not authenticated identities. Reconciliation detects discrepancies but cannot establish the provenance of a statement. No network calls. The fixture accounting policy is deliberately small and not an operational payment protocol.

## Independent challenge

Add partial settlements with an explicit remaining amount while preserving the conservation invariant. Specify the revised transition relation and an independent reference first, then extend the bounded alphabet and show that a rejected over-settlement leaves state unchanged. Do not attach this model to any live system.

Built with AI assistance as an educational portfolio lab; independent authorship or verification by the portfolio owner is not claimed.
