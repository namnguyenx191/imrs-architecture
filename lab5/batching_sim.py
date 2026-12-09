#!/usr/bin/env python3
"""Lab 5 - Mo rong tuy chon: mo phong Dynamic Batching bang asyncio.

Chi dung thu vien chuan. So sanh do tre trung binh khi thay doi BATCH_SIZE va
MAX_WAIT_TIME, de doi chieu voi bang tinh capacity-estimation.xlsx.

Gia dinh (giong de bai):
  - 100 bac si, moi nguoi 1 cau hoi / 30 giay  -> tai den 100/30 = 3,33 req/s
  - Thoi gian GPU xu ly mot lo: 1 yeu cau 0,4 s; 4 yeu cau 0,6 s; 8 yeu cau 0,9 s
  - Lo co kich thuoc khac (2, 3, 5, 6, 7): noi suy tuyen tinh giua cac moc tren
    (gia dinh them cua mo phong, de bai khong cho)
  - Yeu cau den theo qua trinh Poisson (khoang cach giua hai yeu cau co phan bo mu)
  - Do tre cua mot yeu cau = thoi diem lo cua no xu ly xong - thoi diem no den

Thoi gian duoc nen lai TIME_SCALE lan de chay nhanh tren laptop; ket qua in ra
da quy doi ve giay "that". Chay:  python3 batching_sim.py
"""
import asyncio
import random
import statistics

ARRIVAL_RATE = 100 / 30          # req/s
SIM_SECONDS = 300                # thoi gian mo phong (giay "that")
TIME_SCALE = 0.05                # 1 giay "that" = 0,05 giay chay may
BATCH_TIME_POINTS = [(1, 0.4), (4, 0.6), (8, 0.9)]


def batch_time(n):
    """Thoi gian GPU xu ly lo n yeu cau (noi suy tuyen tinh giua cac moc da cho)."""
    pts = BATCH_TIME_POINTS
    for (n0, t0), (n1, t1) in zip(pts, pts[1:]):
        if n0 <= n <= n1:
            return t0 + (t1 - t0) * (n - n0) / (n1 - n0)
    raise ValueError(f"kich thuoc lo ngoai pham vi: {n}")


async def producer(queue, arrivals):
    """Dua yeu cau vao hang doi dung thoi diem da sinh san."""
    loop = asyncio.get_running_loop()
    start = loop.time()
    for t in arrivals:
        delay = start + t * TIME_SCALE - loop.time()
        if delay > 0:
            await asyncio.sleep(delay)
        queue.put_nowait(loop.time())


async def batch_scheduler(queue, batch_size, max_wait, latencies, batch_sizes):
    """BatchScheduler: gom lo den khi du batch_size hoac het max_wait, roi 'chay GPU'."""
    loop = asyncio.get_running_loop()
    while True:
        first = await queue.get()
        batch = [first]
        deadline = loop.time() + max_wait * TIME_SCALE
        while len(batch) < batch_size:
            remaining = deadline - loop.time()
            if remaining <= 0:
                # Het thoi gian cho: van lay not nhung yeu cau da nam san trong hang doi.
                while len(batch) < batch_size and not queue.empty():
                    batch.append(queue.get_nowait())
                break
            try:
                batch.append(await asyncio.wait_for(queue.get(), timeout=remaining))
            except asyncio.TimeoutError:
                break
        await asyncio.sleep(batch_time(len(batch)) * TIME_SCALE)   # GPU xu ly ca lo
        done = loop.time()
        latencies.extend((done - arrived) / TIME_SCALE for arrived in batch)
        batch_sizes.append(len(batch))


async def run_config(batch_size, max_wait, arrivals):
    queue = asyncio.Queue()
    latencies, batch_sizes = [], []
    worker = asyncio.create_task(
        batch_scheduler(queue, batch_size, max_wait, latencies, batch_sizes))
    await producer(queue, arrivals)
    await asyncio.sleep(3 * TIME_SCALE)          # cho xu ly not phan con lai (3 giay "that")
    worker.cancel()
    backlog = queue.qsize()
    lat = sorted(latencies)
    return {
        "batch_size": batch_size, "max_wait": max_wait,
        "served": len(lat), "backlog": backlog,
        "avg": statistics.mean(lat), "p95": lat[int(0.95 * (len(lat) - 1))], "max": lat[-1],
        "avg_batch": statistics.mean(batch_sizes),
    }


async def main():
    rng = random.Random(42)                      # co dinh seed de ket qua lap lai duoc
    arrivals, t = [], 0.0
    while True:
        t += rng.expovariate(ARRIVAL_RATE)
        if t > SIM_SECONDS:
            break
        arrivals.append(t)
    print(f"Số yêu cầu: {len(arrivals)} trong {SIM_SECONDS} s "
          f"(tải thực tế {len(arrivals) / SIM_SECONDS:.2f} req/s)\n")

    configs = [(1, 0.05), (4, 0.05), (8, 0.05), (4, 0.001), (4, 0.5), (8, 0.001), (8, 0.5)]
    results = await asyncio.gather(*(run_config(b, w, arrivals) for b, w in configs))

    header = (f"{'BATCH':>5} {'MAX_WAIT':>9} {'đã xử lý':>9} {'tồn đọng':>9} "
              f"{'lô TB':>6} {'trễ TB (s)':>11} {'p95 (s)':>8} {'max (s)':>8}")
    print(header)
    print("-" * len(header))
    for r in results:
        print(f"{r['batch_size']:>5} {r['max_wait'] * 1000:>7.0f}ms {r['served']:>9} "
              f"{r['backlog']:>9} {r['avg_batch']:>6.2f} {r['avg']:>11.2f} "
              f"{r['p95']:>8.2f} {r['max']:>8.2f}")


if __name__ == "__main__":
    asyncio.run(main())
