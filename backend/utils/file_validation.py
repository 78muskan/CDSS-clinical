import hashlib
import re
from pathlib import Path

import pymupdf


MAX_FILE_SIZE = 25 * 1024 * 1024
MAX_PAGES = 500

RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10))
}


def validate_filename(name: str) -> str:
    """Reject unsafe filenames and directory traversal."""

    if not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9._ -]{0,119}\.pdf",
        name,
        flags=re.IGNORECASE
    ):
        raise ValueError(
            "Use a safe PDF filename containing letters, "
            "numbers, spaces, dots, hyphens or underscores."
        )

    if Path(name).stem.split(".")[0].upper() in RESERVED_NAMES:
        raise ValueError("Reserved Windows filename")

    return name


def sha256_file(path: Path) -> str:
    """Calculate a file hash without loading the whole file."""

    digest = hashlib.sha256()

    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)

    return digest.hexdigest()


def pdf_files(directory: Path) -> list[Path]:
    """List regular PDF files without following symbolic links."""

    return sorted(
        path for path in directory.iterdir()
        if path.is_file()
        and not path.is_symlink()
        and path.suffix.lower() == ".pdf"
    )


def validate_pdf(name: str, data: bytes) -> dict:
    """Validate uploaded PDF content."""

    validate_filename(name)

    if not data:
        raise ValueError("The uploaded file is empty")

    if len(data) > MAX_FILE_SIZE:
        raise ValueError("PDF exceeds the 25 MB size limit")

    if not data.startswith(b"%PDF-"):
        raise ValueError("The file does not contain a valid PDF header")

    try:
        with pymupdf.open(stream=data, filetype="pdf") as document:

            if not document.is_pdf:
                raise ValueError("Invalid PDF document")

            if document.needs_pass:
                raise ValueError(
                    "Password-protected PDFs are not supported"
                )

            if not 1 <= len(document) <= MAX_PAGES:
                raise ValueError(
                    "PDF must contain between 1 and 500 pages"
                )

            has_text = any(
                page.get_text("text").strip()
                for page in document
            )

            if not has_text:
                raise ValueError(
                    "No extractable text found. "
                    "Scanned documents require OCR."
                )

            pages = len(document)

    except ValueError:
        raise

    except Exception as exc:
        raise ValueError("The PDF could not be opened") from exc

    return {
        "name": name,
        "size_bytes": len(data),
        "pages": pages,
        "sha256": hashlib.sha256(data).hexdigest()
    }


def check_duplicate(
    raw_dir: Path,
    name: str,
    digest: str
) -> None:
    """Reject matching filenames and identical PDF contents."""

    for existing in pdf_files(raw_dir):

        if existing.name.casefold() == name.casefold():
            raise FileExistsError(
                "A document with this filename already exists"
            )

        if sha256_file(existing) == digest:
            raise FileExistsError(
                f"Identical PDF content already exists: "
                f"{existing.name}"
            )


def resolve_pdf(raw_dir: Path, name: str) -> Path:
    """Resolve a validated filename inside the raw PDF directory."""

    validate_filename(name)

    path = raw_dir / name

    if path.is_symlink():
        raise ValueError("Symbolic links are not supported")

    if path.resolve().parent != raw_dir.resolve():
        raise ValueError("Invalid document path")

    if not path.is_file():
        raise FileNotFoundError("Document not found")

    return path
