import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/useAuth.js";

export default function AuthPage({ mode }) {
    const isRegister = mode === "register";
    const { login, register } = useAuth();
    const navigate = useNavigate();
    const location = useLocation();
    const [username, setUsername] = useState("");
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [error, setError] = useState("");
    const [pending, setPending] = useState(false);

    async function submit(event) {
        event.preventDefault();
        setPending(true);
        setError("");
        try {
            if (isRegister) {
                await register(username, email, password);
            } else {
                await login(username, password);
            }
            const destination = location.state?.from;
            navigate(
                destination
                    ? `${destination.pathname}${destination.search || ""}${destination.hash || ""}`
                    : "/",
                { replace: true },
            );
        } catch (requestError) {
            setError(requestError.message);
        } finally {
            setPending(false);
        }
    }

    return (
        <main className="account-page">
            <section className="account-card">
                <span className="account-eyebrow">{isRegister ? "JOIN THE COMMUNITY" : "WELCOME BACK"}</span>
                <h1>{isRegister ? "Create your account" : "Sign in to Reelgood"}</h1>
                <p className="account-description">
                    {isRegister
                        ? "Save favorites, add titles, and help shape the community ratings."
                        : "Pick up where you left off and share what you love."}
                </p>
                <form className="account-form" onSubmit={submit}>
                    <label htmlFor="account-username">{isRegister ? "Username" : "Username or email"}</label>
                    <input
                        id="account-username"
                        type={isRegister ? "text" : "text"}
                        autoComplete={isRegister ? "username" : "username"}
                        value={username}
                        onChange={(event) => setUsername(event.target.value)}
                        maxLength={150}
                        required
                    />
                    {isRegister && (
                        <>
                            <label htmlFor="account-email">Email</label>
                            <input
                                id="account-email"
                                type="email"
                                autoComplete="email"
                                value={email}
                                onChange={(event) => setEmail(event.target.value)}
                                required
                            />
                        </>
                    )}
                    <label htmlFor="account-password">Password</label>
                    <input
                        id="account-password"
                        type="password"
                        autoComplete={isRegister ? "new-password" : "current-password"}
                        value={password}
                        onChange={(event) => setPassword(event.target.value)}
                        minLength={isRegister ? 8 : undefined}
                        required
                    />
                    {error && <p className="form-error" role="alert">{error}</p>}
                    <button className="primary-button account-submit" type="submit" disabled={pending}>
                        {pending ? "Please wait…" : isRegister ? "Create account" : "Sign in"}
                    </button>
                </form>
                <p className="account-switch">
                    {isRegister ? "Already have an account?" : "New to Reelgood?"}{" "}
                    <Link to={isRegister ? "/login" : "/register"}>
                        {isRegister ? "Sign in" : "Create an account"}
                    </Link>
                </p>
            </section>
        </main>
    );
}
