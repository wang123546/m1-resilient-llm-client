from fastapi import FastAPI

app = FastAPI(title="M1 Day1 - resilient LLM client")


@app.get("/")
async def root():
    return {"status": "ok"}


# TODO(你): 生成 knowledge.py 后，取消下面两行的注释，把路由接进来
from .routers import knowledge
app.include_router(knowledge.router)
