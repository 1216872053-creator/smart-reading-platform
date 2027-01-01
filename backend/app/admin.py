"""管理员仅查看汇总数量，个人文档接口仍按用户隔离。"""

from contextlib import closing

from fastapi import Depends, HTTPException
from .usage import activity, usage_summary


def register_admin(app, current_user, connect):
    def require_admin(user=Depends(current_user)):
        if user["role"] != "admin":
            raise HTTPException(403, "需要管理员权限")

    @app.get("/admin/stats", dependencies=[Depends(require_admin)],
             summary="管理员查看账号和文档总数")
    def admin_stats() -> dict[str, int]:
        with closing(connect()) as db:
            row = db.execute("""
                SELECT (SELECT COUNT(*) FROM users) AS user_count,
                       (SELECT COUNT(*) FROM documents) AS document_count
            """).fetchone()
        return dict(row)

    @app.get("/admin/usage", dependencies=[Depends(require_admin)], summary="全站问答运行统计")
    def usage():
        with closing(connect()) as db, db:
            db.execute("BEGIN")
            return {**usage_summary(db), **activity(db)}
