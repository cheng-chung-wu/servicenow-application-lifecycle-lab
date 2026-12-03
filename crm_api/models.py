"""Customer input validation and response models."""

import re
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class CustomerFields(BaseModel):
    model_config = ConfigDict(extra="forbid")

    @field_validator("name", check_fields=False)
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name must not be blank")
        return value

    @field_validator("email", check_fields=False)
    @classmethod
    def validate_email(cls, value: str) -> str:
        # Basic lab validation, not full RFC mailbox validation. Preserve casing.
        if not re.fullmatch(r"[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+", value):
            raise ValueError("Email must have a valid address format")
        return value


class CustomerCreate(CustomerFields):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=1, max_length=254)
    company: str | None = Field(default=None, max_length=150)
    external_id: str | None = Field(default=None, max_length=150)


class CustomerUpdate(CustomerFields):
    # Defaults allow omission; explicit null is rejected for required fields below.
    name: str | None = Field(default=None, min_length=1, max_length=100)
    email: str | None = Field(default=None, min_length=1, max_length=254)
    company: str | None = Field(default=None, max_length=150)
    external_id: str | None = Field(default=None, max_length=150)

    @field_validator("name", "email", mode="before")
    @classmethod
    def reject_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("Field cannot be null")
        return value

    @model_validator(mode="after")
    def reject_empty_update(self) -> "CustomerUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one customer field must be supplied")
        return self


class ERPCompanyUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    company: str = Field(min_length=1, max_length=150)

    @field_validator("company")
    @classmethod
    def reject_blank_company(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Company must not be blank")
        return value


class Customer(CustomerCreate):
    id: UUID
    created_at: datetime
    updated_at: datetime
