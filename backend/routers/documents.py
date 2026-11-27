import asyncio
import json

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response

from backend.config import ALLOWED_ORIGINS
from backend.services.index_service import IndexManager

from backend.utils.file_validation import (
    MAX_FILE_SIZE,
    validate_pdf,
    validate_filename,
    check_duplicate,
    resolve_pdf,
    pdf_files
)


def create_document_router(
    manager: IndexManager
) -> APIRouter:

    router = APIRouter(
        prefix="/document-manager",
        tags=["Medical Document Management"]
    )

    def ensure_available(request: Request) -> None:

        origin = request.headers.get("origin")

        if origin and origin not in ALLOWED_ORIGINS:
            raise HTTPException(
                403,
                "Unapproved browser origin"
            )

        if manager.is_running():
            raise HTTPException(
                409,
                "Another indexing operation is running"
            )

        if manager.journal.exists():
            raise HTTPException(
                503,
                "Index recovery is required"
            )

    @router.get("")
    def list_documents():

        metadata_path = (
            manager.data_dir
            / "embeddings"
            / "metadata.json"
        )

        metadata = []

        if metadata_path.is_file():
            metadata = json.loads(
                metadata_path.read_text(encoding="utf-8")
            )

        grouped = {}

        for record in metadata:

            name = record["source"]

            item = grouped.setdefault(
                name,
                {"chunks": 0, "pages": set()}
            )

            item["chunks"] += 1

            page = record.get("page")

            if isinstance(page, int) and page > 0:
                item["pages"].add(page)

        files = {
            path.name: path
            for path in pdf_files(manager.raw_dir)
        }

        names = sorted(
            set(files) | set(grouped)
        )

        documents = []

        for name in names:

            path = files.get(name)

            item = grouped.get(
                name,
                {"chunks": 0, "pages": set()}
            )

            info = path.stat() if path else None

            status = (
                "missing_pdf"
                if path is None
                else "indexed"
                if item["chunks"] > 0
                else "not_indexed"
            )

            documents.append({
                "name": name,
                "size_bytes": info.st_size if info else None,
                "indexed_pages": len(item["pages"]),
                "chunks": item["chunks"],
                "status": status,
                "modified_at": (
                    datetime.fromtimestamp(
                        info.st_mtime,
                        tz=timezone.utc
                    ).isoformat()
                    if info else None
                )
            })

        return documents

    @router.get("/status")
    def index_status():

        return manager.status()

    @router.post("/upload", status_code=202)
    async def upload_document(
        request: Request,
        filename: str,
        public_guideline: bool = False
    ):

        ensure_available(request)

        if not public_guideline:
            raise HTTPException(
                422,
                "Confirm that the PDF is an approved "
                "non-confidential medical guideline"
            )

        if (
            request.headers.get("content-type", "")
            .split(";")[0].strip().lower()
            != "application/pdf"
        ):
            raise HTTPException(
                415,
                "Upload must use application/pdf"
            )

        try:
            filename = validate_filename(filename)

            # Store new uploads with a consistent extension.
            filename = filename[:-4] + ".pdf"

        except ValueError as exc:
            raise HTTPException(400, str(exc))

        content_length = request.headers.get(
            "content-length"
        )

        if content_length is not None:

            try:
                length = int(content_length)
            except ValueError:
                raise HTTPException(
                    400,
                    "Invalid content length"
                )

            if length < 0:
                raise HTTPException(
                    400,
                    "Invalid content length"
                )

            if length > MAX_FILE_SIZE:
                raise HTTPException(
                    413,
                    "PDF exceeds the 25 MB limit"
                )

        content = bytearray()

        async for chunk in request.stream():

            if len(content) + len(chunk) > MAX_FILE_SIZE:
                raise HTTPException(
                    413,
                    "PDF exceeds the 25 MB limit"
                )

            content.extend(chunk)

        data = bytes(content)

        try:

            information = await asyncio.to_thread(
                validate_pdf,
                filename,
                data
            )

            await asyncio.to_thread(
                check_duplicate,
                manager.raw_dir,
                filename,
                information["sha256"]
            )

        except FileExistsError as exc:
            raise HTTPException(409, str(exc))

        except ValueError as exc:
            raise HTTPException(400, str(exc))

        job = manager.start(
            operation="upload",
            filename=filename,
            content=data
        )

        return {
            "document": information,
            "job": job
        }

    @router.post("/reindex", status_code=202)
    async def reindex_documents(request: Request):

        ensure_available(request)

        if not pdf_files(manager.raw_dir):
            raise HTTPException(
                409,
                "No medical PDFs are available"
            )

        return manager.start(
            operation="reindex"
        )

    @router.get("/preview")
    def preview_document(name: str):

        try:

            path = resolve_pdf(
                manager.raw_dir,
                name
            )

        except FileNotFoundError:
            raise HTTPException(
                404,
                "Document not found"
            )

        except ValueError as exc:
            raise HTTPException(400, str(exc))

        if path.stat().st_size > MAX_FILE_SIZE:
            raise HTTPException(
                413,
                "Document exceeds the preview size limit"
            )

        return Response(
            content=path.read_bytes(),
            media_type="application/pdf",
            headers={
                "Content-Disposition": "inline",
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff"
            }
        )

    @router.delete("", status_code=202)
    async def delete_document(
        request: Request,
        name: str,
        confirm: bool = False
    ):

        ensure_available(request)

        if not confirm:
            raise HTTPException(
                400,
                "Explicit deletion confirmation is required"
            )

        try:

            path = resolve_pdf(
                manager.raw_dir,
                name
            )

        except FileNotFoundError:
            raise HTTPException(
                404,
                "Document not found"
            )

        except ValueError as exc:
            raise HTTPException(400, str(exc))

        if len(pdf_files(manager.raw_dir)) <= 1:
            raise HTTPException(
                409,
                "At least one medical PDF must remain"
            )

        return manager.start(
            operation="delete",
            filename=path.name
        )

    return router
