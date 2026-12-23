import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../auth/useAuth.js";
import { deleteCatalogItem, setFavorite, submitRating } from "../data/catalogApi.js";
import { categoryLabel } from "../data/catalog.js";

function TitleDetails({ item, onClose, onFavoriteChange, onRatingChange, onDeleted }) {
    const { user } = useAuth();
    const [favorite, setFavoriteState] = useState(item.is_favorite);
    const [rating, setRating] = useState(item.my_rating || "");
    const [communityRating, setCommunityRating] = useState(item.community_rating);
    const [ratingCount, setRatingCount] = useState(item.rating_count);
    const [pending, setPending] = useState(false);
    const [error, setError] = useState("");
    const [notice, setNotice] = useState("");

    useEffect(() => {
        function closeOnEscape(event) {
            if (event.key === "Escape") onClose();
        }
        window.addEventListener("keydown", closeOnEscape);
        return () => window.removeEventListener("keydown", closeOnEscape);
    }, [onClose]);

    async function toggleFavorite() {
        setPending(true);
        setError("");
        setNotice("");
        try {
            const result = await setFavorite(item.id, !favorite);
            setFavoriteState(result.is_favorite);
            onFavoriteChange?.(item.id, result.is_favorite);
        } catch (requestError) {
            setError(requestError.message);
        } finally {
            setPending(false);
        }
    }

    async function saveRating(event) {
        event.preventDefault();
        setPending(true);
        setError("");
        setNotice("");
        try {
            const result = await submitRating(item.id, Number(rating));
            setCommunityRating(result.community_rating);
            setRatingCount(result.rating_count);
            onRatingChange?.(item.id, result);
            setNotice("Your rating has been included in the community score.");
        } catch (requestError) {
            setError(requestError.message);
        } finally {
            setPending(false);
        }
    }

    async function deleteTitle() {
        if (!window.confirm(`Delete "${item.title}" from the shared catalog?`)) return;
        setPending(true);
        setError("");
        try {
            await deleteCatalogItem(item.id);
            onDeleted?.(item.id);
            onClose();
        } catch (requestError) {
            setError(requestError.message);
        } finally {
            setPending(false);
        }
    }

    return (
        <div className="dialog-backdrop" onMouseDown={onClose}>
            <section
                className="details-dialog"
                role="dialog"
                aria-modal="true"
                aria-labelledby={`title-${item.id}`}
                onMouseDown={(event) => event.stopPropagation()}
            >
                <button className="dialog-close" type="button" onClick={onClose} aria-label="Close details">×</button>
                <div
                    className="details-art poster-api"
                    style={item.poster ? { backgroundImage: `linear-gradient(180deg, rgba(0,0,0,.12), transparent 34%, rgba(0,0,0,.7)), url("${item.poster}")` } : undefined}
                >
                    <span className="poster-tag">{categoryLabel(item.category)}</span>
                    <span className="details-art-title">{item.title}</span>
                </div>
                <div className="details-content">
                    <span className="eyebrow">{categoryLabel(item.category)} spotlight</span>
                    <h2 id={`title-${item.id}`}>{item.title}</h2>
                    <div className="details-meta">
                        <span>{item.year}</span>
                        <span>{item.genre}</span>
                        <span>{item.length}</span>
                    </div>
                    <p>{item.synopsis}</p>
                    <div className="community-score">
                        <span className="community-star" aria-hidden="true">★</span>
                        <span>
                            <strong>{communityRating == null ? "Not rated yet" : communityRating.toFixed(1)}</strong>
                            <small>{ratingCount} community {ratingCount === 1 ? "rating" : "ratings"}</small>
                        </span>
                    </div>
                    {user ? (
                        <div className="media-actions">
                            <button
                                className={`favorite-button${favorite ? " is-favorite" : ""}`}
                                type="button"
                                disabled={pending}
                                onClick={toggleFavorite}
                            >
                                {favorite ? "♥ In your favorites" : "♡ Add to favorites"}
                            </button>
                            <form className="rating-form" onSubmit={saveRating}>
                                <label htmlFor={`rating-${item.id}`}>Your rating</label>
                                <select
                                    id={`rating-${item.id}`}
                                    value={rating}
                                    onChange={(event) => setRating(event.target.value)}
                                    required
                                >
                                    <option value="">Choose 1–10</option>
                                    {Array.from({ length: 10 }, (_, index) => index + 1).map((score) => (
                                        <option key={score} value={score}>{score} / 10</option>
                                    ))}
                                </select>
                                <button className="primary-button" disabled={pending || !rating} type="submit">
                                    {pending ? "Saving…" : "Submit rating"}
                                </button>
                            </form>
                            {user.is_admin && (
                                <button
                                    className="danger-button"
                                    type="button"
                                    disabled={pending}
                                    onClick={deleteTitle}
                                >
                                    Delete from catalog
                                </button>
                            )}
                        </div>
                    ) : (
                        <p className="signin-prompt"><Link to="/login">Sign in</Link> to favorite this title or add your rating.</p>
                    )}
                    {error && <p className="form-error" role="alert">{error}</p>}
                    {notice && <p className="form-success" role="status">{notice}</p>}
                </div>
            </section>
        </div>
    );
}

export default function MediaCard({ item, onFavoriteChange, onRatingChange, onDeleted }) {
    const [detailsOpen, setDetailsOpen] = useState(false);
    const rating = item.community_rating == null ? "—" : item.community_rating.toFixed(1);

    return (
        <article className="title-card">
            <button
                type="button"
                className="poster poster-api"
                style={item.poster ? { backgroundImage: `linear-gradient(180deg, rgba(0,0,0,.12), transparent 34%, rgba(0,0,0,.7)), url("${item.poster}")` } : undefined}
                onClick={() => setDetailsOpen(true)}
                aria-label={`View details for ${item.title}`}
            >
                <span className="poster-tag">{categoryLabel(item.category)}</span>
                {item.top_rank && <span className="poster-rank">#{item.top_rank} TOP 50</span>}
                <span className="poster-copy">
                    <span className="poster-type">{categoryLabel(item.category)}</span>
                    <span className="poster-title">{item.title}</span>
                    <span className="poster-year">{item.year}</span>
                </span>
                <span className="poster-open">View details <span aria-hidden="true">↗</span></span>
            </button>
            <div className="card-information">
                <div className="card-title-row">
                    <h2>{item.title}</h2>
                    <span className="rating" title={`${item.rating_count} community ratings`}>
                        <span aria-hidden="true">★</span> {rating}
                    </span>
                </div>
                <p>{item.year} <span aria-hidden="true">·</span> {item.genre} <span aria-hidden="true">·</span> {item.length}</p>
            </div>
            {detailsOpen && (
                <TitleDetails
                    item={item}
                    onClose={() => setDetailsOpen(false)}
                    onFavoriteChange={onFavoriteChange}
                    onRatingChange={onRatingChange}
                    onDeleted={onDeleted}
                />
            )}
        </article>
    );
}
