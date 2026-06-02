import json
import math
import uuid
from datetime import datetime, timedelta, timezone
from enum import StrEnum
from pathlib import Path
from typing import Annotated, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

# ============================================================
# Models
# ============================================================


class ListingStatus(StrEnum):
    ACTIVE = "active"
    CLOSED = "closed"
    PENDING = "pending"


class ListingCategory(StrEnum):
    TRACTOR = "tractor"
    COMBINE = "combine"
    IMPLEMENT = "implement"
    ATTACHMENT = "attachment"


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
    category: ListingCategory
    starting_price: float
    current_bid: Optional[Bid]
    status: ListingStatus
    ends_at: str
    image_url: str


class CreateListingRequest(BaseModel):
    title: str


class Pagination(BaseModel):
    model_config = ConfigDict(
        populate_by_name=True,
        alias_generator=to_camel,
    )

    page: int
    page_size: int
    total: int
    total_pages: int
    has_next_page: bool
    has_previous_page: bool


class ListingsResponse(BaseModel):
    data: list[Listing]
    pagination: Pagination


class ListingOption(BaseModel):
    value: str
    label: str


class ListingOptionsResponse(BaseModel):
    statuses: list[ListingOption]
    categories: list[ListingOption]


def listing_options_for(enum_type: type[StrEnum]) -> list[ListingOption]:
    return [
        ListingOption(value=option.value, label=option.value.title())
        for option in enum_type
    ]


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
    response_model=ListingsResponse,
    response_model_by_alias=True,
)
def get_listings(
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(alias="pageSize", ge=1, le=100)] = 5,
    status: Optional[ListingStatus] = None,
    category: Optional[ListingCategory] = None,
):
    filtered = listings

    if status is not None:
        filtered = [listing for listing in filtered if listing.status == status]

    if category is not None:
        filtered = [listing for listing in filtered if listing.category == category]

    total = len(filtered)
    total_pages = math.ceil(total / page_size) if total > 0 else 0
    start = (page - 1) * page_size
    end = start + page_size

    return ListingsResponse(
        data=filtered[start:end],
        pagination=Pagination(
            page=page,
            page_size=page_size,
            total=total,
            total_pages=total_pages,
            has_next_page=page < total_pages,
            has_previous_page=page > 1 and total > 0,
        ),
    )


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
        category=ListingCategory.IMPLEMENT,
        starting_price=0,
        current_bid=None,
        status=ListingStatus.ACTIVE,
        ends_at=(datetime.now(timezone.utc) + timedelta(days=7)).isoformat(),
        image_url="",
    )
    listings.append(listing)
    return listing


# TODO: Potential to update frontend to fetch options from the API instead of hardcoding them client-side. This would reduce duplication risk of becoming out of sync, and allow for expanded options without client change. It would add another network request on app though.
@app.get(
    "/api/listings/options",
    response_model=ListingOptionsResponse,
)
def get_listing_options():
    return ListingOptionsResponse(
        statuses=listing_options_for(ListingStatus),
        categories=listing_options_for(ListingCategory),
    )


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
