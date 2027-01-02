"""Independent event-domain model (no double-entry or journal dependency)."""
from collections import Counter

def reference(events):
    funding, outgoing, pending = Counter(), Counter(), {}
    for e in events:
        if e.kind == "fund":
            funding[e.party] += e.amount
        elif e.kind == "reserve":
            pending[e.order] = (e.party,e.amount,"reserved")
        elif e.kind == "release":
            pending[e.order] = (e.party,e.amount,"released")
        elif e.kind == "settle":
            outgoing[e.party] += e.amount
            pending[e.order] = (e.party,e.amount,"settled")
    parties = sorted(funding.keys() | outgoing.keys() | {p for p,_,_ in pending.values()})
    reserved = {p:sum(a for owner,a,state in pending.values() if p == owner and state == "reserved")
                for p in parties}
    return {"cash":sum(funding.values())-sum(outgoing.values()),
            "available":{p:funding[p]-outgoing[p]-reserved[p] for p in parties},
            "reserved":reserved,
            "orders":{key:{"owner":p,"amount":a,"state":s} for key,(p,a,s) in sorted(pending.items())}}
