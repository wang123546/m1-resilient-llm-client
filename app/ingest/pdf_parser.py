# app/ingest/pdf_parser.py
"""PDF 解析：逐页提取文本 + 页码/标题/来源元数据。

【待你下需求生成】核心逻辑故意留空——照 DAY2_任务卡.md 的话术，
先自己想清楚 3 个问题，再让 AI 生成，然后口述验收。
卡住可看 ../M1_Day2_实装参考/ingest/pdf_parser.py（但先自己试）。
"""
# TODO(你): 用 pypdf.PdfReader 逐页提取文本，返回一个带 text/page_no/title/source 的结构列表
# 提示1: 页码从 1 开始（enumerate 的 i + 1）
# 提示2: 标题的启发式——取该页第一行非空文本
# 提示3: 想清楚——为什么页码必须保留？（闭卷题②）

from __future__ import annotations          # 延迟求值类型注解，避免前向引用问题
from dataclasses import dataclass           # 用 dataclass 定义轻量数据结构
from pathlib import Path                    # 统一处理 str/Path 两种入参
from typing import List                     # 类型注解：返回 PageDoc 列表

from pypdf import PdfReader                 # 已安装的 PDF 解析库


@dataclass                                  # 自动生成 __init__/__repr__/__eq__
class PageDoc:                              # 一页 PDF 的结构化表示
    text: str                               # 该页提取出的纯文本（已 strip）
    page_no: int                            # 页码，从 1 开始（符合人类阅读习惯）
    title: str                              # 该页第一行非空文本，作为弱标题
    source: str                             # 来源标识（文件路径 / URL 等）


def _extract_title(text: str) -> str:       # 从页面文本中抽"第一行非空文本"
    for line in text.splitlines():          # 按行遍历，splitlines 比 split('\n') 更稳
        stripped = line.strip()             # 去掉首尾空白（含 \t、\r 等）
        if stripped:                        # 遇到第一个非空行
            return stripped                 # 立即返回，这就是 title
    return ""                               # 整页全空则返回空字符串（不抛错）


def parse_pdf(pdf_path: str | Path) -> List[PageDoc]:   # 主入口：解析整份 PDF
    path = Path(pdf_path)                   # 兼容 str 和 Path 两种入参
    source = str(path)                      # 作为 source 字段（如需绝对路径可改 path.resolve()）
    reader = PdfReader(source)              # 打开 PDF，得到页对象列表

    # 可选：加密 PDF 的保护。若想支持空密码加密文件，可在此解密；
    # 否则遇到加密 PDF 会抛异常，由调用方处理。
    # if reader.is_encrypted:
    #     reader.decrypt("")

    pages: List[PageDoc] = []               # 收集结果
    # enumerate 默认从 0 开始；传 start=1 让页码从 1 计。
    for page_no, page in enumerate(reader.pages, start=1):
        try:
            raw = page.extract_text()       # pypdf 逐页提取文本
        except Exception:                   # 某些损坏页会抛异常，单页失败不拖垮整份文档
            raw = ""                        # 失败时退化为空字符串
        text = (raw or "").strip()          # extract_text 可能返回 None，用 or "" 兜底
        title = _extract_title(text)        # 取该页第一行非空文本作为 title
        pages.append(
            PageDoc(
                text=text,                  # 页面文本
                page_no=page_no,            # 1-based 页码
                title=title,                # 弱标题
                source=source,              # 来源
            )
        )
    return pages                            # 返回逐页结果列表