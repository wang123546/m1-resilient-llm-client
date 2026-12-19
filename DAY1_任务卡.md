# M1 Day1 个人仓库任务卡（深刻版）

> 这份卡是给你**亲手做**的。教练（AI）只搭了空骨架 + 接线层 `main.py`，  
> `config.py`、`llm_client.py`、`knowledge.py` 三个核心文件**故意留空**——由你下需求让 AI 生成。  
> 代码可以用 AI 写，但**下需求、读懂、跑实验、排障、闭卷**必须你自己过手。
>
> 参考手册：`../M1_Day1_详细执行手册.md`（模块 B 在 3.x 节）  
> 对照副本：`../M1_Day1_实装参考/`（卡住时偷偷看一眼可以，但先自己试）

---

## 第 0 步：环境准备（5min）

打开 **PowerShell**（你自己的终端，不是别人的隔离环境）：

```powershell
cd "D:\02.AIAgent\05.学习资料备份\M1_个人仓库"
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

然后**编辑 `.env`**：填一个你自己的 key，或先保留占位（实验 1/3/4 不需要真 key，只有实验 2 切厂商真调用才需要）。

> 提醒：`python` 要指向你装了依赖的那个解释器。用 `python -m uvicorn` 而不是裸 `uvicorn`，避免 PATH 坑。

---

## 第 1 步：下需求生成代码（核心学习动作，60min）

### 你要做的：把下面的话术模板**改成你自己的话**，发给 qwen / deepseek / 任意 AI

话术模板（方括号里的要你自己填，填的过程就是理解）：

```
我在写一个 FastAPI 知识库问答服务，目录结构是 app/{config,services,routers,db,eval}。
请帮我写两个文件：

1) app/config.py：用 pydantic-settings 的 BaseSettings 读根目录 .env，
   字段有 base_url / api_key / model 三个字符串。
   要求：.env 里有多余变量时不报错（提示：model_config 里有个参数专门管这个，请告诉我是哪个）。
   最后实例化一个全局 settings 对象。

2) app/services/llm_client.py：一个 LLMClient 类，
   - __init__ 里建【一个并且只有一个】httpx.AsyncClient（提示：为什么要复用、不能每次请求新建？请解释）
   - 用 asyncio.Semaphore 限制并发数，默认 5
   - call(prompt) 方法：POST 到 /chat/completions，用 settings.model 和 OpenAI 消息格式，
     按返回结构取出回答文本
   - 用 tenacity 装饰器加重试：最多 3 次、指数退避、【只对网络瞬时错误重试，
     400/401 这种请求错误不要重试】——请告诉我用哪个异常类能精准区分这两者
   - 请逐行注释，并在最后说明每个设计选择的理由
```

**关键**：不要原样复制。把方括号里的问题**先自己想一遍答案**再发给 AI——如果 `[为什么要复用 client]`、`[哪个异常类]` 你答不上来，先去手册 3.3 节找答案，找到后再下需求。这就是今天最值钱的 10 分钟。

### AI 给代码后，你要做的验收（口述，不是看）

对着生成的代码，合上手册，自己讲出来。**先口述，再展开下面的参考答要点对照**——讲不出来才翻手册 3.x 节，别硬背。

- [x] 为什么 `AsyncClient` 建在 `__init__` 而不是每次请求建？

<details>

<summary>参考答要点</summary>

全进程只建一个 → 连接池复用、复用 TCP 连接；若在 hot loop 里每次 `async with AsyncClient()`，每请求都新建连接池、握手、销毁，慢且 FD 暴涨。见手册 3.2。

</details>

- [x] `retry_if_exception_type` 里那个异常类为什么选它、不选 `HTTPStatusError`？

<details>

<summary>参考答要点</summary>

要只对**瞬时网络错误**重试，用 `httpx.TransportError`（超时/连接失败）；400/401 抛的是 `HTTPStatusError`，属请求错误，重试一万次也没用还烧钱。429/5xx 也是 `HTTPStatusError`，基础版不重试（进阶才按状态码覆盖）。见手册 3.3。

</details>

- [x] `async with self.sem` 为什么要包住整个请求，而不是包在别处？

<details>

<summary>参考答要点</summary>

Semaphore 限的是"在飞（in-flight）数"=并发度，即 `await post` 发出到响应回来这段占的并发名额（**不是配额**）。闸门要恰好覆盖这段：包小了（不含 await）钥匙瞬间还、限流形同虚设；放错层（重试挪进闸门内）并发上限仍成立，但退避等待白占钥匙、吞吐下降。本代码 `@retry` 在外、`sem` 在内，每次重试重新拿钥匙、退避不占——对的。**追问：重试算配额吗？** 对 Semaphore 算在飞但串行不叠加、不突破并发上限；对供应商 RPM/TPM 配额，每次重试都是真实请求、3 次烧 3 次配额，Semaphore 管不了，要靠限流器（token bucket）。见手册 3.4。

</details>

- [x] 换厂商要改几处？为什么？

<details>

<summary>参考答要点</summary>

只需改 `.env` 三行（base_url / api_key / model）。因为业务代码里 `base_url`、`api_key` 通过 settings 注入 client，`model` 用 `settings.model`，请求路径写统一的 `/chat/completions`——不写死任何厂商名，即"业务只认接口不认厂商"。见手册 3.5/3.6。

</details>

讲不出来就去翻手册，**别硬背**——理解一个理由，胜过抄十行代码。

### 再让 AI 生成路由

```
再帮我写 app/routers/knowledge.py：
- APIRouter(prefix="/knowledge", tags=["knowledge"])
- GET /ask 接口，参数 q 默认"你好"，调用上面那个 LLMClient 的 call(q)，返回 {"answer": ...}
- LLMClient 实例放在模块级，不要放函数里
```

然后把 `main.py` 里那两行注释取消（接上路由）。

---

## 第 2 步：亲手跑 4 个验证实验（30min）

启动：`python -m uvicorn app.main:app --reload`，浏览器开 `http://127.0.0.1:8000/docs`

