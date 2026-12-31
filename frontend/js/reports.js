/* PDF report export honoring active filters when available. */
(function () {
    document.getElementById("generateReport")?.addEventListener("click", async () => {
        try {
            const source =
                typeof window.getFilteredExpenses === "function"
                    ? window.getFilteredExpenses()
                    : (await window.AppAPI.apiRequest("/expenses/")).data?.expenses || [];

            if (!source.length) {
                alert("No expenses available to export.");
                return;
            }

            const categoryMap = window.expenseCategoryNames || {};
            const { jsPDF } = window.jspdf;
            const doc = new jsPDF();
            doc.setFontSize(16);
            doc.text("Expense Report", 14, 18);

            const rows = source.map((exp) => [
                exp.title,
                exp.description || "-",
                categoryMap[exp.category_id] || "Unknown",
                window.AppAPI.formatPKR(exp.amount),
                new Date(exp.created_at).toLocaleDateString(),
            ]);

            const total = source.reduce((sum, exp) => sum + Number(exp.amount), 0);
            doc.autoTable({
                head: [["Title", "Description", "Category", "Amount", "Date"]],
                body: rows,
                startY: 25,
            });

            const finalY = doc.lastAutoTable ? doc.lastAutoTable.finalY + 10 : 40;
            doc.setFontSize(12);
            doc.text(`Total Expenses: ${window.AppAPI.formatPKR(total)}`, 14, finalY);
            doc.save("expenses-report.pdf");
        } catch (error) {
            console.error("PDF Export Error:", error);
            alert("Unable to generate PDF.");
        }
    });
})();
