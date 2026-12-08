
import csv
import io
from datetime import date, timedelta
from backend.database import get_db


def _valid_amount(value):
    try:
        amount = float(value)
    except (TypeError, ValueError):
        raise ValueError("Enter a valid amount.")

    if amount <= 0:
        raise ValueError("Amount must be greater than zero.")

    return amount


def _valid_date(value):
    value = value or date.today().isoformat()
    try:
        date.fromisoformat(value)
    except (ValueError, TypeError):
        raise ValueError("Date must use YYYY-MM-DD.")
    return value


def create_transaction(user_id, data):
    amount = _valid_amount(data.get("amount"))
    typ = data.get("type")

    if typ not in ("income", "expense"):
        raise ValueError("Type must be income or expense.")

    txdate = _valid_date(data.get("date"))
    category_id = data.get("category_id") or None
    description = (data.get("description") or "")[:200]

    db = get_db()
    try:
        if category_id:
            exists = db.execute(
                "SELECT id FROM categories WHERE id=? AND user_id=?",
                (category_id, user_id)
            ).fetchone()

            if not exists:
                raise ValueError("Invalid category.")

        cur = db.execute("""
            INSERT INTO transactions
            (user_id, category_id, amount, type, date, description)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (user_id, category_id, amount, typ, txdate, description))

        db.commit()

        row = db.execute("""
            SELECT t.*, c.name AS category
            FROM transactions t
            LEFT JOIN categories c ON c.id=t.category_id
            WHERE t.id=? AND t.user_id=?
        """, (cur.lastrowid, user_id)).fetchone()

        return dict(row)

    finally:
        db.close()


def list_transactions(user_id):
    db = get_db()
    try:
        rows = db.execute("""
            SELECT t.*, c.name AS category
            FROM transactions t
            LEFT JOIN categories c ON c.id=t.category_id
            WHERE t.user_id=?
            ORDER BY t.date DESC, t.id DESC
        """, (user_id,)).fetchall()

        return [dict(row) for row in rows]
    finally:
        db.close()


def update_transaction(user_id, txid, data):
    db = get_db()
    try:
        row = db.execute("""
            SELECT * FROM transactions
            WHERE id=? AND user_id=?
        """, (txid, user_id)).fetchone()

        if not row:
            return None

        merged = dict(row)
        merged.update(data)

        amount = _valid_amount(merged["amount"])
        typ = merged["type"]

        if typ not in ("income", "expense"):
            raise ValueError("Invalid transaction type.")

        txdate = _valid_date(merged["date"])
        category_id = merged.get("category_id") or None
        description = (merged.get("description") or "")[:200]

        if category_id:
            category = db.execute("""
                SELECT id FROM categories
                WHERE id=? AND user_id=?
            """, (category_id, user_id)).fetchone()

            if not category:
                raise ValueError("Invalid category.")

        db.execute("""
            UPDATE transactions
            SET category_id=?, amount=?, type=?, date=?, description=?
            WHERE id=? AND user_id=?
        """, (
            category_id, amount, typ, txdate,
            description, txid, user_id
        ))

        db.commit()

        updated = db.execute("""
            SELECT t.*, c.name AS category
            FROM transactions t
            LEFT JOIN categories c ON c.id=t.category_id
            WHERE t.id=? AND t.user_id=?
        """, (txid, user_id)).fetchone()

        return dict(updated)

    finally:
        db.close()


def delete_transaction(user_id, txid):
    db = get_db()
    try:
        cur = db.execute("""
            DELETE FROM transactions
            WHERE id=? AND user_id=?
        """, (txid, user_id))

        db.commit()
        return cur.rowcount > 0
    finally:
        db.close()


def create_category(user_id, data):
    name = (data.get("name") or "").strip()

    if not name:
        raise ValueError("Category name is required.")

    if len(name) > 40:
        raise ValueError("Category name must be 40 characters or less.")

    db = get_db()
    try:
        cur = db.execute("""
            INSERT INTO categories(user_id, name)
            VALUES (?, ?)
        """, (user_id, name))

        db.commit()
        return {"id": cur.lastrowid, "name": name}

    except Exception as e:
        if "UNIQUE" in str(e):
            raise ValueError("Category already exists.")
        raise
    finally:
        db.close()


def list_categories(user_id):
    db = get_db()
    try:
        rows = db.execute("""
            SELECT id, name
            FROM categories
            WHERE user_id=?
            ORDER BY name
        """, (user_id,)).fetchall()

        return [dict(row) for row in rows]
    finally:
        db.close()


def create_budget(user_id, data):
    amount = _valid_amount(data.get("amount"))
    period = data.get("period")

    if period not in ("weekly", "monthly"):
        raise ValueError("Period must be weekly or monthly.")

    try:
        savings_target = float(data.get("savings_target") or 0)
    except (ValueError, TypeError):
        raise ValueError("Invalid savings target.")

    if savings_target < 0:
        raise ValueError("Savings target cannot be negative.")

    category_id = data.get("category_id") or None

    db = get_db()
    try:
        if category_id:
            category = db.execute("""
                SELECT id FROM categories
                WHERE id=? AND user_id=?
            """, (category_id, user_id)).fetchone()

            if not category:
                raise ValueError("Invalid category.")

        cur = db.execute("""
            INSERT INTO budgets
            (user_id, category_id, period, amount, savings_target)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, category_id, period, amount, savings_target))

        db.commit()

        row = db.execute("""
            SELECT b.*, c.name AS category
            FROM budgets b
            LEFT JOIN categories c ON c.id=b.category_id
            WHERE b.id=? AND b.user_id=?
        """, (cur.lastrowid, user_id)).fetchone()

        return dict(row)
    finally:
        db.close()


