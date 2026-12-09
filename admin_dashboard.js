const logoutBtn = document.getElementById("logout-btn");
const createUserForm = document.getElementById("create-user-form");
const usersBody = document.getElementById("users-body");
const recordsBody = document.getElementById("records-body");
const recordsFilterForm = document.getElementById("records-filter-form");
const recordsSearchInput = document.getElementById("records-search-input");
const clearRecordsFilterBtn = document.getElementById("clear-records-filter-btn");

const statTotalUsers = document.getElementById("stat-total-users");
const statMembers = document.getElementById("stat-members");
const statLibrarians = document.getElementById("stat-librarians");
const statActiveLoans = document.getElementById("stat-active-loans");

const messageBox = document.createElement("p");
messageBox.id = "message-box";
messageBox.setAttribute("role", "status");
document.querySelector("header").after(messageBox);

let allRecords = [];

function showMessage(text, isError = false) {
    messageBox.textContent = text;
    messageBox.className = isError ? "message error" : "message success";
}

function clearMessage() {
    messageBox.textContent = "";
    messageBox.className = "";
}

async function api(url, options = {}) {
    console.log("Requesting URL:", url);

    const response = await fetch(url, {
        headers: { "Content-Type": "application/json" },
        credentials: "same-origin",
        ...options,
    });

    console.log("Response status:", response.status);

    if (response.status === 401) {
        window.location.href = "/login-page";
        throw new Error("Session expired");
    }

    const data = await response.json().catch(() => ({}));

    if (!response.ok) throw new Error(data.error || "Something went wrong");
    return data;
}

function el(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
}

async function loadAdmin() {
    document.querySelector("header h1").textContent = "Welcome, Admin.";
}

async function loadUsers() {
    try {
        const data = await api("/api/admin/overview");

        renderUsers(data.users);

        statTotalUsers.textContent = data.total_users;
        statMembers.textContent = data.members;
        statLibrarians.textContent = data.librarians;
        statActiveLoans.textContent = data.active_loans;

    } catch (err) {
        showMessage(err.message, true);
    }
}

function updateUserStats(users) {
    statTotalUsers.textContent = users.length;
    statMembers.textContent = users.filter((u) => u.role === "member").length;
    statLibrarians.textContent = users.filter((u) => u.role === "librarian").length;
}

function renderUsers(users) {
    usersBody.replaceChildren();

    if (users.length === 0) {
        const row = document.createElement("tr");
        const cell = el("td", "No user accounts found.");
        cell.colSpan = 6;
        row.appendChild(cell);
        usersBody.appendChild(row);
        return;
    }

    users.forEach((user) => {
        const row = document.createElement("tr");
        row.appendChild(el("td", user.user_name));
        row.appendChild(el("td", user.email));
        row.appendChild(el("td", user.role));
        row.appendChild(el("td", user.is_active === false ? "Inactive" : "Active"));

        //assign role dropdown
        const roleCell = document.createElement("td");
        const roleSelect = document.createElement("select");
        ["member", "librarian", "admin"].forEach((roleValue) => {
            const option = document.createElement("option");
            option.value = roleValue;
            option.textContent = roleValue.charAt(0).toUpperCase() + roleValue.slice(1);
            option.selected = user.role === roleValue;
            roleSelect.appendChild(option);
        });
        roleSelect.addEventListener("change", () => changeUserRole(user.user_id, roleSelect.value));
        roleCell.appendChild(roleSelect);
        row.appendChild(roleCell);

        //activate, deactivate toggle
        const actionCell = document.createElement("td");
        const isActive = user.is_active !== false;
        const toggleBtn = el("button", isActive ? "Deactivate" : "Activate");
        toggleBtn.type = "button";
        toggleBtn.addEventListener("click", () => toggleUserStatus(user.user_id, !isActive, toggleBtn));
        actionCell.appendChild(toggleBtn);
        row.appendChild(actionCell);

        usersBody.appendChild(row);
    });
}

