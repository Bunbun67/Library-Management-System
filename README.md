# Library Management System
A web app for managing a library. Members can search, borrow, and return books, librarians manage books and loans, and admins oversee users and records.

Built with Flask (Python), MySQL, and HTML/CSS/JavaScript.

## How to Run
1. Install:
   ```bash
   pip install flask mysql-connector-python python-dotenv
   ```

2. Set up the database:
   ```bash
   mysql -u root -p < database/schema.sql
   mysql -u root -p < database/book_data.sql
   ```

3. Create a `.env` file in the project folder:
   ```env
   SECRET_KEY=any-random-string
   DB_PASSWORD=your-mysql-password
   ```

4. Create test accounts and start the server:
   ```bash
   cd backend
   python create_test_users.py
   python app.py
   ```

5. Open **http://localhost:5001** in your browser.

## Test Accounts
All test accounts use the password `Test123!`

- Admin: admin@test.com
- Librarian: librarian@test.com
- Member: member@test.com

## Developers
Bejon Orji, Malak Shehata, Van Nguyen, Keona Vertus, Sabrina Kessler
