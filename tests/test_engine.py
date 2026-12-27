import unittest
from app.engine import Record, reconcile
class EngineTests(unittest.TestCase):
    def test_splits_and_normalized_reference(self):
        row=reconcile([Record('a',' x ','USD',100)],[Record('p1','X','USD',50),Record('p2','x','USD',50)])[0]
        self.assertEqual((row['status'],row['variance']),('matched',0))
    def test_under_over_unpaid(self):
        invoices=[Record('a','a','USD',100),Record('b','b','USD',100),Record('c','c','USD',100)]
        rows=reconcile(invoices,[Record('1','a','USD',70),Record('2','b','USD',120)])
        self.assertEqual([r['status'] for r in rows],['underpaid','overpaid','unpaid'])
    def test_currency_isolation(self):
        rows=reconcile([Record('a','a','USD',100)],[Record('p','a','EUR',100)])
        self.assertEqual([r['status'] for r in rows],['unpaid','unmatched'])
    def test_duplicate_payment_rejected(self):
        with self.assertRaises(ValueError): reconcile([], [Record('p','a','USD',100)]*2)
    def test_duplicate_invoice_rejected(self):
        with self.assertRaises(ValueError): reconcile([Record('a','a','USD',100)]*2,[])
    def test_negative_payment_rejected(self):
        with self.assertRaises(ValueError): reconcile([], [Record('p','a','USD',-100)])
if __name__=='__main__': unittest.main()
