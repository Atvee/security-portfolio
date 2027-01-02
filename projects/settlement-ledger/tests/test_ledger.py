from copy import deepcopy
from pathlib import Path
import json
import subprocess
import sys
import unittest
from ledger import Ledger, Event, LedgerError
from reconciliation import reconcile
from reference import reference

FIX=Path(__file__).resolve().parents[1]/"fixtures"
def get(name):
    return json.loads((FIX/name).read_text())
def replay():
    ledger=Ledger()
    for raw in get("events.json"):
        ledger.apply(Event.parse(raw))
    return ledger

def ev(ledger,kind,party="A",amount=1,order="-"):
    seq=len(ledger.events)+1
    return Event(seq,f"e{seq}",kind,party,amount,order)

class LedgerTests(unittest.TestCase):
    def test_demo_snapshot(self):
        l=replay()
        self.assertEqual(l.audit(),reference(l.events))
        self.assertEqual(l.snapshot()["available"],{"A":525,"B":600})
        self.assertEqual(l.snapshot()["reserved"],{"A":125,"B":0})
        self.assertEqual(l.snapshot()["cash"],1250)
        self.assertEqual(len(l.events),7)

    def test_exact_retry(self):
        l=replay()
        before=deepcopy(l)
        self.assertFalse(l.apply(l.events[0]))
        self.assertEqual(l,before)

    def test_conflicting_retry_atomic(self):
        l=replay()
        before=deepcopy(l)
        with self.assertRaises(LedgerError):
            l.apply(Event(1,"e1","fund","A",999,"-"))
        self.assertEqual(l,before)

    def test_invalid_transitions_atomic(self):
        l=replay()
        bad=[ev(l,"settle","A",350,"o1"),ev(l,"release","B",125,"o3"),
             ev(l,"reserve","A",999,"o4"),ev(l,"settle","A",124,"o3"),
             ev(l,"reserve","B",1,"o2"),Event(99,"late","fund","A",1,"-")]
        for e in bad:
            before=deepcopy(l)
            with self.assertRaises(LedgerError):
                l.apply(e)
            self.assertEqual(l,before)

    def test_bad_amount(self):
        for value in [True,0,-1,1.4,"1"]:
            with self.assertRaises(LedgerError):
                Event.parse(dict(seq=1,id="x",kind="fund",party="A",amount=value,order="-"))

    def test_matching_statement(self):
        self.assertEqual(reconcile(replay(),get("statement.json"))["status"],"reconciled")

    def test_equal_total_not_enough(self):
        report=reconcile(replay(),get("statement_exception.json"))
        self.assertEqual(report["status"],"exception")
        self.assertEqual(report["missing"],["e2"])
        self.assertEqual(report["unexpected"],["other"])
        self.assertEqual(report["balance_errors"],[])

    def test_wrong_value_and_balance(self):
        statement=get("statement.json")
        statement["movements"][0]["delta"]=999
        result=reconcile(replay(),statement)
        self.assertEqual(result["mismatched"][0]["event_id"],"e1")
        self.assertTrue(result["balance_errors"])

    def test_duplicate_statement(self):
        statement=get("statement.json")
        statement["movements"].append(statement["movements"][0])
        with self.assertRaises(LedgerError):
            reconcile(replay(),statement)

    def test_journal_consistency(self):
        l=replay()
        l.journal.pop()
        with self.assertRaises(LedgerError):
            l.audit()

    def test_bounded_state_sequences(self):
        # Explore all event choices in a small alphabet to depth four.
        counts=[0,0]
        def visit(l,depth):
            self.assertEqual(l.audit(),reference(l.events))
            counts[0]+=1
            if not depth:
                return
            for kind,party,amount,order in [
                ("fund","A",1,"-"),("fund","B",1,"-"),
                ("reserve","A",1,"a"),("reserve","B",1,"b"),
                ("release","A",1,"a"),("release","B",1,"b"),
                ("settle","A",1,"a"),("settle","B",1,"b")]:
                child=deepcopy(l)
                try:
                    child.apply(ev(child,kind,party,amount,order))
                except LedgerError:
                    counts[1]+=1
                    self.assertEqual(child,l)
                else:
                    visit(child,depth-1)
        visit(Ledger(),4)
        print("bounded visit counts:",counts)
        self.assertEqual(counts,[115,134])

    def test_cli_exit_status(self):
        for name,code in [("statement.json",0),("statement_exception.json",1)]:
            r=subprocess.run([sys.executable,"cli.py",str(FIX/"events.json"),str(FIX/name)],capture_output=True,text=True)
            self.assertEqual(r.returncode,code,r.stderr)
            self.assertTrue(json.loads(r.stdout)["reference_agrees"])

if __name__=="__main__":
    unittest.main()
