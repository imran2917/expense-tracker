from functools import lru_cache

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import InMemoryVectorStore

from .config import RAG_PDF_PATH


@lru_cache
def _get_vector_store() -> InMemoryVectorStore:
    if not RAG_PDF_PATH.exists():
        raise FileNotFoundError(f"RAG PDF not found: {RAG_PDF_PATH}")

    pages = PyPDFLoader(str(RAG_PDF_PATH)).load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    chunks = splitter.split_documents(pages)

    return InMemoryVectorStore.from_documents(
        documents=chunks,
        embedding=OpenAIEmbeddings(model="text-embedding-3-small"),
    )


def get_context(question: str, k: int = 4) -> str:
    """Find the most relevant chunks from the RAG guide PDF."""
    docs = _get_vector_store().similarity_search(question, k=k)
    return "\n\n".join(doc.page_content for doc in docs)

