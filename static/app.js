/**
 * app.js — Client-side JavaScript for the Library Management System.
 *
 * Handles all fetch API calls, DOM rendering, modals, and toast
 * notifications for the single-page application.
 */

// ═══════════════════════════════════════════════════════════════
//  Navigation
// ═══════════════════════════════════════════════════════════════

document.querySelectorAll('.nav-item').forEach(btn => {
    btn.addEventListener('click', () => {
        const view = btn.dataset.view;
        switchView(view);
    });
});

function switchView(name) {
    // Update nav
    document.querySelectorAll('.nav-item').forEach(b => b.classList.remove('active'));
    const activeBtn = document.querySelector(`[data-view="${name}"]`);
    if (activeBtn) activeBtn.classList.add('active');

    // Update views
    document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
    const targetView = document.getElementById(`view-${name}`);
    if (targetView) targetView.classList.add('active');

    // Load data for the view
    loadViewData(name);
}

function loadViewData(name) {
    switch (name) {
        case 'dashboard':   loadDashboard(); break;
        case 'books':       loadBooks(); break;
        case 'users':       loadUsers(); break;
        case 'transactions': loadTransactions(); break;
        case 'overdue':     loadOverdue(); break;
    }
}

// ═══════════════════════════════════════════════════════════════
//  API Helpers
// ═══════════════════════════════════════════════════════════════

