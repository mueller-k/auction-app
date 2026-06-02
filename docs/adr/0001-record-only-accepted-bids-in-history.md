# 0001. Record Only Accepted Bids in Bid History

## Status

Accepted

## Context

The auction backend needs to expose bid history for a listing. Bid requests can be rejected when the listing does not exist, the listing is not active, the bidder name is missing, the amount is not positive, or the amount does not exceed the current bid.

## Decision

Bid history will contain only accepted bids. Rejected bid attempts will not be recorded or returned by the bid history endpoint.

Each accepted bid history record will include:

- `id`
- `listing_id`
- `bidder`
- `amount`
- `placed_at`

## Consequences

Bid history reflects the auction state rather than every attempted action against the auction. This keeps the public history endpoint simple, avoids exposing invalid or failed attempts, and lets the backend append to history only after existing bid validation succeeds.
