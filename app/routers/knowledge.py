# app/routers/knowledge.py
"""知识库问答路由：对外暴露 /knowledge/ask 接口。"""

from fastapi import APIRouter

from app.services.llm_client import LLMClient

# 路由实例：统一前缀 /knowledge，Swagger 分组标签 knowledge
router = APIRouter(prefix="/knowledge", tags=["knowledge"])

# ★ 模块级单例：整个进程共用一个 LLMClient（复用一个 httpx.AsyncClient 连接池）
#   不要放进函数里，否则每个请求都会新建连接池，既浪费资源又无法复用连接
client = LLMClient()


@router.get("/ask")
async def ask(q: str = "你好") -> dict[str, str]:
    """问答接口。

    Args:
        q: 用户问题，默认 "你好"（用于健康检查 / 快速验证）。

    Returns:
        {"answer": "<LLM 回答文本>"}
    """
    # 复用模块级 client，内部已做并发控制 + 网络错误重试
    answer = await client.call(q)
    return {"answer": answer}