
from flask import Flask, request, jsonify, send_from_directory, Response
from flask_cors import CORS
from backend.database import init_db, get_db
from backend.auth import register_user, login_user, token_required
from backend.services import (
    create_transaction, list_transactions, update_transaction, delete_transaction,
    create_category, list_categories, update_category, delete_category,
    create_budget, list_budgets,
    dashboard_summary, analytics, export_transactions
)

app = Flask(__name__, static_folder="frontend", static_url_path="")
CORS(app)
init_db()


@app.get("/")
def home():
    return send_from_directory("frontend", "index.html")


@app.post("/api/register")
def register():
    data = request.get_json(silent=True) or {}
    try:
        user = register_user(data.get("username", ""), data.get("password", ""))
        return jsonify({"message": "Account created", "user": user}), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    try:
        return jsonify(login_user(data.get("username", ""), data.get("password", "")))
    except ValueError as e:
        return jsonify({"error": str(e)}), 401


@app.get("/api/me")
@token_required
def me(user_id):
    db = get_db()
    try:
        user = db.execute(
            "SELECT id, username FROM users WHERE id=?", (user_id,)
        ).fetchone()
        if not user:
            return jsonify({"error": "User not found"}), 404
        return jsonify(dict(user))
    finally:
        db.close()


@app.route("/api/transactions", methods=["GET", "POST"])
@token_required
def transactions(user_id):
    if request.method == "GET":
        return jsonify(list_transactions(user_id))

    try:
        item = create_transaction(
            user_id, request.get_json(silent=True) or {}
        )
        return jsonify(item), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/transactions/<int:transaction_id>", methods=["PUT", "DELETE"])
@token_required
def transaction_detail(user_id, transaction_id):
    if request.method == "DELETE":
        if delete_transaction(user_id, transaction_id):
            return jsonify({"message": "Transaction deleted"})
        return jsonify({"error": "Transaction not found"}), 404

    try:
        item = update_transaction(
            user_id, transaction_id, request.get_json(silent=True) or {}
        )
        if item is None:
            return jsonify({"error": "Transaction not found"}), 404
        return jsonify(item)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/categories", methods=["GET", "POST"])
@token_required
def categories(user_id):
    if request.method == "GET":
        return jsonify(list_categories(user_id))

    try:
        return jsonify(
            create_category(user_id, request.get_json(silent=True) or {})
        ), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/categories/<int:category_id>", methods=["PUT", "DELETE"])
@token_required
def category_detail(user_id, category_id):
    if request.method == "PUT":
        try:
            item = update_category(
                user_id, category_id, request.get_json(silent=True) or {}
            )
            if item is None:
                return jsonify({"error": "Category not found"}), 404
            return jsonify(item)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400

    try:
        deleted = delete_category(user_id, category_id)
        if not deleted:
            return jsonify({"error": "Category not found"}), 404
        return jsonify({"message": "Category deleted"})
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/budgets", methods=["GET", "POST"])
@token_required
def budgets(user_id):
    if request.method == "GET":
        return jsonify(list_budgets(user_id))

    try:
        return jsonify(
            create_budget(user_id, request.get_json(silent=True) or {})
        ), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@app.get("/api/dashboard")
@token_required
def dashboard(user_id):
    return jsonify(dashboard_summary(user_id))


@app.get("/api/analytics")
@token_required
def analytics_route(user_id):
    return jsonify(analytics(user_id))


@app.get("/api/export.csv")
@token_required
def export_csv(user_id):
    csv_text = export_transactions(user_id)
    return Response(
        csv_text,
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=smartfinance_report.csv"
        }
    )


@app.get("/api/health")
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
