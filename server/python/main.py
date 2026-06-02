import json
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

# ============================================================
# Models
# ============================================================


class BidRequest(BaseModel):
    bidder: str
    amount: float


class Bid(BaseModel):
    """Accepted bid history record."""

    model_config = ConfigDict(
        populate_by_name=True,
        alias_generator=to_camel,
    )

    id: str
    listing_id: str
    bidder: str
    amount: float
    placed_at: datetime


class Listing(BaseModel):
    """Wire JSON matches the TypeScript server (camelCase keys)."""

    model_config = ConfigDict(
        populate_by_name=True,
        alias_generator=to_camel,
    )

    id: str
    title: str
    description: str
    category: Literal["tractor", "combine", "implement", "attachment"]
    starting_price: float
    current_bid: Optional[Bid]
    status: Literal["active", "closed", "pending"]
    ends_at: str
    image_url: str


class CreateListingRequest(BaseModel):
    title: str


# ============================================================
# In-memory store — seeded from data/listings.json
# ============================================================

_data_file = Path(__file__).parent / "data" / "listings.json"
listings: list[Listing] = [
    Listing(
        **{
            **item,
            "current_bid": None,
        }
    )
    for item in json.loads(_data_file.read_text())
]
bid_history: list[Bid] = []

# ============================================================
# App
# ============================================================

app = FastAPI(title="Interview Auctions")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get(
    "/api/listings",
    response_model=list[Listing],
    response_model_by_alias=True,
)
def get_listings():
    return listings


@app.post(
    "/api/listings",
    response_model=Listing,
    status_code=201,
    response_model_by_alias=True,
)
def create_listing(body: CreateListingRequest):
    if not body.title or not body.title.strip():
        raise HTTPException(status_code=400, detail="Title is required")

    listing = Listing(
        id=str(uuid.uuid4()),
        title=body.title.strip(),
        description="",
        category="implement",
        starting_price=0,
        current_bid=None,
        status="active",
        ends_at=(datetime.now(timezone.utc) + timedelta(days=7)).isoformat(),
        image_url="",
    )
    listings.append(listing)
    return listing


@app.get(
    "/api/listings/{listing_id}",
    response_model=Listing,
    response_model_by_alias=True,
)
def get_listing(listing_id: str):
    listing = next((l for l in listings if l.id == listing_id), None)
    if listing is None:
        raise HTTPException(status_code=404, detail="Listing not found")
    return listing


@app.get(
    "/api/listings/{listing_id}/bids",
    response_model=list[Bid],
    response_model_by_alias=True,
)
def get_listing_bids(listing_id: str):
    listing = next((l for l in listings if l.id == listing_id), None)
    if listing is None:
        raise HTTPException(status_code=404, detail="Listing not found")

    listing_bids = (bid for bid in bid_history if bid.listing_id == listing_id)
    return sorted(listing_bids, key=lambda bid: bid.placed_at, reverse=True)


@app.post(
    "/api/listings/{listing_id}/bids",
    response_model=Listing,
    status_code=201,
    response_model_by_alias=True,
)
def place_bid(listing_id: str, bid: BidRequest):
    listing = next((l for l in listings if l.id == listing_id), None)
    if listing is None:
        raise HTTPException(status_code=404, detail="Listing not found")

    if listing.status != "active":
        raise HTTPException(
            status_code=400, detail="This listing is not currently active"
        )

    if not bid.bidder or not bid.bidder.strip():
        raise HTTPException(status_code=400, detail="Bidder name is required")

    if bid.amount <= 0:
        raise HTTPException(
            status_code=400, detail="Bid amount must be a positive number"
        )

    minimum_bid = (
        listing.current_bid.amount
        if listing.current_bid is not None
        else listing.starting_price
    )
    minimum_bid_label = (
        "current bid" if listing.current_bid is not None else "starting price"
    )

    if bid.amount <= minimum_bid:
        raise HTTPException(
            status_code=400,
            detail=f"Bid must be greater than the {minimum_bid_label} of ${minimum_bid:,.0f}",
        )

    accepted_bid = Bid(
        id=str(uuid.uuid4()),
        listing_id=listing.id,
        bidder=bid.bidder.strip(),
        amount=bid.amount,
        placed_at=datetime.now(timezone.utc),
    )
    bid_history.append(accepted_bid)

    listing.current_bid = accepted_bid

    return listing
