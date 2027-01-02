"""Independent exhaustive reference for SMALL rubrics, not production evaluation."""
from itertools import product
from schema import Observation

def completion_verdict(rubric, record):
    if len(rubric.criteria) > 12:
        raise ValueError("reference enumeration limited to 12 criteria")
    observed = {e.criterion: e.observation for e in record.evidence}
    possibilities = []
    for criterion in rubric.criteria:
        value = observed.get(criterion.id, Observation.UNKNOWN)
        possibilities.append((True, False) if value == Observation.UNKNOWN else (value == Observation.PASS,))
    results = set()
    for completion in product(*possibilities):
        assignment = dict(zip((c.id for c in rubric.criteria), completion))
        passes = all(assignment[c.id] for c in rubric.criteria if c.kind == "mandatory")
        score = sum(c.weight for c in rubric.criteria if assignment[c.id])
        results.add(passes and score >= rubric.threshold)
    return "approve" if results == {True} else "reject" if results == {False} else "review"
