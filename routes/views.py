from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from backend.database import database, document_table
from backend.security import decode_access_token

templates = Jinja2Templates(directory="templates")

router = APIRouter()


async def get_user_documents(user_id: int):
    query = (
        document_table.select()
        .where(document_table.c.doc_owner == user_id)
        .order_by(document_table.c.created_at.desc())
    )
    return await database.fetch_all(query)


@router.get("/", response_class=HTMLResponse)
async def home_page(request: Request):
    return templates.TemplateResponse("home.html", {"request": request})


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


@router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})


@router.get("/dashboard")
async def dashboard(request: Request):
    try:
        user = await decode_access_token(
            request=request
        )  # from auth middleware / dependency
    except Exception:
        return RedirectResponse("/login", status_code=302)

    try:
        documents = await get_user_documents(user["id"])
    except Exception as e:
        return templates.TemplateResponse(
            "login.html", {"request": request, "error": e}
        )

    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "documents": documents,
            "user": user,
        },
    )


@router.get("/documents/add-document")
async def get_document_form(request: Request):
    try:
        user = await decode_access_token(
            request=request
        )  # from auth middleware / dependency
    except Exception:
        return RedirectResponse("/login", status_code=302)

    return templates.TemplateResponse(
        "add-documents.html", {"request": request, "user": user}
    )
