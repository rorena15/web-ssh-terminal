"""실제 장비 시험: python dev/harness/t_serial.py COM8 [속도]  (Cisco 콘솔이 프롬프트 상태일 때, 주석 줄 '!'만 보냄, Break는 보내지 않음)

서버를 띄우지 않고 raw_handler를 임시 WebSocket 서버에 붙여 시험한다."""
import asyncio
import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import websockets
from wst import rawterm

PORT, BAUD = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 9600
fails = []


def check(name, ok, detail=""):
    print("PASS" if ok else "FAIL", name, detail, flush=True)
    if not ok:
        fails.append(name)


async def opened(uri):
    ws = await websockets.connect(uri, max_size=None, max_queue=None)
    await ws.send(json.dumps({"type": "connect", "proto": "serial", "com": PORT, "baud": BAUD}))
    return ws, json.loads(await asyncio.wait_for(ws.recv(), 5))


async def until_quiet(ws, quiet=1.5):
    out = b""
    while True:
        try:
            m = await asyncio.wait_for(ws.recv(), quiet)
        except asyncio.TimeoutError:
            return out
        out += m if isinstance(m, bytes) else b"[" + m.encode() + b"]"


async def main():
    async with websockets.serve(rawterm.raw_handler, "127.0.0.1", 0) as srv:
        uri = f"ws://127.0.0.1:{srv.sockets[0].getsockname()[1]}/raw"
        ws, m = await opened(uri)
        check("접속", m["type"] == "connected", str(m))
        await ws.send(b"\r")
        r = await until_quiet(ws)
        check("프롬프트", r.rstrip().endswith((b">", b"#")), repr(r[-40:]))

        lat = []
        for ch in b"!latencytest1234567890":
            t = time.perf_counter()
            await ws.send(bytes([ch]))
            await asyncio.wait_for(ws.recv(), 3)
            lat.append((time.perf_counter() - t) * 1000)
        check("키 에코 지연", statistics.median(lat) < 60, f"중앙 {statistics.median(lat):.0f}ms 최대 {max(lat):.0f}ms")
        await ws.send(b"\r")
        await until_quiet(ws)

        lines = [f"!{i:03d}" + "abcdefghij" * 5 for i in range(60)]
        data = "".join(x + "\r" for x in lines).encode()
        t = time.perf_counter()
        await ws.send(data)
        r = await until_quiet(ws, 3)
        missing = [x[:4] for x in lines if x.encode() not in r]
        check(f"긴 붙여넣기 {len(data)}바이트", not missing, f"{time.perf_counter() - t:.1f}초, 빠진 줄 {missing}")

        await ws.send(data)
        await asyncio.sleep(0.5)
        t = time.perf_counter()
        await ws.close()
        while True:                                         # 붙여넣기 중 탭 닫기 → 포트를 바로 놓는지
            ws, m = await opened(uri)
            if m["type"] == "connected" or time.perf_counter() - t > 8:
                break
            await ws.close()
            await asyncio.sleep(0.05)
        dt = time.perf_counter() - t
        check("붙여넣기 중 닫고 다시 열기", m["type"] == "connected" and dt < 1.5, f"{dt:.2f}초")
        await ws.send(b"\x15\r")                            # 남은 입력 줄 지우기
        r = await until_quiet(ws)
        check("다시 연 뒤 응답", r.rstrip().endswith((b">", b"#")), repr(r[-40:]))

        ws2, m = await opened(uri)
        check("사용 중 안내", m["type"] == "error" and "다른 프로그램" in m["message"], m.get("message", ""))
        await ws2.close()
        await ws.close()

    d = rawterm.Serial(PORT, BAUD)
    d.close()
    d.close()
    for f in (d.read, lambda: d.write(b"x"), d.send_break):
        try:
            f()
            check("닫은 뒤 거절", False)
        except OSError:
            pass
    check("두 번 닫기·닫은 뒤 거절", True)


asyncio.run(main())
print("실패:", fails or "없음")
sys.exit(bool(fails))
