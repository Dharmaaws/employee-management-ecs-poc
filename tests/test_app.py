import unittest
from app import app


class EmployeeApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_home_returns_running(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "running")

    def test_health_returns_healthy(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "healthy")

    def test_employees_returns_three_records(self):
        response = self.client.get("/employees")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.get_json()), 3)


if __name__ == "__main__":
    unittest.main()
