"""测量磁盘读取、正文提取、切块与元数据构造，不包含向量化。"""
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean, median
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

from pypdf import PdfReader
from core.ingest import parse_pdf, parse_txt


def measure(file, parser, pages=None):
    data = file.read_bytes()
    warm = parser(file)
    if not warm:
        raise ValueError("样本必须含可提取文本")
    results = []
    for _ in range(5):
        start = perf_counter()
        chunks = parser(file)
        results.append((perf_counter()-start)*1000)
        assert len(chunks) == len(warm)
    return dict(bytes=len(data), sha256=sha256(data).hexdigest(), pages=pages,
                chunks=len(warm), runs_ms=[round(t, 3) for t in results],
                avg_ms=round(mean(results), 3), median_ms=round(median(results), 3),
                chunks_per_second=round(1000*len(warm)/mean(results), 2))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("python -m benchmarks.parsing 可提取文字的PDF 输出文件.json")
    pdf, dest = map(Path, sys.argv[1:])
    with TemporaryDirectory(dir=dest.resolve().parent) as folder:
        txt = Path(folder)/"fixture.txt"
        txt.write_bytes("".join(f"第{i:04d}条：云帆阅览室，请在签到后按编号入座。\n"
                                for i in range(1, 2001)).encode())
        results = {"pdf": measure(pdf, parse_pdf, len(PdfReader(pdf).pages)),
                   "txt": measure(txt, parse_txt)}
    print(results)
    with dest.open("x", encoding="utf8") as out:
        json.dump(results, out, indent=2)
