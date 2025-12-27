import datetime

from fastapi import HTTPException, Request
from jose import ExpiredSignatureError, JWTError, jwt
from passlib.context import CryptContext

from backend.config import config
from backend.database import database, user_table

pwd_context = CryptContext(schemes=["bcrypt"])

SECRET_KEY = config.SECRET_KEY
ALGORITHM = config.ALGORITHM


async def get_users(email: str):
    query = user_table.select().where(user_table.c.email == email)

    result = await database.fetch_one(query)
    if result:
        return result


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password) -> str:
    return pwd_context.verify(plain_password, hashed_password)


async def authenticate_user(email: str, password: str):
    user_record = await get_users(email)

    if user_record is None:
        raise HTTPException(status_code=400, detail="No user found")
    if not verify_password(password, user_record.password):
        raise HTTPException(status_code=400, detail="Invalid email or password")
    return user_record


def create_rag_token(id: str, collection_name: str):
    expire = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=10)

    jwt_data = {
        "vector_db_directory": id,
        "collection_name": collection_name,
        "exp": expire,
    }
    encode_jwt = jwt.encode(jwt_data, key=SECRET_KEY, algorithm=ALGORITHM)
    return encode_jwt


def create_access_token(email: str, id: str):
    expire = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(
        minutes=30
    )

    jwt_data = {"sub": email, "id": id, "exp": expire}
    encode_jwt = jwt.encode(jwt_data, key=SECRET_KEY, algorithm=ALGORITHM)
    return encode_jwt


async def decode_access_token(request: Request):
    access_token = request.cookies.get("access_token")

    if not access_token:
        raise HTTPException(status_code=400, detail="Unauthorized Access")

    try:
        payload = jwt.decode(token=access_token, key=SECRET_KEY, algorithms=ALGORITHM)
    except ExpiredSignatureError as e:
        raise HTTPException(status_code=400, detail="JWT token expired") from e
    except JWTError as e:
        raise HTTPException(status_code=400, detail="Invalid token") from e

    email = payload.get("sub")

    if email is None:
        raise HTTPException(status_code=400, detail="Token is missing Subfield")
    
    user_record = await get_users(email)

    return user_record


def decode_rag_token(rag_token: str):
    if not rag_token:
        raise HTTPException(status_code=400, detail="No Token Found")

    try:
        payload = jwt.decode(token=rag_token, key=SECRET_KEY, algorithms=ALGORITHM)
    except ExpiredSignatureError as e:
        raise HTTPException(status_code=400, detail="JWT token expired") from e
    except JWTError as e:
        raise HTTPException(status_code=400, detail="Invalid token") from e

    vector_db_directory = payload.get("vector_db_directory")
    collection_name = payload.get("collection_name")

    if vector_db_directory is None or collection_name is None:
        raise HTTPException(status_code=400, detail="Token is missing subfield")

    return {
        "vector_db_directory": vector_db_directory,
        "collection_name": collection_name,
    }
