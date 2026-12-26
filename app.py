import os, io, json, sqlite3, secrets, hmac, time
from datetime import datetime, timedelta, timezone
from functools import wraps
import qrcode
from flask import Flask, request, jsonify, session, g, send_file, send_from_directory
from werkzeug.middleware.proxy_fix import ProxyFix

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.environ.get("DB_PATH", os.path.join(BASE, "scan2order.db"))
SHOP = os.environ.get("SHOP_NAME", "Sri Sai Tiffin Centre")
DEMO = os.environ.get("DEMO_PAYMENT", "1") == "1"
STATUSES = ["Pending", "Preparing", "Ready", "Completed"]
IST = timezone(timedelta(hours=5, minutes=30))

app = Flask(__name__, static_folder=os.path.join(BASE, "static"))
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
app.config.update(SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
    SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE") == "1", MAX_CONTENT_LENGTH=20000)

def connect():
    c = sqlite3.connect(DB, timeout=10)
    c.row_factory = sqlite3.Row
    return c

def db():
    if "db" not in g: g.db = connect()
    return g.db

@app.teardown_appcontext
def close(_):
    if "db" in g: g.db.close()

def init_db():
    c = connect()
    c.execute("BEGIN IMMEDIATE")
    fresh = not c.execute("SELECT 1 FROM sqlite_master WHERE name='menu'").fetchone()
    c.execute("CREATE TABLE IF NOT EXISTS menu(id INTEGER PRIMARY KEY, name TEXT, price INTEGER, emoji TEXT, image TEXT, available INTEGER)")
    c.execute("""CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY AUTOINCREMENT, token TEXT UNIQUE, name TEXT,
        table_no TEXT, items TEXT, total INTEGER, method TEXT, paid INTEGER, status TEXT, created TEXT)""")
    if fresh:
        for n, p, e in [("Idli (3 pcs)",30,"⚪"),("Masala Dosa",50,"🫓"),("Poori (3 pcs)",45,"🫓"),
                        ("Veg Meals",90,"🍛"),("Medu Vada (2 pcs)",35,"🍩"),("Tea",12,"🍵")]:
            c.execute("INSERT INTO menu(name,price,emoji,image,available) VALUES(?,?,?,'',1)", (n, p, e))
    c.commit(); c.close()
init_db()

def bad(msg, code=400): return jsonify(error=msg), code

def body():
    d = request.get_json(silent=True)
    return d if isinstance(d, dict) else {}

def owner(f):
    @wraps(f)
    def wrap(*a, **k):
        if not session.get("owner"): return bad("Please log in.", 401)
        return f(*a, **k)
    return wrap

def order_json(r, private=False):
    d = dict(r); d["items"] = json.loads(d["items"]); d["code"] = f"S2O-{r['id']:04d}"
    if private: d.pop("token")
    return d

@app.get("/")
@app.get("/owner")
def page(): return send_from_directory(app.static_folder, "index.html")

@app.get("/api/menu")
def menu():
    return jsonify(shop=SHOP, demo=DEMO, items=[dict(r) for r in db().execute("SELECT * FROM menu ORDER BY id")])

@app.post("/api/orders")
def create_order():
    d = body()
    name = str(d.get("name", "")).strip()
    table = str(d.get("table", "")).strip()
    method, cart = d.get("method"), d.get("cart")
    if not 2 <= len(name) <= 40: return bad("Enter your name (2 to 40 letters).")
    if len(table) > 6 or (table and not table.isalnum()): return bad("Table number: up to 6 letters or digits.")
    if method not in ("demo", "counter") or (method == "demo" and not DEMO): return bad("Choose a payment option.")
    if not isinstance(cart, list) or not 1 <= len(cart) <= 30: return bad("Your cart is empty.")
    items, total, seen = [], 0, set()
    for line in cart:
        if not isinstance(line, dict): return bad("Invalid cart.")
        i, q = line.get("id"), line.get("qty")
        if type(i) is not int or type(q) is not int or not 1 <= q <= 20 or i in seen or not 0 < i < 10**9:
            return bad("Quantity must be 1 to 20 per item.")
        seen.add(i)
        m = db().execute("SELECT * FROM menu WHERE id=? AND available=1", (i,)).fetchone()
        if not m: return bad("An item just became unavailable. Please check your cart.", 409)
        items.append({"name": m["name"], "price": m["price"], "qty": q}); total += m["price"] * q
    token = secrets.token_urlsafe(18)
    # Price and payment state are decided here, never taken from the browser.
    # "demo" is a simulation: no money moves.
    cur = db().execute("INSERT INTO orders(token,name,table_no,items,total,method,paid,status,created) VALUES(?,?,?,?,?,?,?,?,?)",
        (token, name, table, json.dumps(items), total, method, int(method == "demo"), "Pending",
         datetime.now(IST).isoformat(timespec="seconds")))
    db().commit()
    return jsonify(order_json(db().execute("SELECT * FROM orders WHERE id=?", (cur.lastrowid,)).fetchone())), 201

@app.get("/api/track/<token>")
def track(token):
    r = db().execute("SELECT * FROM orders WHERE token=?", (token,)).fetchone()
    return jsonify(order_json(r, True)) if r else bad("Order not found.", 404)

fails = {}
@app.post("/api/owner/login")
def login():
    pw = os.environ.get("OWNER_PASSWORD", "")
    if len(pw) < 8: return bad("Set OWNER_PASSWORD (8+ characters) on the server.", 503)
    ip, now = request.remote_addr, time.time()
    recent = [t for t in fails.get(ip, []) if now - t < 300]
    if len(recent) >= 5: return bad("Too many attempts. Wait 5 minutes.", 429)
    if not hmac.compare_digest(str(body().get("password", "")).encode(), pw.encode()):
        fails[ip] = recent + [now]
        return bad("Wrong password.", 401)
    session["owner"] = True
    return jsonify(ok=True)

@app.post("/api/owner/logout")
def logout():
    session.clear(); return jsonify(ok=True)

@app.get("/api/owner/orders")
@owner
def orders():
    today = datetime.now(IST).date().isoformat()
    # Today's orders, plus older ones that are still open or unpaid.
    rows = db().execute("SELECT * FROM orders WHERE created>=? OR status!='Completed' OR paid=0 ORDER BY id DESC", (today,)).fetchall()
    t = [r for r in rows if r["created"].startswith(today)]
    return jsonify(orders=[order_json(r, True) for r in rows], stats={
        "count": len(t),
        "cash": sum(r["total"] for r in t if r["paid"] and r["method"] == "counter"),
        "demo": sum(r["total"] for r in t if r["method"] == "demo"),
        "unpaid": sum(r["total"] for r in t if not r["paid"])})

@app.patch("/api/owner/orders/<int:oid>")
@owner
def update_order(oid):
    d = body()
    if d.get("status") in STATUSES:
        cur = db().execute("UPDATE orders SET status=? WHERE id=?", (d["status"], oid))
    elif d.get("cash_received") is True:
        cur = db().execute("UPDATE orders SET paid=1 WHERE id=? AND method='counter'", (oid,))
    else: return bad("Nothing to update.")
    db().commit()
    return jsonify(ok=True) if cur.rowcount else bad("Order not found.", 404)

@app.post("/api/owner/menu")
@app.put("/api/owner/menu/<int:mid>")
@owner
def save_item(mid=None):
    d = body()
    name, price = str(d.get("name", "")).strip(), d.get("price")
    emoji = str(d.get("emoji", "")).strip()[:4] or "🍽️"
    image = str(d.get("image", "")).strip()
    if not 2 <= len(name) <= 40: return bad("Item name: 2 to 40 characters.")
    if type(price) is not int or not 1 <= price <= 10000: return bad("Price must be whole rupees, 1 to 10000.")
    if image and (not image.startswith("https://") or len(image) > 500): return bad("Photo link must start with https://")
    vals = (name, price, emoji, image, int(bool(d.get("available", True))))
    if mid is None: db().execute("INSERT INTO menu(name,price,emoji,image,available) VALUES(?,?,?,?,?)", vals)
    elif not db().execute("UPDATE menu SET name=?,price=?,emoji=?,image=?,available=? WHERE id=?", vals + (mid,)).rowcount:
        return bad("Item not found.", 404)
    db().commit(); return jsonify(ok=True)

@app.delete("/api/owner/menu/<int:mid>")
@owner
def delete_item(mid):
    db().execute("DELETE FROM menu WHERE id=?", (mid,)); db().commit(); return jsonify(ok=True)

def public_url(): return os.environ.get("PUBLIC_URL", request.url_root).rstrip("/") + "/"

@app.get("/api/owner/qr-url")
@owner
def qr_url(): return jsonify(url=public_url())

@app.get("/api/owner/qr.png")
@owner
def qr():
    buf = io.BytesIO(); qrcode.make(public_url(), box_size=12, border=4).save(buf, "PNG"); buf.seek(0)
    return send_file(buf, mimetype="image/png", download_name="scan2order-qr.png",
                     as_attachment="download" in request.args)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
