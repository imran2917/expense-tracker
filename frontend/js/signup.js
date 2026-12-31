/* Signup form handler with password validation. */
(function () {
    const form = document.getElementById("signup-form");
    const msg = document.getElementById("message");

    function isStrongPassword(password) {
        return (
            password.length >= 8 &&
            /[A-Z]/.test(password) &&
            /[a-z]/.test(password) &&
            /\d/.test(password) &&
            /[!@#$%^&*(),.?":{}|<>]/.test(password)
        );
    }

    form?.addEventListener("submit", async (event) => {
        event.preventDefault();
        const password = document.getElementById("signup-password").value;
        const confirmPassword = document.getElementById("signup-confirm-password").value;

        if (!isStrongPassword(password)) {
            msg.textContent = "Password does not meet the required criteria.";
            msg.className = "message-error";
            return;
        }
        if (password !== confirmPassword) {
            msg.textContent = "Password and Confirm Password do not match.";
            msg.className = "message-error";
            return;
        }

        try {
            await window.AppAPI.apiRequest("/user/signup", {
                method: "POST",
                auth: false,
                body: {
                    name: document.getElementById("signup-name").value.trim(),
                    username: document.getElementById("signup-username").value.trim(),
                    email: document.getElementById("signup-email").value.trim(),
                    password,
                },
            });
            alert("Signup successful! Please log in.");
            form.reset();
            window.setAuthMode?.("login");
        } catch (error) {
            msg.textContent = error.message || "Signup failed.";
            msg.className = "message-error";
        }
    });
})();
