from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

COUPONS = {
    "SAVE10" : 10,
    "SAVE20" : 20
}

class CartItem(BaseModel):
    name: str
    qty: int
    price: float

class Cart(BaseModel):
    items: list[CartItem]
    coupon: str | None = None

def apply_coupons(total: float, coupon: str| None) -> float :
    if coupon is None:
        return total
    percent = COUPONS.get(coupon)
    if percent is None:
        raise HTTPException(status_code=400, detail="Invalid coupon")
    return round(total * (100 - percent)/100, 2)

@app.post("/cart/total")
def give_total(cart: Cart):
    total_sum = sum(item.qty * item.price  for item in cart.items)
    return {"total": apply_coupons(total_sum, cart.coupon)}
