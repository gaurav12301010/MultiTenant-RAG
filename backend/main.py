from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from backend.database import database
from routes.documents import router as documnet_routes
from routes.query import router as query_routes
from routes.users import router as user_routes
from routes.views import router as views_routes


@asynccontextmanager
async def lifespan(app: FastAPI):
    await database.connect()
    yield
    await database.disconnect()


app = FastAPI()
# app = FastAPI(lifespan=lifespan)

app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")


app.include_router(user_routes)
app.include_router(documnet_routes)
app.include_router(query_routes)
app.include_router(views_routes)
