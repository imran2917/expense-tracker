
const logoutBtn = document.getElementById("logoutBtn");

logoutBtn?.addEventListener("click", function () {
    // Preserve theme preference while clearing auth token
    localStorage.removeItem("access_token");

    window.location.href = "index.html";
});



// Add Expense Modal Elements
const addExpenseBtn = document.getElementById("addExpenseBtn");
const addExpenseModal = document.getElementById("addExpenseModal");
const closeAddModal = document.getElementById("closeAddModal");


// Open Add Expense Modal
addExpenseBtn?.addEventListener("click", function () {
    if (addExpenseModal) {
        addExpenseModal.style.display = "flex";
    }
});

// Close Add Expense Modal
closeAddModal?.addEventListener("click", function () {
    if (addExpenseModal) {
        addExpenseModal.style.display = "none";
    }
});



// Monthly Financial Overview Chart

let monthlyExpenseChart = null;

window.updateMonthlyExpenseChart = function (expenses) {

    // Find the chart canvas
    const chartCanvas = document.getElementById("monthlyExpenseChart");

    // Stop if this page does not contain the chart
    if (!chartCanvas) {
        return;
    }

    // Store monthly expense totals
    const monthlyTotals = {};

    // Get the current month
    const today = new Date();

    // Prepare the last 6 months
    const labels = [];
    const values = [];

    for (let i = 5; i >= 0; i--) {

        const date = new Date(
            today.getFullYear(),
            today.getMonth() - i,
            1
        );

        const year = date.getFullYear();
        const month = String(date.getMonth() + 1).padStart(2, "0");

        const monthKey = `${year}-${month}`;

        monthlyTotals[monthKey] = 0;

        labels.push(
            date.toLocaleDateString("en-US", {
                month: "short",
                year: "numeric"
            })
        );
    }

    // Add expenses to their respective months
    expenses.forEach(function (expense) {

        const expenseDate = new Date(expense.created_at);

        if (isNaN(expenseDate.getTime())) {
            return;
        }

        const year = expenseDate.getFullYear();
        const month = String(expenseDate.getMonth() + 1).padStart(2, "0");

        const monthKey = `${year}-${month}`;

        if (Object.hasOwn(monthlyTotals, monthKey)) {

            monthlyTotals[monthKey] += Number(expense.amount);

        }
    });

    // Convert monthly totals into chart values
    Object.values(monthlyTotals).forEach(function (total) {
        values.push(total);
    });

    // Create the chart
    if (monthlyExpenseChart) {
        monthlyExpenseChart.destroy();
    }

    monthlyExpenseChart = new Chart(chartCanvas, {

        type: "bar",

        data: {
            labels: labels,

            datasets: [{
                label: "Monthly Spending (Rs.)",
                data: values,
                backgroundColor: "rgba(54, 162, 235, 0.6)",
                borderColor: "rgb(54, 162, 235)",
                borderWidth: 1,
                borderRadius: 6
            }]
        },

        options: {
            maintainAspectRatio: false,
            responsive: true,

            plugins: {
                legend: {
                    display: true
                }
            },

            scales: {
                y: {
                    beginAtZero: true,

                    title: {
                        display: true,
                        text: "Amount (Rs.)"
                    }
                },

                x: {
                    title: {
                        display: true,
                        text: "Month"
                    }
                }
            }
        }

    });

};



// Category-wise Expenses Doughnut Chart

let categoryExpenseChart = null;

