import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["DATABASE_URL"] = "sqlite:///./test_resurs.sqlite3"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from database import Base, engine  # noqa: E402
from main import app  # noqa: E402
from tariffs import DEFAULT_TARIFFS, electricity_cost, gas_cost  # noqa: E402

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def test_electricity_tiers():
    t = DEFAULT_TARIFFS["electricity"]
    assert electricity_cost(150, t) == 150 * 650
    assert electricity_cost(350, t) == 200 * 650 + 150 * 900
    assert electricity_cost(700, t) == 200 * 650 + 300 * 900 + 200 * 1100


def test_gas_norm_by_season():
    t = DEFAULT_TARIFFS["gas"]
    assert gas_cost(120, 7, t) == 100 * 1100 + 20 * 2000   # yoz: me'yor 100 m³
    assert gas_cost(120, 1, t) == 120 * 1100               # qish: me'yor 500 m³


def add(resource, date, value, note=None):
    return client.post("/api/readings", json={"resource": resource, "date": date, "value": value, "note": note})


def test_analysis_flow():
    assert client.get("/api/analysis").json()["current"] is None

    for date, value in [("2026-08-31", 1000), ("2026-09-30", 1200), ("2026-10-31", 1400), ("2026-11-30", 1650)]:
        assert add("electricity", date, value).status_code == 200
    for date, value in [("2026-08-31", 100), ("2026-09-30", 110), ("2026-10-31", 120), ("2026-11-30", 140)]:
        add("water", date, value)

    client.post("/api/appliances", json={"name": "Konditsioner", "resource": "electricity",
                                         "rate": 2000, "hours_per_day": 3})
    client.post("/api/appliances", json={"name": "Televizor", "resource": "electricity",
                                         "rate": 100, "hours_per_day": 4})

    a = client.get("/api/analysis").json()
    assert [m["month"] for m in a["months"]] == ["2026-09", "2026-10", "2026-11"]
    nov = a["current"]["resources"]
    assert nov["electricity"] == {"amount": 250, "cost": 200 * 650 + 50 * 900}
    assert nov["water"]["amount"] == 20
    assert a["top_resource"]["resource"] == "electricity"
    assert any(x["resource"] == "water" for x in a["anomalies"])      # 20 m³ vs o'rtacha 10
    assert a["appliances"][0]["name"] == "Konditsioner"
    assert a["appliances"][0]["monthly_amount"] == 180
    texts = " ".join(t["text"] for t in a["tips"])
    assert "200 kVt·soatlik pog'onadan 50" in texts
    assert "Konditsioner" in texts


def test_reading_lower_than_previous_rejected():
    add("gas", "2026-10-31", 500)
    assert add("gas", "2026-11-30", 400).status_code == 400
    assert add("gas", "2026-11-30", 400, note="hisoblagich almashtirildi").status_code == 200


def test_tariffs_update_and_reset():
    r = client.put("/api/tariffs", json={"water": {"price": 5000}})
    assert r.json()["tariffs"]["water"]["price"] == 5000
    assert client.get("/api/estimate", params={"resource": "water", "amount": 10}).json()["cost"] == 50000
    bad = client.put("/api/tariffs", json={"electricity": {"tiers": [[500, 1], [200, 2]]}})
    assert bad.status_code == 400
    assert client.delete("/api/tariffs").json()["tariffs"]["water"]["price"] == DEFAULT_TARIFFS["water"]["price"]


def test_crud_and_dashboard():
    r = client.post("/api/appliances", json={"name": "Dazmol", "resource": "electricity", "rate": 2200, "hours_per_day": 0.5})
    aid = r.json()["id"]
    assert client.put(f"/api/appliances/{aid}", json={"name": "Dazmol", "resource": "electricity",
                                                      "rate": 2000, "hours_per_day": 0.5}).json()["rate"] == 2000
    assert client.delete(f"/api/appliances/{aid}").status_code == 200
    assert client.delete(f"/api/appliances/{aid}").status_code == 404
    assert client.post("/api/appliances", json={"name": "X", "resource": "oil", "rate": 1, "hours_per_day": 1}).status_code == 422
    assert "Smart" in client.get("/").text


def teardown_module():
    engine.dispose()
    Path("test_resurs.sqlite3").unlink(missing_ok=True)
