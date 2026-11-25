from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class InventoryItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=150)
    quantity: int = Field(ge=0)
    reorder_point: int = Field(ge=0)
    location_id: int = Field(gt=0)

    @field_validator("sku", "name")
    @classmethod
    def normalize_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank")
        return value


class InventoryItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku: str | None = Field(default=None, min_length=1, max_length=100)
    name: str | None = Field(default=None, min_length=1, max_length=150)
    reorder_point: int | None = Field(default=None, ge=0)
    location_id: int | None = Field(default=None, gt=0)

    @field_validator("sku", "name")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            raise ValueError("This field cannot be null")
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank")
        return value

    @field_validator("reorder_point", "location_id")
    @classmethod
    def reject_null_numbers(cls, value: int | None) -> int:
        if value is None:
            raise ValueError("This field cannot be null")
        return value


class StockAdjustment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    delta: int
    reason: Literal[
        "received",
        "sale",
        "damaged",
        "count_correction",
        "transfer",
    ]
    note: str | None = None
