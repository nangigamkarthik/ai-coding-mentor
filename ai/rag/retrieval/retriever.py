import re

import httpx
from langchain_core.callbacks import CallbackManagerForRetrieverRun
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.retrievers import BaseRetriever

from ai.rag.ingestion.index import COLLECTION, knowledge_documents


class QdrantRetriever(BaseRetriever):
    collection: str = COLLECTION
    url: str
    api_key: str | None = None
    embeddings: Embeddings

    def _get_relevant_documents(
        self,
        query: str,
        *,
        run_manager: CallbackManagerForRetrieverRun,
    ) -> list[Document]:
        with httpx.Client(timeout=8) as client:
            response = client.post(
                f"{self.url.rstrip('/')}/collections/{self.collection}/points/query",
                headers={"api-key": self.api_key} if self.api_key else {},
                json={
                    "query": self.embeddings.embed_query(query),
                    "limit": 3,
                    "with_payload": True,
                },
            )
            response.raise_for_status()
        return [
            Document(
                page_content=data["text"], metadata={"title": data["title"], "url": data["url"]}
            )
            for point in response.json()["result"]["points"]
            if (data := point["payload"])
        ]


def local_documents(query: str) -> list[Document]:
    words = set(re.findall(r"[a-z]{4,}", query.casefold()))
    ranked = []
    for document in knowledge_documents():
        tokens = set(re.findall(r"[a-z]{4,}", document.page_content.casefold()))
        if overlap := len(tokens & words):
            ranked.append((overlap, document))
    return [document for _, document in sorted(ranked, key=lambda pair: -pair[0])[:2]]
