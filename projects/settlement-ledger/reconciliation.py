"""Compare modeled cash movements against a separately supplied synthetic statement."""
from ledger import LedgerError

def reconcile(ledger, statement):
    if not isinstance(statement, dict) or set(statement) != {"opening","closing","movements"}:
        raise LedgerError("invalid statement schema")
    if any(type(statement[k]) is not int or statement[k] < 0 for k in ("opening","closing")):
        raise LedgerError("invalid statement balance")
    if not isinstance(statement["movements"], list):
        raise LedgerError("invalid movement list")
    observed = {}
    for movement in statement["movements"]:
        if not isinstance(movement, dict) or set(movement) != {"event_id","delta"}:
            raise LedgerError("invalid movement schema")
        key, delta = movement["event_id"], movement["delta"]
        if not isinstance(key, str) or not key.strip() or type(delta) is not int or delta == 0:
            raise LedgerError("invalid movement")
        if key in observed:
            raise LedgerError("duplicate statement reference")
        observed[key] = delta
    expected = {e.id: e.amount if e.kind == "fund" else -e.amount
                for e in ledger.events if e.kind in ("fund", "settle")}
    missing = sorted(set(expected)-set(observed))
    unexpected = sorted(set(observed)-set(expected))
    mismatched = [{"event_id":key,"expected":expected[key],"observed":observed[key]}
                  for key in sorted(set(expected)&set(observed)) if expected[key]!=observed[key]]
    errors = []
    if statement["opening"] != 0:
        errors.append("nonzero opening unsupported")
    if statement["opening"]+sum(observed.values()) != statement["closing"]:
        errors.append("statement arithmetic mismatch")
    if ledger.snapshot()["cash"] != statement["closing"]:
        errors.append("modeled cash differs from statement closing")
    return {"status":"reconciled" if not (missing or unexpected or mismatched or errors) else "exception",
            "missing":missing,"unexpected":unexpected,"mismatched":mismatched,"balance_errors":errors,
            "modeled_cash":ledger.snapshot()["cash"],"statement_cash":statement["closing"]}
