# M1 Day2 个人仓库任务卡（文档解析 + 切分 512/50）

> 这份卡是给你**亲手做**的。教练（AI）只搭了空骨架（`app/ingest/` 里的两个文件带 TODO）+ 样本 PDF 生成器，  
> `pdf_parser.py`、`chunker.py` 两个核心文件**故意留空**——由你下需求让 AI 生成。  
> 代码可以用 AI 写，但**下需求、读懂、跑实验、排障、闭卷**必须你自己过手。
>
> 参考手册：`../M1_Day2_详细执行手册.md`（模块 A/B 在 2.x/3.x 节）  
> 对照副本：`../M1_Day2_实装参考/`（卡住时偷偷看一眼可以，但先自己试）

---

## 第 0 步：环境准备（5min）

在 PowerShell（你自己的终端，不是隔离环境）：

```powershell
cd "D:\02.AIAgent\05.学习资料备份\M1_个人仓库"
python -m pip install -r requirements.txt
python -m make_sample_pdf
```

> 提醒：本机 PyMuPDF 被应用控制策略拦，已改用纯 Python 的 `pypdf` + `reportlab`。用 PowerShell 的 `python -m`，别用 Bash 的 python（双环境，包不通用）。

---

## 第 1 步：下需求生成代码（核心学习动作，60min）

### 你要做的：把下面的话术模板**改成你自己的话**，发给 qwen / deepseek / 任意 AI

话术模板（方括号里的要你自己填，填的过程就是理解）：

```
我在写一个 RAG 知识库服务，目录是 app/ingest/，已装 pypdf。请帮我写两个文件：

1) app/ingest/pdf_parser.py：用 pypdf.PdfReader 逐页提取 PDF 文本。
   定义一个 PageDoc 结构，含 text/page_no/title/source 四个字段。
   - 逐页遍历，页码从 1 开始（提示：enumerate 怎么让它从 1 计？）
   - title 取该页第一行非空文本
   【先回答我：为什么页码必须保留？只提取文本不行吗？】

2) app/ingest/chunker.py：把 PageDoc 列表切成小块。
   - split_text(text, chunk_size=512, overlap=50)：滑动窗口切分
   【先回答我：overlap=50 解决什么问题？步长该怎么算？】
   - chunk_pages(pages, ...)：逐页切，每个块带 chunk_id/page_no/title/source
   【先回答我：为什么每个块要带 page_no 和 title？】
   - 边界条件：chunk_size <= overlap 要报错，为什么？

   请逐行注释，并在最后说明每个设计选择的理由。
```

**关键**：不要原样复制。把方括号里的问题**先自己想一遍答案**再发给 AI——答不上来，先去手册 3.3（overlap）、3.4（元数据）找答案，找到后再下需求。这就是今天最值钱的 10 分钟。

### AI 给代码后，你要做的验收（口述，不是看）

对着生成的代码，合上手册，自己讲出来。**先口述，再展开参考答对照**——讲不出来才翻手册，别硬背。

- [ ] `step = chunk_size - overlap` 为什么是 overlap 的全部秘密？

<details>

<summary>参考答要点</summary>

步长 = 512 - 50 = 462，小于块长 512，所以相邻块会重叠 50 字符（块 A `[0:512]`、块 B `[462:974]`，共享 `[462:512]`）。若步长 = 512（无 overlap），块首尾相接、边界处答案被切断。见手册 3.3。

</details>

- [ ] 为什么页码/标题元数据必须随块保留？

<details>

<summary>参考答要点</summary>

三个用途：①溯源（答案定位到第几页/哪个标题，用户可验证，D4 带引用问答的地基）；②归因（bad case 判断是切分/检索/生成哪层错，W2 bad case 库前提）；③评测（主客观一致性、忠实度按块统计）。没元数据只能靠猜。见手册 3.4。

</details>

- [ ] 为什么 `chunk_size <= overlap` 要报错？

<details>

<summary>参考答要点</summary>

步长 = chunk_size - overlap，若 <= 0，`range(0, len, step<=0)` 会死循环或报 ValueError。加校验把隐蔽的死循环变成明确的报错。见手册 3.8。

</details>

- [ ] 为什么先固定长度切分，不用语义切分？

<details>

<summary>参考答要点</summary>

今天目标不是做最好的切分器，是让表格/跨页/页眉三大难点真实暴露、让 overlap 机制清晰可见。语义切分在 W2 L1 做——先看到问题再学解法。见手册 2.4/3.5。

</details>

讲不出来就去翻手册，**别硬背**——理解一个理由，胜过抄十行代码。

---

## 第 2 步：亲手跑 4 个验证实验（30min）

在个人仓库根目录（`python -m` 用 PowerShell）：

| # | 做什么                                    | 算过的标准                           | 没过查哪里                                   |
| - | -------------------------------------- | ------------------------------- | --------------------------------------- |
| 1 | `python -m app.eval.verify_parse`      | 3 页解析、标题非空、页码 1/2/3             | 解析器逐页遍历；页码是否 i+1                        |
| 2 | `python -m app.eval.verify_overlap`    | 相邻块重叠区字符串一致（50 字）               | 重叠区取上块 `[-50:]` = 下块 `[:50]`，不是 `[50:]` |
| 3 | `python -m app.eval.verify_metadata`   | 每块带 page_no/title/source，同页标题一致 | chunk_pages 是否把 page 元数据传下去             |
| 4 | `python -m app.eval.verify_difficulty` | 观察到表格拦腰/跨页断裂/页眉污染               | 这是观察实验，看打印证据                            |

> 实验 2 提醒：重叠区取法是易错点——是**块尾** 50 字，不是块头。用字符串比较，别肉眼数。

> 验证脚本也在 `../M1_Day2_实装参考/eval/` 有成品，卡住时可对照（但先自己写）。

---

## 第 3 步：commit + push（10min）

```powershell
git add .
git commit -m "feat: pdf parsing and 512/50 chunking with metadata"
git push
```

---

## 第 4 步：闭卷 3 题（15min，合上书说）

1. **为什么切分要带 overlap、保留页码元数据？**（两问都要答：overlap 防边界切断；元数据为溯源/归因/评测）
2. **chunk_size 太大/太小各有什么问题？**（太大混主题/噪声高；太小语义碎/答案散）
3. **overlap 越大越好吗？**（不是，冗余和成本上升，取小值跑分调）

分级：能闭卷说出 → 过关进 Day3；只能看着代码复述 → 回看手册 3.3/3.4；答不出 → 不进 Day3，明早重读模块 B。

---

## 收工清单

- [x] 两个核心文件自己下需求生成、能讲出每个设计理由
- [x] 4 个实验亲手跑过、现象对上
- [x] 一次 commit 已 push
- [x] EVAL_NOTES.md 记了白天切分难点观察（判断，不摘原文）
- [x] 闭卷 3 题过关
- [x] 没熬夜（卡住记 TODO）
