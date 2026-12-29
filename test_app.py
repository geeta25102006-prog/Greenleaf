import unittest
from app import app

class GreenLeafTest(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        self.client = app.test_client()

    def login(self, username, password):
        return self.client.post('/', data={
            'username': username,
            'password': password
        }, follow_redirects=True)

    def test_1_login_page(self):
        res = self.client.get('/')
        self.assertEqual(res.status_code, 200)

    def test_2_wrong_login(self):
        res = self.login('admin', 'wrong')
        self.assertIn(b'Login', res.data)

    def test_3_admin_login(self):
        res = self.login('admin', 'admin123')
        self.assertEqual(res.status_code, 200)

    def test_4_cashier_login(self):
        res = self.login('cashier', 'cash123')
        self.assertEqual(res.status_code, 200)

    def test_5_dashboard_without_login(self):
        res = self.client.get('/dashboard')
        self.assertEqual(res.status_code, 302)

    def test_6_suppliers_without_login(self):
        res = self.client.get('/suppliers')
        self.assertEqual(res.status_code, 302)

    def test_7_reports_as_admin(self):
        self.login('admin', 'admin123')
        res = self.client.get('/reports')
        self.assertEqual(res.status_code, 200)

    def test_8_billing_as_cashier(self):
        self.login('cashier', 'cash123')
        res = self.client.get('/billing')
        self.assertEqual(res.status_code, 200)

    def test_9_suppliers_as_admin(self):
        self.login('admin', 'admin123')
        res = self.client.get('/suppliers')
        self.assertEqual(res.status_code, 200)

    def test_10_logout(self):
        self.login('admin', 'admin123')
        res = self.client.get('/logout')
        self.assertEqual(res.status_code, 302)

if __name__ == '__main__':
    unittest.main()