"""Unit tests for utility functions."""

from backend.utils import build_search_text, normalize_title, safe_filename, slugify


class TestSlugify:
    def test_basic(self):
        assert slugify("Hello World") == "hello-world"

    def test_special_chars_collapsed(self):
        assert slugify("Arba Minch & Co.") == "arba-minch-co"

    def test_leading_trailing_dashes_stripped(self):
        assert slugify("---test---") == "test"

    def test_empty_falls_back(self):
        assert slugify("") == "item"
        assert slugify("!!!") == "item"


class TestNormalizeTitle:
    def test_lowercases(self):
        assert normalize_title("Data Structures") == "data structures"

    def test_strips_special_chars(self):
        # Special chars replaced by spaces, then spaces collapsed
        result = normalize_title("C++ Programming!")
        assert "c" in result
        assert "programming" in result
        assert "+" not in result
        assert "!" not in result

    def test_collapses_spaces(self):
        result = normalize_title("  Too   Many   Spaces  ")
        assert "  " not in result


class TestBuildSearchText:
    def test_joins_parts(self):
        result = build_search_text("CS101", "Data Structures")
        assert "cs101" in result
        assert "data structures" in result

    def test_skips_none(self):
        result = build_search_text("title", None, "topic")
        assert "none" not in result.lower()

    def test_lowercases_all(self):
        result = build_search_text("UPPER", "Lower")
        assert result == result.lower()


class TestSafeFilename:
    def test_basic(self):
        assert safe_filename("document.pdf") == "document.pdf"

    def test_path_traversal_stripped(self):
        name = safe_filename("../../etc/passwd")
        assert ".." not in name
        assert "/" not in name

    def test_backslash_stripped(self):
        name = safe_filename("some\\path\\file.pdf")
        assert "\\" not in name

    def test_leading_dot_stripped(self):
        name = safe_filename(".hidden.pdf")
        assert not name.startswith(".")

    def test_dangerous_chars_replaced(self):
        name = safe_filename("file;rm -rf .pdf")
        assert ";" not in name

    def test_empty_becomes_file(self):
        assert safe_filename("") == "file"
        assert safe_filename("///") == "file"

    def test_long_name_truncated(self):
        name = safe_filename("a" * 300 + ".pdf")
        assert len(name) <= 255
