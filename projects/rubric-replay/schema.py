"""Strict, versioned evidence contracts for synthetic workflow reviews."""
from dataclasses import dataclass
from enum import Enum
import json

class ValidationError(ValueError):
    pass

class Observation(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    UNKNOWN = "unknown"

def exact(obj, keys, label):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValidationError(f"{label}: expected fields {sorted(keys)}")

def ident(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{label}: expected nonempty string")
    return value

def integer(value, label, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValidationError(f"{label}: expected integer >= {minimum}")
    return value

@dataclass(frozen=True)
class Criterion:
    id: str
    kind: str
    weight: int

@dataclass(frozen=True)
class Rubric:
    version: str
    threshold: int
    criteria: tuple[Criterion, ...]

    @classmethod
    def parse(cls, data):
        exact(data, ("schema", "version", "threshold", "criteria"), "rubric")
        if data["schema"] != "rubric/v1":
            raise ValidationError("unsupported rubric schema")
        if not isinstance(data["criteria"], list) or not data["criteria"]:
            raise ValidationError("criteria must be a nonempty list")
        criteria = []
        for item in data["criteria"]:
            exact(item, ("id", "kind", "weight"), "criterion")
            kind = item["kind"]
            if kind not in ("mandatory", "weighted"):
                raise ValidationError("unknown criterion kind")
            weight = integer(item["weight"], "criterion weight")
            if (kind == "mandatory" and weight != 0) or (kind == "weighted" and weight == 0):
                raise ValidationError("mandatory weights must be zero, weighted weights positive")
            criteria.append(Criterion(ident(item["id"], "criterion id"), kind, weight))
        if len({c.id for c in criteria}) != len(criteria):
            raise ValidationError("duplicate criterion id")
        threshold = integer(data["threshold"], "threshold")
        if threshold > sum(c.weight for c in criteria):
            raise ValidationError("threshold beyond maximum score")
        return cls(ident(data["version"], "rubric version"), threshold, tuple(criteria))

@dataclass(frozen=True)
class Evidence:
    criterion: str
    workflow: str
    source: str
    observation: Observation

@dataclass(frozen=True)
class Record:
    workflow: str
    evidence: tuple[Evidence, ...]

    @classmethod
    def parse(cls, data, criteria):
        exact(data, ("schema", "workflow", "evidence"), "record")
        if data["schema"] != "record/v1":
            raise ValidationError("unsupported record schema")
        workflow = ident(data["workflow"], "workflow")
        items = data["evidence"]
        if not isinstance(items, list):
            raise ValidationError("evidence must be a list")
        result = []
        for item in items:
            exact(item, ("criterion", "workflow", "source", "observation"), "evidence")
            criterion = ident(item["criterion"], "criterion")
            if criterion not in criteria:
                raise ValidationError("unknown criterion")
            if item["workflow"] != workflow:
                raise ValidationError("evidence belongs to a different workflow")
            try:
                observation = Observation(item["observation"])
            except (ValueError, TypeError) as exc:
                raise ValidationError("invalid observation") from exc
            result.append(Evidence(criterion, workflow, ident(item["source"], "source"), observation))
        if len({e.criterion for e in result}) != len(result):
            raise ValidationError("duplicate criterion evidence")
        return cls(workflow, tuple(result))

def load(path):
    def no_duplicates(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValidationError(f"duplicate JSON key: {key}")
            obj[key] = value
        return obj
    with open(path, encoding="utf-8") as file:
        return json.load(file, object_pairs_hook=no_duplicates)
