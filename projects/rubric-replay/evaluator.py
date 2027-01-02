"""Deterministic partial-information evaluation; no model or network calls."""
from dataclasses import asdict, dataclass
from schema import Observation, Record, Rubric, ValidationError

@dataclass(frozen=True)
class Verdict:
    version: str
    decision: str
    lower: int
    upper: int
    threshold: int
    mandatory_failed: tuple[str, ...]
    mandatory_unknown: tuple[str, ...]
    unknown_weighted: tuple[str, ...]
    sources: dict[str, str]
    explanation: tuple[str, ...]

def evaluate(rubric: Rubric, record: Record) -> Verdict:
    by_id = {e.criterion: e for e in record.evidence}
    observed = lambda c: by_id[c.id].observation if c.id in by_id else Observation.UNKNOWN
    mandatory = [c for c in rubric.criteria if c.kind == "mandatory"]
    weighted = [c for c in rubric.criteria if c.kind == "weighted"]
    failed = tuple(sorted(c.id for c in mandatory if observed(c) == Observation.FAIL))
    missing = tuple(sorted(c.id for c in mandatory if observed(c) == Observation.UNKNOWN))
    unknown_weighted = tuple(sorted(c.id for c in weighted if observed(c) == Observation.UNKNOWN))
    lower = sum(c.weight for c in weighted if observed(c) == Observation.PASS)
    upper = lower + sum(c.weight for c in weighted if observed(c) == Observation.UNKNOWN)
    reasons = []
    if failed:
        reasons.append("mandatory failure: " + ", ".join(failed))
    if upper < rubric.threshold:
        reasons.append("maximum possible score below threshold")
    if reasons:
        decision = "reject"
    elif not missing and lower >= rubric.threshold:
        decision = "approve"
        reasons.append("all mandatory evidence passes; minimum score meets threshold")
    else:
        decision = "review"
        if missing:
            reasons.append("missing mandatory evidence: " + ", ".join(missing))
        if lower < rubric.threshold:
            reasons.append("score depends on unresolved weighted evidence")
    return Verdict(rubric.version, decision, lower, upper, rubric.threshold,
                   failed, missing, unknown_weighted,
                   {e.criterion: e.source for e in sorted(record.evidence, key=lambda e: e.criterion)
                    if e.criterion in {c.id for c in rubric.criteria}}, tuple(reasons))

def compare(old: Rubric, new: Rubric, record: Record):
    if old.version == new.version:
        raise ValidationError("comparison requires distinct versions")
    old_by = {c.id: c for c in old.criteria}
    new_by = {c.id: c for c in new.criteria}
    changes = []
    for key in sorted(old_by.keys() | new_by.keys()):
        before, after = old_by.get(key), new_by.get(key)
        if before != after:
            changes.append({"criterion": key, "before": asdict(before) if before else None,
                            "after": asdict(after) if after else None})
    before, after = evaluate(old, record), evaluate(new, record)
    return {"workflow": record.workflow, "before": asdict(before), "after": asdict(after),
            "decision_changed": before.decision != after.decision,
            "threshold_changed": old.threshold != new.threshold, "criterion_changes": changes}
