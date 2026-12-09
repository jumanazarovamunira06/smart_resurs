"""Iste'mol, xarajat, anomaliyalar, prognoz va tejash tavsiyalarini hisoblash."""
from collections import defaultdict
from datetime import date

from tariffs import HEATING_MONTHS, RESOURCES, cost, gas_norm, marginal_price

DAYS_IN_MONTH = 30


def month_key(d: date) -> str:
    return f"{d.year}-{d.month:02d}"


def is_heating(month_num: int) -> bool:
    return month_num in HEATING_MONTHS


def same_season(row: dict, month_num: int) -> bool:
    return is_heating(int(row["month"][-2:])) == is_heating(month_num)


def monthly_consumption(readings) -> dict[str, dict[str, float]]:
    """
    Ketma-ket ikki ko'rsatkich farqi — shu oraliqdagi sarf.
    Sarf keyingi ko'rsatkich olingan oyga yoziladi.
    Natija: {"2026-11": {"electricity": 240.0, ...}, ...}
    """
    by_resource = defaultdict(list)
    for r in readings:
        by_resource[r.resource].append(r)

    result: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for resource, items in by_resource.items():
        items.sort(key=lambda r: (r.date, r.id))
        for prev, cur in zip(items, items[1:]):
            used = cur.value - prev.value
            if used >= 0:  # hisoblagich almashtirilgan bo'lsa (manfiy farq) — o'tkazib yuboriladi
                result[month_key(cur.date)][resource] += used
    return {m: dict(v) for m, v in sorted(result.items())}


def monthly_report(readings, tariffs: dict) -> list[dict]:
    report = []
    for month, usage in monthly_consumption(readings).items():
        month_num = int(month[-2:])
        row = {"month": month, "resources": {}, "total_cost": 0.0}
        for resource in RESOURCES:
            amount = round(usage.get(resource, 0.0), 2)
            c = round(cost(resource, amount, month_num, tariffs))
            row["resources"][resource] = {"amount": amount, "cost": c}
            row["total_cost"] += c
        row["total_cost"] = round(row["total_cost"])
        report.append(row)
    return report


def appliance_monthly_usage(appliance) -> float:
    per_hour = appliance.rate / 1000 if appliance.resource == "electricity" else appliance.rate
    return per_hour * appliance.hours_per_day * appliance.quantity * DAYS_IN_MONTH


def appliance_ranking(appliances, last_usage: dict[str, float], month: int, tariffs: dict) -> list[dict]:
    rows = []
    for a in appliances:
        amount = appliance_monthly_usage(a)
        price = marginal_price(a.resource, last_usage.get(a.resource, amount), month, tariffs)
        rows.append({
            "id": a.id,
            "name": a.name,
            "resource": a.resource,
            "monthly_amount": round(amount, 1),
            "monthly_cost": round(amount * price),
        })
    rows.sort(key=lambda r: r["monthly_cost"], reverse=True)
    total = sum(r["monthly_cost"] for r in rows) or 1
    for r in rows:
        r["share"] = round(r["monthly_cost"] / total * 100, 1)
    return rows


