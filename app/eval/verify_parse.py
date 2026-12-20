"""实验1：PDF 解析成功 + 页码/标题元数据保留。

运行：python -m app.eval.verify_parse
判定：3 页都解析出文本，标题非空，页码连续 1/2/3。
前置：先完成第1步生成 pdf_parser.py，并跑过 python -m make_sample_pdf。
"""
from pathlib import Path

from app.ingest.pdf_parser import parse_pdf

pdf = Path(__file__).parent.parent.parent / "data" / "sample.pdf"
pages = parse_pdf(pdf)

print("实验1：PDF 解析 + 元数据")
print(f"解析页数: {len(pages)}")
for p in pages:
    print(f"  第{p.page_no}页 | 标题={p.title!r} | 正文{len(p.text)}字")

assert len(pages) == 3, "页数不对"
assert [p.page_no for p in pages] == [1, 2, 3], "页码不连续"
assert all(p.title.strip() for p in pages), "有页面标题为空"
assert all(len(p.text) > 100 for p in pages), "有页面正文过短"
print("判定: 通过 - 解析与元数据保留正常")
