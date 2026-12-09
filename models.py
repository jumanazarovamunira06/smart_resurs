from datetime import date

from sqlalchemy import Date, Float, Integer, String, JSON
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class Reading(Base):
    """Hisoblagich ko'rsatkichi (elektr — kVt·soat, gaz va suv — m³)."""
    __tablename__ = "readings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    resource: Mapped[str] = mapped_column(String(20), index=True)
    date: Mapped[date] = mapped_column(Date, index=True)
    value: Mapped[float] = mapped_column(Float)
    note: Mapped[str | None] = mapped_column(String(200), nullable=True)


class Appliance(Base):
    """Uydagi qurilma: soatiga qancha resurs sarflashi va kuniga necha soat ishlashi."""
    __tablename__ = "appliances"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    resource: Mapped[str] = mapped_column(String(20))
    # elektr uchun — Vatt, gaz va suv uchun — soatiga m³
    rate: Mapped[float] = mapped_column(Float)
    hours_per_day: Mapped[float] = mapped_column(Float)
    quantity: Mapped[int] = mapped_column(Integer, default=1)


class Setting(Base):
    """Kalit-qiymat sozlamalar (masalan, foydalanuvchi o'zgartirgan tariflar)."""
    __tablename__ = "settings"

    key: Mapped[str] = mapped_column(String(50), primary_key=True)
    value: Mapped[dict] = mapped_column(JSON)
