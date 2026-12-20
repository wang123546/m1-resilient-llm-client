"""实验4：三大切分难点观察——表格被拦腰、跨页断裂、页眉污染。

运行：python -m app.eval.verify_difficulty
判定：这是观察实验，不 assert 对错，打印证据让你亲眼看到三种难点真实存在。
前置：先完成第1步生成 pdf_parser.py + chunker.py。
"""
from pathlib import Path

from app.ingest.chunker import chunk_pages
from app.ingest.pdf_parser import parse_pdf

pdf = Path(__file__).parent.parent.parent / "data" / "sample.pdf"
chunks = chunk_pages(parse_pdf(pdf), chunk_size=512, overlap=50)

print("实验4：三大切分难点观察（按证据判断，无对错）\n")

print("【难点1 表格】表格行 'chunk_size | 512 | 512' 是否完整落在同一块？")
hits = [c.chunk_id for c in chunks if "chunk_size | 512 | 512" in c.text]
print(f"  完整命中块: {hits if hits else '无 → 被切散了'}")
print("  观察：表格按行提取，固定长度切分不看语义，字段容易被切断。\n")

p1_tail = [c for c in chunks if c.page_no == 1 and "未完待续" in c.text]
p2_head = [c for c in chunks if c.page_no == 2 and "接上页" in c.text]
print("【难点2 跨页】同一段落被页边界拆开？")
print(f"  '未完待续' 在 p1 块: {[c.chunk_id for c in p1_tail]}")
print(f"  '接上页' 在 p2 块: {[c.chunk_id for c in p2_head]}")
print("  观察：两个半句分属不同页的块，任一单块语义都不完整。\n")

header_hits = [c.chunk_id for c in chunks if "公开样本" in c.text]
print("【难点3 页眉】页眉 '公开样本' 出现在几个块？")
print(f"  命中块: {header_hits}（共{len(header_hits)}块）")
print("  观察：页眉每页重复，被切进多个块，检索时会形成高频无意义命中。\n")

print("判定: 三大难点都观察到即通过（这是 W2 做 L1 语义切分的动机）")
