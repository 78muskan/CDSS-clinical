import json
import os
import secrets
import shutil
import subprocess
import sys
import time
import socket

from pathlib import Path

import numpy as np
import pymupdf
import pytest
import requests


ROOT = Path(__file__).resolve().parents[2]

PASSWORD = "Synthetic-Phase14-Test-Password"


def free_port():

    with socket.socket() as sock:

        sock.bind(("127.0.0.1", 0))

        return sock.getsockname()[1]


def create_pdf(path, text):

    with pymupdf.open() as document:

        page = document.new_page()

        page.insert_text(
            (72, 72),
            text
        )

        document.save(path)


@pytest.fixture(scope="session")
def isolated_app(tmp_path_factory):

    workspace = tmp_path_factory.mktemp(
        "phase14-isolated"
    )

    project = workspace / "clinical-test"

    project.mkdir()

    shutil.copytree(
        ROOT / "backend",
        project / "backend",
        ignore=shutil.ignore_patterns(
            "__pycache__",
            "*.pyc"
        )
    )

    for name in [
        "raw",
        "processed",
        "chunks",
        "embeddings"
    ]:

        (
            project / "data" / name
        ).mkdir(parents=True)

    (
        project / "database"
    ).mkdir()

    (
        project / "evaluation"
    ).mkdir()

    shutil.copy2(
        ROOT / "evaluation" / "questions.json",
        project / "evaluation" / "questions.json"
    )

    raw = project / "data" / "raw"

    create_pdf(
        raw / "synthetic-a.pdf",
        "Synthetic research evidence A. No medical advice."
    )

    create_pdf(
        raw / "synthetic-b.pdf",
        "Synthetic research evidence B. No medical advice."
    )

    index = project / "data" / "embeddings"

    metadata = [
        {
            "source": "synthetic-a.pdf",
            "page": 1,
            "chunk_id": 1,
            "text": "Synthetic research evidence A."
        },
        {
            "source": "synthetic-b.pdf",
            "page": 1,
            "chunk_id": 2,
            "text": "Synthetic research evidence B."
        }
    ]

    (index / "metadata.json").write_text(
        json.dumps(metadata),
        encoding="utf-8"
    )

    (index / "index_config.json").write_text(
        json.dumps({
            "model": "synthetic-test-model"
        }),
        encoding="utf-8"
    )

    np.save(
        index / "vectors.npy",
        np.array([
            [1.0, 0.0],
            [0.0, 1.0]
        ], dtype=np.float32)
    )

    runner = project / "test_server.py"

    runner.write_text(
        """
import os
from pathlib import Path

import numpy as np
import uvicorn

from backend import retrieval

from backend.security import accounts
from backend.security import backup

ROOT = Path(__file__).resolve().parent

backup.BACKUP_DIR = ROOT / "test-backups"

class FakeEmbeddingModel:

    def __init__(self, name):
        pass

    def encode(self, texts, **kwargs):

        return np.array(
            [[1.0, 0.0] for _ in texts],
            dtype=np.float32
        )

retrieval.SentenceTransformer = FakeEmbeddingModel

# Disable all external LLM requests.

import backend.generator as generator

from types import SimpleNamespace

class FakeGroq:

    def __init__(self, *args, **kwargs):

        self.chat = SimpleNamespace(
            completions=SimpleNamespace(
                create=self.create
            )
        )

    def create(self, **kwargs):

        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content="Synthetic test answer [S1]."
                    )
                )
            ]
        )

generator.Groq = FakeGroq

from backend.secure_app import app

accounts.initialize()

if not accounts.list_users():

    accounts.create_user(
        "testadmin",
        os.environ["TEST_PASSWORD"],
        "administrator"
    )

    accounts.create_user(
        "testresearcher",
        os.environ["TEST_PASSWORD"],
        "researcher"
    )

uvicorn.run(
    app,
    host="127.0.0.1",
    port=int(os.environ["TEST_PORT"]),
    workers=1,
    access_log=False
)
""",
        encoding="utf-8"
    )

    environment = os.environ.copy()

    for key in list(environment):

        if key.startswith(
            ("GROQ_", "CDSS_", "HF_", "PYTHONPATH")
        ):

            environment.pop(key, None)

    port = free_port()

    environment.update({
        "TEST_PORT": str(port),
        "TEST_PASSWORD": PASSWORD,
        "CDSS_JWT_SECRET": secrets.token_hex(48),
        "GROQ_API_KEY": "synthetic-test-key",
        "CDSS_RETRIEVAL_CACHE": "1",
        "HF_HUB_OFFLINE": "1"
    })

    log_path = workspace / "server.log"

    with log_path.open(
        "w",
        encoding="utf-8"
    ) as log:

        process = subprocess.Popen(
            [sys.executable, str(runner)],
            cwd=project,
            env=environment,
            stdout=log,
            stderr=subprocess.STDOUT
        )

        base = f"http://127.0.0.1:{port}"

        try:

            deadline = time.monotonic() + 90

            while time.monotonic() < deadline:

                if process.poll() is not None:

                    raise RuntimeError(
                        log_path.read_text(
                            encoding="utf-8",
                            errors="replace"
                        )
                    )

                try:

                    response = requests.get(
                        base + "/health",
                        timeout=2
                    )

                    if response.status_code == 200:

                        break

                except requests.RequestException:

                    time.sleep(1)

            else:

                raise RuntimeError(
                    "Isolated API startup failed"
                )

            yield {
                "base": base,
                "project": project,
                "password": PASSWORD,
                "log": log_path
            }

        finally:

            process.terminate()

            try:

                process.wait(timeout=15)

            except subprocess.TimeoutExpired:

                process.kill()

                process.wait()


@pytest.fixture(scope="session")
def admin(isolated_app):

    session = requests.Session()

    session.trust_env = False

    response = session.post(
        isolated_app["base"] + "/auth/login",
        json={
            "username": "testadmin",
            "password": isolated_app["password"]
        },
        timeout=20
    )

    response.raise_for_status()

    session.headers["Authorization"] = (
        "Bearer " + response.json()["access_token"]
    )

    yield session

    session.close()


@pytest.fixture(scope="session")
def researcher(isolated_app):

    session = requests.Session()

    session.trust_env = False

    response = session.post(
        isolated_app["base"] + "/auth/login",
        json={
            "username": "testresearcher",
            "password": isolated_app["password"]
        },
        timeout=20
    )

    response.raise_for_status()

    session.headers["Authorization"] = (
        "Bearer " + response.json()["access_token"]
    )

    yield session

    session.close()
