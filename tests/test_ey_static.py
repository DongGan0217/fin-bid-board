"""C-3 정적 시험(3단계 보드, 설계서 §7 S-1~S-10 · §8). 표준 라이브러리만.

  /usr/bin/python3 -m unittest discover -s tests -p 'test_*.py'
"""
import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = open(os.path.join(ROOT, "docs", "assets", "app.js"), encoding="utf-8").read()
CSS = open(os.path.join(ROOT, "docs", "assets", "app.css"), encoding="utf-8").read()
HTML = open(os.path.join(ROOT, "docs", "index.html"), encoding="utf-8").read()
FIX = os.path.join(ROOT, "tests", "fixtures", "bids_ey.json")
SECTORS = ["금융지주", "시중은행", "지방·인터넷", "증권", "생명보험", "손해보험", "저축은행", "카드", "캐피탈", "금고", "금융공기관"]


class EyBoardStaticTest(unittest.TestCase):
    def test_s2_note_is_one_line_spec_text(self):
        self.assertIn('var EY_NOTE = "자동 분류 · 비대상도 꼭 검토하세요"', JS)

    def test_s7_default_ey_and_not_persisted(self):
        self.assertRegex(JS, r'ey: /\[\?&\]ey=all/\.test\(location\.search\) \? "all" : "ey"')
        self.assertEqual(re.findall(r"localStorage\.setItem\(\"([^\"]+)\"", JS), ["fbb-theme"])

    def test_contract_ey_string_values(self):
        self.assertIn('b.ey === "비대상"', JS)
        self.assertIn("D.meta && D.meta.sectors", JS)
        self.assertIn('var SECTOR_ORDER = ' + json.dumps(SECTORS, ensure_ascii=False), JS)

    def test_s10_web_detail_has_single_cta_and_menu_path(self):
        self.assertNotIn('"링크 복사"', JS)
        self.assertIn("b.menu_path", JS)

    def test_sheet_close_rule_scoped_to_direct_child(self):
        # 닫기 버튼 규칙이 상세 시트의 '마감' 배지(.bd.x)까지 숨기던 결함(시안 summary 별도 발견) — 직계 자식으로 좁힘
        self.assertNotRegex(CSS, r"\.sheet \.x\{")
        self.assertEqual(len(re.findall(r"\.sheet>\.x\{", CSS)), 2)

    def test_cache_bust_bumped(self):
        v = re.findall(r"app\.(?:css|js)\?v=(\w+)", HTML)
        self.assertEqual(v, ["20261208pcs", "20261208pcs"])   # t_42e1825e PC 칩 줄 스크롤

    def test_fixture_follows_contract(self):
        with open(FIX, encoding="utf-8") as f:
            d = json.load(f)
        self.assertEqual(d["meta"]["sectors"], SECTORS)
        keys = {"source", "site", "kind", "sector", "closes_text", "period", "ey", "ey_reason", "menu_path", "url"}
        for b in d["bids"]:
            self.assertTrue(keys <= set(b), b["key"])
            self.assertIn(b["ey"], ("대상", "비대상"))
            self.assertIn(b["source"], ("g2b", "web"))
        self.assertFalse(any("ey" in p for p in d["prespecs"]))
        web = [b for b in d["bids"] if b["source"] == "web"]
        self.assertTrue(any(b["menu_path"] for b in web))
        self.assertTrue(any(not b["closes"] and not b["budget"] for b in web))
        ey_orgs = {b["org_id"] for b in d["bids"] if b["ey"] == "대상"}
        self.assertTrue({b["org_id"] for b in d["bids"]} - ey_orgs)      # EY 대상 0건 기관 포함


if __name__ == "__main__":
    unittest.main()
