/* Dashboard charts and AI current-month forecast controller. */
(function () {
    const api = window.AppAPI;
    api.bindLogoutButton();

    const addModal = document.getElementById("addExpenseModal");
    document.getElementById("addExpenseBtn")?.addEventListener("click", () => {
        if (addModal) addModal.style.display = "flex";
    });
    document.getElementById("closeAddModal")?.addEventListener("click", () => {
        if (addModal) addModal.style.display = "none";
    });

    const chartInstances = {};
    function renderChart(key, canvasId, config) {
        const canvas = document.getElementById(canvasId);
        if (!canvas) return;
        chartInstances[key]?.destroy();
        chartInstances[key] = new Chart(canvas, config);
    }

    window.updateMonthlyExpenseChart = function (expenses) {
        const today = new Date();
        const monthlyTotals = {};
        const labels = [];

        for (let i = 5; i >= 0; i--) {
            const d = new Date(today.getFullYear(), today.getMonth() - i, 1);
            const key = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
            monthlyTotals[key] = 0;
            labels.push(d.toLocaleDateString("en-US", { month: "short", year: "numeric" }));
        }

        expenses.forEach((exp) => {
            const d = new Date(exp.created_at);
            if (Number.isNaN(d.getTime())) return;
            const key = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
            if (Object.hasOwn(monthlyTotals, key)) {
                monthlyTotals[key] += Number(exp.amount);
            }
        });

        renderChart("monthly", "monthlyExpenseChart", {
            type: "bar",
            data: {
                labels,
                datasets: [{
                    label: "Monthly Spending (Rs.)",
                    data: Object.values(monthlyTotals),
                    backgroundColor: "rgba(54, 162, 235, 0.65)",
                    borderColor: "rgb(54, 162, 235)",
                    borderWidth: 1,
                    borderRadius: 6,
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: { y: { beginAtZero: true, title: { display: true, text: "Amount (Rs.)" } } },
            },
        });
    };

    window.updateCategoryExpenseChart = function (expenses, categoryNames) {
        const totals = {};
        Object.keys(categoryNames).forEach((id) => { totals[id] = 0; });
        expenses.forEach((exp) => {
            if (Object.hasOwn(totals, exp.category_id)) {
                totals[exp.category_id] += Number(exp.amount);
            }
        });

        renderChart("category", "categoryExpenseChart", {
            type: "doughnut",
            data: {
                labels: Object.keys(totals).map((id) => categoryNames[id]),
                datasets: [{
                    label: "Category Spending",
                    data: Object.values(totals),
                    backgroundColor: [
                        "#4e79a7", "#f28e2b", "#e15759", "#76b7b2", "#59a14f",
                        "#edc949", "#af7aa1", "#ff9da7", "#9c755f", "#bab0ab",
                    ],
                    borderWidth: 2,
                    borderColor: "#ffffff",
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { position: "bottom" } },
            },
        });
    };

    async function loadCurrentMonthPrediction() {
        const predictionEl = document.getElementById("predictedMonthEnd");
        const detailsEl = document.getElementById("currentMonthPredictionDetails");
        if (!predictionEl || !detailsEl) return;

        try {
            const result = await api.apiRequest("/expenses/predictions/current-month");
            const p = result.data;
            const current = Number(p.current_spending);
            const predicted = Number(p.predicted_month_end_spending);

            predictionEl.textContent = `Rs. ${predicted.toFixed(2)}`;
            detailsEl.textContent = `Spent: Rs. ${current.toFixed(2)} | Days remaining: ${p.days_remaining}`;

            renderChart("forecast", "currentMonthForecastChart", {
                type: "bar",
                data: {
                    labels: ["Spent So Far", "Predicted Month-End"],
                    datasets: [{
                        label: "Spending (Rs.)",
                        data: [current, predicted],
                        backgroundColor: ["rgba(54, 162, 235, 0.7)", "rgba(75, 192, 120, 0.7)"],
                        borderRadius: 6,
                    }],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: { y: { beginAtZero: true, title: { display: true, text: "Amount (Rs.)" } } },
                },
            });
        } catch (error) {
            predictionEl.textContent = "Unavailable";
            detailsEl.textContent = error.message;
        }
    }

    window.loadCurrentMonthPrediction = loadCurrentMonthPrediction;
    loadCurrentMonthPrediction();
})();
