"""实验4：限流闸门验证（个人仓库版）。

用 sleep 模拟耗时请求，不联网、不烧 token，直接观察 Semaphore 闸门。
运行： python -m app.eval.verify_limit

注意：这里用的是你自己生成的 llm_client.py 里的属性名 _semaphore
（参考副本里叫 sem，别照抄）——属性名是你自己定的，脚本必须跟着你的代码走。
"""
import asyncio
import time

from app.services.llm_client import LLMClient

MAX = 5
N = 10


async def fake_call(client: LLMClient, i: int):
    """模拟一次耗时请求：进闸门 -> sleep -> 出闸门，带时间戳打印。"""
    t0 = time.monotonic()
    async with client._semaphore:        # 和真实 call 里同一把闸门
        entered = time.monotonic()
        print(f"[{entered-t0:5.2f}s] 请求{i:2d} 进入闸门")
        await asyncio.sleep(1.0)          # 模拟 LLM 响应耗时
        left = time.monotonic()
        print(f"[{left-t0:5.2f}s] 请求{i:2d} 离开闸门")
        return entered, left


async def main():
    client = LLMClient(max_concurrency=MAX)
    print(f"并发上限 = {MAX}，发 {N} 个请求；任意时刻进入未离开的应 <= {MAX}\n")
    spans = await asyncio.gather(*(fake_call(client, i) for i in range(N)))

    # 扫描所有时间点，算同时在飞的最大数量
    events = []
    for s, e in spans:
        events.append((s, 1))    # 进入 +1
        events.append((e, -1))   # 离开 -1
    events.sort()
    cur = peak = 0
    for _, delta in events:
        cur += delta
        peak = max(peak, cur)

    print(f"\n同时在飞峰值 = {peak}（预期 = {MAX}）")
    print("判定: " + ("通过 - Semaphore 生效" if peak <= MAX else "失败 - Semaphore 没生效"))
    await client.aclose()


if __name__ == "__main__":
    asyncio.run(main())
