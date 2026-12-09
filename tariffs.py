"""
Aholi uchun kommunal tariflar (so'm, QQS bilan).

Elektr energiyasi va gaz — VMQ-243 (15.05.2026), 2026-yil 1-iyundan amalda.
Elektr: "boshqa maishiy iste'molchilar" (aholining asosiy qismi) uchun pog'onali tarif.
Gaz: bazaviy me'yor ichida 1 100 so'm/m³; me'yordan ortig'i — 2 000 so'm/m³.
Suv tarifi hududga qarab farq qiladi — o'z kvitansiyangizdagi narxni kiriting.

Tariflarni ilova ichidan ham o'zgartirsa bo'ladi: PUT /api/tariffs
"""
import copy

RESOURCES = {
    "electricity": {"name": "Elektr energiyasi", "unit": "kVt·soat", "color": "#f2b705"},
    "gas": {"name": "Tabiiy gaz", "unit": "m³", "color": "#e8590c"},
    "water": {"name": "Suv", "unit": "m³", "color": "#1c7ed6"},
}

# Isitish mavsumi oylari (gaz me'yori shu oylarda yuqori)
HEATING_MONTHS = [11, 12, 1, 2, 3]

DEFAULT_TARIFFS = {
    "electricity": {
        # [pog'ona yuqori chegarasi (oylik, kVt·soat), 1 birlik narxi]; None — cheksiz
        "tiers": [[200, 650], [500, 900], [1000, 1100], [None, 1650]],
    },
    "gas": {
        "norm_heating": 500,     # isitish mavsumida oylik me'yor, m³
        "norm_other": 100,       # boshqa oylarda, m³
        "price_in_norm": 1100,
        "price_over_norm": 2000,
    },
    "water": {
        "price": 3500,           # 1 m³ uchun — kvitansiyangizdagi narxga almashtiring
    },
}


def merge_tariffs(saved: dict | None) -> dict:
    tariffs = copy.deepcopy(DEFAULT_TARIFFS)
    for resource, values in (saved or {}).items():
        if resource in tariffs and isinstance(values, dict):
            tariffs[resource].update(values)
    return tariffs


def electricity_cost(kwh: float, tariff: dict) -> float:
    cost, prev_limit = 0.0, 0.0
    for limit, price in tariff["tiers"]:
        upper = kwh if limit is None else min(kwh, limit)
        if upper > prev_limit:
            cost += (upper - prev_limit) * price
        if limit is None or kwh <= limit:
            break
        prev_limit = limit
    return cost


def gas_norm(month: int, tariff: dict) -> float:
    return tariff["norm_heating"] if month in HEATING_MONTHS else tariff["norm_other"]


def gas_cost(m3: float, month: int, tariff: dict) -> float:
    norm = gas_norm(month, tariff)
    in_norm = min(m3, norm)
    return in_norm * tariff["price_in_norm"] + max(m3 - norm, 0) * tariff["price_over_norm"]


def cost(resource: str, amount: float, month: int, tariffs: dict) -> float:
    if amount <= 0:
        return 0.0
    if resource == "electricity":
        return electricity_cost(amount, tariffs["electricity"])
    if resource == "gas":
        return gas_cost(amount, month, tariffs["gas"])
    return amount * tariffs["water"]["price"]


def marginal_price(resource: str, monthly_amount: float, month: int, tariffs: dict) -> float:
    """Oydagi oxirgi birlik narxi — tejalgan har bir birlik shuncha pul qaytaradi."""
    if resource == "electricity":
        for limit, price in tariffs["electricity"]["tiers"]:
            if limit is None or monthly_amount <= limit:
                return price
    if resource == "gas":
        t = tariffs["gas"]
        return t["price_over_norm"] if monthly_amount > gas_norm(month, t) else t["price_in_norm"]
    return tariffs["water"]["price"]
