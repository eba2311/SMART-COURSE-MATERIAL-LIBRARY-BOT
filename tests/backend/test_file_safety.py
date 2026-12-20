"""Unit tests for file upload validation."""
import pytest

from backend.security.errors import AppError
from backend.services.file_safety import CleanFile, validate_upload
from backend.services.storage import LocalStorage

PDF_HEADER = b"%PDF-1.4 some content here"
PNG_HEADER = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100
JPEG_HEADER = b"\xff\xd8\xff\xe0" + b"\x00" * 100
# Minimal valid ZIP (local file header magic)
ZIP_HEADER = b"PK\x03\x04" + b"\x00" * 100
# OLE magic for .doc/.ppt
OLE_HEADER = b"\xd0\xcf\x11\xe0" + b"\x00" * 100
EICAR = b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
MZ_HEADER = b"MZ" + b"\x00" * 50


def test_local_storage_creates_nested_directory(tmp_path):
    storage = LocalStorage(str(tmp_path))
    storage.ensure_ready()
    storage.put_bytes("staging/test/resource.pdf", b"%PDF-1.4", "application/pdf")
    assert (tmp_path / "staging" / "test" / "resource.pdf").read_bytes() == b"%PDF-1.4"


class TestValidExtensions:
    def test_pdf_accepted(self):
        result = validate_upload("lecture.pdf", PDF_HEADER + b" content", max_bytes=1_000_000)
        assert isinstance(result, CleanFile)
        assert result.content_type == "application/pdf"

    def test_png_accepted(self):
        result = validate_upload("diagram.png", PNG_HEADER, max_bytes=1_000_000)
        assert result.content_type == "image/png"

    def test_jpeg_accepted(self):
        result = validate_upload("photo.jpg", JPEG_HEADER, max_bytes=1_000_000)
        assert result.content_type == "image/jpeg"

    def test_docx_accepted(self):
        result = validate_upload("notes.docx", ZIP_HEADER, max_bytes=1_000_000)
        assert "wordprocessingml" in result.content_type

    def test_pptx_accepted(self):
        result = validate_upload("slides.pptx", ZIP_HEADER, max_bytes=1_000_000)
        assert "presentationml" in result.content_type

    def test_doc_accepted(self):
        result = validate_upload("paper.doc", OLE_HEADER, max_bytes=1_000_000)
        assert result.content_type == "application/msword"

    def test_txt_accepted(self):
        result = validate_upload("readme.txt", b"hello world\nsome text here", max_bytes=1_000_000)
        assert result.content_type == "text/plain"

    def test_zip_accepted(self):
        result = validate_upload("archive.zip", ZIP_HEADER, max_bytes=1_000_000)
        assert result.content_type == "application/zip"


class TestRejectedFiles:
    def test_exe_blocked(self):
        with pytest.raises(AppError) as exc_info:
            validate_upload("virus.exe", MZ_HEADER, max_bytes=1_000_000)
        assert exc_info.value.code in {"malware_detected", "invalid_file_type"}

    def test_html_blocked(self):
        with pytest.raises(AppError) as exc_info:
            validate_upload("page.html", b"<html>", max_bytes=1_000_000)
        assert exc_info.value.code == "invalid_file_type"

    def test_js_blocked(self):
        with pytest.raises(AppError) as exc_info:
            validate_upload("script.js", b"alert('x')", max_bytes=1_000_000)
        assert exc_info.value.code == "invalid_file_type"

    def test_double_extension_blocked(self):
        with pytest.raises(AppError) as exc_info:
            validate_upload("file.pdf.exe", MZ_HEADER, max_bytes=1_000_000)
        assert exc_info.value.code in {"malware_detected", "invalid_file_type"}

    def test_eicar_signature_blocked(self):
        with pytest.raises(AppError) as exc_info:
            validate_upload("test.pdf", PDF_HEADER + EICAR, max_bytes=1_000_000)
        assert exc_info.value.code == "malware_detected"

    def test_mz_magic_blocked(self):
        with pytest.raises(AppError) as exc_info:
            validate_upload("disguised.pdf", MZ_HEADER + PDF_HEADER, max_bytes=1_000_000)
        assert exc_info.value.code == "malware_detected"

    def test_empty_file_rejected(self):
        with pytest.raises(AppError) as exc_info:
            validate_upload("empty.pdf", b"", max_bytes=1_000_000)
        assert exc_info.value.code == "empty_file"

    def test_oversized_file_rejected(self):
        with pytest.raises(AppError) as exc_info:
            validate_upload("big.pdf", PDF_HEADER + b"x" * 1000, max_bytes=100)
        assert exc_info.value.code == "file_too_large"

    def test_no_extension_rejected(self):
        with pytest.raises(AppError) as exc_info:
            validate_upload("noext", PDF_HEADER, max_bytes=1_000_000)
        assert exc_info.value.code == "invalid_file_type"

    def test_mismatched_signature_rejected(self):
        # Rename a PNG to .pdf — the content doesn't match
        with pytest.raises(AppError) as exc_info:
            validate_upload("fake.pdf", PNG_HEADER, max_bytes=1_000_000)
        assert exc_info.value.code == "invalid_file_type"


class TestSafeFilename:
    def test_checksum_is_stable(self):
        r1 = validate_upload("doc.pdf", PDF_HEADER + b"data", max_bytes=1_000_000)
        r2 = validate_upload("doc.pdf", PDF_HEADER + b"data", max_bytes=1_000_000)
        assert r1.checksum_sha256 == r2.checksum_sha256

    def test_filename_sanitised(self):
        result = validate_upload("My File; rm -rf /.pdf", PDF_HEADER + b"x", max_bytes=1_000_000)
        assert ";" not in result.filename
        assert "/" not in result.filename

    def test_path_traversal_stripped(self):
        result = validate_upload("../../etc/passwd.pdf", PDF_HEADER + b"x", max_bytes=1_000_000)
        assert ".." not in result.filename
