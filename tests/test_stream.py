"""离线运行 python -m unittest tests.test_stream。"""
import json
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import requests
from fastapi.testclient import TestClient

from backend.app import main, streaming, personal
from core.llm import parse_stream
from frontend.streaming import read_answer


def chunk(value):
    return "data: " + json.dumps({"choices": [{"delta": {"content": value}}]}, ensure_ascii=False)


class ParseTests(unittest.TestCase):
    def test_content(self):
        lines = [": ping", "", 'data: {"choices":[{"delta":{"role":"assistant"}}]}',
                 chunk(None), chunk("你"), chunk("\n"), chunk("好"),
                 'data: {"choices":[]}', "data:[DONE]", chunk("不应读取")]
        self.assertEqual(list(parse_stream(lines)), ["你", "\n", "好"])

    def test_incomplete(self):
        for lines in (["data: [DONE]"], [chunk("片段")], ['data: {"error":{}}'],
                      ["data: broken"], [chunk(" "), "data: [DONE]"]):
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                list(parse_stream(lines))

    def test_frontend_rejects_missing_done(self):
        class Stream:
            def iter_lines(self, chunk_size):
                yield streaming.event("text", content="部分").encode()
        with self.assertRaises(ValueError):
            list(read_answer(Stream(), []))


class RouteTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory(dir=Path.cwd()))
        self.enterContext(patch.object(main, "DB", Path(folder) / "test.db"))
        self.enterContext(patch.object(main, "dotenv_values", return_value={"JWT_SECRET": "x" * 32}))
        self.client = self.enterContext(TestClient(main.app))
        self.user = {"id": 15}
        with closing(main.connect()) as db, db:
            db.execute("INSERT INTO users(id, username, password_hash) VALUES (15, 'fixture', 'unused')")
        main.app.dependency_overrides[main.current_user] = lambda: self.user
        self.addCleanup(main.app.dependency_overrides.pop, main.current_user)
        self.body = dict(question="测试", mode="rag", stream=True)
        self.hits = [{"id": "1", "content": "原文", "title": "样例", "page": 2}]

    def post(self, hits, **kw):
        with (patch.object(personal, "sync_private_index", return_value=(hits, None)) as sync,
              patch.object(personal, "get_model"),
              patch.object(personal, "search_kb", return_value=hits)):
            response = self.client.post("/questions", json={**self.body, **kw})
            if sync.called:
                self.assertEqual(sync.call_args.args[1], self.user["id"])
            return response

    def events(self, r):
        self.assertEqual(r.status_code, 200)
        return [json.loads(line[5:]) for line in r.iter_lines() if line.startswith("data:")]

    def test_empty(self):
        with patch.object(streaming, "ask_stream") as model:
            events = self.events(self.post([]))
            model.assert_not_called()
        self.assertEqual(events[0]["content"], "资料中没有相关信息。")
        self.assertEqual(events[-1], {"type": "done", "sources": []})

    def test_success(self):
        with patch.object(streaming, "ask_stream", return_value=iter(["你", "好"])):
            events = self.events(self.post(self.hits))
        self.assertEqual([e["type"] for e in events], ["text", "text", "done"])
        self.assertEqual(events[-1]["sources"], self.hits)

    def test_error(self):
        def broken(prompt):
            yield "片段"
            raise requests.Timeout("private")
        with patch.object(streaming, "ask_stream", broken):
            r = self.post(self.hits)
        self.assertEqual([e["type"] for e in self.events(r)], ["text", "error"])
        self.assertNotIn("private", r.text)

    def test_plain_and_agent(self):
        with patch.object(personal, "ask", return_value="原回答"):
            self.assertEqual(self.post(self.hits, stream=False).json()["answer"], "原回答")
        with patch.object(personal, "run_agent", return_value="工具回答"):
            self.assertEqual(self.post([], stream=False, mode="agent").json()["answer"], "工具回答")
        self.assertEqual(self.post([], mode="agent").status_code, 422)
        self.assertEqual(self.post([], question=" ").status_code, 422)

    def test_auth(self):
        with patch.dict(main.app.dependency_overrides, {}, clear=True):
            self.assertEqual(self.client.post("/questions", json=self.body).status_code, 401)
