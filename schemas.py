from datetime import date as Date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ResourceType = Literal["electricity", "gas", "water"]


class ReadingCreate(BaseModel):
    resource: ResourceType
    date: Date
    value: float = Field(ge=0, description="Hisoblagichdagi ko'rsatkich")
    note: str | None = Field(default=None, max_length=200)


class ReadingOut(ReadingCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class ApplianceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    resource: ResourceType
    rate: float = Field(gt=0, description="Elektr uchun Vatt, gaz/suv uchun soatiga m³")
    hours_per_day: float = Field(ge=0, le=24)
    quantity: int = Field(default=1, ge=1, le=100)


class ApplianceOut(ApplianceCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class ElectricityTariff(BaseModel):
    tiers: list[tuple[float | None, float]] = Field(min_length=1)


class GasTariff(BaseModel):
    norm_heating: float = Field(ge=0)
    norm_other: float = Field(ge=0)
    price_in_norm: float = Field(ge=0)
    price_over_norm: float = Field(ge=0)


class WaterTariff(BaseModel):
    price: float = Field(ge=0)


class TariffsUpdate(BaseModel):
    electricity: ElectricityTariff | None = None
    gas: GasTariff | None = None
    water: WaterTariff | None = None
