import asyncio
import json
import logging
import os
import shutil
import subprocess
import sys
import threading
import uuid

from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import numpy as np
import pymupdf

from backend.utils.file_validation import pdf_files


logger = logging.getLogger(__name__)

DATA_FOLDERS = (
    "raw",
    "processed",
    "chunks",
    "embeddings"
)

STAGES = [
    "queued",
    "preparing",
    "ingestion",
    "chunking",
    "embedding",
    "validation",
    "publishing",
    "completed"
]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class IndexManager:
    """Coordinates one staged index operation at a time."""

    def __init__(self, root: Path, workspace: Path | None = None):

        self.root = root.resolve()
        self.data_dir = self.root / "data"
        self.raw_dir = self.data_dir / "raw"

        self.workspace = workspace or (
            self.root.parent
            / f"{self.root.name}-backups"
            / "document-management"
        )

        self.workspace.mkdir(
            parents=True,
            exist_ok=True
        )

        self.journal = self.workspace / "transaction.json"

        # Prevent index publication while API requests use it.
        self.gate = asyncio.Lock()

        # Protect status updates from worker threads.
        self.status_lock = threading.Lock()

        self._task = None

        self._status = {
            "job_id": None,
            "state": "idle",
            "stage": "idle",
            "message": "No indexing operation is running",
            "updated_at": utc_now()
        }

    def status(self) -> dict:

        with self.status_lock:
            return dict(self._status)

    def update_status(self, **changes) -> None:

        with self.status_lock:
            self._status.update(changes)
            self._status["updated_at"] = utc_now()

    def is_running(self) -> bool:

        return self.status()["state"] == "running"

    def write_journal(
        self,
        job_id: str,
        committed: bool
    ) -> None:
        """Write recovery information before changing live folders."""

        temporary = self.journal.with_suffix(".tmp")

        with temporary.open("w", encoding="utf-8") as handle:

            json.dump({
                "job_id": job_id,
                "committed": committed
            }, handle)

            handle.flush()
            os.fsync(handle.fileno())

        temporary.replace(self.journal)

    def recover(self) -> bool:
        """Restore the previous index after interrupted publication."""

        if not self.journal.exists():
            return False

        transaction = json.loads(
            self.journal.read_text(encoding="utf-8")
        )

        job_id = uuid.UUID(
            transaction["job_id"]
        ).hex

        job_dir = self.workspace / job_id

        if transaction["committed"]:
            self.journal.unlink()
            return False

        previous = job_dir / "previous"
        failed = job_dir / "failed"

        failed.mkdir(
            parents=True,
            exist_ok=True
        )

        for name in reversed(DATA_FOLDERS):

            original = previous / name
            live = self.data_dir / name

            if original.exists():

                if live.exists():
                    destination = failed / name

                    if destination.exists():
                        raise RuntimeError(
                            "Conflicting recovery files. "
                            "Manual recovery required."
                        )

                    live.rename(destination)

                original.rename(live)

        self.journal.unlink()

        logger.warning(
            "Interrupted index publication was rolled back"
        )

        return True

    def prepare(
        self,
        job_id: str,
        operation: str,
        filename: str | None,
        content: bytes | None
    ) -> Path:
        """Run the existing pipeline in an isolated workspace."""

        self.update_status(
            stage="preparing",
            message="Preparing a temporary copy of the knowledge base"
        )

        job_dir = self.workspace / job_id
        stage = job_dir / "stage"

        stage_backend = stage / "backend"
        stage_data = stage / "data"

        stage_backend.mkdir(
            parents=True,
            exist_ok=False
        )

        # Temporary copies of the same implementation.
        # No second ingestion or embedding algorithm is created.
        for name in (
            "__init__.py",
            "ingest.py",
            "chunking.py",
            "embeddings.py"
        ):
            source = self.root / "backend" / name

            if source.exists():
                shutil.copy2(
                    source,
                    stage_backend / name
                )
            elif name == "__init__.py":
                (stage_backend / name).touch()
            else:
                raise FileNotFoundError(name)

        # Copy current medical documents.
        shutil.copytree(
            self.raw_dir,
            stage_data / "raw"
        )

        for name in ("processed", "chunks", "embeddings"):
            (stage_data / name).mkdir()

        staged_raw = stage_data / "raw"

        if operation == "upload":

            if filename is None or content is None:
                raise ValueError("Upload content is missing")

            (staged_raw / filename).write_bytes(content)

        elif operation == "delete":

            if filename is None:
                raise ValueError("Deletion filename is missing")

            (staged_raw / filename).unlink()

        elif operation != "reindex":
            raise ValueError("Unknown index operation")

        if not pdf_files(staged_raw):
            raise ValueError(
                "At least one medical document must remain"
            )

        current_config = json.loads(
            (
                self.data_dir
                / "embeddings"
                / "index_config.json"
            ).read_text(encoding="utf-8")
        )

        model_name = current_config["model"]

        # Preserve the current embedding model.
        environment = os.environ.copy()
        environment["EMBEDDING_MODEL"] = model_name

        # Index construction does not require the LLM API key.
        environment.pop("GROQ_API_KEY", None)
        environment.pop("PYTHONPATH", None)

        pipeline = [
            (
                "ingestion",
                "Extracting text using the existing ingestion module",
                "backend.ingest"
            ),
            (
                "chunking",
                "Creating page-aware searchable chunks",
                "backend.chunking"
            ),
            (
                "embedding",
                "Generating replacement vector embeddings",
                "backend.embeddings"
            )
        ]

        for current_stage, message, module in pipeline:

            self.update_status(
                stage=current_stage,
                message=message
            )

            result = subprocess.run(
                [sys.executable, "-m", module],
                cwd=stage,
                env=environment,
                timeout=1800,
                check=False
            )

            if result.returncode != 0:
                raise RuntimeError(
                    f"{current_stage} failed. "
                    "Inspect the backend terminal."
                )

        self.update_status(
            stage="validation",
            message="Checking vectors, documents and page metadata"
        )

        self.validate_index(
            stage_data,
            model_name
        )

        return stage_data

    @staticmethod
    def validate_index(
        data_dir: Path,
        expected_model: str
    ) -> None:
        """Validate a complete staged index before publication."""

        index_dir = data_dir / "embeddings"

        metadata = json.loads(
            (index_dir / "metadata.json").read_text(
                encoding="utf-8"
            )
        )

        config = json.loads(
            (index_dir / "index_config.json").read_text(
                encoding="utf-8"
            )
        )

        vectors = np.load(
            index_dir / "vectors.npy",
            allow_pickle=False
        )

        if config["model"] != expected_model:
            raise ValueError("Embedding model mismatch")

        if (
            not isinstance(metadata, list)
            or not metadata
            or vectors.ndim != 2
            or vectors.shape[1] == 0
            or len(vectors) != len(metadata)
        ):
            raise ValueError(
                "Invalid or inconsistent vector index"
            )

        if not np.isfinite(vectors).all():
            raise ValueError(
                "Vector index contains invalid numbers"
            )

        if not np.allclose(
            np.linalg.norm(vectors, axis=1),
            1.0,
            atol=0.001
        ):
            raise ValueError(
                "Expected normalized embedding vectors"
            )

        page_counts = {}

        for path in pdf_files(data_dir / "raw"):

            with pymupdf.open(path) as document:
                page_counts[path.name] = len(document)

        indexed_sources = set()

        for record in metadata:

            source = record["source"]
            page = record["page"]
            text = record["text"]

            if source not in page_counts:
                raise ValueError(
                    "Index references an unknown PDF"
                )

            if (
                not isinstance(page, int)
                or not 1 <= page <= page_counts[source]
            ):
                raise ValueError(
                    "Invalid PDF page metadata"
                )

            if not isinstance(text, str) or not text.strip():
                raise ValueError(
                    "Empty indexed evidence passage"
                )

            indexed_sources.add(source)

        if indexed_sources != set(page_counts):
            raise ValueError(
                "One or more medical PDFs were not indexed"
            )

    def publish(
        self,
        job_id: str,
        stage_data: Path,
        clear_cache: Callable[[], None]
    ) -> None:
        """Publish validated data and preserve a recovery backup."""

        previous = self.workspace / job_id / "previous"

        previous.mkdir(
            parents=True,
            exist_ok=False
        )

        self.write_journal(
            job_id,
            committed=False
        )

        try:

            for name in DATA_FOLDERS:

                live = self.data_dir / name
                replacement = stage_data / name

                if not live.is_dir():
                    raise RuntimeError(
                        f"Missing active data folder: {name}"
                    )

                live.rename(previous / name)
                replacement.rename(live)

            # Ensure the next query loads the new index.
            clear_cache()

            self.write_journal(
                job_id,
                committed=True
            )

        except Exception:

            self.recover()
            clear_cache()
            raise

        # If interrupted after commit, startup recovery retains
        # the new index and removes the committed journal.
        self.journal.unlink()

    async def run(
        self,
        job_id: str,
        operation: str,
        filename: str | None,
        content: bytes | None
    ) -> None:

        try:

            stage_data = await asyncio.to_thread(
                self.prepare,
                job_id,
                operation,
                filename,
                content
            )

            self.update_status(
                stage="publishing",
                message="Waiting to publish the validated index"
            )

            from backend.retrieval import load_index

            # Existing requests must finish before publication.
            async with self.gate:

                await asyncio.to_thread(
                    self.publish,
                    job_id,
                    stage_data,
                    load_index.cache_clear
                )

            self.update_status(
                state="succeeded",
                stage="completed",
                message="Knowledge base updated successfully"
            )

        except Exception as exc:

            stage = self.status()["stage"]

            logger.error(
                "Index operation failed at %s: %s",
                stage,
                type(exc).__name__
            )

            self.update_status(
                state="failed",
                message=(
                    f"Indexing failed during {stage}. "
                    + (
                        "Recovery requires attention."
                        if self.journal.exists()
                        else "The previous index has been retained "
                             "or restored."
                    )
                )
            )

        finally:

            if not self.journal.exists():

                await asyncio.to_thread(
                    shutil.rmtree,
                    self.workspace / job_id / "stage",
                    ignore_errors=True
                )

    def start(
        self,
        operation: str,
        filename: str | None = None,
        content: bytes | None = None
    ) -> dict:

        if self.is_running():
            raise RuntimeError(
                "Another indexing operation is running"
            )

        if self.journal.exists():
            raise RuntimeError(
                "Index recovery must be completed first"
            )

        job_id = uuid.uuid4().hex

        self.update_status(
            job_id=job_id,
            state="running",
            stage="queued",
            message=f"Accepted {operation} request"
        )

        self._task = asyncio.create_task(
            self.run(
                job_id,
                operation,
                filename,
                content
            )
        )

        return self.status()
