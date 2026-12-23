import { useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "./auth/useAuth.js";

const navigation = [
    { label: "Discover", to: "/" },
    { label: "Movies", to: "/movies" },
    { label: "Anime", to: "/anime" },
    { label: "Series", to: "/series" },
];

function Navbar() {
    const [query, setQuery] = useState("");
    const [menuOpen, setMenuOpen] = useState(false);
    const navigate = useNavigate();
    const location = useLocation();
    const { user, logout } = useAuth();
    const [logoutError, setLogoutError] = useState("");
    const categoryByPath = {
        "/movies": "movie",
        "/anime": "anime",
        "/series": "series",
    };
    const categoryFromQuery = new URLSearchParams(location.search).get("category");
    const currentCategory = location.pathname === "/add" && Object.prototype.hasOwnProperty.call(
        { movie: true, anime: true, series: true },
        categoryFromQuery,
    )
        ? categoryFromQuery
        : categoryByPath[location.pathname] || "movie";

    async function handleLogout() {
        setLogoutError("");
        try {
            await logout();
            navigate("/");
        } catch (error) {
            setLogoutError(error.message);
        }
    }

    function search(event) {
        event.preventDefault();
        const searchParams = new URLSearchParams();
        if (query.trim()) searchParams.set("q", query.trim());
        navigate(`/${searchParams.size ? `?${searchParams.toString()}` : ""}`);
        setMenuOpen(false);
    }

    return (
        <header className="site-header">
            <div className="navbar-inner">
                <Link className="brand" to="/" aria-label="Reelgood home">
                    <span className="brand-mark">R</span>
                    <span>reel<span className="brand-accent">good</span></span>
                </Link>

                <button
                    className="mobile-menu-toggle"
                    type="button"
                    aria-label={menuOpen ? "Close navigation" : "Open navigation"}
                    aria-expanded={menuOpen}
                    onClick={() => setMenuOpen(!menuOpen)}
                >
                    <span />
                    <span />
                    <span />
                </button>

                <nav className={`main-nav${menuOpen ? " is-open" : ""}`} aria-label="Main navigation">
                    {navigation.map((item) => (
                        <NavLink
                            key={item.to}
                            to={item.to}
                            end={item.to === "/"}
                            className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}
                            onClick={() => setMenuOpen(false)}
                        >
                            {item.label}
                        </NavLink>
                    ))}
                </nav>

                <form className="search-form" role="search" onSubmit={search}>
                    <label className="visually-hidden" htmlFor="site-search">Search titles</label>
                    <svg aria-hidden="true" viewBox="0 0 24 24">
                        <circle cx="10.8" cy="10.8" r="6.8" />
                        <path d="m16 16 5 5" />
                    </svg>
                    <input
                        id="site-search"
                        type="search"
                        placeholder="Find your next favorite..."
                        value={query}
                        onChange={(event) => setQuery(event.target.value)}
                        key={location.pathname}
                    />
                    <button type="submit">Search</button>
                </form>

                <div className="account-actions">
                    {user ? (
                        <>
                            <Link className="add-title-link" to={`/add?category=${currentCategory}`}>+ Add title</Link>
                            <NavLink className={({ isActive }) => `favorites-nav${isActive ? " active" : ""}`} to="/favorites">Favorites</NavLink>
                            <button className="account-button" type="button" onClick={handleLogout}>
                                <span className="account-avatar">{user.username.slice(0, 1).toUpperCase()}</span>
                                Sign out
                            </button>
                        </>
                    ) : (
                        <>
                            <Link className="signin-link" to="/login">Sign in</Link>
                            <Link className="join-link" to="/register">Join</Link>
                        </>
                    )}
                </div>
            </div>
            {logoutError && <p className="navbar-error" role="alert">{logoutError}</p>}
        </header>
    );
}

export default Navbar;
