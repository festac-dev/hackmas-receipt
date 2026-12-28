import unittest
from receipt_sprite.split import split_bill, summarise_history, near_duplicates
class T(unittest.TestCase):
    def test_exact_split_odd_pennies(self):
        s=split_bill(100,{"a":1,"b":1,"c":1}); self.assertEqual(sum(s.values()),100)
        self.assertEqual(sorted(s.values()),[33,33,34])
    def test_weighted(self):
        self.assertEqual(split_bill(1000,{"a":3,"b":1}),{"a":750,"b":250})
    def test_rejects_float_total_and_bad_weights(self):
        with self.assertRaises(ValueError): split_bill(10.5,{"a":1})
        with self.assertRaises(ValueError): split_bill(100,{"a":0})
        with self.assertRaises(ValueError): split_bill(100,{})
    def test_summary_keeps_currencies_separate(self):
        r=summarise_history([{"merchant":"A","currency":"NGN","total_minor":500,"verdict":"ok"},
                             {"merchant":"A","currency":"USD","total_minor":300,"verdict":"flagged"}])
        self.assertEqual(r["by_currency"]["NGN"]["total_minor"],500)
        self.assertEqual(r["verdicts"],{"ok":1,"flagged":1})
    def test_near_duplicates(self):
        e=[{"currency":"NGN","total_minor":500,"date":"2026-12-01","merchant":"A","fingerprint":"x"},
           {"currency":"NGN","total_minor":500,"date":"2026-12-01","merchant":"A Ltd","fingerprint":"y"},
           {"currency":"NGN","total_minor":700,"date":"2026-12-01","merchant":"B","fingerprint":"z"}]
        self.assertEqual(len(near_duplicates(e)),1)
    def test_exact_duplicate_not_near(self):
        e=[{"currency":"NGN","total_minor":5,"date":"d","merchant":"A","fingerprint":"x"}]*2
        self.assertEqual(near_duplicates(e),[])
if __name__=="__main__": unittest.main()
