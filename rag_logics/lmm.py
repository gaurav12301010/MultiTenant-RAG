from dotenv import load_dotenv
from fastapi import HTTPException
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from backend.config import config

load_dotenv()

model = ChatGoogleGenerativeAI(model=config.LLM_MODEL)

prompt = PromptTemplate(
    template=(
        "You are a helpful assistant.\n"
        "Answer the question using the provided context.\n"
        'If the answer is not clearly present, say "I don\'t know".\n\n'
        "Question:\n{query}\n\n"
        "Context:\n{context}\n\n"
        "Answer:"
    ),
    input_variables=["query", "context"],
)

parser = StrOutputParser()


async def get_reply_on_query(query: str, context: str):
    chain = prompt | model | parser

    try:
        print("*" * 100)
        print("QUERY", query)
        print("CONTEXT", context)
        print("*" * 100)
        reply = chain.invoke({"query": query, "context": context})
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Model failed to give reply{e}")

    return reply
