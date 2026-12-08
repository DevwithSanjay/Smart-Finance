from backend.database import init_db, get_db
from backend.auth import register_user
from backend.services import create_category, create_transaction, create_budget
init_db()
for username, password in [("demo_alex","DemoPass123"),("demo_sam","DemoPass123")]:
    db=get_db()
    exists=db.execute("SELECT id FROM users WHERE username=?",(username,)).fetchone()
    db.close()
    if exists: continue
    user=register_user(username,password); uid=user["id"]
    food=create_category(uid,{"name":"Food"})
    transport=create_category(uid,{"name":"Transport"})
    bills=create_category(uid,{"name":"Bills"})
    create_transaction(uid,{"amount":2500,"type":"income","date":"2026-10-01","description":"Monthly allowance"})
    create_transaction(uid,{"amount":850,"type":"expense","date":"2026-10-05","category_id":food["id"],"description":"Groceries"})
    create_transaction(uid,{"amount":300,"type":"expense","date":"2026-11-08","category_id":transport["id"],"description":"Travel"})
    create_transaction(uid,{"amount":500,"type":"expense","date":"2026-12-02","category_id":bills["id"],"description":"Utilities"})
    create_budget(uid,{"period":"monthly","amount":1200})
print("Demo users ready: demo_alex / DemoPass123 and demo_sam / DemoPass123")
