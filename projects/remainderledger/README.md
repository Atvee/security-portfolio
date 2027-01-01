# RemainderLedger

A compact assurance lab for splitting an integer accounting pool between named weighted beneficiaries, such as a fictional reward distribution. Exact arithmetic avoids floating-point drift; ties are explicit and deterministic. AI-assisted learning project, not a deployed blockchain component.

## Specification

For pool P≥0, weights w_i≥0, and W=sum(w_i)>0, let q_i=P*w_i/W. Allocate floor(q_i) first; distribute the remaining units in descending fractional-remainder order, breaking ties by ascending beneficiary name. The remainder count equals the sum of fractional remainders, hence is a nonnegative integer smaller than the number of beneficiaries when the set is nonempty. Each selected positive remainder receives one extra unit, so the total stays P, zero-weight beneficiaries receive zero, and |allocation_i - q_i| < 1. The integer implementation ranks division remainders; an independent rational-quota certificate checks each stated property and the tie rule.

## Reproduce
```sh
python3 allocator.py example.json
python3 -m unittest -v
```
Expected sample: amber 59, birch 25, cedar 17, dune 0; all five certificate flags true. Tests include invalid inputs, exact/tied/zero/huge allocations, weight scaling and exhaustive 2,604 cases (21 pool sizes × 124 nonzero weight triples). This is a bounded test, not mechanized proof of arbitrary implementation behavior. No dependencies beyond Python 3.10+ standard library.

## Boundaries and learning
The specified tie rule is deterministic, not inherently fair across repeated distributions. It does not model changing beneficiary sets, adversarial incentives, transaction fees, or fixed-width overflow. The certificate is a reference model, not independent production audit. Independent challenge: explain the quota bound algebraically; then formalize conservation in Lean 4 without relying on the Python test result. Compare a naive floor-only allocation and show where conservation fails on the example.
