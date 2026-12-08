import os, tempfile, unittest
from backend import database
from backend.auth import register_user, login_user

class AuthTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.NamedTemporaryFile(delete=False); self.tmp.close()
        os.environ["SMARTFINANCE_DB"]=self.tmp.name; database.DB_PATH=self.tmp.name; database.init_db()
    def tearDown(self): os.unlink(self.tmp.name)
    def test_register_and_login(self):
        register_user("student","password123")
        result=login_user("student","password123")
        self.assertIn("token",result)
    def test_bad_password(self):
        register_user("student","password123")
        with self.assertRaises(ValueError): login_user("student","wrongpass")
    def test_short_password_rejected(self):
        with self.assertRaises(ValueError): register_user("student","123")
if __name__=="__main__": unittest.main()
