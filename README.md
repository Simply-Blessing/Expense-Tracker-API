# Expense Tracker API

An API for to track expenses by allowing users to create, read, update and delete expenses. Users are able to sign up and log in to the application and each user has their own set of expensese

---

## Features

- **User Authentication**
  - Register and log in with JWT-based tokens
  - Secure password hashing with Werkzeug
- **Expense Management**
  - Create, read, update, and delete expenses
  - Filter by description or date range
  - Sort expenses by amount (asc or desc)
- **Rate Limiting**
  - 10 requests per minute (disabled in testing)
- **Other**
  - Clean, consistent JSON responses
  - Automatic timestamps (createdat, updatedat)

---

## Installation

1. Clone the repository:

```bash
git clone https://github.com/Simply-Blessing/Expense-Tracker-API.git
cd Expense-Tracker-API
```

2. Create a virtual environment

```bash
python -m venv .venv
```

3. Activate the virtual environment

```bash
source .venv/Scripts/activate
```

4. Install dependencies

```bash
pip install -r requirements.txt
```

---

## Authentication

Before calling /expenses routes, you must register and log in to get a token

### Register

```bash
curl -X POST http://127.0.0.1:5000/register \
  -H "Content-Type: application/json" \
  -d '{"name": "Alice", "email": "alice@example.com", "password": "1234"}'
```

### Login

```bash
curl -X POST http://127.0.0.1:5000/login \
  -H "Content-Type: application/json" \
  -d '{"email": "alice@example.com", "password": "1234"}'
```

### Response

```bash
{ "token": "eyJhbGciOi..." }
```

---

## Running the API

1. Set environment variables

```bash
export FLASK_APP=main.py
export FLASK_ENV=development
```

2. Run the Flask server

```bash
flask run
```

---

## API Endpoints

Create a new expense

```bash
curl -X POST http://127.0.0.1:5000/expenses \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"description": "Vegetables and fruits from Farmer's Market", "amount": 40, "currency":"USD","category":"Groceries"}'
```

Get all Expenses track for a particular User

```bash
curl -X GET http://127.0.0.1:5000/expenses \
  -H "Authorization: Bearer $TOKEN"
```

Get a single expense

```bash
curl -X GET http://127.0.0.1:5000/expenses/1 \
  -H "Authorization: Bearer $TOKEN"
```

Search Expenses

```bash
curl -X GET http://127.0.0.1:5000/expenses?description=Lunch \
  -H "Authorization: Bearer $TOKEN"
```

```bash
curl -X GET http://127.0.0.1:5000/expenses?sort=desc \
  -H "Authorization: Bearer $TOKEN"
```

Update an expense

```bash
curl -X PUT http://127.0.0.1:5000/expenses/1 \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"description": "Vegetables and fruits from Farmer's Market", "amount": 40, "currency":"USD"}'
```

Delete an expense

```bash
curl -X DELETE http://127.0.0.1:5000/expenses/3 \
-H "Authorization: Bearer $TOKEN"
```

Filter by data ranges:

- Past week:

```bash
curl -X GET "http://127.0.0.1:5000/expenses?filter=past_week" \
-H "Authorization: Bearer $TOKEN"
```

- Custom date range:

```bash
curl -X GET "http://127.0.0.1:5000/expenses?filter=custom&start_date=2025-10-01&end_date=2025-10-31" \
-H "Authorization: Bearer $TOKEN"
```

---

## ⚙️ Notes

- Tokens expire after 30 days
- .venv must be activated before running flask run
- Rate limiting is disabled when TESTING=True
- Returns 404 if an expense or route is not found
- Each user’s data is isolated — one user cannot access another’s expenses

---

## Project Inspiration

[Expense Tracker API Roadmap](https://roadmap.sh/projects/expense-tracker-api)
