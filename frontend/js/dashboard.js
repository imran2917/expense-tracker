
console.log("Dashboard JavaScript is loaded!");
const logoutBtn = document.getElementById("logoutBtn");

logoutBtn.addEventListener("click", function () {
    // LocalStorage clear karein
    localStorage.clear();
    
    // Login page par wapas bhej dein
    window.location.href = "index.html";
});



// Add Expense Modal Elements
const addExpenseBtn = document.getElementById("addExpenseBtn");
const addExpenseModal = document.getElementById("addExpenseModal");
const closeAddModal = document.getElementById("closeAddModal");


// Open Add Expense Modal
addExpenseBtn.addEventListener("click", function () {
    addExpenseModal.style.display = "flex";
});

// Close Add Expense Modal
closeAddModal.addEventListener("click", function () {
    addExpenseModal.style.display = "none";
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
