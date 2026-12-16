import json
import sys
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from agent_reliability import ErrorJournal
from agent_reliability.web import make_server


class VaultExtraTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.j = ErrorJournal(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_from_chat(self):
        chat = {
            "id": "chat_test_1",
            "title": "Разбор ошибки парсера",
            "messages": [
                "Ошибка AttributeError после переименования поля в парсере",
                "Нужно найти все ссылки на старое имя и прогнать проверку.",
            ],
        }
        p = self.root / "chat_test_1.json"
        p.write_text(json.dumps(chat, ensure_ascii=False), encoding="utf-8")
        added = self.j.from_chat(p, limit=10)
        self.assertEqual(len(added), 1)
        self.assertEqual(added[0]["cat"], "chat")
        self.assertFalse(added[0]["active"])
        self.assertIn("AttributeError", added[0]["symptom"])
        self.assertIn("Нужно", added[0]["rule"])
        self.assertEqual(self.j.from_chat(p, limit=10), [])

    def test_trainer_with_llm_and_fallback(self):
        self.j.add("code", "bug one", "cause one", "rule one")
        mock = self.root / "mock_llm.py"
        mock.write_text(
            "import sys\nsys.stdin.read()\nprint('## Упражнение от LLM\\n**Ответ:** mock')\n",
            encoding="utf-8",
        )
        cmd = f'"{sys.executable}" "{mock}"'
        out = self.j.trainer_markdown(llm_cmd=cmd)
        self.assertIn("Упражнение от LLM", out)
        # failing command falls back to template
        out2 = self.j.trainer_markdown(llm_cmd='"definitely-not-a-command-xyz-123"', timeout=10)
        self.assertIn("LLM недоступна", out2)
        self.assertIn("rule one", out2)

    def test_web_view(self):
        self.j.add("code", "active symptom one", "cause one", "rule one")
        self.j.add("process", "archived symptom two", "cause two", "rule two", active=False)
        srv = make_server(str(self.root), "127.0.0.1", 0)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            base = f"http://127.0.0.1:{port}"
            home = urllib.request.urlopen(base + "/", timeout=10).read().decode("utf-8")
            self.assertIn("Knowledge Vault", home)
            self.assertIn("rule one", home)
            # home shows active rules only
            self.assertNotIn("rule two", home)
            search = urllib.request.urlopen(base + "/search?q=symptom+one", timeout=10).read().decode("utf-8")
            self.assertIn("rule one", search)
            entry = urllib.request.urlopen(base + "/entry/E-001", timeout=10).read().decode("utf-8")
            self.assertIn("cause one", entry)
            arch = urllib.request.urlopen(base + "/archive", timeout=10).read().decode("utf-8")
            self.assertIn("rule two", arch)
            exp = urllib.request.urlopen(base + "/export", timeout=10).read().decode("utf-8")
            self.assertIn("# Knowledge Vault", exp)
        finally:
            srv.shutdown()
            srv.server_close()
            t.join(timeout=5)


if __name__ == "__main__":
    unittest.main()
