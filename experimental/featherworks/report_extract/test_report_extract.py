import io
import re
import unittest
from report_extract import extract

class TestReport(unittest.TestCase):
    def test_rows_pages_flags_and_blanks(self):
        t = "level\tpage_num\tleft\ttop\twidth\theight\tconf\ttext\n"
        t += "5\t1\t10\t10\t30\t10\t99\tWidget\n"
        t += "5\t1\t110\t11\t20\t10\t60\t5.34\n"
        t += "5\t1\t10\t30\t20\t10\t99\tEmpty\n"
        t += "5\t2\t10\t10\t20\t10\t99\tOther\n"
        t += "5\t2\t95\t10\t20\t10\t99\t7\n"
        rows = extract(io.StringIO(t), [("item",0,100),("amount",100,200)])
        self.assertEqual([r["page"] for r in rows], [1,1,2])
        self.assertEqual(rows[0]["cells"], {"item":"Widget","amount":"5.34"})
        self.assertEqual(rows[1]["cells"]["amount"], "")
        self.assertEqual(rows[0]["review"][0]["reason"], "low_confidence")
        self.assertEqual(rows[2]["review"][0]["reason"], "crosses_boundary")
        self.assertEqual(len(extract(io.StringIO(t), [("all",0,200)], skip=re.compile("Empty"))), 2)
    def test_invalid(self):
        with self.assertRaises(ValueError):
            extract(io.StringIO("wrong\n"), [("a",0,10)])
        with self.assertRaises(ValueError):
            extract(io.StringIO(""), [("a",0,10),("b",9,20)])

if __name__ == "__main__":
    unittest.main()
