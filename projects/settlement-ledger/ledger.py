"""Offline event-sourced settlement accounting. No external transfers."""
from dataclasses import dataclass, field, replace
from collections import defaultdict

class LedgerError(ValueError):
    pass

@dataclass(frozen=True)
class Event:
    seq: int
    id: str
    kind: str
    party: str
    amount: int
    order: str

    @classmethod
    def parse(cls, obj):
        if not isinstance(obj, dict) or set(obj) != {"seq","id","kind","party","amount","order"}:
            raise LedgerError("invalid event fields")
        if type(obj["seq"]) is not int or obj["seq"] < 1:
            raise LedgerError("invalid sequence")
        if type(obj["amount"]) is not int or obj["amount"] < 1:
            raise LedgerError("amount must be positive integer minor units")
        if any(not isinstance(obj[k], str) or not obj[k].strip() for k in ("id","party","kind","order")):
            raise LedgerError("invalid identifier")
        if obj["kind"] not in {"fund","reserve","release","settle"}:
            raise LedgerError("invalid event kind")
        return cls(**obj)

@dataclass(frozen=True)
class Order:
    owner: str
    amount: int
    state: str

@dataclass(frozen=True)
class Posting:
    event_id: str
    account: str
    delta: int

@dataclass
class Ledger:
    balances: dict[str, int] = field(default_factory=dict)
    orders: dict[str, Order] = field(default_factory=dict)
    events: list[Event] = field(default_factory=list)
    journal: list[Posting] = field(default_factory=list)
    by_id: dict[str, Event] = field(default_factory=dict)

    def apply(self, event: Event) -> bool:
        """Apply one validated event atomically; exact retries are no-ops."""
        event = Event.parse(vars(event))
        if event.id in self.by_id:
            if self.by_id[event.id] == event:
                return False
            raise LedgerError("conflicting event ID")
        if event.seq != len(self.events)+1:
            raise LedgerError("sequence discontinuity")
        free, held = "free:"+event.party, "held:"+event.party
        order = self.orders.get(event.order)
        new_order = None
        if event.kind == "fund":
            if event.order != "-":
                raise LedgerError("funding must not reference an order")
            legs = {"cash":event.amount, free:-event.amount}
        elif event.kind == "reserve":
            if event.order == "-" or order is not None:
                raise LedgerError("order already exists or invalid ID")
            if -self.balances.get(free, 0) < event.amount:
                raise LedgerError("insufficient available amount")
            legs = {free:event.amount, held:-event.amount}
            new_order = Order(event.party, event.amount, "reserved")
        else:
            if order is None or order.state != "reserved":
                raise LedgerError("order not reserved")
            if order.owner != event.party or order.amount != event.amount:
                raise LedgerError("order owner or amount mismatch")
            target = free if event.kind == "release" else "cash"
            legs = {held:event.amount, target:-event.amount}
            new_order = replace(order, state="released" if event.kind == "release" else "settled")
        proposed = dict(self.balances)
        for account, delta in legs.items():
            proposed[account] = proposed.get(account,0)+delta
        if sum(legs.values()) != 0 or sum(proposed.values()) != 0:
            raise LedgerError("journal imbalance")
        if proposed.get("cash", 0) < 0 or any(v > 0 for a,v in proposed.items() if a != "cash"):
            raise LedgerError("negative asset or customer liability")
        # All validation precedes mutation.
        self.balances = proposed
        if new_order is not None:
            self.orders[event.order] = new_order
        self.events.append(event)
        self.by_id[event.id] = event
        self.journal.extend(Posting(event.id, a, d) for a,d in sorted(legs.items()))
        return True

    def snapshot(self):
        parties = sorted({e.party for e in self.events})
        return {"cash":self.balances.get("cash",0),
                "available":{p:-self.balances.get("free:"+p,0) for p in parties},
                "reserved":{p:-self.balances.get("held:"+p,0) for p in parties},
                "orders":{k:vars(v) for k,v in sorted(self.orders.items())}}

    def audit(self):
        """Check journal, order liabilities, and cash conservation independently."""
        by_event = defaultdict(list)
        totals = defaultdict(int)
        for posting in self.journal:
            by_event[posting.event_id].append(posting)
            totals[posting.account] += posting.delta
        if set(by_event) != set(self.by_id):
            raise LedgerError("journal event coverage")
        for entries in by_event.values():
            if len(entries) != 2 or sum(p.delta for p in entries) != 0:
                raise LedgerError("unbalanced posting")
        if dict(totals) != self.balances:
            raise LedgerError("journal/account mismatch")
        snapshot = self.snapshot()
        for party, reserved in snapshot["reserved"].items():
            if reserved != sum(o.amount for o in self.orders.values()
                               if o.owner == party and o.state == "reserved"):
                raise LedgerError("order/hold mismatch")
        if snapshot["cash"] != sum(snapshot["available"].values()) + sum(snapshot["reserved"].values()):
            raise LedgerError("cash/liability mismatch")
        if any(x < 0 for x in [snapshot["cash"], *snapshot["available"].values(), *snapshot["reserved"].values()]):
            raise LedgerError("negative quantity")
        return snapshot
