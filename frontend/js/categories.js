
const API_URL = "http://127.0.0.1:8000/categories/";

const token = localStorage.getItem("access_token");

const categoryForm = document.getElementById("addCategoryForm");
const categoryName = document.getElementById("categoryName");
const categoryTableBody = document.getElementById("categoryTableBody");
const logoutBtn = document.getElementById("logoutBtn");

// Check authentication
if (!token) {
    window.location.href = "index.html";
}

// Handle API errors
async function getErrorMessage(response) {
    const result = await response.json();

    return result.detail || result.message || "Something went wrong";
}

// Load all categories
async function loadCategories() {
    try {
        const response = await fetch(API_URL, {
            method: "GET",
            headers: {
                "Authorization": `Bearer ${token}`
            }
        });

        if (!response.ok) {
            alert(await getErrorMessage(response));
            return;
        }

        const result = await response.json();
        const categories = result.data.categories;

        categoryTableBody.innerHTML = "";

        categories.forEach(function (category) {
            const row = document.createElement("tr");

            const nameCell = document.createElement("td");
            nameCell.textContent = category.name;

            const typeCell = document.createElement("td");
            typeCell.textContent = category.is_default ? "Default" : "Custom";

            const actionCell = document.createElement("td");

            if (!category.is_default) {
                const editButton = document.createElement("button");
                editButton.textContent = "Edit";
                editButton.classList.add("btn-edit");

                editButton.addEventListener("click", function () {
                    editCategory(category);
                });

                const deleteButton = document.createElement("button");
                deleteButton.textContent = "Delete";
                deleteButton.classList.add("btn-delete");

                deleteButton.addEventListener("click", function () {
                    deleteCategory(category.id);
                });

                actionCell.appendChild(editButton);
                actionCell.appendChild(deleteButton);
            } else {
                actionCell.textContent = "Protected";
            }

            row.appendChild(nameCell);
            row.appendChild(typeCell);
            row.appendChild(actionCell);

            categoryTableBody.appendChild(row);
        });

    } catch (error) {
        console.error("Load Categories Error:", error);
        alert("Unable to connect to the backend.");
    }
}

// Add a category
categoryForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    const name = categoryName.value.trim();

    if (!name) {
        alert("Please enter a category name.");
        return;
    }

    try {
        const response = await fetch(API_URL, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${token}`
            },
            body: JSON.stringify({ name: name })
        });

        if (!response.ok) {
            alert(await getErrorMessage(response));
            return;
        }

        alert("Category added successfully!");

        categoryForm.reset();
        await loadCategories();

    } catch (error) {
        console.error("Add Category Error:", error);
        alert("Unable to connect to the backend.");
    }
});

// Edit a category
async function editCategory(category) {
    const newName = prompt("Enter the new category name:", category.name);

    if (newName === null) return;

    const name = newName.trim();

    if (!name) {
        alert("Category name cannot be empty.");
        return;
    }

    try {
        const response = await fetch(`${API_URL}${category.id}`, {
            method: "PUT",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${token}`
            },
            body: JSON.stringify({ name: name })
        });

        if (!response.ok) {
            alert(await getErrorMessage(response));
            return;
        }

        alert("Category updated successfully!");
        await loadCategories();

    } catch (error) {
        console.error("Edit Category Error:", error);
        alert("Unable to connect to the backend.");
    }
}

// Delete a category
async function deleteCategory(categoryId) {
    const confirmed = confirm(
        "Are you sure you want to delete this category?"
    );

    if (!confirmed) return;

    try {
        const response = await fetch(`${API_URL}${categoryId}`, {
            method: "DELETE",
            headers: {
                "Authorization": `Bearer ${token}`
            }
        });

        if (!response.ok) {
            alert(await getErrorMessage(response));
            return;
        }

        alert("Category deleted successfully!");
        await loadCategories();

    } catch (error) {
        console.error("Delete Category Error:", error);
        alert("Unable to connect to the backend.");
    }
}

// Logout
logoutBtn?.addEventListener("click", function () {
    localStorage.removeItem("access_token");
    window.location.href = "index.html";
});

// Load categories when the page opens
loadCategories();
