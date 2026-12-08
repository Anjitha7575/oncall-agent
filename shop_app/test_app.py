from fastapi.testclient import TestClient   # calls your API in tests, no real server needed
from shop_app.app import app

client = TestClient(app)
ITEMS = [{"name": "pen", "price": 50, "qty": 2}]   # total = 100


def test_no_coupon():
    res = client.post("/cart/total", json={"items": ITEMS})
    assert res.json()["total"] == 100


def test_valid_coupon():
    res = client.post("/cart/total", json={"items": ITEMS, "coupon": "SAVE10"})
    assert res.json()["total"] == 90


def test_unknown_coupon_gives_400():
    res = client.post("/cart/total", json={"items": ITEMS, "coupon": "FAKE50"})
    assert res.status_code == 400

def test_small_case_coupon_gives_400():
    res = client.post("/cart/total", json={"items": ITEMS, "coupon": "save10"})
    assert res.status_code == 400