| # | 做什么                                         | 算过的标准                                                           | 没过查哪里                                                                   |
| - | ------------------------------------------- | --------------------------------------------------------------- | ----------------------------------------------------------------------- |
| 1 | 看 `/docs`                                   | 出现 `/` 和 `/knowledge/ask`                                       | `main.py` 有没有 `include_router`；缺 `__init__.py` 会报 `ModuleNotFoundError` |
| 2 | `.env` 换 `model` 或厂商                        | 同一份代码跑通（填真 key 才能真调）                                            | `settings.model` 有没有写死厂商名                                               |
| 3 | `BASE_URL` 改成 `http://127.0.0.1:9`，调 `/ask` | 卡几秒后抛 `ConnectError`；**用打点数发起几次请求=3 来判断重试**（别数秒、别找 Retrying 日志） | 装饰器参数；tenacity 9.x 等的是 2s/4s 不是 1s/2s                                   |
| 4 | 并发发 10 个请求                                  | 同时最多 5 个在飞（临时给 call 加 `print` 看 enter/leave）                    | `async with self.sem` 有没有包住 post；实例是不是同一个                               |

> 实验 3 提醒：不要用"写错 api_key"验重试——401 是 `HTTPStatusError`，本就不重试。

---

## 第 3 步：两次 commit + push（10min）

```powershell
git add .
git commit -m "feat: layered skeleton with root route"
# 上面第一次 commit 应在第1步建好空骨架时就做——如果已过，这里做第二次即可
git add .
git commit -m "feat: resilient llm client (retries, rate limit, switchable model)"
git remote add origin <你的GitHub仓库地址>
git push -u origin main
```

> 没有 GitHub 仓库？先在 GitHub 网页建一个空仓库（不要勾 README/.gitignore，本地已有），拿到地址再 push。

---

## 第 4 步：闭卷 3 题（15min，合上书说）

1. **为什么 LLM 调用要限流和重试？**（重试管偶发失败、限流管可控压力，两者缺一不可——展开说）
2. **Semaphore 和 worker 数是一回事吗？**（不是，前者是并发闸门、后者是执行器数量）
3. **为什么配置不写在 main.py 里？**（密钥不进库、切环境不改代码、集中管理）

分级：能闭卷说出 → 过关进 Day2；只能看着代码复述 → 回看 httpx 文档单 client Warning 段；答不出 → 不进 Day2，明早重读手册 3.3/3.4。

---

## 收工清单

- [x] 三个核心文件自己下需求生成、能讲出每个设计理由
- [x] 4 个实验亲手跑过、现象对上（2026-12-19 全部跑通）
- [x] commit 已 push（2026-12-19，18 objects；`main` → `origin/main`，已建立 upstream 跟踪）  
  仓库：https://github.com/wang123546/m1-resilient-llm-client.git（分支 `main`）  
  注意：`.env` 已被 `.gitignore` 排除，密钥没有进仓库；只推了 `.env.example` 占位模板。
- [x] EVAL_NOTES.md 记了白天 3 问（2026-12-19 已从参考副本复制到个人仓库，内容基于公开源码、合规）
- [x] 闭卷 3 题过关（2026-12-19 3/3 过，题1补"指数退避+两者关系"、题3补"多环境+集中管理"即满分）
- [x] 没熬夜（卡住记 TODO）
