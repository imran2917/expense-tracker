/* Login form handler. */
(function () {
    const form = document.getElementById("login-form");
    const msg = document.getElementById("message");

    form?.addEventListener("submit", async (event) => {
        event.preventDefault();
        const email = document.getElementById("login-email").value.trim();
        const password = document.getElementById("login-password").value;

        try {
            const data = await window.AppAPI.apiRequest("/auth/", {
                method: "POST",
                auth: false,
                body: { email, password },
            });
            window.AppAPI.setToken(data.access_token);
            msg.textContent = "Login successful!";
            msg.className = "message-success";
            window.location.href = "dashboard.html";
        } catch (error) {
            msg.textContent = error.message || "Unable to connect to server.";
            msg.className = "message-error";
        }
    });
})();
