const localApiUrl = `${window.location.protocol}//${window.location.hostname}:8000`;
const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || localApiUrl).replace(/\/$/, "");

async function csrfToken(signal) {
    const response = await fetch(`${API_BASE_URL}/api/csrf/`, {
        credentials: "include",
        signal,
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
        throw new Error(payload.error || "Could not start a secure session.");
    }
    return payload.csrfToken;
}

async function request(path, { method = "GET", body, signal } = {}) {
    const headers = { Accept: "application/json" };
    if (body !== undefined) headers["Content-Type"] = "application/json";
    if (method !== "GET" && method !== "HEAD") {
        headers["X-CSRFToken"] = await csrfToken(signal);
    }

    let response;
    try {
        response = await fetch(`${API_BASE_URL}${path}`, {
            method,
            headers,
            credentials: "include",
            signal,
            body: body === undefined ? undefined : JSON.stringify(body),
        });
    } catch (error) {
        if (error.name === "AbortError") throw error;
        throw new Error("Cannot reach the server. Make sure Django is running.");
    }

    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
        const error = new Error(data.error || `Request failed (${response.status}).`);
        error.status = response.status;
        throw error;
    }
    return data;
}

export function getCatalog(category, search = "", signal) {
    const params = new URLSearchParams();
    if (search) params.set("q", search);
    const query = params.size ? `?${params.toString()}` : "";
    return request(`/api/catalog/${category}/${query}`, { signal });
}

export function searchOMDb(query, category, signal) {
    const params = new URLSearchParams({ q: query, category });
    return request(`/api/catalog/search/?${params.toString()}`, { signal });
}

export function addCatalogItem(imdbId, category, rating) {
    return request("/api/catalog/add/", {
        method: "POST",
        body: { imdb_id: imdbId, category, rating },
    });
}

export function deleteCatalogItem(itemId) {
    return request(`/api/catalog/item/${itemId}/`, { method: "DELETE" });
}

export function getFavorites(signal) {
    return request("/api/favorites/", { signal });
}

export function setFavorite(itemId, favorite) {
    return request(`/api/favorites/${itemId}/`, {
        method: favorite ? "POST" : "DELETE",
    });
}

export function submitRating(itemId, rating) {
    return request(`/api/catalog/item/${itemId}/rating/`, {
        method: "POST",
        body: { rating },
    });
}

export async function getCurrentUser(signal) {
    const response = await request("/api/auth/me/", { signal });
    return response.user;
}

export async function signIn(identifier, password) {
    const response = await request("/api/auth/login/", {
        method: "POST",
        body: { identifier, password },
    });
    return response.user;
}

export async function registerAccount(username, email, password) {
    const response = await request("/api/auth/register/", {
        method: "POST",
        body: { username, email, password },
    });
    return response.user;
}

export function signOut() {
    return request("/api/auth/logout/", { method: "POST" });
}
