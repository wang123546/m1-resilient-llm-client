"""生成公开样本 PDF（自己造的数据，零合规风险，可复现）。

运行：python -m make_sample_pdf
产出：data/sample.pdf —— 3 页，含标题、正文、表格、跨页段落、页眉，
专门用来演示 D2 的三大切分难点（表格 / 页眉 / 跨页）。

说明：计划原本指定 PyMuPDF，但本机应用控制策略拦截其原生 DLL，
改用纯 Python 的 reportlab 生成（解析侧用 pypdf），原理完全一致。
"""
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfgen import canvas

OUT = Path(__file__).parent / "data" / "sample.pdf"

# 注册 reportlab 内置 CJK 字体（UnicodeCIDFont 不需要外部字体文件）
pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
FONT = "STSong-Light"

PAGES = [
    {
        "title": "RAG 系统设计与实现",
        "header": "知识库测试文档 · 公开样本 · 第 1 页",
        "body": [
            "本章介绍检索增强生成（RAG）系统的整体架构。RAG 把大语言模型的生成能力"
            "与外部知识库的检索能力结合起来，让模型在回答时能够引用真实文档，从而减少"
            "幻觉并提升答案的可验证性。一个完整的 RAG 系统通常包含文档解析、切分、向量化、"
            "检索、重排和生成六个环节，每个环节都会对最终答案质量产生影响。",
            "下表列出服务器与客户端的关键配置参数。注意表格在 PDF 中通常按行提取，"
            "切分时容易被拦腰截断，这是文档解析阶段最常见的难点之一。",
            "参数 | 服务端 | 客户端 | 说明",
            "chunk_size | 512 | 512 | 单个文本块的最大字符数",
            "overlap | 50 | 50 | 相邻文本块的重叠字符数",
            "top_k | 5 | 5 | 检索返回的最大块数",
            "embedding_model | BGE-M3 | BGE-M3 | 向量化模型名称",
            "跨页段落开始：在真实知识库中，一个完整的语义段落经常跨越页面边界。"
            "上一页末尾与下一页开头本应连成一句，但按页解析后再切分，往往会在页边界处断开，"
            "导致检索时任一单块都不包含完整语义。这正是保留页码元数据并谨慎处理 overlap 的原因。（未完待续）",
        ],
    },
    {
        "title": "文档切分策略",
        "header": "知识库测试文档 · 公开样本 · 第 2 页",
        "body": [
            "接上页：……这正是保留页码元数据并谨慎处理 overlap 的原因。工程上常见的做法是"
            "先按页解析，再在切分阶段允许跨页合并，或者至少在块元数据里记录来源页码，"
            "让检索结果能够溯源到原始文档位置。",
            "切分的核心矛盾是粒度。块太大，单块包含多个主题，检索时噪声高、embedding 被稀释，"
            "而且容易超出模型的上下文窗口；块太小，单个块语义不完整，答案被拆散在多个块里，"
            "召回时要么漏掉关键块，要么拼接后仍然缺失上下文。512 字符配 50 字符重叠是中小文档"
            "的一个经验起点，不是放之四海皆准的定值。",
            "重叠（overlap）的作用是让相邻两个块共享一小段文本。如果答案恰好落在块的边界附近，"
            "没有重叠时它可能被拦腰切断，两个块各自只剩半句，检索都命中不了；有了重叠，"
            "至少有一个块包含完整答案。代价是块数变多、有冗余，向量库占用和检索耗时都会上升。",
            "页眉和页脚是另一类噪声。它们每页重复出现，内容相同，如果不处理，会被切进多个块，"
            "在检索时形成高频无意义命中，污染向量空间。工业级解析器通常会先识别并剔除页眉页脚，"
            "本样本保留页眉，是为了让你在实验里亲眼看到它如何被切进块中。",
        ],
    },
    {
        "title": "评测与验收",
        "header": "知识库测试文档 · 公开样本 · 第 3 页",
        "body": [
            "切分质量无法用一个数字直接评判，通常通过下游任务间接衡量。常用的观察指标包括："
            "检索命中率（正确文档是否被召回）、答案忠实度（生成答案是否忠于检索到的原文）、"
            "以及人工抽查块的可读性（一个块是否表达完整意思）。",
            "元数据是评测的抓手。每个块至少应保留来源文件名、页码和标题，这样当某个答案出错时，"
            "你能立刻定位到它来自哪一页、哪个标题下，进而判断是切分切坏了、检索选错了，"
            "还是模型生成时编造了。没有元数据的 RAG 系统，bad case 只能靠猜。",
            "本样本由程序生成，内容均为公开教学示例，不含任何公司数据。你可以放心用它做实验、"
            "截图和记录；真实工作中请把同样的解析与切分方法应用到公开可下载的真实 PDF 上，"
            "但不要把公司内部文档带出或提交到个人仓库。",
        ],
    },
]


def wrap_cjk(text: str, width: int) -> list[str]:
    """按字符数粗折行（中文近似等宽），够教学用。"""
    lines, buf = [], ""
    for ch in text:
        buf += ch
        if len(buf) >= width:
            lines.append(buf)
            buf = ""
    if buf:
        lines.append(buf)
    return lines


def build() -> Path:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(OUT), pagesize=A4)
    page_w, page_h = A4
    for data in PAGES:
        # 先画标题（y 最高）——pypdf 提取时排在最前，便于"取第一行当标题"
        c.setFont(FONT, 18)
        c.drawString(40, page_h - 60, data["title"])
        # 再画正文
        c.setFont(FONT, 10.5)
        y = page_h - 95
        for para in data["body"]:
            for line in wrap_cjk(para, 46):
                c.drawString(40, y, line)
                y -= 16
            y -= 8
        # 最后画页眉（y 最低）——提取时排在最后，演示页眉作为噪声混进末尾
        c.setFont(FONT, 9)
        c.drawString(40, 25, data["header"])
        c.showPage()
    c.save()
    return OUT


if __name__ == "__main__":
    path = build()
    print(f"已生成样本 PDF: {path}")
    print(f"页数: {len(PAGES)}")
