const searchForm = document.querySelector(".search-container form");
const searchInput = document.getElementById("search-input");
const booksList = document.getElementById("books-list");
const historyBody = document.getElementById("history-body");
const logoutBtn = document.getElementById("logout-btn");
const selectedPanel = document.getElementById("selected-books-panel");
const selectedTitle = document.getElementById("selected-book-title");
const selectedMeta = document.getElementById("selected-book-meta");
const selectedStatus = document.getElementById("selected-book-status");
const borrowBtn = document.getElementById("confirm-borrow-btn");
const cancelBtn = document.getElementById("cancel-select-btn");

const messageBox = document.createElement("p");
messageBox.id = "message-box";
messageBox.setAttribute("role", "status");
document.querySelector("header").after(messageBox);

let selectedBook = null;

function showMessage(text, isError = false){
    messageBox.textContent = text;
    messageBox.className = isError ? "message error" : "message success";
}

function clearMessage(){
    messageBox.textContent = "";
    messageBox.className = "";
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

async function loadMember() {
    try {
        const me = await api("/api/member/me");
        document.querySelector("header h1").textContent = `Welcome, ${me.user_name}.`;
    } catch (err) {
        console.error(err);
    }
}

async function loadBooks(query = ""){
    try{
        const books = await api (`/api/member/books?q=${encodeURIComponent(query)}`);
        renderBooks(books);
    }catch (err){
        showMessage(err.message, true);
    }
}

function renderBooks(books){
    booksList.replaceChildren();

    if(books.length === 0) {
        booksList.appendChild(el("p", "No books found"));
        return;
    }
    books.forEach((book) => {
        const card = el("div", undefined, "book-card");
        card.appendChild(el("h3", book.title));
        card.appendChild(el("p", `by ${book.author}`));
        card.appendChild(el("p", `Genre: ${book.genre || "N/A"}`));

        const available = book.available_copies > 0;
        card.appendChild(
            el(
                "p",
                available
                ? `Available: ${book.available_copies} of ${book.total_copies}`
                : "Currently unavailable",
                available ? "availability in-stock" : "availability out-of-stock"
            
            )
        );
        const btn = el("button", "Select");
        btn.type = "button";

        if (book.already_borrowed){
            btn.textContent = "Already borrowed";
            btn.disabled = true;
        } else if (!available){
            btn.textContent = "Unavailable";
            btn.disabled = true;
        }else{
            btn.addEventListener("click", () => selectBook(book));
        }
        card.appendChild(btn);
        booksList.appendChild(card);
    });
}

//borrow book
function selectBook(book){
    selectedBook = book;
    selectedTitle.textContent = book.title;
    selectedMeta.textContent = `${book.author} | ${book.genre || "N/A"} | ISBN ${book.isbn}`;
    selectedStatus.textContent = `${book.available_copies} of ${book.total_copies} copies available`;
    selectedPanel.hidden = false;
    selectedPanel.scrollIntoView({ behavior: "smooth", block: "nearest"});
}

function clearSelection() {
    selectedBook = null;
    selectedPanel.hidden = true;
}

borrowBtn.addEventListener("click", async () => {
    if (!selectedBook) return;

    borrowBtn.disabled = true;
    try {
        const result = await api("/api/member/borrow", {
            method: "POST",
            body: JSON.stringify({ isbn: selectedBook.isbn }),
        });
        showMessage(result.message);
        clearSelection();
        await Promise.all([loadBooks(searchInput.value.trim()), loadHistory()]);
    } catch (err) {
        showMessage(err.message, true);
    } finally {
        borrowBtn.disabled = false;
    }
});

cancelBtn.addEventListener("click", clearSelection);

//history
async function loadHistory() {
    try {
        const loans = await api("/api/member/loans");
        renderHistory(loans);
    } catch (err) {
        showMessage(err.message, true);
    }
}

function renderHistory(loans) {
    historyBody.replaceChildren();

    if (loans.length === 0) {
        const row = document.createElement("tr");
        const cell = el("td", "You haven't borrowed any books yet.");
        cell.colSpan = 5;
        row.appendChild(cell);
        historyBody.appendChild(row);
        return;
    }

    loans.forEach((loan) => {
        const row = document.createElement("tr");
        if (loan.status === "Overdue") row.classList.add("overdue")

        row.appendChild(el("td", loan.title));
        row.appendChild(el("td", loan.borrow_date));
        row.appendChild(el("td", loan.due_date));
        row.appendChild(el("td", loan.return_date || "Not returned"));

        const actionCell = document.createElement("td");
        if (loan.return_date) {
            actionCell.textContent = "Returned";
        } else {
            const returnBtn = el("button", loan.status === "Overdue" ? "Return (Overdue)" : "Return");
            returnBtn.type = "button";
            returnBtn.addEventListener("click", () => returnBook(loan, returnBtn));
            actionCell.appendChild(returnBtn);
        }
        row.appendChild(actionCell);

        historyBody.appendChild(row);
    });
}


async function returnBook(loan, button) {
    button.disabled = true;
    try {
        const result = await api("/api/member/return", {
            method: "POST",
            body: JSON.stringify({ transaction_id: loan.transaction_id }),
        });
        showMessage(result.message);
        await Promise.all([loadBooks(searchInput.value.trim()), loadHistory()]);
    } catch (err) {
        showMessage(err.message, true);
        button.disabled = false;
    }
}


searchForm.addEventListener("submit", (event) => {
    event.preventDefault();   // stop the page reloading
    clearMessage();
    loadBooks(searchInput.value.trim());
});

logoutBtn.addEventListener("click", async () => {
    try {
        await fetch("/logout", { method: "POST", credentials: "same-origin" });
    } finally {
        window.location.href = "/login-page";
    }
});

loadMember();
loadBooks();
loadHistory();
