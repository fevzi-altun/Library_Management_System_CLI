import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
import main
from library import Library
from models import Book, User
from storage import JSONStorage


class TestCLIEdgeCases(unittest.TestCase):
    def test_select_book_from_matches_handles_invalid_and_cancel(self) -> None:
        b1 = Book("1984", "George Orwell", 1949)
        b2 = Book("1984", "George Orwell", 2003)

        buf = io.StringIO()
        with patch("builtins.input", side_effect=["abc", "99", "0"]), redirect_stdout(buf):
            selected = main.select_book_from_matches([b1, b2])
        self.assertIsNone(selected)
        self.assertIn("Invalid selection.", buf.getvalue())

    def test_prompt_int_rejects_non_digits_and_below_min(self) -> None:
        buf = io.StringIO()
        with patch("builtins.input", side_effect=["abc", "0", "2024"]), redirect_stdout(buf):
            self.assertIsNone(main.prompt_int("Year: ", min_value=1))
            self.assertIsNone(main.prompt_int("Year: ", min_value=1))
            self.assertEqual(main.prompt_int("Year: ", min_value=1), 2024)

    def test_add_book_rejects_invalid_type_and_zero_year(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            storage = JSONStorage(Path(tmp) / "lib.json")
            lib = Library("Test")

            buf1 = io.StringIO()
            with patch("builtins.input", side_effect=["9"]), redirect_stdout(buf1):
                main.add_book(lib, storage)
            self.assertIn("Invalid book type.", buf1.getvalue())
            self.assertEqual(lib.books, [])

            buf2 = io.StringIO()
            with patch("builtins.input", side_effect=["1", "Clean Code", "Martin", "0"]), redirect_stdout(buf2):
                main.add_book(lib, storage)
            self.assertIn("Invalid book details.", buf2.getvalue())
            self.assertEqual(lib.books, [])

    def test_authenticate_user_rejects_empty_registration_and_wrong_login(self) -> None:
        lib = Library("Test")
        lib.add_user(User("ali", password="1234"))
        buf = io.StringIO()
        with patch(
            "builtins.input",
            side_effect=["1", "ali", "wrong", "2", "", "1234", "0"],
        ), redirect_stdout(buf):
            user = main.authenticate_user(lib)
        self.assertIsNone(user)
        out = buf.getvalue()
        self.assertIn("Invalid username or password.", out)
        self.assertIn("Username and password cannot be empty.", out)

    def test_print_grouped_inventory_and_my_borrowed_when_empty(self) -> None:
        lib = Library("Empty")
        user = User("ali", password="1234")
        buf = io.StringIO()
        with redirect_stdout(buf):
            main.print_grouped_inventory(lib)
            main.show_my_borrowed_books(lib, user)
        out = buf.getvalue()
        self.assertIn("Inventory is empty.", out)
        self.assertIn("You have no borrowed books.", out)


if __name__ == "__main__":
    unittest.main()
