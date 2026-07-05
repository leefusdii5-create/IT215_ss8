from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from enum import Enum
from typing import Optional
import re

app = FastAPI(
    title="IT Asset Management API",
    version="1.0.0"
)


class AssetStatus(str, Enum):
    READY = "READY"
    ALLOCATED = "ALLOCATED"
    REPAIRING = "REPAIRING"
    SCRAPPED = "SCRAPPED"


assets = [
    {
        "id": 1,
        "serial_number": "SN-MAC-01",
        "model": "MacBook Pro M3",
        "stock_available": 5,
        "status": "READY"
    },
    {
        "id": 2,
        "serial_number": "SN-DELL-02",
        "model": "Dell UltraSharp 27",
        "stock_available": 10,
        "status": "READY"
    },
    {
        "id": 3,
        "serial_number": "SN-THINK-03",
        "model": "ThinkPad X1 Carbon",
        "stock_available": 0,
        "status": "REPAIRING"
    }
]

allocations = [
    {
        "id": 1,
        "asset_id": 1,
        "employee_email": "dev.nguyen@company.com",
        "allocated_quantity": 1,
        "start_date": "2026-07-01",
        "duration_months": 12
    }
]


class Asset(BaseModel):
    serial_number: str
    model: str = Field(min_length=2, max_length=255)
    stock_available: int = Field(ge=0)
    status: AssetStatus


class Allocation(BaseModel):
    asset_id: int
    employee_email: str
    allocated_quantity: int = Field(gt=0)
    start_date: str
    duration_months: int = Field(ge=1, le=12)


@app.post("/assets")
def create_asset(asset: Asset):
    for item in assets:
        if item["serial_number"].lower() == asset.serial_number.lower():
            raise HTTPException(
                status_code=400,
                detail="Serial number already exists"
            )

    new_asset = asset.model_dump()
    new_asset["id"] = len(assets) + 1

    assets.append(new_asset)

    return new_asset


@app.get("/assets")
def get_assets(
    keyword: Optional[str] = None,
    status: Optional[AssetStatus] = None,
    min_stock: Optional[int] = Query(default=None, ge=0)
):
    result = assets

    if keyword:
        result = [
            asset for asset in result
            if keyword.lower() in asset["serial_number"].lower()
            or keyword.lower() in asset["model"].lower()
        ]

    if status:
        result = [
            asset for asset in result
            if asset["status"] == status
        ]

    if min_stock is not None:
        result = [
            asset for asset in result
            if asset["stock_available"] >= min_stock
        ]

    return result


@app.get("/assets/{asset_id}")
def get_asset(asset_id: int):
    for asset in assets:
        if asset["id"] == asset_id:
            return asset

    raise HTTPException(
        status_code=404,
        detail="Asset not found"
    )


@app.put("/assets/{asset_id}")
def update_asset(asset_id: int, updated: Asset):
    for item in assets:
        if (
            item["id"] != asset_id
            and item["serial_number"].lower() == updated.serial_number.lower()
        ):
            raise HTTPException(
                status_code=400,
                detail="Serial number already exists"
            )

    for index, asset in enumerate(assets):
        if asset["id"] == asset_id:
            assets[index] = {
                "id": asset_id,
                **updated.model_dump()
            }
            return assets[index]

    raise HTTPException(
        status_code=404,
        detail="Asset not found"
    )


@app.delete("/assets/{asset_id}")
def delete_asset(asset_id: int):
    for index, asset in enumerate(assets):
        if asset["id"] == asset_id:
            assets.pop(index)
            return {"message": "Asset deleted successfully"}

    raise HTTPException(
        status_code=404,
        detail="Asset not found"
    )


@app.post("/allocations")
def create_allocation(allocation: Allocation):
    asset = None

    for item in assets:
        if item["id"] == allocation.asset_id:
            asset = item
            break

    if asset is None:
        raise HTTPException(
            status_code=404,
            detail="Asset not found"
        )

    if asset["status"] != "READY":
        raise HTTPException(
            status_code=400,
            detail="Asset is not ready"
        )

    if allocation.allocated_quantity > asset["stock_available"]:
        raise HTTPException(
            status_code=400,
            detail="Allocated quantity exceeds available stock"
        )

    pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"

    if not re.fullmatch(pattern, allocation.employee_email):
        raise HTTPException(
            status_code=400,
            detail="Invalid email format"
        )

    asset["stock_available"] -= allocation.allocated_quantity

    if asset["stock_available"] == 0:
        asset["status"] = "ALLOCATED"

    new_allocation = allocation.model_dump()
    new_allocation["id"] = len(allocations) + 1

    allocations.append(new_allocation)

    return new_allocation


@app.get("/allocations")
def get_allocations():
    return allocations
