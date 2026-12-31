/* Charts on the Expenses page (daily trend & category horizontal bars). */
(function () {
    let trendChart = null;
    let categoryChart = null;

    function updateExpenseTrendChart(expenses) {
        const canvas = document.getElementById("expenseTrendChart");
        if (!canvas) return;

        const dailyTotals = {};
        expenses.forEach((exp) => {
            const key = window.AppAPI.toLocalDateKey(exp.created_at);
            if (!key) return;
            dailyTotals[key] = (dailyTotals[key] || 0) + Number(exp.amount);
        });

        const sorted = Object.keys(dailyTotals).sort();
        trendChart?.destroy();
        trendChart = new Chart(canvas, {
            type: "line",
            data: {
                labels: sorted.map((k) => new Date(`${k}T00:00:00`).toLocaleDateString()),
                datasets: [{
                    label: "Daily Spending",
                    data: sorted.map((k) => dailyTotals[k]),
                    tension: 0.3,
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: { beginAtZero: true, title: { display: true, text: "Amount (Rs.)" } },
                    x: { title: { display: true, text: "Date" } },
                },
            },
        });
    }

    function updateExpenseCategoryChart(expenses, categoryNames) {
        const canvas = document.getElementById("expenseCategoryChart");
        if (!canvas) return;

        const totals = {};
        expenses.forEach((exp) => {
            const name = categoryNames[exp.category_id] || "Unknown";
            totals[name] = (totals[name] || 0) + Number(exp.amount);
        });

        const sorted = Object.entries(totals).sort((a, b) => b[1] - a[1]);
        categoryChart?.destroy();
        categoryChart = new Chart(canvas, {
            type: "bar",
            data: {
                labels: sorted.map(([name]) => name),
                datasets: [{ label: "Total Spending", data: sorted.map(([, val]) => val) }],
            },
            options: {
                indexAxis: "y",
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: { x: { beginAtZero: true, title: { display: true, text: "Amount (Rs.)" } } },
            },
        });
    }

    window.updateExpenseCharts = function (expenses, categoryNames) {
        updateExpenseTrendChart(expenses);
        updateExpenseCategoryChart(expenses, categoryNames);
    };
})();
