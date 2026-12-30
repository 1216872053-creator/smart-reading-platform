"""真实 HTTP、鉴权、SQLite、BGE 和 Chroma，默认模拟生成。"""
import argparse
import json
import math
import os
import secrets
import socket
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

import requests
import uvicorn


def session():
    s = requests.Session()
    s.trust_env = False
    return s


def exercise(base, live, output):
    from frontend.streaming import read_answer
    clients = []
    for i in range(4):
        s = session()
        clients.append(s)
        account = {"username": f"bench{i}", "password": secrets.token_urlsafe(20)}
        s.post(base+"/auth/register", json=account, timeout=15).raise_for_status()
        login = s.post(base+"/auth/login", data=account, timeout=15)
        login.raise_for_status()
        s.headers["Authorization"] = "Bearer " + login.json()["access_token"]
        doc = f"星光阅览室的签到房间号为 {731+i}。"
        upload = ("room.txt", doc.encode(), "text/plain")
        s.post(base+"/documents", files={"file": upload}, timeout=180).raise_for_status()

    def query(i, barrier):
        row = {"user": i, "ok": False, "first_ms": None}
        request = {"question":"星光阅览室签到房间号是多少？仅输出阿拉伯数字。","stream":True}
        barrier.wait(timeout=15)
        start = time.perf_counter()
        try:
            with clients[i].post(base+"/questions", json=request, stream=True, timeout=120) as r:
                r.raise_for_status()
                sources = []
                chunks = read_answer(r, sources)
                first = next(chunks)
                row["first_ms"] = round((time.perf_counter()-start)*1000, 2)
                answer = first + "".join(chunks)
                code = str(731+i)
                row["source_ok"] = len(sources)==1 and code in sources[0]["content"]
                row["ok"] = row["source_ok"] and answer.strip() == code
        except Exception as exc:
            row["error"] = type(exc).__name__
        row["total_ms"] = round((time.perf_counter()-start)*1000, 2)
        return row

    with ThreadPoolExecutor(max_workers=4) as pool, Path(output).open("x", encoding="utf8") as f:
        for width in [1, 4]:
            rows = []
            for batch in range(4):
                gate = threading.Barrier(width)
                jobs = [pool.submit(query, (batch+i)%4, gate) for i in range(width)]
                for future in jobs:
                    result = dict(future.result(), batch=batch, concurrency=width, live=live)
                    rows.append(result)
                    print(json.dumps(result), file=f, flush=True)
            passed = [r for r in rows if r["ok"]]
            print(f"concurrency={width} passed={len(passed)}/{len(rows)}", flush=True)
            for key in ["first_ms", "total_ms"]:
                vals = sorted(r[key] for r in passed)
                if vals:
                    print(key, "mean", round(statistics.mean(vals),2),
                          "P95", vals[math.ceil(.95*len(vals))-1], flush=True)
    for s in clients:
        s.close()


def run(folder, live, output):
    from backend.app import main, streaming
    main.DB = Path(folder)/"bench.db"
    main.dotenv_values = lambda *a,**kw: {"JWT_SECRET":secrets.token_hex(32)}
    if live:
        from core.llm import load_key
        load_key()
    else:
        def fake(prompt):
            import re
            code = re.search(r"签到房间号为 (\d+)", prompt).group(1)
            yield code[:1]
            time.sleep(.05)
            yield code[1:]
        streaming.ask_stream = fake
    with closing(socket.socket()) as sock:
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(main.app, log_level="error", access_log=False))
        worker = threading.Thread(target=server.run, kwargs={"sockets":[sock]}, daemon=True)
        worker.start()
        try:
            for _ in range(300):
                if server.started:
                    break
                time.sleep(.05)
            if not server.started:
                raise RuntimeError("服务启动失败")
            exercise(f"http://127.0.0.1:{sock.getsockname()[1]}", live, output)
        finally:
            server.should_exit = True
            worker.join(15)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--live", action="store_true", help="使用 20 次真实 DeepSeek 请求")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("输出文件已存在，请指定新路径")
    os.environ.update(HF_HUB_OFFLINE="1", ANONYMIZED_TELEMETRY="False")
    with tempfile.TemporaryDirectory(dir=args.output.resolve().parent) as folder:
        code = "from benchmarks.concurrency import run;import sys;run(sys.argv[1],sys.argv[2]=='live',sys.argv[3])"
        subprocess.run([sys.executable,"-X","utf8","-c",code,folder,
                        "live" if args.live else "mock",str(args.output)], check=True)
