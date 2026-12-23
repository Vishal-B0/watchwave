import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useAuth } from "../auth/useAuth.js";
import { addCatalogItem, searchOMDb } from "../data/catalogApi.js";

const categoryLabels = {
    movie: "Movie",
    anime: "Anime",
    series: "Series",
};

export default function AddTitlePage() {
    const { user } = useAuth();
    const [searchParams] = useSearchParams();
    const [query, setQuery] = useState("");
    const [results, setResults] = useState([]);
    const [ratings, setRatings] = useState({});
    const [searching, setSearching] = useState(false);
    const [addingId, setAddingId] = useState("");
    const [error, setError] = useState("");
    const [notice, setNotice] = useState("");
    const requestedCategory = searchParams.get("category");
    const category = Object.prototype.hasOwnProperty.call(categoryLabels, requestedCategory)
        ? requestedCategory
        : "movie";
    const categoryLabel = categoryLabels[category];
    const categoryNoun = category === "anime" ? "anime" : `a ${categoryLabel.toLowerCase()}`;
    const searchableNoun = category === "movie" ? "movies" : category === "series" ? "series" : "anime titles";

    async function search(event) {
        event.preventDefault();
        if (!query.trim()) return;
        setSearching(true);
        setError("");
        setNotice("");
        setResults([]);
        try {
            const response = await searchOMDb(query.trim(), category);
            setResults(response.results);
            if (response.results.length === 0) setNotice("No matching titles found. Try another search.");
        } catch (requestError) {
            setError(requestError.message);
        } finally {
            setSearching(false);
        }
    }

    async function addTitle(result) {
        const rating = Number(ratings[result.imdb_id]);
        if (!Number.isInteger(rating) || rating < 1 || rating > 10) return;
        setAddingId(result.imdb_id);
        setError("");
        setNotice("");
        try {
            await addCatalogItem(result.imdb_id, category, rating);
            setResults((current) => current.map((item) => (
                item.imdb_id === result.imdb_id ? { ...item, already_added: true } : item
            )));
            setNotice(`${result.title} has been added to the shared catalog.`);
        } catch (requestError) {
            if (requestError.status === 409) {
                setResults((current) => current.map((item) => (
                    item.imdb_id === result.imdb_id ? { ...item, already_added: true } : item
                )));
            }
            setError(requestError.message);
        } finally {
            setAddingId("");
        }
    }

    return (
        <main className="catalog-page add-title-page">
            <section className="catalog-hero">
                <div className="hero-copy">
                    <span className="eyebrow"><span className="eyebrow-dot" /> COMMUNITY CONTRIBUTIONS</span>
                    <h1>Add {categoryNoun} to the collection.</h1>
                    <p>Search OMDb for {searchableNoun} and share them with everyone on Reelgood.</p>
                    <div className="hero-stats"><span>Signed in as <strong>{user?.username}</strong></span></div>
                </div>
            </section>

            <section className="catalog-section add-title-content">
                <div className="section-heading">
                    <div>
                        <span className="eyebrow section-eyebrow">SEARCH OMDb · {categoryLabel.toUpperCase()}</span>
                        <h2>Find {category === "anime" ? "anime" : `a ${categoryLabel.toLowerCase()}`} to add</h2>
                    </div>
                    <Link className="text-link" to={`/${category === "movie" ? "movies" : category}`}>
                        Back to {categoryLabel.toLowerCase()}
                    </Link>
                </div>
                <form className="omdb-search-form" onSubmit={search}>
                    <label className="omdb-query">
                        <span>{categoryLabel} title</span>
                        <input
                            type="search"
                            value={query}
                            onChange={(event) => setQuery(event.target.value)}
                            placeholder="Search by title…"
                            maxLength={100}
                            required
                        />
                    </label>
                    <button className="primary-button" type="submit" disabled={searching}>
                        {searching ? "Searching…" : "Search"}
                    </button>
                </form>

                {error && <p className="form-error page-message" role="alert">{error}</p>}
                {notice && <p className="form-success page-message" role="status">{notice}</p>}

                {searching ? (
                    <div className="loading-state"><span className="loading-spinner" /><p>Searching OMDb…</p></div>
                ) : results.length > 0 ? (
                    <div className="omdb-results">
                        {results.map((result) => (
                            <article className="omdb-result" key={result.imdb_id}>
                                {result.poster ? (
                                    <img src={result.poster} alt="" loading="lazy" />
                                ) : (
                                    <div className="omdb-poster-fallback" aria-hidden="true">RG</div>
                                )}
                                <div className="omdb-result-info">
                                    <h3>{result.title}</h3>
                                    <p>{result.year} <span>·</span> {result.omdb_type}</p>
                                </div>
                                <label className="omdb-rating">
                                    <span>Your rating</span>
                                    <select
                                        aria-label={`Your rating for ${result.title}`}
                                        value={ratings[result.imdb_id] || ""}
                                        disabled={result.already_added || addingId === result.imdb_id}
                                        onChange={(event) => setRatings((current) => ({
                                            ...current,
                                            [result.imdb_id]: event.target.value,
                                        }))}
                                        required
                                    >
                                        <option value="">Rate 1–10</option>
                                        {Array.from({ length: 10 }, (_, index) => index + 1).map((score) => (
                                            <option key={score} value={score}>{score} / 10</option>
                                        ))}
                                    </select>
                                </label>
                                <button
                                    className={result.already_added ? "secondary-button" : "primary-button"}
                                    type="button"
                                    disabled={result.already_added || addingId === result.imdb_id || !ratings[result.imdb_id]}
                                    onClick={() => addTitle(result)}
                                >
                                    {result.already_added
                                        ? "Already added"
                                        : addingId === result.imdb_id
                                            ? "Adding…"
                                            : "Add to catalog"}
                                </button>
                            </article>
                        ))}
                    </div>
                ) : (
                    <div className="empty-state add-empty-state">
                        <span aria-hidden="true">⌕</span>
                        <h3>Search for something you love</h3>
                        <p>Titles already in the shared catalog cannot be added twice.</p>
                    </div>
                )}
            </section>
        </main>
    );
}
