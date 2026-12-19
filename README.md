# m1-resilient-llm-client

> 一个「能扛事」的 LLM 客户端：把裸调 API 变成**可重试、可限流、可换厂商**的生产级组件。
> FastAPI + httpx + tenacity，M1 Day1 亲手实装。

## 为什么做这个项目

看过一个入门级 RAG 服务的 LLM 调用后，发现三个真实问题：

| 问题 | 裸调的表现 | 本项目的解法 |
| --- | --- | --- |
| 偶发超时 | 一次超时 = 一次失败问答，用户看到 500 | 指数退避重试，只对**网络瞬时错误**重试 |
| 供应商限流 | 429 来了被动挨打，请求直接丢 | Semaphore 把并发压在配额内，让 429 尽量不发生 |
| 换模型厂商 | 改 import、改实例化、改参数，动 2–3 处代码 | 配置收敛到 `.env` 三行，业务代码一个字不改 |

一句话：**限流防发生，重试救偶发，配置解耦合**。三者是三件事，缺一不可。

## 特性

- **连接池复用**：进程内只建一个 `httpx.AsyncClient`，不在 hot loop 里反复握手
- **并发闸门**：`asyncio.Semaphore` 默认 5，控制同时在飞的请求数
- **精准重试**：`httpx.TimeoutException` / `NetworkError` / `RemoteProtocolError` / `asyncio.TimeoutError` 才重试；`HTTPStatusError`（400/401/429）不重试，避免烧配额
- **指数退避**：最多 3 次，`wait_exponential(multiplier=1, min=1, max=10)`，`reraise=True` 保留原始异常
- **厂商无关**：`base_url` / `api_key` / `model` 全部由 `pydantic-settings` 从 `.env` 注入，请求路径统一 `/chat/completions`
- **资源收尾**：提供 `aclose()` 与 `async with` 上下文管理

## 目录结构

```
.
├── app/
│   ├── main.py                   # FastAPI 入口，挂根路由 + knowledge 路由
│   ├── config.py                 # Settings：读根目录 .env，extra="ignore"
│   ├── routers/knowledge.py      # GET /knowledge/ask?q=...
│   ├── services/llm_client.py    # ★ 核心：重试 + 限流 + 可切模型
│   └── eval/verify_limit.py      # 实验 4：并发闸门峰值验证（不联网）
├── EVAL_NOTES.md                 # 白天 3 问判断（只写判断，不摘代码、不带公司数据）
├── DAY1_任务卡.md                # 下需求话术 + 口述验收 + 4 实验 + 闭卷题
├── .env.example                  # 配置模板（占位符，无真实密钥）
└── requirements.txt
```

## 快速开始

```bash
python -m pip install -r requirements.txt
cp .env.example .env        # Windows: Copy-Item .env.example .env
# 编辑 .env：填 base_url / api_key / model（三行即可换厂商）
python -m uvicorn app.main:app --reload
```

打开 `http://127.0.0.1:8000/docs`，尝试 `GET /knowledge/ask?q=你好`。

> 用 `python -m uvicorn` 而不是裸 `uvicorn`，避开 PATH 指向不同解释器的问题。

## 四个验证实验

| # | 验证点 | 判定标准 |
| --- | --- | --- |
| 1 | `/docs` 出现 `/` 与 `/knowledge/ask` | `main.py` 已 `include_router` |
| 2 | 改 `.env` 里的 `model`/厂商 | 同一份代码跑通 |
| 3 | `BASE_URL=http://127.0.0.1:9` 调 `/ask` | 打点数请求次数 = 3（等待 1s/2s，别数秒） |
| 4 | `python -m app.eval.verify_limit` | 同时在飞峰值 = 5（预期并发上限） |

实验 4 用 `sleep` 模拟耗时请求，不联网、不烧 token。

## 设计决策 Q&A

**Q1：为什么只建一个 `AsyncClient`？**
连接池复用、TCP 握手只做一次。每次请求 `async with AsyncClient()` 会让 FD 暴涨、延迟上升。

**Q2：为什么选 `httpx.TransportError` 家族而不选 `HTTPStatusError`？**
前者是超时/连接失败等瞬时故障，重试有意义；后者是 400/401/429 这类请求错误，重试一万次也没用还烧钱。

**Q3：Semaphore 和 worker 数是一回事吗？**
不是。前者是**并发闸门**（同时在飞数），后者是执行器数量。闸门管的是"在飞"，配额（RPM/TPM）管的是"总量"——每次重试都是真实请求、都烧配额，Semaphore 管不了，要靠 token bucket 限流器。

**Q4：为什么配置不写在 `main.py` 里？**
密钥不进代码库、切环境不改代码、集中管理（一处定义全局注入）。

**Q5：重试和闸门的位置关系？**
`@retry` 在外、`sem` 在内：`call()` 带重试装饰器，每次重试调用 `_post()` 时重新拿闸门钥匙；退避等待发生在两次拿钥匙之间，**不占并发名额**。另一种排法（`sem` 在外、重试在内）并发上限也成立，但退避白占钥匙、吞吐下降。取舍点在"退避不占坑" vs "实现简单"。

**Q6：`timeout=60s` 和 `wait_exponential(max=10s)` 什么区别？**
两个独立计时器，管的是不同阶段：

- **60s（单次请求超时）**：`httpx` 的单个请求从发出到拿到响应的最长等待。超时抛 `TimeoutException` → 属于可重试异常 → 触发重试。
- **10s（退避等待上限）**：两次重试之间"歇多久"的上限，等待序列 1s、2s、4s...（指数 = `attempt_number-1`，`multiplier=1`，封顶 10s）。**不是请求本身耗时**，是失败后主动等待的时间。3 次尝试只有 2 次等待，所以等待是 1s + 2s。

联系：一次 `call()` 的最坏耗时 ≈ 3×60s（三次请求各自超时）+ 2×退避（1s+2s）≈ 183s。前者决定"单次失败得多快"，后者决定"失败后多久再试"；两者相加叠加，才构成用户感知的总延迟。别把 10s 当成请求超时，也别以为 60s 是总预算。

## 合规说明

`EVAL_NOTES.md` 只记录对公开项目的**判断与结论**，不摘代码、不截图、不带出任何公司数据。双载体（个人学习 / 公司工作）严格隔离。

## 下一步

Day2：补 RAG 分层与 golden set，把这个客户端接到真实知识库查询链路上。
