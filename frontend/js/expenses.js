/* Expense CRUD, table rendering, filtering, and sorting controller. */
(function () {
    const api = window.AppAPI;
    if (!api.requireAuth()) return;

    const tableBody = document.getElementById("expenseTableBody");
    const addForm = document.getElementById("addExpenseForm");
    const editForm = document.getElementById("editExpenseForm");
    const addModal = document.getElementById("addExpenseModal");
    const editModal = document.getElementById("editExpenseModal");
    const addCatSelect = document.getElementById("expenseCategory");
    const editCatSelect = document.getElementById("editExpenseCategory");
    const searchInput = document.getElementById("searchExpense");
    const startDateInput = document.getElementById("startDate");
    const endDateInput = document.getElementById("endDate");
    const totalEl = document.getElementById("totalExpenses");
    const countEl = document.getElementById("totalTransactions");
    const avgEl = document.getElementById("averageExpense");

    let allExpenses = [];
    let categoryNames = {};
    let selectedExpenseId = null;
    let dateAscending = false;
    let amountAscending = false;

    function populateSelect(select, categories) {
        if (!select) return;
        select.innerHTML = '<option value="" disabled selected>Select a category</option>';
        categories.forEach((cat) => {
            const opt = document.createElement("option");
            opt.value = cat.id;
            opt.textContent = cat.name;
            select.appendChild(opt);
        });
    }

    async function loadCategories() {
        try {
            const result = await api.apiRequest("/categories/");
            const categories = result.data.categories || [];
            categoryNames = {};
            categories.forEach((c) => { categoryNames[c.id] = c.name; });
            window.expenseCategoryNames = categoryNames;
            populateSelect(addCatSelect, categories);
            populateSelect(editCatSelect, categories);
        } catch (error) {
            alert(error.message || "Unable to load categories.");
        }
    }

    function getFilteredExpenses() {
        const term = (searchInput?.value || "").toLowerCase().trim();
        const start = startDateInput?.value || "";
        const end = endDateInput?.value || "";

        return allExpenses.filter((exp) => {
            const matchesText =
                !term ||
                exp.title.toLowerCase().includes(term) ||
                (exp.description || "").toLowerCase().includes(term);
            const dateKey = api.toLocalDateKey(exp.created_at);
            return matchesText && (!start || dateKey >= start) && (!end || dateKey <= end);
        });
    }

    function updateSummary(expenses) {
        const total = expenses.reduce((sum, e) => sum + Number(e.amount), 0);
        const count = expenses.length;
        if (totalEl) totalEl.textContent = api.formatPKR(total);
        if (countEl) countEl.textContent = String(count);
        if (avgEl) avgEl.textContent = api.formatPKR(count ? total / count : 0);
    }

    function buildRow(exp) {
        const row = document.createElement("tr");
        row.dataset.id = exp.id;
        row.dataset.date = exp.created_at;
        row.dataset.amount = exp.amount;

        const values = [
            exp.title,
            exp.description || "-",
            categoryNames[exp.category_id] || "Unknown",
            api.formatPKR(exp.amount),
            new Date(exp.created_at).toLocaleDateString(),
            new Date(exp.updated_at || exp.created_at).toLocaleDateString(),
        ];
        values.forEach((val) => {
            const td = document.createElement("td");
            td.textContent = val;
            row.appendChild(td);
        });

        const actions = document.createElement("td");
        const editBtn = document.createElement("button");
        editBtn.textContent = "Edit";
        editBtn.className = "btn-edit";
        editBtn.addEventListener("click", () => openEditModal(exp));

        const deleteBtn = document.createElement("button");
        deleteBtn.textContent = "Delete";
        deleteBtn.className = "btn-delete";
        deleteBtn.addEventListener("click", () => deleteExpense(exp.id));

        actions.append(editBtn, deleteBtn);
        row.appendChild(actions);
        return row;
    }

    function renderTable(expenses) {
        if (!tableBody) return;
        const displayed = totalEl ? expenses.slice(0, 5) : expenses;
        tableBody.innerHTML = "";
        if (!displayed.length) {
            tableBody.innerHTML = '<tr><td colspan="7" class="empty-message">No expenses found.</td></tr>';
            return;
        }
        displayed.forEach((exp) => tableBody.appendChild(buildRow(exp)));
    }

    function applyFilters() {
        const filtered = getFilteredExpenses();
        renderTable(filtered);
        window.updateExpenseCharts?.(filtered, categoryNames);
    }

    async function loadExpenses() {
        try {
            const result = await api.apiRequest("/expenses/");
            allExpenses = (result.data.expenses || []).sort(
                (a, b) => new Date(b.created_at) - new Date(a.created_at)
            );
            window.updateMonthlyExpenseChart?.(allExpenses);
            window.updateCategoryExpenseChart?.(allExpenses, categoryNames);
            window.loadCurrentMonthPrediction?.();
            updateSummary(allExpenses);
            applyFilters();
        } catch (error) {
            alert(error.message || "Unable to fetch expenses.");
        }
    }

    function openEditModal(exp) {
        selectedExpenseId = exp.id;
        document.getElementById("editExpenseTitle").value = exp.title;
        document.getElementById("editExpenseDescription").value = exp.description || "";
        document.getElementById("editExpenseAmount").value = exp.amount;
        if (editCatSelect) editCatSelect.value = exp.category_id;
        if (editModal) editModal.style.display = "flex";
    }

    async function deleteExpense(id) {
        if (!confirm("Are you sure you want to delete this expense?")) return;
        try {
            await api.apiRequest(`/expenses/${id}`, { method: "DELETE" });
            alert("Expense deleted successfully!");
            await loadExpenses();
        } catch (error) {
            alert(error.message);
        }
    }

    addForm?.addEventListener("submit", async (event) => {
        event.preventDefault();
        try {
            await api.apiRequest("/expenses/", {
                method: "POST",
                body: {
                    title: document.getElementById("expenseTitle").value.trim(),
                    description: document.getElementById("expenseDescription").value.trim(),
                    amount: Number(document.getElementById("expenseAmount").value),
                    category_id: Number(addCatSelect.value),
                    show: true,
                },
            });
            alert("Expense added successfully!");
            addForm.reset();
            if (addModal) addModal.style.display = "none";
            await loadExpenses();
        } catch (error) {
            alert(error.message);
        }
    });

    editForm?.addEventListener("submit", async (event) => {
        event.preventDefault();
        if (selectedExpenseId === null) return alert("No expense selected.");
        try {
            await api.apiRequest(`/expenses/${selectedExpenseId}`, {
                method: "PUT",
                body: {
                    title: document.getElementById("editExpenseTitle").value.trim(),
                    description: document.getElementById("editExpenseDescription").value.trim(),
                    amount: Number(document.getElementById("editExpenseAmount").value),
                    category_id: Number(editCatSelect.value),
                    show: true,
                },
            });
            alert("Expense updated successfully!");
            editForm.reset();
            if (editModal) editModal.style.display = "none";
            selectedExpenseId = null;
            await loadExpenses();
        } catch (error) {
            alert(error.message);
        }
    });

    document.getElementById("closeEditModal")?.addEventListener("click", () => {
        if (editModal) editModal.style.display = "none";
    });

    searchInput?.addEventListener("input", applyFilters);
    startDateInput?.addEventListener("change", applyFilters);
    endDateInput?.addEventListener("change", applyFilters);
    document.getElementById("clearFilters")?.addEventListener("click", () => {
        if (startDateInput) startDateInput.value = "";
        if (endDateInput) endDateInput.value = "";
        if (searchInput) searchInput.value = "";
        applyFilters();
    });

    document.getElementById("sortDate")?.addEventListener("click", function () {
        dateAscending = !dateAscending;
        allExpenses.sort((a, b) => {
            const diff = new Date(a.created_at) - new Date(b.created_at);
            return dateAscending ? diff : -diff;
        });
        this.textContent = dateAscending ? "Date ↑" : "Date ↓";
        applyFilters();
    });

    document.getElementById("sortAmount")?.addEventListener("click", function () {
        amountAscending = !amountAscending;
        allExpenses.sort((a, b) => {
            const diff = Number(a.amount) - Number(b.amount);
            return amountAscending ? diff : -diff;
        });
        this.textContent = amountAscending ? "Amount ↑" : "Amount ↓";
        applyFilters();
    });

    window.getFilteredExpenses = getFilteredExpenses;
    window.loadExpenses = loadExpenses;

    (async () => {
        if (addCatSelect || editCatSelect) await loadCategories();
        await loadExpenses();
    })();
})();