def list_budgets(user_id):
    db = get_db()
    try:
        rows = db.execute("""
            SELECT b.*, c.name AS category
            FROM budgets b
            LEFT JOIN categories c ON c.id=b.category_id
            WHERE b.user_id=?
            ORDER BY b.id DESC
        """, (user_id,)).fetchall()

        return [dict(row) for row in rows]
    finally:
        db.close()


def dashboard_summary(user_id):
    db = get_db()
    try:
        rows = db.execute("""
            SELECT type, COALESCE(SUM(amount), 0) AS total
            FROM transactions
            WHERE user_id=?
            GROUP BY type
        """, (user_id,)).fetchall()

        totals = {row["type"]: row["total"] for row in rows}

        income = totals.get("income", 0)
        expenses = totals.get("expense", 0)
        balance = income - expenses

        return {
            "total_income": round(income, 2),
            "total_expenses": round(expenses, 2),
            "net_balance": round(balance, 2),
            "savings": None
        }
    finally:
        db.close()


def analytics(user_id):
    db = get_db()
    today = date.today()

    try:
        rows = db.execute("""
            SELECT COALESCE(c.name, 'Uncategorized') AS category,
                   ROUND(SUM(t.amount), 2) AS total
            FROM transactions t
            LEFT JOIN categories c ON c.id=t.category_id
            WHERE t.user_id=? AND t.type='expense'
            GROUP BY category
            ORDER BY total DESC
        """, (user_id,)).fetchall()

        budgets = db.execute("""
            SELECT * FROM budgets
            WHERE user_id=?
        """, (user_id,)).fetchall()

        budget_results = []

        for budget in budgets:
            if budget["period"] == "weekly":
                start_date = (
                    today - timedelta(days=today.weekday())
                ).isoformat()
            else:
                start_date = today.replace(day=1).isoformat()

            query = """
                SELECT COALESCE(SUM(amount), 0) AS spent
                FROM transactions
                WHERE user_id=?
                  AND type='expense'
                  AND date>=?
                  AND date<=?
            """

            params = [
                user_id,
                start_date,
                today.isoformat()
            ]

            if budget["category_id"] is not None:
                query += " AND category_id=?"
                params.append(budget["category_id"])

            spent = db.execute(query, params).fetchone()["spent"]

            utilization = (
                spent / budget["amount"] * 100
                if budget["amount"] > 0 else 0
            )

            budget_results.append({
                "period": budget["period"],
                "amount": budget["amount"],
                "category_id": budget["category_id"],
                "spent": round(spent, 2),
                "utilization_percent": round(utilization, 1),
                "overspent": spent > budget["amount"]
            })

        return {
            "by_category": [dict(row) for row in rows],
            "budgets": budget_results
        }

    finally:
        db.close()


def export_transactions(user_id):
    rows = list_transactions(user_id)

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "id", "date", "type", "amount",
        "category", "description"
    ])

    for row in rows:
        writer.writerow([
            row["id"],
            row["date"],
            row["type"],
            row["amount"],
            row.get("category") or "",
            row["description"]
        ])

    return output.getvalue()

def update_category(user_id, category_id, data):
    name = (data.get("name") or "").strip()

    if not name:
        raise ValueError("Category name is required.")

    if len(name) > 40:
        raise ValueError("Category name must be 40 characters or less.")

    db = get_db()
    try:
        category = db.execute("""
            SELECT id FROM categories
            WHERE id=? AND user_id=?
        """, (category_id, user_id)).fetchone()

        if not category:
            return None

        db.execute("""
            UPDATE categories
            SET name=?
            WHERE id=? AND user_id=?
        """, (name, category_id, user_id))

        db.commit()

        return {"id": category_id, "name": name}

    except Exception as e:
        if "UNIQUE" in str(e):
            raise ValueError("Category already exists.")
        raise
    finally:
        db.close()


def delete_category(user_id, category_id):
    db = get_db()
    try:
        category = db.execute("""
            SELECT id FROM categories
            WHERE id=? AND user_id=?
        """, (category_id, user_id)).fetchone()

        if not category:
            return False

        used_transactions = db.execute("""
            SELECT COUNT(*) AS total FROM transactions
            WHERE category_id=? AND user_id=?
        """, (category_id, user_id)).fetchone()["total"]

        used_budgets = db.execute("""
            SELECT COUNT(*) AS total FROM budgets
            WHERE category_id=? AND user_id=?
        """, (category_id, user_id)).fetchone()["total"]

        if used_transactions or used_budgets:
            raise ValueError(
                "This category is being used by transactions or budgets. "
                "Remove those links first."
            )

        db.execute("""
            DELETE FROM categories
            WHERE id=? AND user_id=?
        """, (category_id, user_id))

        db.commit()
        return True

    finally:
        db.close()
