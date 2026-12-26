import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
import main
from storage import JSONStorage


class TestCLIFlowE2E(unittest.TestCase):
    def test_run_seeds_registers_adds_borrows_restarts_and_returns(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "library.json"
            storage = JSONStorage(db_path)

            # 1. Ilk oturum: seed -> register -> list -> yeni kitap ekle -> 1984 odunc al -> cikis
            inputs_session_1 = [
                "2",             # Register
                "ali",           # Username
                "1234",          # Password
                "1",             # List all books (grouped)
                "2",             # Add a book
                "2",             # Novel
                "Sefiller",      # Title
                "Victor Hugo",   # Author
                "1862",          # Year
                "Classic",       # Genre
                "3",             # Borrow a book
                "1984",          # Title (3 eslesme)
                "1",             # Ilk eslesmeyi sec
                "0",             # Save & Exit
            ]
            buf1 = io.StringIO()
            with patch.object(main, "DATA_FILE", str(db_path)), patch(
                "builtins.input", side_effect=inputs_session_1
            ), redirect_stdout(buf1):
                main.run()

            lib_after_1 = storage.load()
            self.assertEqual(len(lib_after_1.books), 16)  # 15 seed + 1 yeni kitap
            self.assertEqual(len(lib_after_1.search_books_by_title("Sefiller")), 1)

            user_ali = lib_after_1.search_user("ali")
            self.assertIsNotNone(user_ali)
            self.assertEqual(len(user_ali.borrowed_book_ids), 1)
            borrowed_id = user_ali.borrowed_book_ids[0]
            self.assertTrue(lib_after_1.search_book_by_id(borrowed_id).is_borrowed)

            # 2. Ikinci oturum: login -> my borrowed books -> return -> exit
            inputs_session_2 = [
                "1",             # Login
                "ali",           # Username
                "1234",          # Password
                "5",             # My borrowed books
                "4",             # Return a book
                "",              # List all borrowed
                "0",             # Save & Exit (tek kitap oldugu icin otomatik secilip iade edilir)
            ]
            buf2 = io.StringIO()
            with patch.object(main, "DATA_FILE", str(db_path)), patch(
                "builtins.input", side_effect=inputs_session_2
            ), redirect_stdout(buf2):
                main.run()

            lib_after_2 = storage.load()
            self.assertEqual(lib_after_2.search_user("ali").borrowed_book_ids, [])
            self.assertFalse(lib_after_2.search_book_by_id(borrowed_id).is_borrowed)


if __name__ == "__main__":
    unittest.main()
