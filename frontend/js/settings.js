/* Settings page controller (profile, password, tab switching). */
(function () {
    const api = window.AppAPI;
    if (!api.requireAuth()) return;
    api.bindLogoutButton();

    const profileForm = document.getElementById("profileForm");
    const passwordForm = document.getElementById("passwordForm");
    const fullNameInput = document.getElementById("fullName");
    const emailInput = document.getElementById("email");
    const profileMsg = document.getElementById("profileMessage");
    const passwordMsg = document.getElementById("passwordMessage");

    function setMessage(el, text, isError = false) {
        if (!el) return;
        el.textContent = text;
        el.className = `settings-message ${isError ? "message-error" : "message-success"}`;
    }

    // Settings sidebar tab switching
    const navButtons = document.querySelectorAll(".settings-nav-item[data-settings-section]");
    const sections = document.querySelectorAll(".settings-section[id]");

    function activateSection(id) {
        navButtons.forEach((btn) =>
            btn.classList.toggle("active", btn.dataset.settingsSection === id)
        );
        sections.forEach((sec) => sec.classList.toggle("hidden", sec.id !== id));
    }

    navButtons.forEach((btn) =>
        btn.addEventListener("click", () => activateSection(btn.dataset.settingsSection))
    );
    if (navButtons.length) activateSection("profile");

    async function loadProfile() {
        try {
            const result = await api.apiRequest("/user/me");
            fullNameInput.value = result.data.user.name;
            emailInput.value = result.data.user.email;
        } catch (error) {
            setMessage(profileMsg, error.message, true);
        }
    }

    profileForm?.addEventListener("submit", async (event) => {
        event.preventDefault();
        try {
            const result = await api.apiRequest("/user/me", {
                method: "PUT",
                body: { name: fullNameInput.value.trim(), email: emailInput.value.trim() },
            });
            setMessage(profileMsg, result.message);
        } catch (error) {
            setMessage(profileMsg, error.message, true);
        }
    });

    passwordForm?.addEventListener("submit", async (event) => {
        event.preventDefault();
        const current_password = document.getElementById("currentPassword").value;
        const new_password = document.getElementById("newPassword").value;
        const confirmPassword = document.getElementById("confirmPassword").value;

        if (new_password !== confirmPassword) {
            return setMessage(passwordMsg, "New passwords do not match.", true);
        }
        if (current_password === new_password) {
            return setMessage(
                passwordMsg,
                "New password must be different from current password.",
                true
            );
        }

        try {
            const result = await api.apiRequest("/user/change-password", {
                method: "PUT",
                body: { current_password, new_password },
            });
            setMessage(passwordMsg, result.message);
            passwordForm.reset();
        } catch (error) {
            setMessage(passwordMsg, error.message, true);
        }
    });

    loadProfile();
})();
