
let token = localStorage.getItem("sf_token");
let authMode = "login";
let chart = null;
let allTransactions = [];
let allCategories = [];

const $ = id => document.getElementById(id);

const money = n =>
    new Intl.NumberFormat("en-US", {
        style: "currency",
        currency: "USD"
    }).format(Number(n || 0));

async function api(path, opts = {}) {
    opts.headers = {
        ...(opts.headers || {}),
        ...(token ? { Authorization: "Bearer " + token } : {})
    };

    if (opts.body) {
        opts.headers["Content-Type"] = "application/json";
    }

    const response = await fetch(path, opts);
    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        throw Error(data.error || "Request failed");
    }

    return data;
}

function showAuth(mode) {
    authMode = mode;
    $("authSubmit").textContent =
        mode === "login" ? "Login" : "Create account";
    $("authMessage").textContent = "";
}

$("authForm").addEventListener("submit", async e => {
    e.preventDefault();

    try {
        const data = await api("/api/" + authMode, {
            method: "POST",
            body: JSON.stringify({
                username: $("username").value.trim(),
                password: $("password").value
            })
        });

        if (authMode === "register") {
            showAuth("login");
            $("authMessage").textContent =
                "Account created. Please log in.";
            return;
        }

        token = data.token;
        localStorage.setItem("sf_token", token);
        await startApp();

    } catch (err) {
        $("authMessage").textContent = err.message;
    }
});

function logout() {
    token = null;
    localStorage.removeItem("sf_token");

    $("app").hidden = true;
    $("auth").hidden = false;
    $("userArea").innerHTML = "";
}

async function startApp() {
    try {
        const me = await api("/api/me");

        $("auth").hidden = true;
        $("app").hidden = false;

        $("userArea").innerHTML =
            `${escapeHtml(me.username)} ·
             <button onclick="logout()">Logout</button>`;

        await refresh();

    } catch (err) {
        logout();
    }
}

// Navigation
document.querySelectorAll("nav button").forEach(button => {
    button.onclick = () => {
        document.querySelectorAll("nav button")
            .forEach(item => item.classList.remove("active"));

        button.classList.add("active");

        document.querySelectorAll(".view")
            .forEach(view => view.hidden = true);

        $(button.dataset.view).hidden = false;

        if (button.dataset.view === "analytics") {
            loadAnalytics();
        }
    };
});

// Refresh all application data
async function refresh() {
    await Promise.all([
        loadDashboard(),
        loadTransactions(),
        loadCategories(),
        loadBudgets(),
        loadAnalytics()
    ]);
}

// Safe HTML output
function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[char]);
}

// Dashboard
async function loadDashboard() {
    const data = await api("/api/dashboard");

    $("income").textContent = money(data.total_income);
    $("expenses").textContent = money(data.total_expenses);
    $("balance").textContent = money(data.net_balance);

    $("savings").textContent =
        data.savings == null
            ? "Not calculated"
            : money(data.savings);
}

// Add frontend controls
function addExtraControls() {
    const transactionView = $("transactions");

    if (!transactionView || $("transactionFilters")) return;

    const filters = document.createElement("div");
    filters.id = "transactionFilters";
    filters.className = "card";

    filters.innerHTML = `
        <h2>Filter transactions</h2>
        <div class="formgrid">
            <label>
                From
                <input type="date" id="filterFrom">
            </label>
            <label>
                To
                <input type="date" id="filterTo">
            </label>
            <button type="button" id="applyFilters">Apply filters</button>
            <button type="button" id="clearFilters">Clear filters</button>
        </div>
    `;

    const historyCard = $("txList").parentElement;
    transactionView.insertBefore(filters, historyCard);

    const categoryCard = document.createElement("div");
    categoryCard.className = "card";

    categoryCard.innerHTML = `
        <h2>Manage categories</h2>
        <form id="categoryForm" class="formgrid">
            <input id="categoryName"
                   placeholder="New category name"
                   required minlength="2" maxlength="40">
            <button class="primary">Add category</button>
        </form>
        <div id="categoryList"></div>
    `;

    transactionView.insertBefore(categoryCard, filters);

    $("applyFilters").onclick = renderTransactions;

    $("clearFilters").onclick = () => {
        $("filterFrom").value = "";
        $("filterTo").value = "";
        renderTransactions();
    };

    $("categoryForm").onsubmit = addCategory;
}

