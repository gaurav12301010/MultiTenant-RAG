from fastapi import APIRouter, Form, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from backend.database import database, user_table
from backend.security import (
    authenticate_user,
    create_access_token,
    get_password_hash,
    get_users,
)
from models.users import UserIn

templates = Jinja2Templates(directory="templates")

router = APIRouter()


# @router.get("/")
# async def get_home_page():
#     return {"detail": "Welcome to the Multi Tenant RAG system"}


@router.post("/api/register")
async def register_user(user: UserIn):
    user_record = await get_users(email=user.email)

    if user_record is not None:
        raise HTTPException(status_code=400, detail="User already exists")

    hash_password = get_password_hash(password=user.password)
    query = user_table.insert().values(email=user.email, password=hash_password)
    await database.execute(query)
    return {"detail": "User registered"}


@router.post("/register")
async def register_user_form(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
):
    try:
        user_record = await get_users(email=email)

        if user_record:
            return templates.TemplateResponse(
                "register.html",
                {"request": request, "error": "User already exists"},
                status_code=400,
            )

        hashed_password = get_password_hash(password=password)

        query = user_table.insert().values(name= name, email=email, password=hashed_password)
        await database.execute(query)

        return templates.TemplateResponse(
            "login.html",
            {"request": request, "success": "Registration successful. Please log in."},
        )

    except Exception as e:
        return templates.TemplateResponse(
            "register.html",
            {"request": request, "error": f"Something went wrong. Please try again: {e}"},
            status_code=500,
        )


@router.post("/api/login")
async def login_user(user: UserIn, response: Response):
    user = await authenticate_user(user.email, password=user.password)

    access_token = create_access_token(user.email, user.id)

    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,  # 🔒 JS cannot access it
        secure=False,  # ✅ set True in production (HTTPS)
        samesite="lax",  # prevents CSRF in most cases
        max_age=60 * 60 * 24,  # 1 day
    )
    return {"detail": "Logged in successfully"}


@router.post("/login")
async def login_form(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
):
    try:
        user = await authenticate_user(email=email, password=password)

        if not user:
            return templates.TemplateResponse(
                "login.html",
                {"request": request, "error": "Invalid email or password"},
                status_code=401,
            )
    except Exception as e:
        return templates.TemplateResponse(
            "login.html",
            {"request": request, "error": e},
            status_code=500,
        )

    access_token = create_access_token(user.email, user.id)

    response = RedirectResponse(url="/dashboard", status_code=302)

    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=False,  # True in production (HTTPS)
        samesite="lax",
        max_age=60 * 60 * 24,
        path="/",  # 👈 important
    )

    return response


@router.get("/logout")
async def logout(request: Request, response: Response):
    response = RedirectResponse(url="/login", status_code=302)

    response.delete_cookie(
        key="access_token",
        httponly=True,
        samesite="lax",
    )

    return response
