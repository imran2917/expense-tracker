const logoutBtn = document.getElementById("logoutBtn");
logoutBtn?.addEventListener("click", function () {
    localStorage.removeItem("access_token");
    window.location.href = "index.html";
});

const passwordForm = document.getElementById("passwordForm");

const currentPasswordInput = document.getElementById("currentPassword");
const newPasswordInput = document.getElementById("newPassword");
const confirmPasswordInput = document.getElementById("confirmPassword");

const passwordMessage = document.getElementById("passwordMessage");

const fullNameInput = document.getElementById("fullName");
const emailInput = document.getElementById("email");
const profileMessage = document.getElementById("profileMessage");

async function loadUserProfile() {

    const token = localStorage.getItem("access_token");

    if (!token) {
        window.location.href = "index.html";
        return;
    }

    try {

        const response = await fetch("http://127.0.0.1:8000/user/me", {
            method: "GET",
            headers: {
                "Authorization": `Bearer ${token}`
            }
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "Failed to load profile");
        }

        const user = result.data.user;

        fullNameInput.value = user.name;
        emailInput.value = user.email;

    } catch (error) {

        profileMessage.textContent = error.message;
        console.error("Profile loading error:", error);

    }
}

loadUserProfile();


// event lister for profile
// Update User Profile

const profileForm = document.getElementById("profileForm");

profileForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    const token = localStorage.getItem("access_token");

    const updatedName = fullNameInput.value.trim();
    const updatedEmail = emailInput.value.trim();

    try {

        const response = await fetch("http://127.0.0.1:8000/user/me", {
            method: "PUT",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${token}`
            },
            body: JSON.stringify({
                name: updatedName,
                email: updatedEmail
            })
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "Profile update failed");
        }

        profileMessage.textContent = result.message;
        profileMessage.style.color = "green";

    } catch (error) {

        profileMessage.textContent = error.message;
        profileMessage.style.color = "red";

        console.error("Profile update error:", error);
    }
});



passwordForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    const currentPassword = currentPasswordInput.value;
    const newPassword = newPasswordInput.value;
    const confirmPassword = confirmPasswordInput.value;

    if (newPassword !== confirmPassword) {
        passwordMessage.textContent = "New passwords do not match";
        passwordMessage.style.color = "red";
        return;
    }

    if (currentPassword === newPassword) {
        passwordMessage.textContent = "New password must be different from current password";
        passwordMessage.style.color = "red";
        return;
    }

    const token = localStorage.getItem("access_token");

    try {
        const response = await fetch("http://127.0.0.1:8000/user/change-password", {
            method: "PUT",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${token}`
            },
            body: JSON.stringify({
                current_password: currentPassword,
                new_password: newPassword
            })
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "Failed to change password");
        }

        passwordMessage.textContent = result.message;
        passwordMessage.style.color = "green";

        passwordForm.reset();

    } catch (error) {
        passwordMessage.textContent = error.message;
        passwordMessage.style.color = "red";
    }
});