/* Shared frontend API client, auth helpers, and formatters. */
(function () {
    const API_BASE_URL = "http://127.0.0.1:8000";
    const TOKEN_KEY = "access_token";

    function getToken() {
        return localStorage.getItem(TOKEN_KEY);
    }

    function setToken(token) {
        localStorage.setItem(TOKEN_KEY, token);
    }

    function logout() {
        // Clear only auth token so user theme preference persists.
        localStorage.removeItem(TOKEN_KEY);
        window.location.href = "index.html";
    }

    function requireAuth() {
        const token = getToken();
        if (!token) {
            window.location.href = "index.html";
            return null;
        }
        return token;
    }

    async function apiRequest(path, { method = "GET", body = null, auth = true } = {}) {
        const headers = {};
        if (body !== null) {
            headers["Content-Type"] = "application/json";
        }
        if (auth) {
            const token = requireAuth();
            if (!token) throw new Error("Authentication required");
            headers["Authorization"] = `Bearer ${token}`;
        }

        const response = await fetch(`${API_BASE_URL}${path}`, {
            method,
            headers,
            body: body !== null ? JSON.stringify(body) : undefined,
        });

        let data = {};
        try {
            data = await response.json();
        } catch (_) {
            data = {};
        }

        if (response.status === 401 && auth) {
            logout();
            throw new Error("Session expired. Please login again.");
        }
        if (!response.ok) {
            throw new Error(data.detail || data.message || "Request failed");
        }
        return data;
    }

    function formatPKR(amount) {
        return "Rs. " + Number(amount || 0).toLocaleString();
    }

    function toLocalDateKey(isoString) {
        const d = new Date(isoString);
        if (Number.isNaN(d.getTime())) return "";
        return [
            d.getFullYear(),
            String(d.getMonth() + 1).padStart(2, "0"),
            String(d.getDate()).padStart(2, "0"),
        ].join("-");
    }

    function bindLogoutButton() {
        document.getElementById("logoutBtn")?.addEventListener("click", logout);
    }

    window.AppAPI = {
        API_BASE_URL,
        getToken,
        setToken,
        logout,
        requireAuth,
        apiRequest,
        formatPKR,
        toLocalDateKey,
        bindLogoutButton,
    };
})();
