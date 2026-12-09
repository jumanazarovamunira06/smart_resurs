"""Namuna ma'lumotlar: 6 oylik hisoblagich ko'rsatkichlari va uydagi qurilmalar.

Ishga tushirish:  python seed.py
"""
from datetime import date

from sqlalchemy import delete

from database import Base, Session, engine
from models import Appliance, Reading

Base.metadata.create_all(bind=engine)

# Oylik sarf (iyun → noyabr): elektr kVt·soat, gaz m³, suv m³
MONTHLY = {
    "electricity": [230, 310, 340, 260, 210, 285],
    "gas": [45, 30, 32, 40, 85, 310],
    "water": [9, 11, 12, 10, 9, 15],
}
START = {"electricity": 15420, "gas": 8210, "water": 640}
# Ko'rsatkichlar har oyning oxirgi kuni olinadi
DATES = [date(2026, 5, 31), date(2026, 6, 30), date(2026, 7, 31), date(2026, 8, 31),
         date(2026, 9, 30), date(2026, 10, 31), date(2026, 11, 30)]

APPLIANCES = [
    ("Muzlatgich", "electricity", 150, 24, 1),
    ("Konditsioner", "electricity", 1800, 2, 1),
    ("Kir yuvish mashinasi", "electricity", 2000, 0.7, 1),
    ("Elektr choynak", "electricity", 2000, 0.5, 1),
    ("Televizor", "electricity", 120, 5, 1),
    ("Lampochka (oddiy)", "electricity", 75, 6, 4),
    ("Dazmol", "electricity", 2200, 0.3, 1),
    ("Gaz kotyol (isitish)", "gas", 1.2, 9, 1),
    ("Gaz plita", "gas", 0.4, 2, 1),
    ("Dush", "water", 0.6, 0.5, 1),
]


def main():
    with Session() as db:
        db.execute(delete(Reading))
        db.execute(delete(Appliance))
        for resource, usages in MONTHLY.items():
            value = START[resource]
            db.add(Reading(resource=resource, date=DATES[0], value=value))
            for d, used in zip(DATES[1:], usages):
                value += used
                db.add(Reading(resource=resource, date=d, value=value))
        for name, resource, rate, hours, qty in APPLIANCES:
            db.add(Appliance(name=name, resource=resource, rate=rate, hours_per_day=hours, quantity=qty))
        db.commit()
    print("Namuna ma'lumotlar qo'shildi.")


if __name__ == "__main__":
    main()
