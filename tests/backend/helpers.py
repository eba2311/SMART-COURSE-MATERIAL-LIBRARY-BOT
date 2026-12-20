"""Shared test helpers for backend tests."""


def pdf_bytes(label: str = "test") -> bytes:
    """Return a minimal valid PDF byte string."""
    return (
        b"%PDF-1.4 1 0 obj<</Type/Catalog>>endobj\nxref\n0 0\n"
        b"trailer<</Size 1>>\nstartxref\n9\n%%EOF"
        + label.encode()
    )
