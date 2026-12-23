import { useEffect, useState } from "react";
import { AuthContext } from "./context.js";
import {
    getCurrentUser,
    registerAccount,
    signIn,
    signOut,
} from "../data/catalogApi.js";

export function AuthProvider({ children }) {
    const [user, setUser] = useState(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const controller = new AbortController();
        getCurrentUser(controller.signal)
            .then(setUser)
            .catch(() => {
                if (!controller.signal.aborted) setUser(null);
            })
            .finally(() => {
                if (!controller.signal.aborted) setLoading(false);
            });
        return () => controller.abort();
    }, []);

    async function login(identifier, password) {
        const authenticatedUser = await signIn(identifier, password);
        setUser(authenticatedUser);
        return authenticatedUser;
    }

    async function register(username, email, password) {
        const authenticatedUser = await registerAccount(username, email, password);
        setUser(authenticatedUser);
        return authenticatedUser;
    }

    async function logout() {
        await signOut();
        setUser(null);
    }

    return (
        <AuthContext.Provider value={{ user, loading, login, register, logout }}>
            {children}
        </AuthContext.Provider>
    );
}
