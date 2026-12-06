import base64
import hashlib
import hmac
import json

import httpx
import pytest
from langchain_core.embeddings import Embeddings

from ai.rag.ingestion.index import COLLECTION, index_knowledge, knowledge_documents
from ai.rag.retrieval.retriever import QdrantRetriever
from apps.api.app.core.config import get_settings
from apps.api.app.github.webhook import PullEvent, added_lines, review_pull_request


def test_pr_review_only_comments_on_verified_added_lines():
    sha = "b" * 40
    payload = {
        "number": 1,
        "installation": {"id": 9},
        "repository": {"id": 3, "full_name": "sample/repo"},
        "pull_request": {"head": {"sha": sha}},
    }
    calls = []

    def github(request):
        url = request.url.path
        if url.endswith("/reviews") and request.method == "GET":
            return httpx.Response(200, json=[])
        if url.endswith("/files"):
            return httpx.Response(
                200,
                json=[
                    {
                        "filename": "example.py",
                        "sha": sha,
                        "status": "modified",
                        "patch": "@@ -1 +1,2 @@\n+import math\n print(1)",
                    }
                ],
            )
        if "/git/blobs/" in url:
            source = b"import math\nprint(1)\n"
            return httpx.Response(
                200,
                json={
                    "encoding": "base64",
                    "size": len(source),
                    "content": base64.b64encode(source).decode(),
                },
            )
        if request.method == "POST":
            calls.append(json.loads(request.content))
            return httpx.Response(201, json={})
        return httpx.Response(200, json={"head": {"sha": sha}})

    with httpx.Client(
        base_url="https://api.github.com", transport=httpx.MockTransport(github)
    ) as client:
        review_pull_request(client, PullEvent.model_validate(payload))
    assert len(calls) == 1
    assert [(item["line"], item["path"]) for item in calls[0]["comments"]] == [(1, "example.py")]
    assert calls[0]["commit_id"] == sha
    assert added_lines("@@ -1,2 +3,2 @@\n-old\n+new\n same") == {3}


@pytest.mark.asyncio
async def test_webhook_validates_signatures_before_parsing(api_client, monkeypatch):
    settings = get_settings()
    for attr, value in (
        ("GITHUB_APP_ID", "1"),
        ("GITHUB_PRIVATE_KEY", "dummy"),
        ("GITHUB_WEBHOOK_SECRET", "test-secret"),
    ):
        monkeypatch.setattr(settings, attr, value)
    raw = b'{"action":"closed"}'
    path = "/api/v1/github/webhook"
    assert (await api_client.post(path, content=raw)).status_code == 401
    signature = "sha256=" + hmac.new(b"test-secret", raw, hashlib.sha256).hexdigest()
    result = await api_client.post(
        path,
        content=raw,
        headers={"X-GitHub-Event": "pull_request", "X-Hub-Signature-256": signature},
    )
    assert result.status_code == 202 and result.json()["status"] == "ignored"


def test_qdrant_ingestion_and_retrieval_use_same_vectors_and_payload(monkeypatch):
    points = []

    def qdrant(request):
        path = request.url.path
        if request.method == "GET":
            return httpx.Response(404)
        body = json.loads(request.content)
        if path.endswith("/points"):
            points.extend(body["points"])
        elif path.endswith("/points/query"):
            assert len(body["query"]) == 12
            return httpx.Response(200, json={"result": {"points": [points[0]]}})
        else:
            assert body["vectors"]["size"] == 12
        assert path.startswith("/collections/" + COLLECTION)
        return httpx.Response(200, json={"status": "ok"})

    client_class = httpx.Client

    def client(*args, **kwargs):
        return client_class(*args, transport=httpx.MockTransport(qdrant), **kwargs)

    monkeypatch.setattr(httpx, "Client", client)

    class TestEmbeddings(Embeddings):
        def embed_query(self, text):
            return [float(len(text))] * 12

        def embed_documents(self, texts):
            return [self.embed_query(text) for text in texts]

    embeddings = TestEmbeddings()
    with client(base_url="http://qdrant.test") as connection:
        assert index_knowledge(connection, embeddings) == len(knowledge_documents())
    docs = QdrantRetriever(url="http://qdrant.test", embeddings=embeddings).invoke("Python")
    assert docs[0].metadata["url"].startswith("https://")
    assert docs[0].page_content == points[0]["payload"]["text"]
