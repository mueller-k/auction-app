import { useEffect, useState } from "react";
import { getListings } from "./api/listings";
import CreateListingForm from "./components/CreateListingForm";
import ListingCard from "./components/ListingCard";
import ListingDetail from "./components/ListingDetail";
import type { Listing, ListingPagination } from "./types";
import { ListingCategory, ListingStatus } from "./types";

const PAGE_SIZE = 5;

function filterLabel(value: string) {
	return value.charAt(0).toUpperCase() + value.slice(1);
}

export default function App() {
	const [listings, setListings] = useState<Listing[]>([]);
	const [pagination, setPagination] = useState<ListingPagination | null>(null);
	const [page, setPage] = useState(1);
	const [statusFilter, setStatusFilter] = useState<ListingStatus | "">("");
	const [categoryFilter, setCategoryFilter] = useState<ListingCategory | "">(
		"",
	);
	const [selectedId, setSelectedId] = useState<string | null>(null);
	const [showCreateForm, setShowCreateForm] = useState(false);
	const [loading, setLoading] = useState(true);
	const [error, setError] = useState<string | null>(null);

	useEffect(() => {
		setLoading(true);
		setError(null);

		getListings({
			page,
			pageSize: PAGE_SIZE,
			status: statusFilter || undefined,
			category: categoryFilter || undefined,
		})
			.then((response) => {
				setListings(response.data);
				setPagination(response.pagination);
			})
			.catch((err) =>
				setError(
					err instanceof Error ? err.message : "Failed to load listings",
				),
			)
			.finally(() => setLoading(false));
	}, [page, statusFilter, categoryFilter]);

	const selectedListing = listings.find((l) => l.id === selectedId) ?? null;

	const handleBidSuccess = (updated: Listing) => {
		setListings((prev) => prev.map((l) => (l.id === updated.id ? updated : l)));
	};

	const handleListingCreated = () => {
		setSelectedId(null);
		setShowCreateForm(false);
		setPage(1);
	};

	const handlePageChange = (nextPage: number) => {
		setSelectedId(null);
		setShowCreateForm(false);
		setPage(nextPage);
	};

	const handleFilterChange = ({
		status,
		category,
	}: {
		status?: ListingStatus | "";
		category?: ListingCategory | "";
	}) => {
		if (status !== undefined) {
			setStatusFilter(status);
		}

		if (category !== undefined) {
			setCategoryFilter(category);
		}

		setSelectedId(null);
		setShowCreateForm(false);
		setPage(1);
	};

	return (
		<div className="app">
			<header className="app-header">
				<h1>Interview Auctions</h1>
				<p className="app-header__subtitle">Farm Equipment Marketplace</p>
			</header>
			<div className="app-body">
				<aside className="panel panel--left">
					<div className="panel__heading-row">
						<h2 className="panel__heading">Listings</h2>
						<button
							type="button"
							className="panel__heading-action"
							onClick={() => {
								setShowCreateForm(true);
								setSelectedId(null);
							}}
						>
							+ New
						</button>
					</div>
					<div className="listing-filters">
						<label className="listing-filter">
							<span>Status</span>
							<select
								value={statusFilter}
								onChange={(e) =>
									handleFilterChange({
										status: e.target.value as ListingStatus | "",
									})
								}
							>
								<option value="">All statuses</option>
								{Object.values(ListingStatus).map((status) => (
									<option key={status} value={status}>
										{filterLabel(status)}
									</option>
								))}
							</select>
						</label>
						<label className="listing-filter">
							<span>Category</span>
							<select
								value={categoryFilter}
								onChange={(e) =>
									handleFilterChange({
										category: e.target.value as ListingCategory | "",
									})
								}
							>
								<option value="">All categories</option>
								{Object.values(ListingCategory).map((category) => (
									<option key={category} value={category}>
										{filterLabel(category)}
									</option>
								))}
							</select>
						</label>
					</div>
					{loading && <div className="state-message">Loading listings…</div>}
					{error && (
						<div className="state-message state-message--error">{error}</div>
					)}
					{!loading && !error && (
						<>
							{listings.length > 0 ? (
								<div className="listing-grid">
									{listings.map((listing) => (
										<ListingCard
											key={listing.id}
											listing={listing}
											isSelected={listing.id === selectedId}
											onClick={() => setSelectedId(listing.id)}
										/>
									))}
								</div>
							) : (
								<div className="state-message">
									No listings match these filters.
								</div>
							)}
							{pagination && (
								<div className="pagination">
									<button
										type="button"
										className="pagination__button"
										disabled={!pagination.hasPreviousPage}
										onClick={() => handlePageChange(page - 1)}
									>
										Previous
									</button>
									<span className="pagination__summary">
										Page {pagination.page}
										{pagination.totalPages > 0
											? ` of ${pagination.totalPages}`
											: ""}
									</span>
									<button
										type="button"
										className="pagination__button"
										disabled={!pagination.hasNextPage}
										onClick={() => handlePageChange(page + 1)}
									>
										Next
									</button>
								</div>
							)}
						</>
					)}
				</aside>
				<main className="panel panel--right">
					{showCreateForm ? (
						<CreateListingForm onSuccess={handleListingCreated} />
					) : selectedListing ? (
						<ListingDetail
							listing={selectedListing}
							onBidSuccess={handleBidSuccess}
						/>
					) : (
						<div className="empty-state">
							<p>Select a listing to view details and place a bid.</p>
						</div>
					)}
				</main>
			</div>
		</div>
	);
}
