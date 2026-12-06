from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import httpx
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

KNOWLEDGE = Path(__file__).resolve().parents[1] / "knowledge"
COLLECTION = "codementor_knowledge_v1"
SOURCES = {
    "python": "https://docs.python.org/3/tutorial/controlflow.html#default-argument-values",
    "security": "https://owasp.org/www-project-top-ten/",
    "testing": "https://docs.python.org/3/library/unittest.html",
}


def knowledge_documents() -> list[Document]:
    documents = []
    for path in sorted(KNOWLEDGE.glob("*.md")):
        heading, *paragraphs = path.read_text(encoding="utf-8").strip().split("\n\n")
        for index, paragraph in enumerate(paragraphs):
            documents.append(
                Document(
                    id=str(uuid5(NAMESPACE_URL, f"codementor/{path.stem}/{index}")),
                    page_content=paragraph,
                    metadata={"title": heading.removeprefix("# "), "url": SOURCES[path.stem]},
                )
            )
    return documents


def index_knowledge(client: httpx.Client, embeddings: Embeddings) -> int:
    documents = knowledge_documents()
    vectors = embeddings.embed_documents([document.page_content for document in documents])
    collection = f"/collections/{COLLECTION}"
    response = client.get(collection)
    if response.status_code == 404:
        client.put(
            collection, json={"vectors": {"size": len(vectors[0]), "distance": "Cosine"}}
        ).raise_for_status()
    else:
        response.raise_for_status()
    points = [
        {"id": doc.id, "vector": vector, "payload": {"text": doc.page_content, **doc.metadata}}
        for doc, vector in zip(documents, vectors, strict=True)
    ]
    client.put(
        f"{collection}/points", params={"wait": "true"}, json={"points": points}
    ).raise_for_status()
    return len(points)


def main() -> None:
    from langchain_openai import OpenAIEmbeddings

    from apps.api.app.core.config import get_settings

    settings = get_settings()
    if not settings.OPENAI_API_KEY:
        raise SystemExit("OPENAI_API_KEY is required to index the knowledge base.")
    embeddings = OpenAIEmbeddings(model=settings.EMBEDDING_MODEL, api_key=settings.OPENAI_API_KEY)
    headers = {"api-key": settings.QDRANT_API_KEY} if settings.QDRANT_API_KEY else {}
    with httpx.Client(base_url=settings.QDRANT_URL, headers=headers, timeout=30) as client:
        print(f"Indexed {index_knowledge(client, embeddings)} knowledge passages.")


if __name__ == "__main__":
    main()
