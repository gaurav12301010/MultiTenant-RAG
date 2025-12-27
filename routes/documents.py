import tempfile

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from backend.database import database, document_table
from backend.security import create_rag_token, decode_access_token
from models.documents import DocumntsIn
from rag_logics.rag import create_embeddings, delete_collection_vectors

router = APIRouter()
templates = Jinja2Templates(directory="templates")


async def create_document_record(
    doc_owner: int,
    collection_name: str,
):
    query = document_table.insert().values(
        doc_owner=doc_owner,
        collection_name=collection_name,
        clicks=0,
    )
    await database.execute(query)


@router.post("/documents/upload")
async def upload_documents(
    request: Request,
    document: DocumntsIn = Depends(DocumntsIn.as_form),
    file: UploadFile = File(...),
):
    try:
        user = await decode_access_token(request=request)
    except Exception:
        return RedirectResponse("/login", status_code=302)

    user_id = user["id"]

    query = document_table.select().where(
        (document_table.c.collection_name == document.collection_name)
        & (document_table.c.doc_owner == user_id)
    )
    if await database.fetch_one(query):
        return templates.TemplateResponse(
            "add-documents.html",
            {"request": request, "error": "Choose different collection name"},
        )

    with tempfile.NamedTemporaryFile(delete=False) as tmp:
        while chunk := await file.read(1024):
            tmp.write(chunk)
        temp_file_path = tmp.name

    await create_embeddings(
        file_path=temp_file_path,
        user_id=user_id,
        collection_name=document.collection_name,
    )

    rag_token = create_rag_token(user_id, document.collection_name)

    await create_document_record(
        doc_owner=user_id,
        collection_name=document.collection_name,
    )

    # 👇 show token page
    return templates.TemplateResponse(
        "show-token.html",
        {"request": request, "token": rag_token, "user": user},
    )


@router.post("/documents/delete/{collection_name}")
async def delete_document(
    request: Request,
    collection_name: str,
):
    try:
        user = await decode_access_token(request=request)
    except Exception:
        return RedirectResponse("/login", status_code=302)

    user_id = user["id"]

    # Check ownership
    query = document_table.select().where(
        (document_table.c.collection_name == collection_name)
        & (document_table.c.doc_owner == user_id)
    )
    document = await database.fetch_one(query)

    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    # 1️⃣ Delete from vector DB
    await delete_collection_vectors(
        user_id=user_id,
        collection_name=collection_name,
    )

    # 2️⃣ Delete from SQL DB
    delete_query = document_table.delete().where(
        (document_table.c.collection_name == collection_name)
        & (document_table.c.doc_owner == user_id)
    )
    await database.execute(delete_query)

    return RedirectResponse("/dashboard", status_code=302)
