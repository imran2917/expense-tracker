/* Categories management controller. */
(function () {
    const api = window.AppAPI;
    if (!api.requireAuth()) return;
    api.bindLogoutButton();

    const form = document.getElementById("addCategoryForm");
    const nameInput = document.getElementById("categoryName");
    const tableBody = document.getElementById("categoryTableBody");

    function renderCategories(categories) {
        tableBody.innerHTML = "";
        categories.forEach((cat) => {
            const row = document.createElement("tr");
            const nameCell = document.createElement("td");
            nameCell.textContent = cat.name;

            const typeCell = document.createElement("td");
            typeCell.textContent = cat.is_default ? "Default" : "Custom";

            const actionCell = document.createElement("td");
            if (cat.is_default) {
                actionCell.textContent = "Protected";
            } else {
                const editBtn = document.createElement("button");
                editBtn.textContent = "Edit";
                editBtn.className = "btn-edit";
                editBtn.addEventListener("click", () => editCategory(cat));

                const deleteBtn = document.createElement("button");
                deleteBtn.textContent = "Delete";
                deleteBtn.className = "btn-delete";
                deleteBtn.addEventListener("click", () => deleteCategory(cat.id));

                actionCell.append(editBtn, deleteBtn);
            }

            row.append(nameCell, typeCell, actionCell);
            tableBody.appendChild(row);
        });
    }

    async function loadCategories() {
        try {
            const result = await api.apiRequest("/categories/");
            renderCategories(result.data.categories || []);
        } catch (error) {
            alert(error.message);
        }
    }

    async function editCategory(category) {
        const input = prompt("Enter the new category name:", category.name);
        if (input === null) return;
        const name = input.trim();
        if (!name) return alert("Category name cannot be empty.");

        try {
            await api.apiRequest(`/categories/${category.id}`, {
                method: "PUT",
                body: { name },
            });
            alert("Category updated successfully!");
            await loadCategories();
        } catch (error) {
            alert(error.message);
        }
    }

    async function deleteCategory(id) {
        if (!confirm("Are you sure you want to delete this category?")) return;
        try {
            await api.apiRequest(`/categories/${id}`, { method: "DELETE" });
            alert("Category deleted successfully!");
            await loadCategories();
        } catch (error) {
            alert(error.message);
        }
    }

    form?.addEventListener("submit", async (event) => {
        event.preventDefault();
        const name = nameInput.value.trim();
        if (!name) return alert("Please enter a category name.");
        try {
            await api.apiRequest("/categories/", { method: "POST", body: { name } });
            alert("Category added successfully!");
            form.reset();
            await loadCategories();
        } catch (error) {
            alert(error.message);
        }
    });

    loadCategories();
})();