APPLIANCE_TIPS = [
    (("konditsioner", "kondisioner", "split"),
     "Konditsionerni 24–26 °C da ishlating: har 1 °C pasaytirish sarfni ~7–10% oshiradi. Filtrni oyda bir tozalang."),
    (("isitgich", "obogrevatel", "radiator", "pech", "teng"),
     "Elektr isitgich eng ko'p tok yeydigan qurilmalardan. Termostatli rejimdan foydalaning, eshik-derazalar tirqishini yoping."),
    (("kir yuv", "stiral"),
     "Kir yuvish mashinasini to'liq yuklab, 30–40 °C rejimda yuving — suvni isitishga ketadigan tok ancha kamayadi."),
    (("muzlatgich", "xolodil", "sovutgich"),
     "Muzlatgichni issiq joydan (pech, quyosh nuri) uzoqroq qo'ying, eshik rezinasini tekshiring, muzini vaqtida eriting."),
    (("dazmol",),
     "Kiyimlarni bir yo'la ko'proq dazmollang — dazmolni har safar qayta qizdirish ortiqcha tok sarflaydi."),
    (("choynak", "chaynik"),
     "Elektr choynakda faqat kerakli miqdordagi suvni qaynating."),
    (("lampa", "lampochka", "chiroq", "yoritish"),
     "Oddiy lampochkalarni LED lampaga almashtiring — yoritish uchun sarf ~5–8 baravar kamayadi."),
    (("televizor", "kompyuter", "noutbuk", "router", "pristavka"),
     "Kechasi televizor va kompyuterni kutish rejimida emas, butunlay o'chiring (uzaytirgichni o'chirish qulay)."),
    (("kotyol", "qozon", "kolonka"),
     "Gaz kotyoli va kolonkani mavsum boshida ustaga tekshirtiring; issiq suv haroratini 50–55 °C qilib qo'ying."),
    (("plita", "gaz plita"),
     "Ovqatni qopqoq bilan pishiring va olov idish tagidan chiqib ketmasin — gaz 20–30% kam sarflanadi."),
    (("dush", "vanna", "jo'mrak", "kran", "unitaz"),
     "Tejamkor dush boshchasi va jo'mrak nasadkalari suv sarfini 30–50% kamaytiradi."),
]


def tips_for(appliance_name: str) -> str | None:
    name = appliance_name.lower()
    for keywords, tip in APPLIANCE_TIPS:
        if any(k in name for k in keywords):
            return tip
    return None


