
from dotenv import load_dotenv
from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_qdrant import QdrantVectorStore

load_dotenv()


DOCUMENT_PATH = Path(__file__).parent/"files"/"nodejs.pdf"

# Loading the PDF file in Python Program.
pdf_loader = PyPDFLoader(file_path=DOCUMENT_PATH)
docs = pdf_loader.load()

print("Type of docs", type(docs)) # <class 'list'>
print("Type of docs[0]", type(docs[0])) # <class 'langchain_core.documents.base.Document'>
print("No of Pages:", len(docs)) # 125
print("Page 1 Content:\n", docs[1]) # page_content='A PDF Reference for...'

# splitting the text into smaller chunks
text_splitters = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=30)
chunks = text_splitters.split_documents(documents=docs)

print("Type of `chunks`: ", type(chunks))
print("Type of `chunks[0]`: ", type(chunks[0]))

# Create an OpenAI Embedding model, auto reads API key from the environment
embedding_model = OpenAIEmbeddings(
    model="text-embedding-3-large"
)

vector_store = QdrantVectorStore.from_documents(
    documents=chunks,
    embedding=embedding_model,
    url="http://localhost:6333",
    collection_name="rag_quickstart"
)

print("Indexing of documents done....")