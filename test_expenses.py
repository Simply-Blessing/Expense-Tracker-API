import unittest, uuid
from main import app, db, Users, Expenses

class ExpenseApiTest(unittest.TestCase):
    def setUp(self):
        # Configure test app
        app.config["TESTING"] = True
        app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
        app.config["RATELIMIT_ENABLED"] = False
        self.client = app.test_client()

        with app.app_context():
            db.drop_all()
            db.create_all()

    def register_user(self):
        """Registers a new user and returns (response, email)."""
        unique_email = f"{uuid.uuid4()}@example.com"
        resp = self.client.post(
            "/register",
            json={
                "name": "Test User",
                "email": unique_email,
                "password": "password",
            },
        )
        return resp, unique_email

    def login_user(self, email, password="password"):
        """Logs in a user."""
        return self.client.post(
            "/login", json={"email": email, "password": password}
        )

    def create_expense(self, token, description="Test Expense", amount=10.0, currency="USD"):
        """Creates an expense."""
        return self.client.post(
            "/expenses",
            json={
                "description": description,
                "amount": amount,
                "currency": currency,
            },
            headers={"Authorization": f"Bearer {token}"},
        )

    # ------------------ TESTS ------------------

    def test_register_user(self):
        """Test user registration."""
        resp, _ = self.register_user()
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIn("token", data)
        self.assertIn("refresh_token", data)

    def test_login_user(self):
        """Test login after registration."""
        _, email = self.register_user()
        resp = self.login_user(email=email)
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIn("token", data)

    def test_create_expense(self):
        """Test creating an expense after login."""
        _, email = self.register_user()
        login_resp = self.login_user(email=email)
        token = login_resp.get_json()["token"]

        resp = self.create_expense(token)
        self.assertEqual(resp.status_code, 201)
        data = resp.get_json()
        self.assertEqual(data["description"], "Test Expense")

    def test_get_expenses(self):
        """Test retrieving all expenses."""
        _, email = self.register_user()
        login_resp = self.login_user(email=email)
        token = login_resp.get_json()["token"]

        self.create_expense(token, description="Expense A", amount=20)
        self.create_expense(token, description="Expense B", amount=30)

        resp = self.client.get(
            "/expenses",
            headers={"Authorization": f"Bearer {token}"},
        )

        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertTrue(len(data) >= 2)

    def test_update_expense(self):
        """Test updating an existing expense."""
        _, email = self.register_user()
        login_resp = self.login_user(email=email)
        token = login_resp.get_json()["token"]

        create_resp = self.create_expense(token, description="Old Expense")
        expense_id = create_resp.get_json()["id"]

        update_resp = self.client.put(
            f"/expenses/{expense_id}",
            json={"description": "Updated Expense", "amount": 99.99},
            headers={"Authorization": f"Bearer {token}"},
        )

        self.assertEqual(update_resp.status_code, 200)
        updated = update_resp.get_json()
        self.assertEqual(updated["description"], "Updated Expense")

    def test_delete_expense(self):
        """Test deleting an expense."""
        _, email = self.register_user()
        login_resp = self.login_user(email=email)
        token = login_resp.get_json()["token"]

        create_resp = self.create_expense(token)
        expense_id = create_resp.get_json()["id"]

        delete_resp = self.client.delete(
            f"/expenses/{expense_id}",
            headers={"Authorization": f"Bearer {token}"},
        )

        self.assertEqual(delete_resp.status_code, 200)
        msg = delete_resp.get_json()
        self.assertIn("deleted", msg["message"].lower())

    def test_create_expense_invalid_currency(self):
        """Test invalid currency code."""
        _, email = self.register_user()
        login_resp = self.login_user(email=email)
        token = login_resp.get_json()["token"]

        resp = self.create_expense(token, currency="INVALID")
        self.assertEqual(resp.status_code, 400)

if __name__ == "__main__":
    unittest.main()
