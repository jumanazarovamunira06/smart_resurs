# smart_resurs
aqlli tizim

**Smart Resurs** — uy xo'jaligidagi resurslar (elektr energiyasi, tabiiy gaz, suv) sarfini hisoblash,
qaysi resurs va qaysi qurilma eng ko'p pul yeyotganini aniqlash hamda xarajatni kamaytirish bo'yicha
tavsiyalar beradigan veb-ilova.

## Imkoniyatlar

- **Hisoblagich ko'rsatkichlari** — har oy elektr (kVt·soat), gaz va suv (m³) hisoblagichidagi raqamni kiritasiz,
  oylik sarf ikki ko'rsatkich farqidan avtomatik hisoblanadi.
- **Xarajat** — O'zbekistondagi aholi tariflari bo'yicha: elektrning pog'onali tarifi, gazning mavsumiy me'yori
  (isitish mavsumida 500 m³, boshqa oylarda 100 m³).
- **Tahlil** — oylik xarajat grafigi, resurslar ulushi, eng qimmat resurs, o'tgan oyga nisbatan o'zgarish.
- **Anomaliyalar** — sarf o'rtachadan 25% dan ko'p oshsa ogohlantiradi (masalan, suv sizib chiqishi).
- **Prognoz** — keyingi oy to'lovi (gaz uchun mavsum hisobga olinadi).
- **Qurilmalar reytingi** — quvvat × soat × 30 kun bo'yicha qaysi qurilma qancha so'm sarflashi.
- **Tejash tavsiyalari** — tarif pog'onasidan oshganda qancha tejash mumkinligi, gaz me'yoridan oshish,
  qurilmalarga mos maslahatlar (konditsioner, isitgich, lampochka, muzlatgich va h.k.).
- **Tariflar sozlamasi va kalkulyator** — narxlarni ilovaning o'zida o'zgartirish mumkin.

## Ishga tushirish

```bash
pip install -r requirements.txt
python seed.py            # ixtiyoriy: namuna ma'lumotlar
uvicorn main:app --reload
```

- Dashboard: http://127.0.0.1:8000/
- API hujjatlari: http://127.0.0.1:8000/docs
- Testlar: `pip install pytest && pytest -q tests`

## Tariflar

Standart qiymatlar `tariffs.py` faylida (2026-yil 1-iyundan, VMQ-243):

| Resurs | Tarif |
|---|---|
| Elektr | 0–200 kVt·soat — 650 so'm, 201–500 — 900, 501–1000 — 1 100, undan ortig'i — 1 650 (taxminiy) |
| Gaz | me'yor ichida 1 100 so'm/m³, me'yordan ortig'i — 2 000 so'm/m³ |
| Suv | 3 500 so'm/m³ — hududga qarab farq qiladi, kvitansiyangizdagi narxni kiriting |

## Tuzilishi

| Fayl | Vazifasi |
|---|---|
| `main.py` | FastAPI ilova, dashboard sahifasini beradi |
| `api.py` | `/api/readings`, `/api/appliances`, `/api/tariffs`, `/api/analysis`, `/api/estimate` |
| `analytics.py` | oylik sarf, xarajat, anomaliya, prognoz, qurilmalar reytingi, tavsiyalar |
| `tariffs.py` | tariflar va narx hisoblash |
| `models.py`, `schemas.py`, `database.py` | SQLAlchemy modellari, Pydantic sxemalari, SQLite ulanishi |
| `static/index.html` | dashboard (Chart.js grafiklari) |
| `seed.py` | namuna ma'lumotlar |
