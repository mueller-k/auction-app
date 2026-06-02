export interface Bid {
	id: string;
	listingId: string;
	bidder: string;
	amount: number;
	placedAt: string;
}

export const ListingStatus = [
	"active",
	"closed",
	"pending",
] as const;

export type ListingStatus =
	(typeof ListingStatus)[number];

export const ListingCategory = [
	"tractor",
	"combine",
	"implement",
	"attachment",
] as const;

export type ListingCategory =
	(typeof ListingCategory)[number];

export interface Listing {
	id: string;
	title: string;
	description: string;
	category: ListingCategory;
	startingPrice: number;
	currentBid: Bid | null;
	status: ListingStatus;
	endsAt: string;
	imageUrl: string;
}

export interface ListingPagination {
	page: number;
	pageSize: number;
	total: number;
	totalPages: number;
	hasNextPage: boolean;
	hasPreviousPage: boolean;
}

export interface ListingsResponse {
	data: Listing[];
	pagination: ListingPagination;
}
