
/* ============================= */
/* GLOBAL THEME MANAGEMENT      */
/* ============================= */

// Get the saved theme from localStorage
const savedTheme = localStorage.getItem("theme") || "system";

// Detect the operating system theme
const systemDarkMode = window.matchMedia("(prefers-color-scheme: dark)");


// Function to apply the theme
function applyTheme(theme) {

    // If user selects System Default
    if (theme === "system") {

        // Detect whether the OS is currently using Dark Mode
        const systemTheme = systemDarkMode.matches ? "dark" : "light";

        // Apply the detected theme to HTML
        document.documentElement.setAttribute("data-theme", systemTheme);

    } else {

        // Apply manually selected Light or Dark theme
        document.documentElement.setAttribute("data-theme", theme);
    }
}


// Apply theme immediately when the page loads
applyTheme(savedTheme);


// Listen for operating system theme changes
systemDarkMode.addEventListener("change", function () {

    // Only update automatically if System Default is selected
    if (localStorage.getItem("theme") === "system") {

        applyTheme("system");
    }
});


/* ============================= */
/* APPEARANCE / THEME SETTINGS  */
/* ============================= */

const themeSelect = document.getElementById("themeSelect");
const themeMessage = document.getElementById("themeMessage");


// Load the saved theme into the dropdown
if (themeSelect) {

    themeSelect.value = localStorage.getItem("theme") || "system";


    // Listen for theme selection changes
    themeSelect.addEventListener("change", function () {

        const selectedTheme = themeSelect.value;

        // Save the selected theme
        localStorage.setItem("theme", selectedTheme);

        // Apply the selected theme immediately
        applyTheme(selectedTheme);


        // Display feedback
        if (themeMessage) {

            themeMessage.textContent = "Theme updated successfully!";

            // Clear message after a short period
            setTimeout(function () {
                themeMessage.textContent = "";
            }, 2000);
        }
    });
}