async function api(endpoint, options = {}) {
    try {
        const res = await fetch(endpoint, {
            headers: { 'Content-Type': 'application/json' },
            ...options,
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || 'Request failed');
        return data;
    } catch (err) {
        throw err;
    }
}

// ═══════════════════════════════════════════════════════════════
//  Dashboard
// ═══════════════════════════════════════════════════════════════

async function loadDashboard() {
    try {
        const [books, users, transactions, overdue] = await Promise.all([
            api('/api/books'),
            api('/api/users'),
            api('/api/transactions'),
            api('/api/overdue'),
        ]);

        document.getElementById('stat-total-books').textContent = books.length;
        document.getElementById('stat-total-users').textContent = users.length;

        const activeBorrows = transactions.filter(t => t.status === 'BORROWED' || t.status === 'OVERDUE').length;
        document.getElementById('stat-active-borrows').textContent = activeBorrows;
        document.getElementById('stat-overdue').textContent = overdue.length;

        // Recent transactions (last 5)
        const container = document.getElementById('recent-transactions');
        const recent = transactions.slice(-5).reverse();
        if (recent.length === 0) {
            container.innerHTML = '<p class="empty-state">No transactions yet</p>';
        } else {
            container.innerHTML = recent.map(t => `
                <div class="recent-item">
                    <div class="recent-item-info">
                        <span class="recent-item-title">${escHtml(t.book_title)}</span>
                        <span class="recent-item-meta">by ${escHtml(t.user_name)} · ${t.borrow_date}</span>
                    </div>
                    <span class="badge badge-${t.status.toLowerCase()}">${t.status}</span>
                </div>
            `).join('');
        }
    } catch (err) {
        showToast('Failed to load dashboard: ' + err.message, 'error');
    }
}

// ═══════════════════════════════════════════════════════════════
//  Books
// ═══════════════════════════════════════════════════════════════

let allBooks = [];

async function loadBooks() {
    try {
        allBooks = await api('/api/books');
        renderBooks(allBooks);
    } catch (err) {
        showToast('Failed to load books: ' + err.message, 'error');
    }
}

function renderBooks(books) {
    const tbody = document.getElementById('books-tbody');
    const empty = document.getElementById('books-empty');

    if (books.length === 0) {
        tbody.innerHTML = '';
        empty.style.display = 'block';
        return;
    }
    empty.style.display = 'none';

    tbody.innerHTML = books.map(b => {
        const ratio = b.available_copies / b.total_copies;
        const dotClass = ratio > 0.5 ? 'green' : ratio > 0 ? 'yellow' : 'red';
        return `
            <tr>
                <td>${b.book_id}</td>
                <td><strong>${escHtml(b.title)}</strong></td>
                <td>${escHtml(b.author)}</td>
                <td style="color: var(--text-muted); font-size:0.83rem">${escHtml(b.isbn)}</td>
                <td>
                    <span class="avail">
                        <span class="avail-dot ${dotClass}"></span>
                        ${b.available_copies}
                    </span>
                </td>
                <td>${b.total_copies}</td>
                <td>
                    <button class="btn btn-sm btn-danger" onclick="deleteBook(${b.book_id})">Remove</button>
                </td>
            </tr>`;
    }).join('');
}

function searchBooks() {
    const q = document.getElementById('book-search').value.toLowerCase();
    const filtered = allBooks.filter(b =>
        b.title.toLowerCase().includes(q) || b.author.toLowerCase().includes(q)
    );
    renderBooks(filtered);
}

async function deleteBook(id) {
    if (!confirm('Remove this book from the catalogue?')) return;
    try {
        await api(`/api/books/${id}`, { method: 'DELETE' });
        showToast('Book removed successfully', 'success');
        loadBooks();
        loadDashboard();
    } catch (err) {
        showToast(err.message, 'error');
    }
}

// ═══════════════════════════════════════════════════════════════
//  Users
// ═══════════════════════════════════════════════════════════════

async function loadUsers() {
    try {
        const users = await api('/api/users');
        const tbody = document.getElementById('users-tbody');
        const empty = document.getElementById('users-empty');

        if (users.length === 0) {
            tbody.innerHTML = '';
            empty.style.display = 'block';
            return;
        }
        empty.style.display = 'none';

        tbody.innerHTML = users.map(u => `
            <tr>
                <td>${u.user_id}</td>
                <td><strong>${escHtml(u.name)}</strong></td>
                <td>${escHtml(u.email)}</td>
                <td style="color:var(--text-muted)">${escHtml(u.phone || '—')}</td>
                <td>
                    <button class="btn btn-sm btn-info" onclick="viewUserBorrows(${u.user_id}, '${escHtml(u.name)}')">View Borrows</button>
                </td>
            </tr>
        `).join('');
    } catch (err) {
        showToast('Failed to load users: ' + err.message, 'error');
    }
}

async function viewUserBorrows(userId, userName) {
    try {
        const borrows = await api(`/api/users/${userId}/borrows`);
        const content = document.getElementById('user-borrows-content');

        if (borrows.length === 0) {
            content.innerHTML = `<p class="empty-state">${escHtml(userName)} has no active borrows.</p>`;
        } else {
            content.innerHTML = `
                <p style="padding: 0 24px; color: var(--text-secondary); margin-bottom:12px;">
                    Active borrows for <strong>${escHtml(userName)}</strong>
                </p>
                <table>
                    <thead>
                        <tr><th>Txn ID</th><th>Book</th><th>Borrowed</th><th>Due</th><th>Status</th></tr>
                    </thead>
                    <tbody>
                        ${borrows.map(b => `
                            <tr>
                                <td>${b.transaction_id}</td>
                                <td>${escHtml(b.book_title)}</td>
                                <td>${b.borrow_date}</td>
                                <td>${b.due_date}</td>
                                <td><span class="badge badge-${b.status.toLowerCase()}">${b.status}</span></td>
                            </tr>
                        `).join('')}
                    </tbody>
                </table>
            `;
        }
        openModal('user-borrows-modal');
    } catch (err) {
        showToast(err.message, 'error');
    }
}

// ═══════════════════════════════════════════════════════════════
//  Transactions
// ═══════════════════════════════════════════════════════════════

async function loadTransactions() {
    try {
        const txns = await api('/api/transactions');
        const tbody = document.getElementById('transactions-tbody');
        const empty = document.getElementById('transactions-empty');

        if (txns.length === 0) {
            tbody.innerHTML = '';
            empty.style.display = 'block';
            return;
        }
        empty.style.display = 'none';

        tbody.innerHTML = txns.map(t => `
            <tr>
                <td>${t.transaction_id}</td>
                <td>${escHtml(t.book_title)}</td>
                <td>${escHtml(t.user_name)}</td>
                <td>${t.borrow_date}</td>
                <td>${t.due_date}</td>
                <td>${t.return_date || '—'}</td>
                <td><span class="badge badge-${t.status.toLowerCase()}">${t.status}</span></td>
            </tr>
        `).join('');
    } catch (err) {
        showToast('Failed to load transactions: ' + err.message, 'error');
    }
}

// ═══════════════════════════════════════════════════════════════
//  Overdue
// ═══════════════════════════════════════════════════════════════

async function loadOverdue() {
    try {
        const overdue = await api('/api/overdue');
        const tbody = document.getElementById('overdue-tbody');
        const empty = document.getElementById('overdue-empty');

        if (overdue.length === 0) {
            tbody.innerHTML = '';
            empty.style.display = 'block';
            return;
        }
        empty.style.display = 'none';

        tbody.innerHTML = overdue.map(o => `
            <tr>
                <td>${o.transaction_id}</td>
                <td>${escHtml(o.book_title)}</td>
                <td>${escHtml(o.user_name)}</td>
                <td>${o.due_date}</td>
                <td><span class="badge badge-overdue">OVERDUE</span></td>
            </tr>
        `).join('');
    } catch (err) {
        showToast('Failed to load overdue list: ' + err.message, 'error');
    }
}

// ═══════════════════════════════════════════════════════════════
//  Modal Helpers
// ═══════════════════════════════════════════════════════════════

function openModal(id) {
    const overlay = document.getElementById(id);
    overlay.classList.add('open');

    // Populate selects for borrow/return modals
    if (id === 'borrow-modal') populateBorrowSelects();
    if (id === 'return-modal') populateReturnSelect();

    // Close on overlay click
    overlay.addEventListener('click', (e) => {
        if (e.target === overlay) closeModal(id);
    });
}

function closeModal(id) {
    document.getElementById(id).classList.remove('open');
}

async function populateBorrowSelects() {
    try {
        const [books, users] = await Promise.all([api('/api/books'), api('/api/users')]);

        const bookSelect = document.getElementById('borrow-book-id');
        const available = books.filter(b => b.available_copies > 0);
        bookSelect.innerHTML = available.length
            ? available.map(b => `<option value="${b.book_id}">${b.title} (${b.available_copies} avail)</option>`).join('')
            : '<option disabled>No books available</option>';

        const userSelect = document.getElementById('borrow-user-id');
        userSelect.innerHTML = users.length
            ? users.map(u => `<option value="${u.user_id}">${u.name}</option>`).join('')
            : '<option disabled>No users registered</option>';
    } catch (err) {
        showToast(err.message, 'error');
    }
}

async function populateReturnSelect() {
    try {
        const txns = await api('/api/transactions');
        const active = txns.filter(t => t.status === 'BORROWED' || t.status === 'OVERDUE');
        const select = document.getElementById('return-txn-id');

        select.innerHTML = active.length
            ? active.map(t => `<option value="${t.transaction_id}">#${t.transaction_id} — ${t.book_title} (${t.user_name})</option>`).join('')
            : '<option disabled>No active borrows to return</option>';
    } catch (err) {
        showToast(err.message, 'error');
    }
}

// ═══════════════════════════════════════════════════════════════
//  Form Handlers
// ═══════════════════════════════════════════════════════════════

async function handleAddBook(e) {
    e.preventDefault();
    const title  = document.getElementById('book-title').value.trim();
    const author = document.getElementById('book-author').value.trim();
    const isbn   = document.getElementById('book-isbn').value.trim();
    const copies = parseInt(document.getElementById('book-copies').value) || 1;

    try {
        const book = await api('/api/books', {
            method: 'POST',
            body: JSON.stringify({ title, author, isbn, copies }),
        });
        showToast(`"${book.title}" added successfully!`, 'success');
        closeModal('add-book-modal');
        e.target.reset();
        document.getElementById('book-copies').value = '1';
        loadBooks();
        loadDashboard();
    } catch (err) {
        showToast(err.message, 'error');
    }
}

async function handleAddUser(e) {
    e.preventDefault();
    const name  = document.getElementById('user-name').value.trim();
    const email = document.getElementById('user-email').value.trim();
    const phone = document.getElementById('user-phone').value.trim();

    try {
        const user = await api('/api/users', {
            method: 'POST',
            body: JSON.stringify({ name, email, phone }),
        });
        showToast(`${user.name} registered successfully!`, 'success');
        closeModal('add-user-modal');
        e.target.reset();
        loadUsers();
        loadDashboard();
    } catch (err) {
        showToast(err.message, 'error');
    }
}

async function handleBorrow(e) {
    e.preventDefault();
    const book_id = parseInt(document.getElementById('borrow-book-id').value);
    const user_id = parseInt(document.getElementById('borrow-user-id').value);

    try {
        const txn = await api('/api/borrow', {
            method: 'POST',
            body: JSON.stringify({ book_id, user_id }),
        });
        showToast(`Book borrowed! Due: ${txn.due_date}`, 'success');
        closeModal('borrow-modal');
        loadBooks();
        loadTransactions();
        loadDashboard();
    } catch (err) {
        showToast(err.message, 'error');
    }
}

async function handleReturn(e) {
    e.preventDefault();
    const transaction_id = parseInt(document.getElementById('return-txn-id').value);

    try {
        await api('/api/return', {
            method: 'POST',
            body: JSON.stringify({ transaction_id }),
        });
        showToast('Book returned successfully!', 'success');
        closeModal('return-modal');
        loadBooks();
        loadTransactions();
        loadDashboard();
    } catch (err) {
        showToast(err.message, 'error');
    }
}

// ═══════════════════════════════════════════════════════════════
//  Toast Notifications
// ═══════════════════════════════════════════════════════════════

function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    const icons = { success: '✅', error: '❌', info: 'ℹ️' };

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `
        <span class="toast-icon">${icons[type] || icons.info}</span>
        <span>${escHtml(message)}</span>
    `;

    container.appendChild(toast);
    setTimeout(() => toast.remove(), 4000);
}

// ═══════════════════════════════════════════════════════════════
//  Utilities
// ═══════════════════════════════════════════════════════════════

function escHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

// ═══════════════════════════════════════════════════════════════
//  Init
// ═══════════════════════════════════════════════════════════════

document.addEventListener('DOMContentLoaded', () => {
    loadDashboard();
});