window.updateCategoryExpenseChart = function (expenses, categoryNames) {

    // Find the chart canvas
    const chartCanvas = document.getElementById("categoryExpenseChart");

    // Stop if this page does not contain the chart
    if (!chartCanvas) {
        return;
    }

    // Store spending totals for each category
    const categoryTotals = {};

    // Initialize every category with zero spending
    Object.entries(categoryNames).forEach(function ([id, name]) {
        categoryTotals[id] = 0;
    });

    // Add expense amounts to their respective categories
    expenses.forEach(function (expense) {

        const categoryId = expense.category_id;

        if (Object.hasOwn(categoryTotals, categoryId)) {
            categoryTotals[categoryId] += Number(expense.amount);
        }

    });

    // Prepare chart labels and values
    const labels = Object.keys(categoryTotals).map(function (id) {
        return categoryNames[id];
    });

    const values = Object.values(categoryTotals);

    // Remove the previous chart before creating a new one
    if (categoryExpenseChart) {
        categoryExpenseChart.destroy();
    }

    // Create the doughnut chart
    categoryExpenseChart = new Chart(chartCanvas, {

        type: "doughnut",

        data: {
            labels: labels,

            datasets: [{
                label: "Category Spending",
                data: values,

                backgroundColor: [
                    "#4e79a7",
                    "#f28e2b",
                    "#e15759",
                    "#76b7b2",
                    "#59a14f",
                    "#edc949",
                    "#af7aa1",
                    "#ff9da7",
                    "#9c755f",
                    "#bab0ab"
                ],

                borderWidth: 2,
                borderColor: "#ffffff"
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    position: "bottom"
                }
            }
        }

    });

};



// --------------------------------------------------
// AI Current Month Prediction
// --------------------------------------------------

async function loadCurrentMonthPrediction() {

    const predictionElement = document.getElementById(
        "predictedMonthEnd"
    );

    const detailsElement = document.getElementById(
        "currentMonthPredictionDetails"
    );

    if (!predictionElement || !detailsElement) {
        return;
    }

    // Get login token

    const token = localStorage.getItem("access_token");

    if (!token) {
        predictionElement.textContent = "Login required";
        detailsElement.textContent = "Please login again.";
        return;
    }

    try {

        // Request prediction from FastAPI

        const response = await fetch(
            "http://127.0.0.1:8000/expenses/predictions/current-month",
            {
                method: "GET",
                headers: {
                    "Authorization": "Bearer " + token
                }
            }
        );

        const result = await response.json();

        // Check for API errors

        if (!response.ok) {
            throw new Error(
                result.detail || "Unable to load prediction"
            );
        }

        // Get prediction data

        const prediction = result.data;

        // Display predicted spending

        predictionElement.textContent =
            "Rs. " + Number(
                prediction.predicted_month_end_spending
            ).toFixed(2);

        // Display current spending and remaining days

        detailsElement.textContent =
            "Spent: Rs. " +
            Number(prediction.current_spending).toFixed(2) +
            " | Days remaining: " +
            prediction.days_remaining;

        // update AI forecast Chart
        updateCurrentMonthForecastChart(
            Number(prediction.current_spending),
            Number(prediction.predicted_month_end_spending)
        )

    } catch (error) {

        console.error("Prediction error:", error);

        predictionElement.textContent = "Unavailable";

        detailsElement.textContent = error.message;
    }
}


// Load prediction when dashboard opens

loadCurrentMonthPrediction();


// --------------------------------------------------
// AI Current Month Forecast Chart
// --------------------------------------------------

let currentMonthForecastChart = null;


function updateCurrentMonthForecastChart(
    currentSpending,
    predictedSpending
) {

    const chartCanvas = document.getElementById(
        "currentMonthForecastChart"
    );

    if (!chartCanvas) {
        return;
    }

    // Remove the previous chart

    if (currentMonthForecastChart) {
        currentMonthForecastChart.destroy();
    }

    // Create the comparison chart

    currentMonthForecastChart = new Chart(chartCanvas, {

        type: "bar",

        data: {
            labels: [
                "Spent So Far",
                "Predicted Month-End"
            ],

            datasets: [{
                label: "Spending (Rs.)",

                data: [
                    currentSpending,
                    predictedSpending
                ],

                backgroundColor: [
                    "rgba(54, 162, 235, 0.7)",
                    "rgba(75, 192, 120, 0.7)"
                ],

                borderRadius: 6
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    display: false
                }
            },

            scales: {
                y: {
                    beginAtZero: true,

                    title: {
                        display: true,
                        text: "Amount (Rs.)"
                    }
                }
            }
        }

    });

}