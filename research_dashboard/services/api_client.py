import os
import requests


BASE_URL = os.getenv(
    "CDSS_API_BASE_URL",
    "http://127.0.0.1:8000"
)


class APIError(Exception):
    """A request to the CDSS backend failed."""


class CDSSClient:

    def __init__(self, base_url: str = BASE_URL):

        self.base_url = base_url.rstrip("/")
        self.access_token = None

    def request(
        self,
        method: str,
        endpoint: str,
        timeout: int = 15,
        **kwargs
    ):

        try:

            headers = dict(kwargs.pop("headers", {}))

            if self.access_token:
                headers["Authorization"] = (
                    f"Bearer {self.access_token}"
                )

            response = requests.request(
                method=method,
                url=f"{self.base_url}{endpoint}",
                timeout=timeout,
                headers=headers,
                **kwargs
            )

        except requests.exceptions.Timeout as exc:

            raise APIError(
                "Backend request timed out. Check FastAPI."
            ) from exc

        except requests.exceptions.ConnectionError as exc:

            raise APIError(
                "Cannot connect to FastAPI at port 8000."
            ) from exc

        except requests.exceptions.RequestException as exc:

            raise APIError(
                "Backend communication failed."
            ) from exc

        if not response.ok:

            try:

                detail = response.json().get(
                    "detail",
                    response.reason
                )

            except ValueError:

                detail = response.reason

            raise APIError(
                f"HTTP {response.status_code}: {detail}"
            )

        try:

            return response.json()

        except ValueError as exc:

            raise APIError(
                "Backend returned an invalid JSON response."
            ) from exc

    def health(self) -> dict:

        return self.request(
            "GET",
            "/health",
            timeout=5
        )

    def stats(self) -> dict:

        return self.request(
            "GET",
            "/stats"
        )

    def documents(self) -> list:

        return self.request(
            "GET",
            "/documents"
        )

    def history(
        self,
        search: str = "",
        limit: int = 50,
        offset: int = 0
    ) -> list:

        return self.request(
            "GET",
            "/history",
            params={
                "search": search,
                "limit": limit,
                "offset": offset
            }
        )

    def history_record(self, query_id: int) -> dict:

        return self.request(
            "GET",
            f"/history/{query_id}"
        )

    def openapi(self) -> dict:

        return self.request(
            "GET",
            "/openapi.json"
        )

    def index_status(self) -> dict:

        return self.request(
            "GET",
            "/document-manager/status"
        )

    def ask(
        self,
        question: str,
        top_k: int,
        synthetic_confirmed: bool
    ) -> dict:

        question = question.strip()

        if not 3 <= len(question) <= 2000:

            raise ValueError(
                "Question must contain 3 to 2000 characters."
            )

        if not isinstance(top_k, int) or not 1 <= top_k <= 10:

            raise ValueError(
                "Retrieval top-k must be between 1 and 10."
            )

        if synthetic_confirmed is not True:

            raise ValueError(
                "Synthetic-data confirmation is required."
            )

        result = self.request(
            "POST",
            "/ask",
            timeout=180,
            json={
                "question": question,
                "top_k": top_k,
                "synthetic_or_deidentified": True
            }
        )

        if (
            not isinstance(result, dict)
            or not isinstance(result.get("answer"), str)
            or not isinstance(result.get("sources"), list)
        ):

            raise APIError(
                "Unexpected response from the RAG backend."
            )

        return result