// Categories
async function loadCategories() {
    const rows = await api("/api/categories");
    allCategories = rows;

    ["txCategory", "budgetCategory"].forEach(id => {
        const element = $(id);

        if (!element || !element.options.length) return;

        const firstOption = element.options[0].outerHTML;

        element.innerHTML = firstOption +
            rows.map(category =>
                `<option value="${Number(category.id)}">
                    ${escapeHtml(category.name)}
                </option>`
            ).join("");
    });

    if ($("categoryList")) {
        $("categoryList").innerHTML = rows.length
            ? rows.map(category => `
                <div class="item">
                    <span>${escapeHtml(category.name)}</span>
                    <span>
                        <button type="button"
                                onclick="editCategory(${Number(category.id)})">
                            Edit
                        </button>

                        <button type="button"
                                class="danger"
                                onclick="removeCategory(${Number(category.id)})">
                            Delete
                        </button>
                    </span>
                </div>
            `).join("")
            : "No categories available.";
    }
}

// Add category
async function addCategory(event) {
    event.preventDefault();

    const name = $("categoryName").value.trim();

    if (!name) {
        alert("Enter a category name.");
        return;
    }

    try {
        await api("/api/categories", {
            method: "POST",
            body: JSON.stringify({ name })
        });

        $("categoryForm").reset();
        await loadCategories();

        alert("Category added successfully.");

    } catch (err) {
        alert(err.message);
    }
}

// Edit category
async function editCategory(id) {
    const category = allCategories.find(
        item => Number(item.id) === Number(id)
    );

    if (!category) {
        alert("Category not found.");
        return;
    }

    const name = prompt(
        "Enter new category name:",
        category.name
    );

    if (name === null) return;

    if (!name.trim()) {
        alert("Category name is required.");
        return;
    }

    if (name.trim().length > 40) {
        alert("Category name must be 40 characters or less.");
        return;
    }

    try {
        await api("/api/categories/" + id, {
            method: "PUT",
            body: JSON.stringify({ name: name.trim() })
        });

        await refresh();

        alert("Category updated successfully.");

    } catch (err) {
        alert(err.message);
    }
}

// Delete category
async function removeCategory(id) {
    if (!confirm("Are you sure you want to delete this category?")) {
        return;
    }

    try {
        await api("/api/categories/" + id, {
            method: "DELETE"
        });

        await refresh();

        alert("Category deleted successfully.");

    } catch (err) {
        alert(err.message);
    }
}

// Transactions
$("txForm").onsubmit = async event => {
    event.preventDefault();

    try {
        await api("/api/transactions", {
            method: "POST",
            body: JSON.stringify({
                type: $("txType").value,
                amount: $("txAmount").value,
                date: $("txDate").value,
                category_id: $("txCategory").value || null,
                description: $("txDescription").value
            })
        });

        event.target.reset();
        $("txDate").value = new Date().toISOString().slice(0, 10);

        await refresh();

        alert("Transaction added successfully.");

    } catch (err) {
        alert(err.message);
    }
};

async function loadTransactions() {
    allTransactions = await api("/api/transactions");
    renderTransactions();
}

function renderTransactions() {
    const from = $("filterFrom")?.value || "";
    const to = $("filterTo")?.value || "";

    if (from && to && from > to) {
        alert("The starting date cannot be after the ending date.");
        return;
    }

    const filtered = allTransactions.filter(transaction => {
        return (!from || transaction.date >= from) &&
               (!to || transaction.date <= to);
    });

    $("txList").innerHTML = filtered.length
        ? filtered.map(transaction => `
            <div class="item">
                <span>
                    <b>${escapeHtml(
                        transaction.description || transaction.type
                    )}</b>
                    <br>
                    <small>
                        ${escapeHtml(transaction.date)}
                        ·
                        ${escapeHtml(transaction.category || "Uncategorized")}
                    </small>
                </span>

                <span>
                    ${transaction.type === "income" ? "+" : "−"}
                    ${money(transaction.amount)}

                    <button type="button"
                            onclick="editTx(${Number(transaction.id)})">
                        Edit
                    </button>

                    <button type="button"
                            class="danger"
                            onclick="removeTx(${Number(transaction.id)})">
                        Delete
                    </button>
                </span>
            </div>
        `).join("")
        : "No transactions found for this period.";
}

