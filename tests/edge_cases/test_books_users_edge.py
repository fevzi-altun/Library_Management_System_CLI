import json
import tempfile
import unittest
from pathlib import Path
from library import Library
from models import Book, User
from storage import JSONStorage


class TestBooksUsersEdgeCases(unittest.TestCase):
    def test_book_validation_rejects_invalid_fields(self) -> None:
        with self.assertRaises(ValueError):
            Book("   ", "Author", 2000)
        with self.assertRaises(ValueError):
            Book("Title", "   ", 2000)
        with self.assertRaises(ValueError):
            Book("Title", "Author", 0)
        with self.assertRaises(ValueError):
            Book("Title", "Author", -1990)
        with self.assertRaises(ValueError):
            Book("Title", "Author", True)  # type: ignore[arg-type]

    def test_book_from_dict_rejects_missing_or_corrupt_fields(self) -> None:
        with self.assertRaises(ValueError):
            Book.from_dict({"title": "Only Title"})
        with self.assertRaises(ValueError):
            Book.from_dict({"title": "A", "author": "B", "publication_year": "abc"})
        with self.assertRaises(ValueError):
            Book.from_dict("not-a-dict")  # type: ignore[arg-type]

    def test_user_validation_and_malformed_hash(self) -> None:
        with self.assertRaises(ValueError):
            User("   ", password="1234")
        with self.assertRaises(ValueError):
            User("ali")
        with self.assertRaises(ValueError):
            User.from_dict({"password_hash": "a$b"})

        bad_hash_user = User("ali", password_hash="not-a-valid-hash")
        self.assertFalse(bad_hash_user.check_password("1234"))

        bad_hex_user = User("ali", password_hash="zzzz$1234")
        self.assertFalse(bad_hex_user.check_password("1234"))

    def test_empty_library_and_invalid_search_inputs(self) -> None:
        lib = Library("Empty")
        self.assertEqual(lib.show_books_grouped(), {"Novels": [], "Magazines": [], "Books": []})
        self.assertEqual(lib.search_books_by_title(""), [])
        self.assertEqual(lib.search_books_by_title(None), [])  # type: ignore[arg-type]
        self.assertIsNone(lib.search_book_by_id(""))
        self.assertIsNone(lib.search_book_by_id(None))  # type: ignore[arg-type]
        self.assertIsNone(lib.search_user(""))
        self.assertIsNone(lib.search_user(None))  # type: ignore[arg-type]

    def test_borrow_and_return_missing_book_id(self) -> None:
        lib = Library("Test")
        user = User("ali", password="1234")
        lib.add_user(user)
        self.assertFalse(lib.borrow_book_by_id(user, "BK-MISSING")[0])
        self.assertFalse(lib.return_book_by_id(user, "BK-MISSING")[0])

    def test_restore_relationships_drops_dangling_and_duplicate_ownership(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "dangling.json"
            book = Book("1984", "George Orwell", 1949, is_borrowed=True, borrowed_by="ali")
            u1 = User("ali", password="1234", borrowed_book_ids=["BK-GHOST", book.book_id])
            u2 = User("ayse", password="5678", borrowed_book_ids=[book.book_id])
            payload = {
                "name": "Test",
                "books": [book.to_dict()],
                "users": [u1.to_dict(), u2.to_dict()],
            }
            path.write_text(json.dumps(payload), encoding="utf-8")

            loaded = JSONStorage(path).load()
            self.assertEqual(loaded.search_user("ali").borrowed_book_ids, [book.book_id])
            self.assertEqual(loaded.search_user("ayse").borrowed_book_ids, [])
            self.assertEqual(loaded.search_book_by_id(book.book_id).borrowed_by, "ali")


if __name__ == "__main__":
    unittest.main()
