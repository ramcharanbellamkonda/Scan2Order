# Run: pip install playwright && playwright install chromium && python test_e2e.py
import os, tempfile, threading
os.environ.update(DB_PATH=tempfile.mktemp(), OWNER_PASSWORD="test-password-1")
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright, expect
from app import app
srv = make_server("127.0.0.1", 5055, app, threaded=True)
threading.Thread(target=srv.serve_forever, daemon=True).start()
U = "http://127.0.0.1:5055"
with sync_playwright() as p:
    b = p.chromium.launch(); errors = []
    s = b.new_context(viewport={"width": 390, "height": 800}).new_page()
    o = b.new_context(viewport={"width": 390, "height": 800}).new_page()
    for pg in (s, o):
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.route("**/fonts.g*/**", lambda r: r.abort())
    assert s.request.get(U + "/api/owner/orders").status == 401
    o.goto(U + "/owner"); o.fill("input[type=password]", "test-password-1"); o.get_by_role("button", name="Log in").click()
    expect(o.get_by_text("No orders yet")).to_be_visible()
    for method, name in (("demo", "Asha"), ("counter", "Ravi")):
        s.goto(U); s.click("[aria-label='Add one Masala Dosa']"); s.click("[aria-label='Add one Tea']")
        s.click("text=View cart"); s.click("text=Go to checkout")
        s.get_by_label("Your name").fill(name); s.locator("select").select_option(method)
        s.click("text=Make Demo Payment" if method == "demo" else "text=Place order")
        expect(s.get_by_text("Order confirmed")).to_be_visible()
    s.screenshot(path="/tmp/student.png")
    expect(o.get_by_text("S2O-0002 Ravi")).to_be_visible(timeout=8000)   # arrives without refresh
    o.get_by_role("button", name="Mark cash received").click(); o.click("text=Yes, I received")
    expect(o.get_by_text("Paid (cash)")).to_be_visible()
    o.locator("select").first.select_option("Ready")
    expect(s.locator("b", has_text="Ready")).to_be_visible(timeout=11000)
    o.screenshot(path="/tmp/owner.png")
    o.get_by_role("button", name="Menu", exact=True).click()
    o.get_by_label("Name").fill("Upma"); o.get_by_label("Price").fill("35"); o.click("text=Save item")
    card = o.locator(".card.row", has_text="Upma"); expect(card).to_be_visible()
    card.get_by_text("Edit").click(); o.get_by_label("Price").fill("40"); o.click("text=Save item")
    expect(card).to_contain_text("₹40")
    card.get_by_text("Mark sold out").click(); expect(card).to_contain_text("Mark available")
    card.get_by_text("Delete").click(); card.get_by_text("Confirm delete").click(); expect(card).to_have_count(0)
    o.get_by_role("button", name="QR code").click(); expect(o.get_by_text(U + "/")).to_be_visible()
    assert o.request.get(U + "/api/owner/qr.png").headers["content-type"] == "image/png"
    assert not errors, errors
    print("ALL CHECKS PASSED")
srv.shutdown()
