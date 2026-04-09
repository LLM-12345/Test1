const express = require('express');
const bodyParser = require('body-parser');
const cookieParser = require('cookie-parser');

const app = express();
const PORT = process.env.PORT || 3000;

app.use(bodyParser.urlencoded({ extended: true }));
app.use(bodyParser.json());
app.use(cookieParser());

let books = [];

/* =========================
   AUTH MIDDLEWARE
========================= */
function requireAuth(req, res, next) {
    if (req.cookies.auth === "true") {
        next();
    } else {
        res.redirect('/login');
    }
}

/* =========================
   ROOT → ALWAYS LOGIN
========================= */
app.get('/', (req, res) => {
    res.redirect('/login');
});

/* =========================
   LOGIN PAGE
========================= */
app.get('/login', (req, res) => {
    res.send(`
        <h2>Login - Port ${PORT}</h2>
        <form method="POST" action="/login">
            <input name="username" placeholder="Username" value="admin"/><br/><br/>
            <input type="password" name="password" placeholder="Password" value="password"/><br/><br/>
            <button type="submit">Login</button>
        </form>
        <p>Use admin / password</p>
    `);
});

/* =========================
   HANDLE LOGIN
========================= */
app.post('/login', (req, res) => {
    const { username, password } = req.body;

    if (username === "admin" && password === "password") {
        res.cookie("auth", "true", { httpOnly: true });
        res.redirect('/books');
    } else {
        res.redirect('/login');
    }
});

/* =========================
   LOGOUT
========================= */
app.get('/logout', (req, res) => {
    res.clearCookie("auth");
    res.redirect('/login');
});

/* =========================
   BOOKSHOP PAGE (PROTECTED)
========================= */
app.get('/books', requireAuth, (req, res) => {

    let bookList = books.map((b, i) => `
        <li>
            ${b.title} - ${b.author} - $${b.price}
            <a href="/edit/${i}">Edit</a>
            <a href="/delete/${i}">Delete</a>
        </li>
    `).join('');

    res.send(`
        <h1>📚 Bookshop - Port ${PORT}</h1>
        <a href="/logout">Logout</a>
        <hr/>

        <h3>Add Book</h3>
        <form method="POST" action="/add">
            <input name="title" placeholder="Title" required/>
            <input name="author" placeholder="Author" required/>
            <input name="price" placeholder="Price" required/>
            <button type="submit">Add</button>
        </form>

        <hr/>
        <h3>Books</h3>
        <ul>${bookList}</ul>
    `);
});

/* =========================
   ADD BOOK
========================= */
app.post('/add', requireAuth, (req, res) => {
    books.push(req.body);
    res.redirect('/books');
});

/* =========================
   DELETE BOOK
========================= */
app.get('/delete/:id', requireAuth, (req, res) => {
    books.splice(req.params.id, 1);
    res.redirect('/books');
});

/* =========================
   EDIT FORM
========================= */
app.get('/edit/:id', requireAuth, (req, res) => {
    const book = books[req.params.id];

    res.send(`
        <h2>Edit Book - Port ${PORT}</h2>
        <form method="POST" action="/edit/${req.params.id}">
            <input name="title" value="${book.title}" required/><br/><br/>
            <input name="author" value="${book.author}" required/><br/><br/>
            <input name="price" value="${book.price}" required/><br/><br/>
            <button type="submit">Save</button>
        </form>
    `);
});

/* =========================
   HANDLE EDIT
========================= */
app.post('/edit/:id', requireAuth, (req, res) => {
    books[req.params.id] = req.body;
    res.redirect('/books');
});

/* =========================
   START SERVER
========================= */
app.listen(PORT, () => {
    console.log("Server running on port " + PORT);
});