async function changeUserRole(userId, newRole) {
    clearMessage();
    try {
        const result = await api(`/api/admin/users/${userId}/role`, {
            method: "POST",
            body: JSON.stringify({ role: newRole }),
        });
        showMessage(result.message || "User role updated.");
        await loadUsers();
    } catch (err) {
        showMessage(err.message, true);
        await loadUsers();
    }
}

async function toggleUserStatus(userId, isActive, button) {
    clearMessage();
    const actionLabel = isActive ? "activate" : "deactivate";
    if (!window.confirm(`Are you sure you want to ${actionLabel} this account?`)) {
        return;
    }

    button.disabled = true;
    try {
        const result = await api(`/api/admin/users/${userId}/status`, {
            method: "POST",
            body: JSON.stringify({ is_active: isActive }),
        });
        showMessage(result.message || "Account status updated.");
        await loadUsers();
    } catch (err) {
        showMessage(err.message, true);
    } finally {
        button.disabled = false;
    }
}

createUserForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearMessage();

    const payload = {
        user_name: document.getElementById("new-user-name").value.trim(),
        email: document.getElementById("new-user-email").value.trim(),
        password: document.getElementById("new-user-password").value,
        role: document.getElementById("new-user-role").value,
    };

    try {
        const result = await api("/api/admin/users", {
            method: "POST",
            body: JSON.stringify(payload),
        });
        showMessage(result.message || "Account created.");
        createUserForm.reset();
        await loadUsers();
    } catch (err) {
        showMessage(err.message, true);
    }
});

async function loadRecords() {
    try {
        allRecords = await api("/api/admin/records");
        statActiveLoans.textContent = allRecords.filter((r) => !r.return_date).length;
        applyRecordsFilter();
    } catch (err) {
        showMessage(err.message, true);
    }
}

function applyRecordsFilter() {
    const term = recordsSearchInput.value.trim().toLowerCase();

    const filtered = allRecords.filter((rec) =>
        (rec.title || "").toLowerCase().includes(term) ||
        (rec.user_name || "").toLowerCase().includes(term) ||
        (rec.status || "").toLowerCase().includes(term)
    );

    renderRecords(filtered);
}


function formatDate(date) {
    if (!date) return "Not returned";

    const d = new Date(date);

    return d.toLocaleDateString("en-US", {
        month: "short",
        day: "numeric",
        year: "numeric",
        timeZone: "UTC"
    });
}

function renderRecords(records) {
    recordsBody.replaceChildren();

    if (records.length === 0) {
        const row = document.createElement("tr");
        const cell = el("td", "No library records found.");
        cell.colSpan = 7;
        row.appendChild(cell);
        recordsBody.appendChild(row);
        return;
    }

    records.forEach((rec) => {
        const row = document.createElement("tr");

        if (rec.status === "Overdue") {
            row.classList.add("overdue");
        }

        row.appendChild(el("td", rec.transaction_id));
        row.appendChild(el("td", rec.title));
        row.appendChild(el("td", rec.user_name));
        row.appendChild(el("td", formatDate(rec.borrow_date)));
        row.appendChild(el("td", formatDate(rec.due_date)));
        row.appendChild(el("td", formatDate(rec.return_date)));
        row.appendChild(el("td", rec.status || (rec.return_date ? "Returned" : "Borrowed")));

        recordsBody.appendChild(row);
    });
}

// Search records
recordsFilterForm.addEventListener("submit", (event) => {
    event.preventDefault();
    applyRecordsFilter();
});

recordsSearchInput.addEventListener("input", () => {
    applyRecordsFilter();
});

// Clear search
clearRecordsFilterBtn.addEventListener("click", () => {
    recordsSearchInput.value = "";
    applyRecordsFilter();
});

// Logout
logoutBtn.addEventListener("click", async () => {
    try {
        await fetch("/logout", {
            method: "POST",
            credentials: "same-origin"
        });
    } finally {
        window.location.href = "/login-page";
    }
});

// Load dashboard
loadAdmin();
loadUsers();
loadRecords();
