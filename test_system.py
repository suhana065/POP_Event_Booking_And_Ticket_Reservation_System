"""Automated tests. Run with: python -m unittest test_system -v"""
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

import main as app  # change "main" to your file's name, without .py


class BookingTests(unittest.TestCase):

    def setUp(self):
        """Use a temporary folder so real data files are never touched."""
        self.old_folder = os.getcwd()
        self.folder = tempfile.TemporaryDirectory()
        os.chdir(self.folder.name)
        with redirect_stdout(io.StringIO()):
            self.system = app.EventBookingSystem()
        self.event = app.Event("E001", "Tech Meetup", "2027-01-15",
                               "City Hall", "Technology", 500, 5)
        self.system.events.append(self.event)
        self.system.save_events()
        self.system.refresh_data()

    def tearDown(self):
        os.chdir(self.old_folder)
        self.folder.cleanup()

    def run_with_input(self, answers, function, *args):
        """Calls a function with typed answers; returns (result, output)."""
        output = io.StringIO()
        with patch("builtins.input", side_effect=answers), redirect_stdout(output):
            result = function(*args)
        return result, output.getvalue()

    def book(self, quantity):
        return self.run_with_input(["E001", quantity], self.system.book_tickets,
                                   "Demo", "demo@example.com")[1]

    def cancel(self, email="demo@example.com"):
        return self.run_with_input(["B001"], self.system.cancel_booking, email)[1]

    def test_booking_reduces_tickets(self):
        self.book("2")
        self.assertEqual(self.event.available, 3)
        self.assertEqual(self.system.bookings[0].booking_id, "B001")

    def test_exact_number_of_tickets_is_allowed(self):
        self.book("5")
        self.assertEqual(self.event.available, 0)

    def test_overbooking_is_rejected(self):
        output = self.book("6")
        self.assertIn("Not enough tickets", output)
        self.assertEqual(self.event.available, 5)
        self.assertEqual(self.system.bookings, [])

    def test_sold_out(self):
        self.event.available = 0
        _, output = self.run_with_input(["E001"], self.system.book_tickets,
                                        "Demo", "demo@example.com")
        self.assertIn("sold out", output)

    def test_invalid_numbers_are_asked_again(self):
        number, _ = self.run_with_input(["two", "0", "3"],
                                        self.system.get_number, "Tickets: ", 1)
        self.assertEqual(number, 3)

    def test_cancel_returns_tickets_only_once(self):
        self.book("2")
        self.cancel()
        self.assertIn("already cancelled", self.cancel())
        self.assertEqual(self.event.available, 5)

    def test_cannot_cancel_another_customers_booking(self):
        self.book("2")
        self.cancel("other@example.com")
        self.assertEqual(self.system.bookings[0].status, app.CONFIRMED)

    def test_data_is_saved(self):
        self.book("2")
        with redirect_stdout(io.StringIO()):
            reloaded = app.EventBookingSystem()
        self.assertEqual(reloaded.find_event("E001").available, 3)
        self.assertEqual(len(reloaded.bookings), 1)

    def test_event_with_booking_cannot_be_deleted(self):
        self.book("1")
        self.run_with_input(["E001"], self.system.delete_event)
        self.assertIsNotNone(self.system.find_event("E001"))

    def test_old_event_id_is_not_reused(self):
        self.book("1")
        self.cancel()
        self.run_with_input(["E001", "YES"], self.system.delete_event)
        self.assertEqual(self.system.next_event_id(), "E002")

    def test_dates(self):
        self.assertTrue(self.system.valid_date("2027-02-28"))
        self.assertFalse(self.system.valid_date("2027-02-31"))
        self.assertFalse(self.system.valid_date("28-02-2027"))

    def test_emails(self):
        self.assertTrue(self.system.valid_email("a@example.com"))
        self.assertFalse(self.system.valid_email("a.example.com"))

    def test_password_rules(self):
        self.assertTrue(self.system.password_is_strong("demo123"))
        self.assertFalse(self.system.password_is_strong("abcdef"))
        self.assertFalse(self.system.password_is_strong("a1"))

    def test_password_hashing(self):
        first = self.system.hash_password("demo123")
        second = self.system.hash_password("demo123")
        self.assertNotEqual(first, second)
        self.assertTrue(self.system.verify_password("demo123", first))
        self.assertFalse(self.system.verify_password("wrong1", first))

    def test_admin_login(self):
        self.assertIsNotNone(self.system.find_admin("admin", "admin123"))
        self.assertIsNone(self.system.find_admin("admin", "wrong1"))

    def test_user_is_abstract(self):
        with self.assertRaises(TypeError):
            app.User("someone")

    def test_polymorphism(self):
        system = Mock()
        app.Customer("Demo", "demo@example.com").open_dashboard(system)
        app.Admin("admin").open_dashboard(system)
        system.customer_dashboard.assert_called_once_with("Demo", "demo@example.com")
        system.admin_dashboard.assert_called_once_with("admin")

    def test_broken_line_is_reported(self):
        """Passes only after you add the broken-line message."""
        with open(app.EVENTS_FILE, "a", encoding="utf-8") as file:
            file.write("E009|Broken|line\n")
        _, output = self.run_with_input([], self.system.load_events)
        self.assertIn("Skipping", output)


if __name__ == "__main__":
    unittest.main()
