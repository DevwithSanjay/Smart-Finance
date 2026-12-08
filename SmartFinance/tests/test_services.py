import os, tempfile, unittest
from backend import database
from backend.auth import register_user
from backend.services import create_category, create_transaction, dashboard_summary, list_transactions, delete_transaction

class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.NamedTemporaryFile(delete=False); self.tmp.close()
        os.environ["SMARTFINANCE_DB"]=self.tmp.name
        database.DB_PATH=self.tmp.name
        database.init_db()
        self.user=register_user("tester","password123")
    def tearDown(self):
        os.unlink(self.tmp.name)
    def test_totals_and_persisted_transaction(self):
        create_transaction(self.user["id"],{"amount":100,"type":"income","date":"2026-12-01"})
        create_transaction(self.user["id"],{"amount":30,"type":"expense","date":"2026-12-02"})
        result=dashboard_summary(self.user["id"])
        self.assertEqual(result["total_income"],100)
        self.assertEqual(result["total_expenses"],30)
        self.assertEqual(result["net_balance"],70)
    def test_reject_zero_amount(self):
        with self.assertRaises(ValueError):
            create_transaction(self.user["id"],{"amount":0,"type":"expense","date":"2026-12-01"})
    def test_user_data_isolation(self):
        other=register_user("other","password123")
        create_transaction(self.user["id"],{"amount":20,"type":"expense","date":"2026-12-01"})
        self.assertEqual(len(list_transactions(other["id"])),0)
    def test_delete_ownership(self):
        other=register_user("other2","password123")
        tx=create_transaction(self.user["id"],{"amount":20,"type":"expense","date":"2026-12-01"})
        self.assertFalse(delete_transaction(other["id"],tx["id"]))

if __name__=="__main__": unittest.main()
