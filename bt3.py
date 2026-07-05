from fastapi import FastAPI, HTTPException, Query, Response, status
from pydantic import BaseModel, Field
from enum import Enum
from typing import Optional

app = FastAPI(
    title="Co-working Space API",
    version="1.0.0"
)


class DeskStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    UNAVAILABLE = "UNAVAILABLE"
    MAINTENANCE = "MAINTENANCE"


class PaymentStatus(str, Enum):
    PENDING = "PENDING"
    PAID = "PAID"
    CANCELLED = "CANCELLED"


desks = [
    {
        "id": 1,
        "desk_number": "DSK-A-01",
        "zone": "Zone A - Quiet Space",
        "price_per_day": 150000.0,
        "status": "AVAILABLE"
    },
    {
        "id": 2,
        "desk_number": "DSK-B-02",
        "zone": "Zone B - Creative",
        "price_per_day": 200000.0,
        "status": "AVAILABLE"
    },
    {
        "id": 3,
        "desk_number": "DSK-C-03",
        "zone": "Zone C - Panoramic",
        "price_per_day": 250000.0,
        "status": "MAINTENANCE"
    }
]

bookings = [
    {
        "id": 1,
        "desk_id": 1,
        "customer_name": "Nguyen Van A",
        "booking_date": "2026-07-01",
        "payment_status": "PAID"
    }
]


class Desk(BaseModel):
    desk_number: str
    zone: str
    price_per_day: float = Field(gt=0)
    status: DeskStatus


class Booking(BaseModel):
    desk_id: int
    customer_name: str
    booking_date: str
    payment_status: PaymentStatus


@app.post("/desks")
def create_desk(desk: Desk):
    for item in desks:
        if item["desk_number"].lower() == desk.desk_number.lower():
            raise HTTPException(
                status_code=400,
                detail="Desk number already exists"
            )

    new_desk = desk.model_dump()
    new_desk["id"] = max([d["id"] for d in desks], default=0) + 1

    desks.append(new_desk)
    return new_desk


@app.get("/desks")
def get_desks(
    zone_keyword: Optional[str] = None,
    max_price: Optional[float] = Query(default=None, gt=0),
    status: Optional[DeskStatus] = None
):
    result = desks

    if zone_keyword:
        result = [
            desk for desk in result
            if zone_keyword.lower() in desk["zone"].lower()
        ]

    if max_price is not None:
        result = [
            desk for desk in result
            if desk["price_per_day"] <= max_price
        ]

    if status:
        result = [
            desk for desk in result
            if desk["status"] == status
        ]

    return result


@app.get("/desks/{desk_id}")
def get_desk(desk_id: int):
    for desk in desks:
        if desk["id"] == desk_id:
            return desk

    raise HTTPException(
        status_code=404,
        detail="Desk not found"
    )


@app.put("/desks/{desk_id}")
def update_desk(desk_id: int, updated: Desk):
    for item in desks:
        if (
            item["id"] != desk_id
            and item["desk_number"].lower() == updated.desk_number.lower()
        ):
            raise HTTPException(
                status_code=400,
                detail="Desk number already exists"
            )

    for index, desk in enumerate(desks):
        if desk["id"] == desk_id:
            desks[index] = {
                "id": desk_id,
                **updated.model_dump()
            }
            return desks[index]

    raise HTTPException(
        status_code=404,
        detail="Desk not found"
    )


@app.delete("/desks/{desk_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_desk(desk_id: int):
    for index, desk in enumerate(desks):
        if desk["id"] == desk_id:
            desks.pop(index)
            return Response(status_code=status.HTTP_204_NO_CONTENT)

    raise HTTPException(
        status_code=404,
        detail="Desk not found"
    )


@app.post("/bookings", status_code=status.HTTP_201_CREATED)
def create_booking(booking: Booking):
    desk = None

    for item in desks:
        if item["id"] == booking.desk_id:
            desk = item
            break

    if desk is None:
        raise HTTPException(
            status_code=404,
            detail="Desk not found"
        )

    if desk["status"] != "AVAILABLE":
        raise HTTPException(
            status_code=400,
            detail="Desk is not available"
        )

    for item in bookings:
        if (
            item["desk_id"] == booking.desk_id
            and item["booking_date"] == booking.booking_date
        ):
            raise HTTPException(
                status_code=400,
                detail="Desk already booked on this date"
            )

    new_booking = booking.model_dump()
    new_booking["id"] = max([b["id"] for b in bookings], default=0) + 1

    bookings.append(new_booking)

    return new_booking


@app.get("/bookings")
def get_bookings():
    return bookings
