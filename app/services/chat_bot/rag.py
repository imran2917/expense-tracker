from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import InMemoryVectorStore

from .config import RAG_PDF_PATH
if not RAG_PDF_PATH:
    raise FileNotFoundError(f"RAG PDF not Foudn{RAG_PDF_PATH}")


# load the data 
pages = PyPDFLoader(str(RAG_PDF_PATH)).load()

splitter = RecursiveCharacterTextSplitter(chunk_size = 1000, chunk_overlap = 200)

chunks = splitter.split_documents(pages)

vector_store = InMemoryVectorStore(
    documents = chunks,
    embedding = OpenAIEmbeddings(model = "text-embedding-3-small")
)


def get_context(question : str, k : int = 4) -> str:
    "It Would Find the Similary Search Based on the Question for the pdf"
    context = vector_store.similarity_search(question, k = k )
    return "\n\n".join(doc.page_context for doc in context)

