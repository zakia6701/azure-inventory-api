"""Request and response shapes. Pydantic rejects bad input before it reaches SQL."""

from pydantic import BaseModel, ConfigDict, Field


class ProductIn(BaseModel):
    """A product as a client sends it."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Dell WD19S Dock",
                "sku": "DOCK-WD19S",
                "price": 199.99,
                "quantity": 12,
            }
        }
    )

    name: str = Field(min_length=1, max_length=200)
    sku: str = Field(
        min_length=1, max_length=64, description="Unique identifier, like an asset tag"
    )
    price: float = Field(ge=0, description="Unit price, cannot be negative")
    quantity: int = Field(ge=0, description="Units in stock, cannot be negative")


class ProductUpdate(BaseModel):
    """A partial update. Every field is optional; omitted fields are left alone."""

    name: str | None = Field(default=None, min_length=1, max_length=200)
    sku: str | None = Field(default=None, min_length=1, max_length=64)
    price: float | None = Field(default=None, ge=0)
    quantity: int | None = Field(default=None, ge=0)


class ProductOut(ProductIn):
    """A product as the API returns it, with its database ID."""

    id: int
