


"""实验2：overlap 机制验证——相邻块共享 overlap 字符。

运行：python -m app.eval.verify_overlap
判定：相邻块的重叠区字符串一致（重叠 50 字），不靠肉眼。
前置：先完成第1步生成 chunker.py。
"""
from app.ingest.chunker import split_text

CHUNK, OVERLAP = 512, 50
# 用足够长、无重复的可预测文本，避免"碰巧相同"的误判
text = "".join(chr(0x4E00 + (i % 2000)) for i in range(1500))

chunks = split_text(text, CHUNK, OVERLAP)
print("实验2：overlap 重叠验证")
print(f"原文{len(text)}字，chunk={CHUNK}, overlap={OVERLAP}，切出{len(chunks)}块")
print(f"各块长度: {[len(c) for c in chunks]}")

assert len(chunks) >= 2, "至少应切出 2 块"
for i in range(len(chunks) - 1):
    # 重叠区 = 上一块的最后 OVERLAP 字符 = 下一块的最前 OVERLAP 字符
    n = min(OVERLAP, len(chunks[i]), len(chunks[i + 1]))
    expected_overlap = chunks[i][-n:]
    actual_next_head = chunks[i + 1][:n]
    assert expected_overlap == actual_next_head, f"第{i}、{i+1}块重叠区不一致"

print(f"相邻块重叠区一致（重叠{OVERLAP}字）")
print("判定: 通过 - overlap 生效，相邻块共享边界上下文")



