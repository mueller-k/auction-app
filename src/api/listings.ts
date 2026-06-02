import type {
	Listing,
	ListingCategory,
	ListingStatus,
	ListingsResponse,
} from "../types";

interface GetListingsParams {
	page?: number;
	pageSize?: number;
	status?: ListingStatus;
	category?: ListingCategory;
}

export async function getListings(
	params: GetListingsParams = {},
): Promise<ListingsResponse> {
	const searchParams = new URLSearchParams();

	if (params.page !== undefined) {
		searchParams.set("page", String(params.page));
	}

	if (params.pageSize !== undefined) {
		searchParams.set("pageSize", String(params.pageSize));
	}

	if (params.status !== undefined) {
		searchParams.set("status", params.status);
	}

	if (params.category !== undefined) {
		searchParams.set("category", params.category);
	}

	const query = searchParams.toString();
	const res = await fetch(`/api/listings${query ? `?${query}` : ""}`);
	if (!res.ok) throw new Error("Failed to fetch listings");
	return res.json();
}

export async function getListing(id: string): Promise<Listing> {
	const res = await fetch(`/api/listings/${id}`);
	if (!res.ok) throw new Error("Failed to fetch listing");
	return res.json();
}

export async function createListing(data: { title: string }): Promise<Listing> {
	const res = await fetch("/api/listings", {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(data),
	});
	if (!res.ok) {
		const body = await res.json().catch(() => ({}));
		throw new Error(body.error || body.detail || "Failed to create listing");
	}
	return res.json();
}

export async function placeBid(
	listingId: string,
	bidder: string,
	amount: number,
): Promise<Listing> {
	const res = await fetch(`/api/listings/${listingId}/bids`, {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify({ bidder, amount }),
	});
	if (!res.ok) {
		const data = await res.json().catch(() => ({}));
		throw new Error(data.error || data.detail || "Failed to place bid");
	}
	return res.json();
}
