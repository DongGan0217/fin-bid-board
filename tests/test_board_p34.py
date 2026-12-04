"""t_f91c0c80 — 보안 칩 11개(P-3-A) 내장 목록 · EY 기본 필터 반영 시험 · 주제 칩 줄 가로 스크롤 유지(정적 점검)."""
import ast
import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = open(os.path.join(ROOT, "docs", "assets", "app.js"), encoding="utf-8").read()
HTML = open(os.path.join(ROOT, "docs", "index.html"), encoding="utf-8").read()
VB = open(os.path.join(ROOT, "tests", "verify_board.py"), encoding="utf-8").read()
TOPICS_JSON = os.path.expanduser("~/projects/fin_bid_watch/config/topics.json")
WANT = ["ISP·ISMP·컨설팅", "AI·데이터", "회계·세무자문", "연구용역", "감리", "구축·개발",
        "유지보수", "운영·위탁", "회선·인프라", "보안", "기타"]


def js_builtin():
    m = re.search(r"var TOPICS_BUILTIN = (\[[^\]]*\]);", JS)
    return json.loads(m.group(1))


def vb_builtin():
    m = re.search(r"BUILTIN_TOPICS = (\[[^\]]*\])", VB)
    return ast.literal_eval(m.group(1))


class BuiltinTopics(unittest.TestCase):
    def test_app_js_builtin_has_security_before_etc(self):
        self.assertEqual(js_builtin(), WANT)

    def test_verify_board_builtin_matches_app_js(self):
        self.assertEqual(vb_builtin(), js_builtin())

    @unittest.skipUnless(os.path.exists(TOPICS_JSON), "fin_bid_watch topics.json 없음")
    def test_builtin_matches_topics_json_display(self):
        with open(TOPICS_JSON, encoding="utf-8") as f:
            self.assertEqual(js_builtin(), json.load(f)["display"])


class VerifyBoardRules(unittest.TestCase):
    def test_no_fixed_chip_count(self):
        self.assertNotRegex(VB, r"len\(chips\) == 10")
        self.assertIn("len(chips) == len(want_order)", VB)

    def test_no_fixed_zero_topic(self):
        # 0건 칩은 데이터에서 찾는다 — 'AI·데이터' 고정 전제 금지
        self.assertNotIn('out["counts"].get("AI·데이터") == 0', VB)
        self.assertNotIn('if t == "AI·데이터"', VB)

    def test_counts_follow_ey_mode_both_modes(self):
        self.assertIn('for mode in ("ey", "all")', VB)
        self.assertIn("비대상", VB)


class ChipRowScroll(unittest.TestCase):
    def test_chip_rows_scroll_kept_on_rerender(self):
        self.assertIn("function keepChips(", JS)
        body = JS[JS.index("function keepChips("):]
        body = body[:body.index("\n  }\n") + 4]
        self.assertIn("scrollLeft", body)
        self.assertIn('aria-pressed="true"', body)        # 선택 칩을 줄 안으로(inline: nearest)
        self.assertIn("nearest", body)

    def test_chip_ey_pc_handlers_use_keepchips(self):
        for act in ("chip", "ey", "pc"):
            m = re.search(r'if \(a === "%s"\) \{(.*?)\n    \}' % act, JS, re.S) or \
                re.search(r'if \(a === "%s"\) \{([^\n]*)' % act, JS)
            self.assertIsNotNone(m, act)
            self.assertIn("keepChips(", m.group(1), act)

    def test_no_new_hex_in_js(self):
        self.assertEqual(re.findall(r"#[0-9A-Fa-f]{6}\b", JS), [])

    def test_cache_bust_bumped(self):
        v = re.findall(r"app\.(?:css|js)\?v=(\w+)", HTML)
        self.assertEqual(len(v), 2)
        self.assertEqual(v[0], v[1])
        self.assertNotIn(v[0], ("20261201ey", "20261125b"))


if __name__ == "__main__":
    unittest.main()
