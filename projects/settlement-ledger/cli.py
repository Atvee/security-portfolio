import argparse
import json
from ledger import Ledger, Event, LedgerError
from reconciliation import reconcile
from reference import reference

def load(path):
    def unique(pairs):
        result={}
        for key,value in pairs:
            if key in result:
                raise LedgerError("duplicate JSON key")
            result[key]=value
        return result
    with open(path,encoding="utf-8") as file:
        return json.load(file,object_pairs_hook=unique)

def main():
    parser=argparse.ArgumentParser(description="Offline settlement replay and reconciliation")
    parser.add_argument("events")
    parser.add_argument("statement")
    args=parser.parse_args()
    try:
        data=load(args.events)
        if not isinstance(data,list):
            raise LedgerError("event stream must be a list")
        ledger=Ledger()
        retries=0
        for raw in data:
            retries += not ledger.apply(Event.parse(raw))
        snapshot=ledger.audit()
        if snapshot!=reference(ledger.events):
            raise LedgerError("independent reference mismatch")
        report=reconcile(ledger,load(args.statement))
        print(json.dumps({"snapshot":snapshot,"reconciliation":report,"unique_events":len(ledger.events),
                          "exact_retries":retries,"reference_agrees":True},indent=2,sort_keys=True))
        return 0 if report["status"]=="reconciled" else 1
    except (OSError,ValueError,AssertionError) as exc:
        parser.exit(2,f"invalid ledger: {exc}\n")

if __name__=="__main__":
    raise SystemExit(main())
