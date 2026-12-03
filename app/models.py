from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, field_validator, model_validator


class Item(BaseModel):
    description: str
    amount: float

    @field_validator("amount")
    @classmethod
    def amount_must_be_positive(cls, v):
        if v <= 0:
            raise ValueError("amount must be greater than 0")
        return v


class ApplicationRequest(BaseModel):
    applicant_name: str
    address: Optional[str] = None
    application_date: str  # ISO format: YYYY-MM-DD
    is_priority: bool = False
    remarks: Optional[str] = None
    reference_number: Optional[str] = None
    currency: str = "BDT"
    items: List[Item]

    @field_validator("application_date")
    @classmethod
    def date_must_be_valid_and_not_future(cls, v):
        try:
            d = datetime.strptime(v, "%Y-%m-%d").date()
        except ValueError:
            raise ValueError("application_date must be a valid date in YYYY-MM-DD format")
        if d > date.today():
            raise ValueError("application_date cannot be in the future")
        return v

    @model_validator(mode="after")
    def items_must_not_be_empty(self):
        if not self.items:
            raise ValueError("items cannot be empty")
        return self
