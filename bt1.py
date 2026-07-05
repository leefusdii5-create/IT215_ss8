from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from enum import Enum
from typing import Optional

app = FastAPI(
    title="Carrier Management API",
    version="1.0.0"
)


class CarrierStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    SUSPENDED = "SUSPENDED"


class Shift(str, Enum):
    MORNING = "MORNING"
    AFTERNOON = "AFTERNOON"
    NIGHT = "NIGHT"


carriers = [
    {
        "id": 1,
        "code": "GHN",
        "name": "Giao Hang Nhanh",
        "max_weight_capacity": 5000,
        "status": "ACTIVE"
    },
    {
        "id": 2,
        "code": "GHTK",
        "name": "Giao Hang Tiet Kiem",
        "max_weight_capacity": 3000,
        "status": "ACTIVE"
    },
    {
        "id": 3,
        "code": "VTP",
        "name": "Viettel Post",
        "max_weight_capacity": 10000,
        "status": "SUSPENDED"
    }
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]


class Carrier(BaseModel):
    code: str
    name: str = Field(min_length=3)
    max_weight_capacity: int = Field(gt=0)
    status: CarrierStatus


class Shipment(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int = Field(gt=0)
    dispatch_date: str
    shift: Shift


@app.post("/carriers")
def create_carrier(carrier: Carrier):
    for item in carriers:
        if item["code"].lower() == carrier.code.lower():
            raise HTTPException(
                status_code=400,
                detail="Carrier code already exists"
            )

    new_carrier = carrier.model_dump()
    new_carrier["id"] = len(carriers) + 1
    carriers.append(new_carrier)
    return new_carrier


@app.get("/carriers")
def get_carriers(
    keyword: Optional[str] = None,
    status: Optional[CarrierStatus] = None,
    min_weight: Optional[int] = Query(default=None, gt=0)
):
    result = carriers

    if keyword:
        result = [
            carrier for carrier in result
            if keyword.lower() in carrier["code"].lower()
            or keyword.lower() in carrier["name"].lower()
        ]

    if status:
        result = [
            carrier for carrier in result
            if carrier["status"] == status
        ]

    if min_weight:
        result = [
            carrier for carrier in result
            if carrier["max_weight_capacity"] >= min_weight
        ]

    return result


@app.get("/carriers/{carrier_id}")
def get_carrier(carrier_id: int):
    for carrier in carriers:
        if carrier["id"] == carrier_id:
            return carrier

    raise HTTPException(
        status_code=404,
        detail="Carrier not found"
    )


@app.put("/carriers/{carrier_id}")
def update_carrier(carrier_id: int, updated: Carrier):
    for carrier in carriers:
        if carrier["id"] != carrier_id and carrier["code"].lower() == updated.code.lower():
            raise HTTPException(
                status_code=400,
                detail="Carrier code already exists"
            )

    for index, carrier in enumerate(carriers):
        if carrier["id"] == carrier_id:
            carriers[index] = {
                "id": carrier_id,
                **updated.model_dump()
            }
            return carriers[index]

    raise HTTPException(
        status_code=404,
        detail="Carrier not found"
    )


@app.delete("/carriers/{carrier_id}")
def delete_carrier(carrier_id: int):
    for index, carrier in enumerate(carriers):
        if carrier["id"] == carrier_id:
            carriers.pop(index)
            return {"message": "Carrier deleted successfully"}

    raise HTTPException(
        status_code=404,
        detail="Carrier not found"
    )


@app.post("/shipments")
def create_shipment(shipment: Shipment):
    carrier = None

    for item in carriers:
        if item["id"] == shipment.carrier_id:
            carrier = item
            break

    if carrier is None:
        raise HTTPException(
            status_code=404,
            detail="Carrier not found"
        )

    if carrier["status"] != "ACTIVE":
        raise HTTPException(
            status_code=400,
            detail="Carrier is not active"
        )

    if shipment.total_weight > carrier["max_weight_capacity"]:
        raise HTTPException(
            status_code=400,
            detail="Shipment weight exceeds carrier capacity"
        )

    for item in shipments:
        if (
            item["carrier_id"] == shipment.carrier_id
            and item["dispatch_date"] == shipment.dispatch_date
            and item["shift"] == shipment.shift
        ):
            raise HTTPException(
                status_code=400,
                detail="Carrier already has a shipment in this shift"
            )

    new_shipment = shipment.model_dump()
    new_shipment["id"] = len(shipments) + 1

    shipments.append(new_shipment)

    return new_shipment


@app.get("/shipments")
def get_shipments():
    return shipments
