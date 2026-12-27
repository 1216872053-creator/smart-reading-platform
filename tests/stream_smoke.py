"""本地 HTTP 流式冒烟测试。默认模拟生成，加 --live 才调用一次 DeepSeek。"""
from contextlib import closing
from pathlib import Path
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
import time

import requests
import uvicorn


def fake_answer(prompt):
    yield "签到地点"
    time.sleep(0.4)
    yield "是银杏楼 307 室。"


def run(folder, live):
    from backend.app import main, streaming
    from frontend.streaming import read_answer

    main.DB = Path(folder) / "test.db"
    main.dotenv_values = lambda *a, **kw: {"JWT_SECRET": secrets.token_hex(32)}
    if not live:
        streaming.ask_stream = fake_answer

    with closing(socket.socket()) as sock, requests.Session() as client:
        client.trust_env = False
        sock.bind(("127.0.0.1", 0))
        base = f"http://127.0.0.1:{sock.getsockname()[1]}"
        cfg = uvicorn.Config(main.app, log_level="error", access_log=False)
        server = uvicorn.Server(cfg)
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(200):
                if server.started:
                    break
                time.sleep(0.05)
            assert server.started
            account = {"username": "fixture", "password": secrets.token_urlsafe(24)}
            client.post(base + "/auth/register", json=account, timeout=15).raise_for_status()
            login = client.post(base + "/auth/login", data=account, timeout=15)
            login.raise_for_status()
            client.headers["Authorization"] = "Bearer " + login.json()["access_token"]
            doc = "云帆自习室的签到地点是银杏楼 307 室，开放时间为上午九点至下午五点。"
            files = {"file": ("demo.txt", doc.encode(), "text/plain")}
            client.post(base + "/documents", files=files, timeout=180).raise_for_status()
            body = {"question": "请完整说明云帆自习室的签到地点和开放时间，房间号用数字。",
                    "mode": "rag", "stream": True}
            sources = []
            start = time.perf_counter()
            with client.post(base + "/questions", json=body, stream=True, timeout=120) as r:
                r.raise_for_status()
                assert r.headers["Content-Type"].startswith("text/event-stream")
                chunks = read_answer(r, sources)
                first = next(chunks)
                first_ms = (time.perf_counter() - start) * 1000
                parts = [first, *chunks]
                total_ms = (time.perf_counter() - start) * 1000
            assert len(sources) == 1 and "307" in sources[0]["content"]
            assert "307" in "".join(parts)
            if not live:
                assert total_ms - first_ms > 300
            print("".join(parts))
            print(f"live={live} chunks={len(parts)} first={first_ms:.1f}ms total={total_ms:.1f}ms")
            print("PASS", sources[0].get("source"))
        finally:
            server.should_exit = True
            thread.join(10)


if __name__ == "__main__":
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["ANONYMIZED_TELEMETRY"] = "False"
    # 子进程退出后释放 Windows 下 Chroma 的文件句柄，再由父进程清理临时库。
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as folder:
        subprocess.run([sys.executable, "-X", "utf8", "-c",
                        "from tests.stream_smoke import run; import sys; run(sys.argv[1],sys.argv[2]=='live')",
                        folder, "live" if "--live" in sys.argv else "fake"], check=True)
