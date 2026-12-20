"""验证脚本模板 —— 写新实验时复制这个文件，改 5 处即可。

运行：python -m app.eval._template
复制后必改的 5 处（对应下面 ①~⑤ 的注释标记）：
  ① 文档头：实验名 / 运行命令 / 判定标准 / 前置条件
  ② 导入：换成你要测的被测函数（from app.xxx import yyy）
  ③ 构造与调用：准备可预测的输入，调用被测函数
  ④ 打印证据：先打印中间结果，失败时看得见值
  ⑤ 断言 + 判定行：一条判定对应一条 assert，末尾打印判定

三个设计点（写验证脚本时始终记住）：
  1. 输入要可预测——能唯一证明你要验的性质，别让输入"碰巧相同"造成假通过。
  2. 先打印后断言——assert 失败时，打印是唯一能告诉你"实际值是什么"的东西。
  3. 断言 = 判定标准的翻译——一条判定一条 assert，失败消息写具体原因。

两个变体：
  - 观察型（如 verify_difficulty）：现象无法用对错判断时，不写 assert，只打印证据。
  - 计算型（如 verify_limit）：要验的量读不出来（并发峰值/耗时），先算指标再断言。

底线：不靠肉眼、可重复、不联网、不烧 token、不带出公司数据。
"""

# ② 导入：模板用自包含示例，复制后换成你的被测函数
#    from app.ingest.chunker import split_text


# ---------- 以下仅是本模板的示例实现，复制后删掉 ----------
def split_text(text, chunk_size=512, overlap=50):
    """假装的被测函数：让模板能直接跑通，复制后删掉。"""
    if chunk_size <= overlap:
        raise ValueError("chunk_size 必须 > overlap")
    step = chunk_size - overlap
    out = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        out.append(text[start:end])
        if end == len(text):
            break
        start += step
    return out
# ---------------------------------------------------------


# ③ 构造与调用：用可预测、无重复的输入
text = "".join(chr(0x4E00 + i % 2000) for i in range(1500))
chunks = split_text(text, chunk_size=512, overlap=50)
print("实验N：一句话说清验证什么")
print(f"原文{len(text)}字，切出{len(chunks)}块，各块长度{[len(c) for c in chunks]}")

# ④ 打印证据：放在断言之前，失败时能看到实际值
for i, c in enumerate(chunks):
    print(f"  块{i}: 开头={c[:12]!r} 结尾={c[-12:]!r}")

# ⑤ 断言：一条判定一条 assert，失败消息写具体原因
assert len(chunks) >= 2, "至少应切出 2 块"
for i in range(len(chunks) - 1):
    n = min(50, len(chunks[i]), len(chunks[i + 1]))
    assert chunks[i][-n:] == chunks[i + 1][:n], f"第{i}、{i+1}块重叠区不一致"

# ⑤ 判定行：一眼看到结果
print("判定: 通过 - overlap 生效，相邻块共享边界上下文")
