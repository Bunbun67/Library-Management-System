const overdueBody = document.getElementById("overdue-body");

const addBookForm = document.getElementById("add-book-form");
const addBookMessage = document.getElementById("add-book-message");

const editSearchForm = document.getElementById("edit-book-search-form");
const editSearchInput = document.getElementById("edit-search-input");
const editBooksList = document.getElementById("edit-books-list");
const editBookForm = document.getElementById("edit-book-form");
const editBookHeading = document.getElementById("edit-book-heading");
const editBookIsbn = document.getElementById("edit-book-isbn");
const editBookTitle = document.getElementById("edit-book-title");
const editBookAuthor = document.getElementById("edit-book-author");
const editBookGenre = document.getElementById("edit-book-genre");
const editBookCopies = document.getElementById("edit-book-copies");
const cancelEditBtn = document.getElementById("cancel-edit-btn");
const editBookMessage = document.getElementById("edit-book-message");

const checkoutForm = document.getElementById("checkout-form");
const checkoutMemberEmail = document.getElementById("checkout-member-email");
const checkoutBookIsbn = document.getElementById("checkout-book-isbn");

const circulationMessage = document.getElementById("circulation-message");
const activeLoansBody = document.getElementById("active-loans-body");
const logoutBtn = document.getElementById("logout-btn");


function showStatus(element, text, isError = false) {
    element.textContent = text;
    element.className = isError ? "message error" : "message success";
}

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

function el(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
}

//overdue books
async function loadOverdue() {
    overdueBody.replaceChildren();
    try {
        const books = await api("/api/librarian/overdue");

        if (books.length === 0) {
            const row = document.createElement("tr");
            const cell = el("td", "No overdue books.");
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

//edit a book
async function loadCatalog(query = "") {
    editBooksList.replaceChildren();
    try {
        const books = await api(`/api/librarian/books?q=${encodeURIComponent(query)}`);
        if (books.length === 0) {
            editBooksList.appendChild(el("p", "No matching books found."));
            return;
        }

        books.forEach((book) => {
            const card = el("div", undefined, "book-card");
            card.appendChild(el("h3", book.title));
            card.appendChild(el("p", `by ${book.author}`));
            card.appendChild(el("p", `ISBN: ${book.isbn} | Genre: ${book.genre || "N/A"}`));
            card.appendChild(el("p", `Copies: ${book.available_copies} / ${book.total_copies}`));

            const editBtn = el("button", "Edit");
            editBtn.type = "button";
            editBtn.addEventListener("click", () => populateEditForm(book));
            card.appendChild(editBtn);

            editBooksList.appendChild(card);
        });
    } catch (err) {
        showStatus(editBookMessage, err.message, true);
    }
}

function populateEditForm(book) {
    editBookIsbn.value = book.isbn;
    editBookHeading.textContent = `${book.title} (${book.isbn})`;
    editBookTitle.value = book.title;
    editBookAuthor.value = book.author;
    editBookGenre.value = book.genre || "";
    editBookCopies.value = book.total_copies;
    editBookForm.hidden = false;
    editBookForm.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

cancelEditBtn.addEventListener("click", () => {
    editBookForm.hidden = true;
    editBookForm.reset();
});

editSearchForm.addEventListener("submit", (event) => {
    event.preventDefault();
    editBookMessage.textContent = "";
    loadCatalog(editSearchInput.value.trim());
});

editBookForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const isbn = editBookIsbn.value;
    const updatedBook = {
        title: editBookTitle.value.trim(),
        author: editBookAuthor.value.trim(),
        genre: editBookGenre.value.trim(),
        total_copies: Number(editBookCopies.value),
    };

    try {
        const result = await api(`/api/librarian/books/${encodeURIComponent(isbn)}`, {
            method: "PUT",
            body: JSON.stringify(updatedBook),
        });
        showStatus(editBookMessage, result.message || "Book updated.");
        editBookForm.hidden = true;
        await Promise.all([loadCatalog(editSearchInput.value.trim()), loadActiveLoans()]);
    } catch (err) {
        showStatus(editBookMessage, err.message, true);
    }
});

//check in_out
async function loadActiveLoans() {
    activeLoansBody.replaceChildren();
    try {
        const loans = await api("/api/librarian/loans");
        if (loans.length === 0) {
            const row = document.createElement("tr");
            const cell = el("td", "No active loans.");
            cell.colSpan = 6;
            row.appendChild(cell);
            activeLoansBody.appendChild(row);
            return;
        }

        loans.forEach((loan) => {
            const row = document.createElement("tr");
            if (loan.status === "Overdue") row.classList.add("overdue");

            row.appendChild(el("td", loan.transaction_id));
            row.appendChild(el("td", loan.title));
            row.appendChild(el("td", `${loan.user_name} (${loan.email})`));
            row.appendChild(el("td", loan.borrow_date));
            row.appendChild(el("td", loan.due_date));

            const actionCell = document.createElement("td");
            const checkInBtn = el("button", "Check In");
            checkInBtn.type = "button";
            checkInBtn.addEventListener("click", () => checkInBook(loan.transaction_id, checkInBtn));
            actionCell.appendChild(checkInBtn);
            row.appendChild(actionCell);

            activeLoansBody.appendChild(row);
        });
    } catch (err) {
        showStatus(circulationMessage, err.message, true);
    }
}

checkoutForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const payload = {
        email: checkoutMemberEmail.value.trim(),
        isbn: checkoutBookIsbn.value.trim(),
    };

    try {
        const result = await api("/api/librarian/checkout", {
            method: "POST",
            body: JSON.stringify(payload),
        });
        showStatus(circulationMessage, result.message || "Book checked out.");
        checkoutForm.reset();
        await Promise.all([
            loadActiveLoans(),
            loadCatalog(editSearchInput.value.trim()),
            loadOverdue(),
        ]);
    } catch (err) {
        showStatus(circulationMessage, err.message, true);
    }
});

async function checkInBook(transactionId, button) {
    button.disabled = true;
    try {
        const result = await api("/api/librarian/checkin", {
            method: "POST",
            body: JSON.stringify({ transaction_id: transactionId }),
        });
        showStatus(circulationMessage, result.message || "Book checked in.");
        await Promise.all([
            loadActiveLoans(),
            loadCatalog(editSearchInput.value.trim()),
            loadOverdue(),
        ]);
    } catch (err) {
        showStatus(circulationMessage, err.message, true);
        button.disabled = false;
    }
}

//logo ut
logoutBtn.addEventListener("click", async () => {
    try {
        await fetch("/logout", { method: "POST", credentials: "same-origin" });
    } finally {
        window.location.href = "/login-page";
    }
});

loadOverdue();
loadCatalog();
loadActiveLoans();