// Edit transaction
async function editTx(id) {
    const transaction = allTransactions.find(
        item => Number(item.id) === Number(id)
    );

    if (!transaction) {
        alert("Transaction not found.");
        return;
    }

    const type = prompt(
        "Type: income or expense",
        transaction.type
    );

    if (type === null) return;

    if (!["income", "expense"].includes(type.trim().toLowerCase())) {
        alert("Type must be income or expense.");
        return;
    }

    const amount = prompt("Enter amount:", transaction.amount);
    if (amount === null) return;

    if (!Number.isFinite(Number(amount)) || Number(amount) <= 0) {
        alert("Enter a valid positive amount.");
        return;
    }

    const date = prompt("Enter date (YYYY-MM-DD):", transaction.date);
    if (date === null) return;

    if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) {
        alert("Enter date in YYYY-MM-DD format.");
        return;
    }

    const description = prompt(
        "Enter description:",
        transaction.description || ""
    );

    if (description === null) return;

    const category = prompt(
        "Enter category ID, or leave blank for no category:",
        transaction.category_id ?? ""
    );

    if (category === null) return;

    try {
        await api("/api/transactions/" + id, {
            method: "PUT",
            body: JSON.stringify({
                type: type.trim().toLowerCase(),
                amount,
                date,
                description,
                category_id: category.trim() || null
            })
        });

        await refresh();
        alert("Transaction updated successfully.");

    } catch (err) {
        alert(err.message);
    }
}

// Delete transaction
async function removeTx(id) {
    if (!confirm("Delete this transaction?")) return;

    try {
        await api("/api/transactions/" + id, {
            method: "DELETE"
        });

        await refresh();
        alert("Transaction deleted successfully.");

    } catch (err) {
        alert(err.message);
    }
}

// Budgets
$("budgetForm").onsubmit = async event => {
    event.preventDefault();

    try {
        await api("/api/budgets", {
            method: "POST",
            body: JSON.stringify({
                period: $("budgetPeriod").value,
                amount: $("budgetAmount").value,
                category_id: $("budgetCategory").value || null,
                savings_target: $("savingsTarget").value || 0
            })
        });

        event.target.reset();
        await refresh();

        alert("Budget saved successfully.");

    } catch (err) {
        alert(err.message);
    }
};

async function loadBudgets() {
    const rows = await api("/api/budgets");
    const analyticsData = await api("/api/analytics");

    $("budgetList").innerHTML = rows.length
        ? rows.map((budget, index) => {
            const result = analyticsData.budgets?.[index] || {};
            const utilization = Number(
                result.utilization_percent || 0
            );

            const target = Number(budget.savings_target || 0);

            return `
                <div class="card">
                    <h3>
                        ${escapeHtml(budget.period)} budget
                        · ${escapeHtml(budget.category || "Overall")}
                    </h3>

                    <p>Budget amount: <b>${money(budget.amount)}</b></p>
                    <p>Spent: ${money(result.spent || 0)}</p>
                    <p>Utilization: ${utilization.toFixed(1)}%</p>
                    <p>Savings target: ${money(target)}</p>

                    ${
                        result.overspent
                            ? "<p>Warning: Budget exceeded.</p>"
                            : utilization >= 100
                                ? "<p>Warning: Budget reached.</p>"
                                : ""
                    }
                </div>
            `;
        }).join("")
        : "No budgets created yet.";
}

// Analytics
async function loadAnalytics() {
    const data = await api("/api/analytics");
    const categories = data.by_category || [];

    $("analyticsContent").innerHTML = categories.length
        ? categories.map(item => `
            <p>
                ${escapeHtml(item.category)}:
                <b>${money(item.total)}</b>
            </p>
        `).join("")
        : "No expense data yet.";

    const canvas = $("spendChart");

    if (!canvas || typeof Chart === "undefined") return;

    const labels = categories.map(item => item.category);
    const values = categories.map(item => item.total);

    if (chart) chart.destroy();

    chart = new Chart(canvas, {
        type: "doughnut",
        data: {
            labels,
            datasets: [{ data: values }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true
        }
    });
}

// Export filtered transactions
function exportReport(event) {
    event.preventDefault();

    const from = $("filterFrom")?.value || "";
    const to = $("filterTo")?.value || "";

    if (from && to && from > to) {
        alert("Invalid date range.");
        return false;
    }

    const rows = allTransactions.filter(transaction =>
        (!from || transaction.date >= from) &&
        (!to || transaction.date <= to)
    );

    const headers = [
        "ID",
        "Type",
        "Amount",
        "Date",
        "Category",
        "Description"
    ];

    const csvEscape = value =>
        '"' + String(value ?? "").replace(/"/g, '""') + '"';

    const csv = [
        headers,
        ...rows.map(transaction => [
            transaction.id,
            transaction.type,
            transaction.amount,
            transaction.date,
            transaction.category || "Uncategorized",
            transaction.description || ""
        ])
    ].map(row => row.map(csvEscape).join(",")).join("\n");

    const blob = new Blob([csv], {
        type: "text/csv;charset=utf-8;"
    });

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    link.href = url;
    link.download = "smartfinance_report.csv";
    link.click();

    URL.revokeObjectURL(url);

    return false;
}

// Start
addExtraControls();

$("txDate").value = new Date().toISOString().slice(0, 10);

if (token) {
    startApp();
}
