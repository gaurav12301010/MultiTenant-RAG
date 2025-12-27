import asyncio

from fastapi import APIRouter, HTTPException

from backend.database import database, document_table
from backend.security import decode_rag_token
from models.query import QueryIn
from rag_logics.lmm import get_reply_on_query
from rag_logics.rag import vector_store

router = APIRouter()


async def increment_collection_clicks(
    doc_owner: int,
    collection_name: str,
):
    query = (
        document_table.update()
        .where(
            (document_table.c.doc_owner == doc_owner)
            & (document_table.c.collection_name == collection_name)
        )
        .values(clicks=document_table.c.clicks + 1)
    )
    await database.execute(query)


@router.post("/query")
async def get_query(query: QueryIn):
    vector_db_info = decode_rag_token(rag_token=query.token)

    db_query = document_table.select().where(
        (document_table.c.doc_owner == vector_db_info["vector_db_directory"])
        & (document_table.c.collection_name == vector_db_info["collection_name"])
    )

    docs_info = await database.fetch_one(db_query)

    if docs_info is None:
        raise HTTPException(status_code=400, detail="No relavent embedding db exists")

    vs = await vector_store(
        vector_db_info["vector_db_directory"], vector_db_info["collection_name"]
    )

    if vs is None:
        raise HTTPException(status_code=400, detail="No relavent embedding db exists")

    similar_chunks = vs.similarity_search(query=query.query, k=3)

    context = "\n\n".join(doc.page_content for doc in similar_chunks)

    if context is None:
        raise HTTPException(status_code=400, detail="No relavent embedding db exists")

    print("-" * 20)
    print(context)
    print("-" * 20)

    # pass to model and find reply
    try:
        reply = await asyncio.wait_for(
            get_reply_on_query(query=query.query, context=context), timeout=30
        )
    except asyncio.TimeoutError:
        raise HTTPException(status_code=500, detail="Model took too long to respond")

    await increment_collection_clicks(
        vector_db_info["vector_db_directory"], vector_db_info["collection_name"]
    )

    return {"query": query.query, "reply": reply}
