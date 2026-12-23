import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../auth/useAuth.js";
import { getFavorites } from "../data/catalogApi.js";
import MediaCard from "../components/MediaCard.jsx";
import "./Catalog.css";

export default function FavoritesPage() {
    const { user } = useAuth();
    const [items, setItems] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    useEffect(() => {
        const controller = new AbortController();
        getFavorites(controller.signal)
            .then((response) => setItems(response.items))
            .catch((requestError) => {
                if (!controller.signal.aborted) setError(requestError.message);
            })
            .finally(() => {
                if (!controller.signal.aborted) setLoading(false);
            });
        return () => controller.abort();
    }, []);

    function updateFavorite(itemId, isFavorite) {
        if (!isFavorite) setItems((current) => current.filter((item) => item.id !== itemId));
    }

    return (
        <main className="catalog-page">
            <section className="catalog-hero">
                <div className="hero-copy">
                    <span className="eyebrow"><span className="eyebrow-dot" /> YOUR PERSONAL COLLECTION</span>
                    <h1>{user?.username}&apos;s favorites.</h1>
                    <p>The movies, anime, and series you want to keep close.</p>
                    <div className="hero-actions">
                        <Link className="primary-button hero-add-link" to="/add?category=movie">+ Add a title</Link>
                    </div>
                </div>
            </section>
            <section className="catalog-section">
                <div className="section-heading">
                    <div>
                        <span className="eyebrow section-eyebrow">SAVED BY YOU</span>
                        <h2>Your watchlist</h2>
                    </div>
                    <Link className="text-link" to="/">Browse catalog</Link>
                </div>
                {error ? (
                    <div className="empty-state api-error" role="alert"><h3>Favorites unavailable</h3><p>{error}</p></div>
                ) : loading ? (
                    <div className="loading-state" role="status"><span className="loading-spinner" /><p>Loading favorites…</p></div>
                ) : items.length ? (
                    <div className="title-grid">
                        {items.map((item) => <MediaCard key={item.id} item={item} onFavoriteChange={updateFavorite} />)}
                    </div>
                ) : (
                    <div className="empty-state">
                        <span aria-hidden="true">♡</span>
                        <h3>Your favorites list is empty</h3>
                        <p>Open any catalog title and add it to your favorites.</p>
                        <Link className="primary-button empty-action" to="/">Explore the catalog</Link>
                    </div>
                )}
            </section>
        </main>
    );
}
