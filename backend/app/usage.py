"""每次通过权限和参数校验的问答产生一行运行记录。"""
from contextlib import closing
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import logging
import sqlite3
from time import perf_counter


def create_usage_table(db):
    db.execute("""
        CREATE TABLE IF NOT EXISTS question_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
            mode TEXT NOT NULL CHECK (mode IN ('rag','agent')),
            streaming INTEGER NOT NULL CHECK (streaming IN (0,1)),
            status TEXT NOT NULL CHECK (status IN ('ok','empty','limit','error','interrupted')),
            elapsed_ms REAL NOT NULL,
            first_ms REAL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)


@dataclass
class QuestionRun:
    started: float = field(default_factory=perf_counter)
    user_id: int | None = None
    mode: str = ""
    streaming: bool = False
    status: str = "error"
    first_ms: float | None = None

    def elapsed(self):
        return round((perf_counter() - self.started) * 1000, 2)

    def first_text(self):
        if self.first_ms is None:
            self.first_ms = self.elapsed()


def track_questions(connect):
    # 请求级依赖在流式响应结束后清理。等待模型时不占用 SQLite 写锁。
    def track():
        run = QuestionRun()
        try:
            yield run
        finally:
            if run.user_id is not None:
                elapsed = run.elapsed()
                try:
                    with closing(connect()) as db, db:
                        db.execute("PRAGMA busy_timeout=500")
                        db.execute("""
                            INSERT INTO question_runs
                            (user_id, mode, streaming, status, elapsed_ms, first_ms)
                            VALUES (?, ?, ?, ?, ?, ?)
                        """, (run.user_id, run.mode, int(run.streaming), run.status, elapsed, run.first_ms))
                except sqlite3.Error:
                    logging.getLogger(__name__).warning("运行日志写入失败，统计可能不完整")
    return track


def activity(db):
    """按北京时间补齐最近七个自然日。只返回聚合值。"""
    today = datetime.now(timezone(timedelta(hours=8))).date()
    days = {str(today - timedelta(days=i)): 0 for i in range(6, -1, -1)}
    for day, count in db.execute("""
        SELECT date(created_at, '+8 hours'), COUNT(*) FROM question_runs
        GROUP BY 1
    """):
        if day in days:
            days[day] = count
    docs = {"PDF": 0, "TXT": 0}
    for suffix, count in db.execute("""
        SELECT upper(substr(filename, -3)), COUNT(*) FROM documents GROUP BY 1
    """):
        label = suffix if suffix in ("PDF", "TXT") else "其他"
        docs[label] = docs.get(label, 0) + count
    return {"daily": days, "documents": docs}


def usage_summary(db):
    # 一次 SQL 查询生成快照。每一组里分别统计分母，避免平均值再取平均。
    rows = db.execute("""
        SELECT mode, status, COUNT(*) AS n, SUM(elapsed_ms) AS total_ms,
               SUM(first_ms) AS first_sum, COUNT(first_ms) AS first_n
        FROM question_runs GROUP BY mode, status
    """).fetchall()
    modes = {"rag": 0, "agent": 0}
    statuses = dict.fromkeys(("ok", "empty", "limit", "error", "interrupted"), 0)
    elapsed = first = first_n = 0
    for row in rows:
        modes[row["mode"]] += row["n"]
        statuses[row["status"]] += row["n"]
        if row["status"] == "ok":
            elapsed += row["total_ms"]
            first += row["first_sum"] or 0
            first_n += row["first_n"]
    total = sum(modes.values())
    failed = statuses["limit"] + statuses["error"] + statuses["interrupted"]
    return {
        "total": total, "modes": modes, "statuses": statuses,
        "failure_pct": round(100 * failed / total, 1) if total else None,
        "avg_ms": round(elapsed / statuses["ok"], 1) if statuses["ok"] else None,
        "avg_first_ms": round(first / first_n, 1) if first_n else None,
        "first_samples": first_n,
    }
