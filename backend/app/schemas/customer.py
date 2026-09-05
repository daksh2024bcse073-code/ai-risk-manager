"""Pydantic schemas for Customer CRUD."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class CustomerCreate(BaseModel):
    customer_ref: str = Field(..., max_length=64, examples=["CUST_00042"])
    signup_date: date
    country: str = Field(..., min_length=2, max_length=2, examples=["IN"])


class CustomerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_ref: str
    signup_date: date
    country: str
    created_at: datetime
    updated_at: datetime
