import React from "react";
import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";
import Home from "./Home.jsx";
import Layout from "./Layout.jsx";
import CatalogPage from "./pages/CatalogPage.jsx";
import AddTitlePage from "./pages/AddTitlePage.jsx";
import AuthPage from "./pages/AuthPage.jsx";
import FavoritesPage from "./pages/FavoritesPage.jsx";
import { AuthProvider } from "./auth/AuthContext.jsx";
import { useAuth } from "./auth/useAuth.js";

function ProtectedRoute({ children }) {
    const { user, loading } = useAuth();
    const location = useLocation();
    if (loading) return <div className="route-loading">Checking your account…</div>;
    if (!user) return <Navigate to="/login" state={{ from: location }} replace />;
    return children;
}

function App() {
    return (
        <AuthProvider>
            <BrowserRouter>
                <Routes>
                    <Route element={<Layout />}>
                        <Route path="/" element={<Home />} />
                        <Route path="/movies" element={<CatalogPage category="movie" />} />
                        <Route path="/anime" element={<CatalogPage category="anime" />} />
                        <Route path="/series" element={<CatalogPage category="series" />} />
                        <Route path="/login" element={<AuthPage mode="login" />} />
                        <Route path="/register" element={<AuthPage mode="register" />} />
                        <Route path="/add" element={<ProtectedRoute><AddTitlePage /></ProtectedRoute>} />
                        <Route path="/favorites" element={<ProtectedRoute><FavoritesPage /></ProtectedRoute>} />
                        <Route path="*" element={<Navigate to="/" replace />} />
                    </Route>
                </Routes>
            </BrowserRouter>
        </AuthProvider>
    );
}

export default App;