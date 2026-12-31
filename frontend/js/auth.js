/* Toggle between Login and Signup forms on index.html. */
(function () {
    const loginForm = document.getElementById("login-form");
    const signupForm = document.getElementById("signup-form");
    const formTitle = document.getElementById("form-title");
    const formDescription = document.getElementById("form-description");
    const switchButton = document.getElementById("switch-button");
    const switchDescription = document.getElementById("switch-description");
    const messageEl = document.getElementById("message");

    function setAuthMode(mode) {
        const isLogin = mode === "login";
        loginForm.classList.toggle("hidden", !isLogin);
        signupForm.classList.toggle("hidden", isLogin);
        formTitle.textContent = isLogin ? "Welcome Back" : "Create Account";
        formDescription.textContent = isLogin
            ? "Please enter your details to login."
            : "Enter your details to create an account.";
        switchDescription.textContent = isLogin
            ? "Don't have an account?"
            : "Already have an account?";
        switchButton.textContent = isLogin ? "Sign Up" : "Login";
        if (messageEl) {
            messageEl.textContent = "";
            messageEl.className = "";
        }
    }

    switchButton?.addEventListener("click", () => {
        setAuthMode(loginForm.classList.contains("hidden") ? "login" : "signup");
    });

    window.setAuthMode = setAuthMode;
})();
