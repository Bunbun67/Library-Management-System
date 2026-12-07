const overdueBody = document.getElementById("overdue-body");
const addBookForm = document.getElementById("add-book-form");
const addBookMessage = document.getElementById("add-book-message");
const logoutBtn = document.getElementById("logout-btn");

async function api(url, options = {}) {
    const response = await fetch(url, {
        headers: { "Content-Type": "application/json" },
        credentials: "same-origin",
        ...options,
    });
    if (response.status === 401) {
        window.location.href = "/login-page";
        throw new Error("Session expired");
    }
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || "Something went wrong");
    return data;
}

function el(tag, text) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    return node;
}

//overdue books
async function loadOverdue() {
    overdueBody.replaceChildren();
    try {
        const books = await api("/api/librarian/overdue");

        if (books.length === 0) {
            const row = document.createElement("tr");
            const cell = el("td", "No overdue books");
            cell.colSpan = 4;
            row.appendChild(cell);
            overdueBody.appendChild(row);
            return;
        }

        books.forEach((book) => {
            const row = document.createElement("tr");
            row.appendChild(el("td", book.title));
            row.appendChild(el("td", book.user_name));
            row.appendChild(el("td", book.email));
            row.appendChild(el("td", book.due_date));
            overdueBody.appendChild(row);
        });
    } catch (err) {
        console.error(err);
    }
}

//add a new book
addBookForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const newBook = {
        isbn: document.getElementById("book-isbn").value.trim(),
        title: document.getElementById("book-title").value.trim(),
        author: document.getElementById("book-author").value.trim(),
        genre: document.getElementById("book-genre").value.trim(),
        total_copies: Number(document.getElementById("book-copies").value),
    };

    try {
        const result = await api("/api/librarian/books", {
            method: "POST",
            body: JSON.stringify(newBook),
        });
        addBookMessage.textContent = result.message;
        addBookMessage.className = "message success";
        addBookForm.reset();
    } catch (err) {
        addBookMessage.textContent = err.message;
        addBookMessage.className = "message error";
    }
});

logoutBtn.addEventListener("click", async () => {
    try {
        await fetch("/logout", { method: "POST", credentials: "same-origin" });
    } finally {
        window.location.href = "/login-page";
    }
});

loadOverdue();