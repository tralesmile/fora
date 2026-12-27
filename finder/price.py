"""What a product costs at the buyer's door. Rules live in data/tax.json; site/site.js does the same sum in the browser."""


def door(price, rule):
    """{"vat", "duty", "fee", "total"}; duty None means customs applies but the rate depends on the product."""
    p = round(float(price), 2)
    if p <= rule["vat_free_to"]:
        return {"vat": 0.0, "duty": 0.0, "fee": 0.0, "total": p}
    duty = 0.0
    if p > rule["duty_free_to"]:
        if rule["duty"] is None or p > rule["duty_to"]:
            return {"vat": None, "duty": None, "fee": rule["fee"], "total": None}
        duty = p * rule["duty"]
    vat = (p + duty) * rule["vat"]
    return {"vat": round(vat, 2), "duty": round(duty, 2), "fee": rule["fee"], "total": round(p + duty + vat + rule["fee"], 2)}
