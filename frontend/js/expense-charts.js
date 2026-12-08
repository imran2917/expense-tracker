// Keep references to chart instances
let expenseTrendChart = null;
let expenseCategoryChart = null;


// Update Spending Trend Line Chart
function updateExpenseTrendChart(expenses) {

    const dailyTotals = {};

    expenses.forEach(function (expense) {

        const date = new Date(expense.created_at);

        const dateKey = [
            date.getFullYear(),
            String(date.getMonth() + 1).padStart(2, "0"),
            String(date.getDate()).padStart(2, "0")
        ].join("-");

        dailyTotals[dateKey] =
            (dailyTotals[dateKey] || 0) + Number(expense.amount);

    });

    const sortedDates = Object.keys(dailyTotals).sort();

    const labels = sortedDates.map(function (dateKey) {
        return new Date(dateKey + "T00:00:00").toLocaleDateString();
    });

    const amounts = sortedDates.map(date => dailyTotals[date]);

    if (expenseTrendChart) {
        expenseTrendChart.destroy();
    }

    expenseTrendChart = new Chart(
        document.getElementById("expenseTrendChart"),
        {
            type: "line",

            data: {
                labels: labels,

                datasets: [{
                    label: "Daily Spending",
                    data: amounts,
                    tension: 0.3
                }]
            },

            options: {
                responsive: true,
                maintainAspectRatio: false,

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
                            text: "Date"
                        }
                    }
                }
            }
        }
    );
}


// Update Category-wise Spending Horizontal Bar Chart
function updateExpenseCategoryChart(expenses, categoryNames) {

    const categoryTotals = {};

    expenses.forEach(function (expense) {

        const categoryName =
            categoryNames[expense.category_id] || "Unknown";

        categoryTotals[categoryName] =
            (categoryTotals[categoryName] || 0) +
            Number(expense.amount);

    });

    const sortedCategories = Object.entries(categoryTotals)
        .sort((a, b) => b[1] - a[1]);

    const labels = sortedCategories.map(item => item[0]);
    const amounts = sortedCategories.map(item => item[1]);

    if (expenseCategoryChart) {
        expenseCategoryChart.destroy();
    }

    expenseCategoryChart = new Chart(
        document.getElementById("expenseCategoryChart"),
        {
            type: "bar",

            data: {
                labels: labels,

                datasets: [{
                    label: "Total Spending",
                    data: amounts
                }]
            },

            options: {
                indexAxis: "y",
                responsive: true,
                maintainAspectRatio: false,

                plugins: {
                    legend: {
                        display: false
                    }
                },

                scales: {
                    x: {
                        beginAtZero: true,
                        title: {
                            display: true,
                            text: "Amount (Rs.)"
                        }
                    }
                }
            }
        }
    );
}


// Public function called by expenses.js
function updateExpenseCharts(expenses, categoryNames) {

    updateExpenseTrendChart(expenses);

    updateExpenseCategoryChart(expenses, categoryNames);

}