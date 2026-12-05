const searchForm = document.getElementById("search-container");
const searchInput = document.getElementById("search-input");
const booksList = document.getElementById("books-list");
const historyBody = document.getElementById("history-body");
const logoutBtn = document.getElementById("logout-btn");
const selectedPanel = document.getElementById("selected-book-panel");
const selectedTitle = document.getElementById("selected-book-title");
const selectedMeta = document.getElementById("selected-book-meta");
const selectedStatus = document.getElementById("selected-book-status");
const confirmBorrowBtn = document.getElementById("confirm-borrow-btn");
const cancelSelectBtn = document.getElementById("cancel-select-btn");

let loadedBooks = [];
let selectedBooks = null;

    
