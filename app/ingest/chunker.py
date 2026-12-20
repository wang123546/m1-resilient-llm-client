# app/ingest/chunker.py
"""切分：512 字符块、50 字符重叠、块级元数据跟随。

【待你下需求生成】核心逻辑故意留空——照 DAY2_任务卡.md 的话术，
先自己想清楚为什么 overlap=50、为什么块要带页码，再让 AI 生成。
卡住可看 ../M1_Day2_实装参考/ingest/chunker.py（但先自己试）。
"""
# TODO(你): 实现 split_text(text, chunk_size=512, overlap=50) 和 chunk_pages(pages, ...)
# 提示1: 关键一行是 step = chunk_size - overlap，想清楚它为什么是 overlap 的全部秘密
# 提示2: 边界条件是 chunk_size <= overlap 要报错，否则死循环
# 提示3: 每个块要带 page_no/title/source——想清楚为什么（闭卷题①②）
from __future__ import annotations          # 延迟注解
from dataclasses import dataclass           # 用 dataclass 定义 Chunk
from typing import List                     # 类型注解

from app.ingest.pdf_parser import PageDoc   # 复用上一步的 PageDoc


@dataclass                                  # 一个切分后的知识块
class Chunk:
    chunk_id: str                           # 全局唯一 ID，方便向量库 upsert/溯源
    text: str                               # 块文本
    page_no: int                            # 所属页码
    title: str                              # 所属页弱标题
    source: str                             # 所属来源


def _validate_window(chunk_size: int, overlap: int) -> None:
    # 窗口大小必须为正数，否则切片没有意义
    if chunk_size <= 0:
        raise ValueError(f"chunk_size 必须 > 0，当前为 {chunk_size}")
    # overlap 不能为负，负重叠相当于跳读，会丢内容
    if overlap < 0:
        raise ValueError(f"overlap 必须 >= 0，当前为 {overlap}")
    # 关键约束：overlap 必须严格小于 chunk_size
    # 因为步长 step = chunk_size - overlap：
    #   overlap == chunk_size → step == 0 → while 循环原地打转 → 死循环
    #   overlap >  chunk_size → step < 0  → start 递减 → 死循环且块越切越靠前
    # 所以这里必须报错，把非法参数挡在入口。
    if chunk_size <= overlap:
        raise ValueError(
            f"chunk_size({chunk_size}) 必须大于 overlap({overlap})，"
            f"否则步长 <= 0 会导致死循环"
        )


def split_text(text: str, chunk_size: int = 512, overlap: int = 50) -> List[str]:
    _validate_window(chunk_size, overlap)   # 先校验参数合法性
    if not text:                            # 空文本直接返回空列表
        return []

    step = chunk_size - overlap             # 每次窗口前进的步长
    n = len(text)                           # 总长度
    chunks: List[str] = []                  # 结果
    start = 0                               # 窗口左边界
    while start < n:                        # 只要左边界还没到末尾就继续
        end = min(start + chunk_size, n)    # 窗口右边界，末尾处截断
        chunks.append(text[start:end])      # 切出当前块
        if end == n:                        # 已经切到末尾，避免多切一次
            break
        start += step                       # 窗口右移 step（step > 0 由校验保证）
    return chunks                           # 返回切分后的字符串列表


def chunk_pages(
    pages: List[PageDoc],
    chunk_size: int = 512,
    overlap: int = 50,
) -> List[Chunk]:
    _validate_window(chunk_size, overlap)   # pages 为空时 split_text 不会被调用，
                                            # 这里提前校验，避免参数错误被静默忽略
    result: List[Chunk] = []                # 收集所有块
    for page in pages:                      # 逐页处理
        pieces = split_text(page.text, chunk_size, overlap)   # 对该页文本滑窗切分
        for idx, piece in enumerate(pieces):                  # 枚举该页内的块序号
            # chunk_id 由 source + 页码 + 页内序号组成，保证全局唯一
            chunk_id = f"{page.source}#p{page.page_no}#c{idx}"
            result.append(
                Chunk(
                    chunk_id=chunk_id,          # 唯一 ID
                    text=piece,                 # 块文本
                    page_no=page.page_no,       # 页内块共享同一页的元数据
                    title=page.title,           # 冗余存 title，方便检索时直接展示
                    source=page.source,         # 冗余存 source，方便过滤/溯源
                )
            )
    return result                           # 返回所有 Chunk