def analyze(readings, appliances, tariffs: dict) -> dict:
    report = monthly_report(readings, tariffs)
    result = {
        "months": report,
        "current": None,
        "cost_share": [],
        "top_resource": None,
        "anomalies": [],
        "forecast": None,
        "appliances": [],
        "tips": [],
    }
    if not report:
        result["tips"].append({
            "level": "info",
            "text": "Kamida ikki oylik hisoblagich ko'rsatkichini kiriting — shunda sarf va xarajat hisoblanadi.",
        })
        result["appliances"] = appliance_ranking(appliances, {}, date.today().month, tariffs)
        return result

    current = report[-1]
    month_num = int(current["month"][-2:])
    previous = report[:-1][-6:]
    result["current"] = current

    # Xarajat ulushi va eng qimmat resurs
    total = current["total_cost"] or 1
    shares = [
        {
            "resource": res,
            "name": RESOURCES[res]["name"],
            "cost": data["cost"],
            "share": round(data["cost"] / total * 100, 1),
        }
        for res, data in current["resources"].items()
    ]
    shares.sort(key=lambda s: s["cost"], reverse=True)
    result["cost_share"] = shares
    if shares[0]["cost"] > 0:
        result["top_resource"] = shares[0]

    # Anomaliya: o'rtachadan 25% dan ko'p o'sish (gaz — faqat shu mavsumdagi oylar bilan solishtiriladi)
    for res in RESOURCES:
        history = [m["resources"][res]["amount"] for m in previous
                   if m["resources"][res]["amount"] > 0 and (res != "gas" or same_season(m, month_num))]
        now = current["resources"][res]["amount"]
        if len(history) >= 2 and now > 0:
            avg = sum(history) / len(history)
            change = (now - avg) / avg * 100 if avg else 0
            if change >= 25:
                result["anomalies"].append({
                    "resource": res,
                    "name": RESOURCES[res]["name"],
                    "current": now,
                    "average": round(avg, 1),
                    "change_percent": round(change, 1),
                })

    # Prognoz: oxirgi 3 oy o'rtachasi (gaz — keyingi oy bilan bir mavsumdagi oylar)
    next_month = month_num % 12 + 1
    forecast = {"month_number": next_month, "resources": {}, "total_cost": 0}
    for res in RESOURCES:
        basis = report[-3:]
        if res == "gas":
            basis = [m for m in basis if same_season(m, next_month)] or [current]
        amount = round(sum(m["resources"][res]["amount"] for m in basis) / len(basis), 1)
        c = round(cost(res, amount, next_month, tariffs))
        forecast["resources"][res] = {"amount": amount, "cost": c}
        forecast["total_cost"] += c
    result["forecast"] = forecast

    # Qurilmalar reytingi
    last_usage = {res: d["amount"] for res, d in current["resources"].items()}
    result["appliances"] = appliance_ranking(appliances, last_usage, month_num, tariffs)

    # ── Tavsiyalar ──
    tips = result["tips"]
    kwh = current["resources"]["electricity"]["amount"]
    tiers = tariffs["electricity"]["tiers"]
    for i, (limit, price) in enumerate(tiers[:-1]):
        next_limit = tiers[i + 1][0]
        if limit is not None and kwh > limit and (next_limit is None or kwh <= next_limit):
            over = kwh - limit
            saving = cost("electricity", kwh, month_num, tariffs) - cost("electricity", limit, month_num, tariffs)
            tips.append({
                "level": "warning",
                "text": (f"Elektr sarfi {kwh:.0f} kVt·soat — {limit} kVt·soatlik pog'onadan {over:.0f} kVt·soat oshgan. "
                         f"Shu chegaradan oshmaslik oyiga ~{saving:,.0f} so'm tejaydi "
                         f"(kuniga ~{over / DAYS_IN_MONTH:.1f} kVt·soat kamroq).").replace(",", " "),
            })
            break

    m3 = current["resources"]["gas"]["amount"]
    norm = gas_norm(month_num, tariffs["gas"])
    if m3 > norm:
        over = m3 - norm
        extra = over * (tariffs["gas"]["price_over_norm"] - tariffs["gas"]["price_in_norm"])
        tips.append({
            "level": "warning",
            "text": (f"Gaz sarfi {m3:.0f} m³ — oylik me'yordan ({norm} m³) {over:.0f} m³ ko'p. "
                     f"Me'yordan ortiq gaz qimmatroq: shu oyda ~{extra:,.0f} so'm ortiqcha to'lov.").replace(",", " "),
        })

    for a in result["anomalies"]:
        unit = RESOURCES[a["resource"]]["unit"]
        text = (f"{a['name']} sarfi o'rtachadan {a['change_percent']:g}% ko'p "
                f"({a['current']:g} {unit}, o'rtacha {a['average']:g} {unit}).")
        if a["resource"] == "water":
            text += " Jo'mrak, unitaz va quvurlardan suv sizib chiqmayotganini tekshiring."
        elif a["resource"] == "gas" and month_num not in (11, 12, 1, 2, 3):
            text += " Isitish mavsumi bo'lmasa ham gaz ko'p ketmoqda — kotyol va plita sozligini tekshiring."
        else:
            text += " Yangi qurilma qo'shilgan yoki biror qurilma uzoq ishlab qolgan bo'lishi mumkin."
        tips.append({"level": "danger", "text": text})

    seen = set()
    for app in result["appliances"][:5]:
        tip = tips_for(app["name"])
        if tip and tip not in seen:
            seen.add(tip)
            tips.append({"level": "info", "text": f"{app['name']} ({app['share']}% xarajat): {tip}"})

    if result["top_resource"]:
        top = result["top_resource"]
        tips.insert(0, {
            "level": "info",
            "text": f"Eng ko'p xarajat — {top['name'].lower()}: {top['cost']:,} so'm (umumiyning {top['share']}%).".replace(",", " "),
        })
    if len(tips) == 1:
        tips.append({"level": "success", "text": "Sarf me'yorda, hech qanday keskin o'sish yo'q. Shunday davom eting!"})
    return result
