import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { categories, categoryLabel } from "../data/catalog.js";
import { getCatalog } from "../data/catalogApi.js";
import MediaCard from "../components/MediaCard.jsx";
import "./Catalog.css";

function compareCatalogItems(left, right) {
    if (left.community_rating == null && right.community_rating != null) return 1;
    if (left.community_rating != null && right.community_rating == null) return -1;
    if (left.community_rating !== right.community_rating) {
        return right.community_rating - left.community_rating;
    }
    if (left.rating_count !== right.rating_count) {
        return right.rating_count - left.rating_count;
    }
    return (left.top_rank ?? Number.MAX_SAFE_INTEGER) - (right.top_rank ?? Number.MAX_SAFE_INTEGER);
}

export default function CatalogPage({ category }) {
    const [searchParams] = useSearchParams();
    const [genre, setGenre] = useState("All genres");
    const [catalogState, setCatalogState] = useState({
        key: "",
        items: [],
        error: "",
    });
    const searchQuery = searchParams.toString();
    const requestKey = `${category}?${searchQuery}`;
    const searchTerm = new URLSearchParams(searchQuery).get("q") || "";
    const page = categories[category];
    const addCategory = category === "all" ? "movie" : category;

    useEffect(() => {
        const controller = new AbortController();
        getCatalog(category, searchTerm, controller.signal)
            .then((result) => {
                setCatalogState({
                    key: requestKey,
                    items: result.items,
                    error: "",
                });
            })
            .catch((requestError) => {
                if (!controller.signal.aborted) {
                    setCatalogState({
                        key: requestKey,
                        items: [],
                        error: requestError.message,
                    });
                }
            });
        return () => controller.abort();
    }, [category, requestKey, searchTerm]);

    const loading = catalogState.key !== requestKey;
    const items = loading ? [] : [...catalogState.items].sort(compareCatalogItems);
    const error = loading ? "" : catalogState.error;
    const genres = ["All genres", ...new Set(items.map((item) => item.genre).filter(Boolean))];
    const selectedGenre = genres.includes(genre) ? genre : "All genres";
    const visibleItems = selectedGenre === "All genres"
        ? items
        : items.filter((item) => item.genre === selectedGenre);

    function updateFavorite(itemId, isFavorite) {
        setCatalogState((previous) => ({
            ...previous,
            items: previous.items.map((item) => (
                item.id === itemId ? { ...item, is_favorite: isFavorite } : item
            )),
        }));
    }

    function updateRating(itemId, result) {
        setCatalogState((previous) => ({
            ...previous,
            items: previous.items.map((item) => (
                item.id === itemId
                    ? {
                        ...item,
                        community_rating: result.community_rating,
                        rating_count: result.rating_count,
                        my_rating: result.my_rating,
                    }
                    : item
            )),
        }));
    }

    function removeCatalogItem(itemId) {
        setCatalogState((previous) => ({
            ...previous,
            items: previous.items.filter((item) => item.id !== itemId),
        }));
    }

    return (
        <main className="catalog-page">
            <section className={`catalog-hero${category === "all" ? " hero-discover" : ""}`}>
                <div className="hero-copy">
                    <span className="eyebrow"><span className="eyebrow-dot" /> YOUR NEXT FAVORITE IS IN HERE</span>
                    <h1>{page.title}</h1>
                    <p>{page.subtitle}</p>
                    {category === "all" && (
                        <div className="hero-stats">
                            <span><strong>{loading ? "…" : items.length}</strong> titles in the shared catalog</span>
                            <span className="hero-stat-divider" />
                            <span>Movies <i>·</i> Anime <i>·</i> Series</span>
                        </div>
                    )}
                </div>
                {category === "all" && (
                    <div className="hero-art" aria-hidden="true">
                        <div className="hero-orbit orbit-one" />
                        <div className="hero-orbit orbit-two" />
                        <span className="hero-star star-one">✦</span>
                        <span className="hero-star star-two">✧</span>
                        <div className="hero-ticket">
                            <span>TONIGHT'S PICK</span>
                            <strong>Make it<br />a story.</strong>
                            <i>✦</i>
                        </div>
                    </div>
                )}
            </section>

            <section className="catalog-section" aria-labelledby="catalog-heading">
                <div className="section-heading">
                    <div>
                        <span className="eyebrow section-eyebrow">
                            {category === "all" ? "THE COMMUNITY COLLECTION" : `${categoryLabel(category).toUpperCase()} COLLECTION`}
                        </span>
                        <h2 id="catalog-heading">
                            {searchTerm
                                ? `Results for “${searchTerm}”`
                                : category === "all"
                                    ? "Added by the community"
                                    : `Explore ${categoryLabel(category).toLowerCase()}`}
                        </h2>
                    </div>
                    <div className="catalog-heading-actions">
                        <Link className="primary-button catalog-add-link" to={`/add?category=${addCategory}`}>
                            + Add title
                        </Link>
                        <label className="genre-filter">
                            <span className="visually-hidden">Filter by genre</span>
                            <select value={selectedGenre} onChange={(event) => setGenre(event.target.value)}>
                                {genres.map((itemGenre) => <option key={itemGenre}>{itemGenre}</option>)}
                            </select>
                            <span aria-hidden="true">⌄</span>
                        </label>
                    </div>
                </div>

                {error ? (
                    <div className="empty-state api-error" role="alert">
                        <span aria-hidden="true">!</span>
                        <h3>Catalog unavailable</h3>
                        <p>{error}</p>
                    </div>
                ) : loading ? (
                    <div className="loading-state" role="status" aria-live="polite">
                        <span className="loading-spinner" />
                        <p>Loading the community catalog…</p>
                    </div>
                ) : visibleItems.length > 0 ? (
                    <div className="title-grid">
                        {visibleItems.map((item) => (
                            <MediaCard
                                key={item.id}
                                item={item}
                                onFavoriteChange={updateFavorite}
                                onRatingChange={updateRating}
                                onDeleted={removeCatalogItem}
                            />
                        ))}
                    </div>
                ) : (
                    <div className="empty-state">
                        <span aria-hidden="true">⌕</span>
                        <h3>{items.length ? "No titles in this genre" : "The catalog is waiting for its first title"}</h3>
                        <p>{items.length
                            ? "Choose another genre to keep browsing."
                            : "Search OMDb and add a movie, anime, or series to get the collection started."}</p>
                        {!items.length && (
                            <Link className="primary-button empty-action" to={`/add?category=${addCategory}`}>
                                Add {category === "all"
                                    ? "a title"
                                    : category === "anime"
                                        ? "anime"
                                        : `a ${categoryLabel(category).toLowerCase()}`}
                            </Link>
                        )}
                    </div>
                )}
            </section>

            <footer className="site-footer">
                <span className="footer-brand">reel<span>good</span></span>
                <p>A little inspiration for your next watch.</p>
                <span className="provider-attribution">
                    This product uses the OMDb API and is not endorsed or certified by OMDb.
                </span>
            </footer>
        </main>
    );
}
