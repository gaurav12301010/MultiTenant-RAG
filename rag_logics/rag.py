import os
from uuid import uuid4

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from backend.config import config

load_dotenv()

# ---------------- OFFLINE LOCK ----------------
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_DATASETS_OFFLINE"] = "1"

# ---------------- EMBEDDING MODEL ----------------
MODEL_PATH = config.EMBEDDING_MODEL_PATH
VECTOR_DB_BASE = "vector_db"
SNAPSHOT = os.path.join(MODEL_PATH, os.listdir(MODEL_PATH)[0])

embedding_model = HuggingFaceEmbeddings(
    model_name=SNAPSHOT,
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True, "batch_size": 8},
)


# ---------------- DOCUMENT CHUNKING ----------------
async def docs_to_chunks(file_path: str, user_id: str, file_name: str):
    loader = PyPDFLoader(file_path)
    docs = loader.load()

    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=10)

    chunks = splitter.split_documents(docs)

    for idx, chunk in enumerate(chunks):
        chunk.metadata.update(
            {
                "id": str(uuid4()),
                "chunk_index": idx,
                "file_name": file_name,
                "user": user_id,
            }
        )

    return chunks


# ---------------- VECTOR STORE ----------------
async def vector_store(user_id: str, collection_name: str):
    return Chroma(
        embedding_function=embedding_model,
        persist_directory=f"{VECTOR_DB_BASE}/{user_id}",
        collection_name=collection_name,
    )


# ---------------- EMBEDDING PIPELINE ----------------
async def create_embeddings(file_path: str, user_id: str, collection_name: str):
    chunks = await docs_to_chunks(file_path, user_id, collection_name)

    vs = await vector_store(user_id, collection_name)
    vs.add_documents(chunks)

    return vs


# Adjust this path to your actual vector DB base directory


async def delete_collection_vectors(user_id: int, collection_name: str):
    """
    Deletes a Chroma collection for a given user
    """
    persist_dir = f"{VECTOR_DB_BASE}/{user_id}"

    if not os.path.exists(persist_dir):
        return

    vs = Chroma(
        embedding_function=embedding_model,
        persist_directory=persist_dir,
        collection_name=collection_name,
    )

    vs.delete_collection()