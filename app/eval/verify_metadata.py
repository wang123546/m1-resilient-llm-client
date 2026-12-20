"""实验3：块级元数据跟随——每个块都能溯源到页码/标题/来源。

运行：python -m app.eval.verify_metadata
判定：所有块带 page_no/title/source，且同一页的块标题一致。
前置：先完成第1步生成 pdf_parser.py + chunker.py。
"""
from pathlib import Path

from app.ingest.chunker import chunk_pages
from app.ingest.pdf_parser import parse_pdf

pdf = Path(__file__).parent.parent.parent / "data" / "sample.pdf"
chunks = chunk_pages(parse_pdf(pdf), chunk_size=512, overlap=50)

print("实验3：块级元数据溯源")
print(f"共 {len(chunks)} 块")
for c in chunks:
    print(f"  {c}")

assert all(c.page_no in (1, 2, 3) for c in chunks), "有块页码异常"
assert all(c.title.strip() for c in chunks), "有块标题为空"
assert all(Path(c.source).name == "sample.pdf" for c in chunks), "有块来源文件名不对（兼容完整路径）"
by_page = {}
for c in chunks:
    by_page.setdefault(c.page_no, set()).add(c.title)
assert all(len(titles) == 1 for titles in by_page.values()), "同一页的块标题不一致"

print("判定: 通过 - 每个块都能溯源到 页码/标题/来源")
