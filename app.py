import sqlite3
from flask import Flask, render_template, request, redirect, url_for, flash

from db import get_conn
from ai import suggest_category

app = Flask(__name__)
app.secret_key = "ecobuildops-demo-secret"


@app.get("/favicon.ico")
def favicon():
    return "", 204


@app.get("/apple-touch-icon.png")
@app.get("/apple-touch-icon-precomposed.png")
def apple_touch_icon():
    return "", 204


@app.get("/")
def index():
    return render_template("index.html")


# WASTE
@app.get("/waste")
def waste_list():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM waste_records ORDER BY id DESC").fetchall()
    return render_template("waste_list.html", rows=rows)


@app.get("/waste/new")
def waste_new():
    return render_template("waste_form.html", item=None)


@app.post("/waste/new")
def waste_create():
    project_name = request.form.get("project_name", "").strip()
    site = request.form.get("site", "").strip()
    description = request.form.get("description", "").strip()
    quantity = request.form.get("quantity", "0").strip()
    unit = (request.form.get("unit", "kg") or "kg").strip()

    if not project_name or not site or not description:
        flash("Заполни проект, площадку и описание.", "error")
        return redirect(url_for("waste_new"))

    qty_raw = (quantity or "0").replace(",", ".")
    try:
        qty = float(qty_raw)
    except ValueError:
        flash("Количество должно быть числом.", "error")
        return redirect(url_for("waste_new"))

    ai_cat = suggest_category(description)

    with get_conn() as conn:
        conn.execute(
            """INSERT INTO waste_records(project_name, site, description, ai_category, quantity, unit)
               VALUES(?,?,?,?,?,?)""",
            (project_name, site, description, ai_cat, qty, unit),
        )

    flash(f"Запись создана. AI-подсказка: {ai_cat}", "ok")
    return redirect(url_for("waste_list"))


@app.get("/waste/<int:waste_id>/delete")
def waste_delete(waste_id: int):
    try:
        with get_conn() as conn:
            conn.execute("DELETE FROM waste_records WHERE id = ?", (waste_id,))
        flash("Запись удалена.", "ok")
    except sqlite3.IntegrityError:
        flash("Нельзя удалить: отход используется в заявке.", "error")

    return redirect(url_for("waste_list"))


# REQUESTS
@app.get("/requests")
def request_list():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM disposal_requests ORDER BY id DESC").fetchall()
    return render_template("request_list.html", rows=rows)


@app.get("/requests/new")
def request_new():
    with get_conn() as conn:
        wastes = conn.execute(
            "SELECT id, description, ai_category FROM waste_records ORDER BY id DESC"
        ).fetchall()
    return render_template("request_form.html", wastes=wastes)


@app.post("/requests/new")
def request_create():
    project_name = request.form.get("project_name", "").strip()
    site = request.form.get("site", "").strip()
    planned_date = request.form.get("planned_date", "").strip()
    comment = request.form.get("comment", "").strip()
    waste_ids = request.form.getlist("waste_ids")

    if not project_name or not site or not planned_date:
        flash("Заполни проект, площадку и плановую дату.", "error")
        return redirect(url_for("request_new"))

    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO disposal_requests(project_name, site, planned_date, status, comment)
               VALUES(?,?,?,?,?)""",
            (project_name, site, planned_date, "DRAFT", comment),
        )
        req_id = cur.lastrowid

        for wid in waste_ids:
            conn.execute(
                "INSERT INTO request_items(request_id, waste_id) VALUES(?,?)",
                (req_id, int(wid)),
            )

    flash("Заявка создана (DRAFT).", "ok")
    return redirect(url_for("request_list"))


@app.get("/requests/<int:req_id>/approve")
def request_approve(req_id: int):
    with get_conn() as conn:
        conn.execute("UPDATE disposal_requests SET status='APPROVED' WHERE id=?", (req_id,))
    flash("Заявка согласована (APPROVED).", "ok")
    return redirect(url_for("request_list"))


@app.get("/requests/<int:req_id>/reject")
def request_reject(req_id: int):
    with get_conn() as conn:
        conn.execute("UPDATE disposal_requests SET status='REJECTED' WHERE id=?", (req_id,))
    flash("Заявка отклонена (REJECTED).", "ok")
    return redirect(url_for("request_list"))


# ACTS
@app.get("/acts")
def act_list():
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT a.*, r.project_name, r.site, r.status
               FROM disposal_acts a
               JOIN disposal_requests r ON r.id = a.request_id
               ORDER BY a.id DESC"""
        ).fetchall()

        approved = conn.execute(
            "SELECT * FROM disposal_requests WHERE status='APPROVED' ORDER BY id DESC"
        ).fetchall()

    return render_template("act_list.html", rows=rows, approved=approved)


@app.post("/acts/new")
def act_create():
    request_id = request.form.get("request_id", "").strip()
    carrier = request.form.get("carrier", "").strip()
    vehicle_plate = request.form.get("vehicle_plate", "").strip()
    actual_date = request.form.get("actual_date", "").strip()
    doc_number = request.form.get("doc_number", "").strip()

    if not request_id or not carrier or not vehicle_plate or not actual_date or not doc_number:
        flash("Заполни все поля акта.", "error")
        return redirect(url_for("act_list"))

    req_id = int(request_id)

    with get_conn() as conn:
        row = conn.execute(
            "SELECT status FROM disposal_requests WHERE id = ?", (req_id,)
        ).fetchone()

        if not row:
            flash("Заявка не найдена.", "error")
            return redirect(url_for("act_list"))

        if row["status"] != "APPROVED":
            flash("Акт можно создать только для заявки со статусом APPROVED.", "error")
            return redirect(url_for("act_list"))

        conn.execute(
            """INSERT INTO disposal_acts(request_id, carrier, vehicle_plate, actual_date, doc_number)
               VALUES(?,?,?,?,?)""",
            (req_id, carrier, vehicle_plate, actual_date, doc_number),
        )
        conn.execute("UPDATE disposal_requests SET status='DONE' WHERE id=?", (req_id,))

    flash("Акт создан. Заявка переведена в DONE.", "ok")
    return redirect(url_for("act_list"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)