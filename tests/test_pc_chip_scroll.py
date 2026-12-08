"""t_42e1825e — PC(마우스·트랙패드)에서 1024 미만 칩 줄 가로 스크롤 결함 재현 시험(실브라우저).

결함: 1024 미만 레이아웃의 .chips 줄은 overflow-x:auto 인데 스크롤 막대를 숨겨(scrollbar-width:none),
마우스 사용자는 뒤쪽 칩(유지보수~보안·기타)에 닿을 수 없었다.
기대: pointer:fine 에서 (1) 세로 휠 → 가로 스크롤(끝이면 페이지 스크롤 통과), (2) 얇은 가로 스크롤 막대,
(3) Tab 이동 시 포커스 칩이 줄 안에 보임. 390 터치 화면·1280 레이아웃은 그대로.
Playwright(Chromium)가 없으면 건너뛴다. 실행: /usr/bin/python3 -m unittest discover -s tests
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import board_harness as H  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover — 시험 환경에 Playwright 없음
    sync_playwright = None

TOPIC = '#app .chips[aria-label="주제"]'
ROW_JS = """(sel) => { const g = document.querySelector(sel), gr = g.getBoundingClientRect();
  const bs = [...g.querySelectorAll('button')], last = bs[bs.length - 1], r = last.getBoundingClientRect();
  const cs = getComputedStyle(g);
  return {sl: g.scrollLeft, sw: g.scrollWidth, cw: g.clientWidth, oh: g.offsetHeight, ch: g.clientHeight,
          sbw: cs.scrollbarWidth, y: window.scrollY, lastIn: r.right <= gr.right + 1 && r.left >= gr.left - 1}; }"""


@unittest.skipIf(sync_playwright is None, "Playwright 없음")
class PcChipScroll(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv, cls.base = H.serve()
        cls.pw = sync_playwright().start()
        cls.br = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.br.close()
        cls.pw.stop()
        cls.srv.shutdown()

    def page(self, width, touch=False, scheme="light"):
        ctx = self.br.new_context(viewport={"width": width, "height": 800}, color_scheme=scheme,
                                  is_mobile=touch, has_touch=touch)
        self.addCleanup(ctx.close)
        pg = ctx.new_page()
        msgs = []
        pg.on("console", lambda m: msgs.append("%s: %s" % (m.type, m.text)))
        pg.on("pageerror", lambda x: msgs.append("pageerror: %s" % x))
        pg.goto(self.base + "#/latest", wait_until="networkidle")
        pg.wait_for_selector("#app .xa-bid, #app .a-hint")
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(200)
        return pg, msgs

    def row(self, pg, sel=TOPIC):
        return pg.evaluate(ROW_JS, sel)

    def wheel_to_end(self, pg, sel):
        box = pg.locator(sel).bounding_box()
        pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        for _ in range(40):
            if self.row(pg, sel)["lastIn"]:
                break
            pg.mouse.wheel(0, 120)
            pg.wait_for_timeout(60)
        return self.row(pg, sel)

    def test_mouse_wheel_scrolls_topic_row_800_900(self):
        for w in (800, 900):
            with self.subTest(width=w):
                pg, msgs = self.page(w)
                self.assertTrue(pg.evaluate("matchMedia('(hover:hover) and (pointer:fine)').matches"))
                pg.evaluate("window.scrollTo(0, 0)")
                r0 = self.row(pg)
                self.assertGreater(r0["sw"], r0["cw"], "전제: 주제 칩 줄이 넘친다")
                self.assertFalse(r0["lastIn"])
                box = pg.locator(TOPIC).bounding_box()
                pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                pg.mouse.wheel(0, 120)
                pg.wait_for_timeout(100)
                r1 = self.row(pg)
                self.assertGreater(r1["sl"], r0["sl"], "세로 휠 → 가로 스크롤")
                self.assertEqual(r1["y"], r0["y"], "가로로 더 갈 수 있으면 페이지는 그대로")
                r2 = self.wheel_to_end(pg, TOPIC)
                self.assertTrue(r2["lastIn"], "마지막 칩(기타)이 줄 안에 보인다")
                self.assertEqual(r2["y"], r0["y"])
                # 가로 끝 → 휠은 페이지 스크롤로 통과
                for _ in range(3):
                    pg.mouse.wheel(0, 120)
                    pg.wait_for_timeout(100)
                self.assertGreater(self.row(pg)["y"], r0["y"], "끝에서는 페이지 스크롤")
                self.assertEqual([m for m in msgs if "passive" in m.lower() or m.startswith(("error", "pageerror"))], [])

    def test_all_overflowing_rows_reachable_by_wheel(self):
        for hash_ in ("#/latest", "#/prespec", "#/org/kdb", "#/search"):
            pg, _ = self.page(800)
            pg.goto(self.base + hash_, wait_until="networkidle")
            pg.wait_for_timeout(200)
            labels = pg.evaluate("[...document.querySelectorAll('#app .chips[aria-label]')].map(g => g.getAttribute('aria-label'))")
            for lab in labels:
                sel = '#app .chips[aria-label="%s"]' % lab
                with self.subTest(view=hash_, row=lab):
                    pg.evaluate("window.scrollTo(0, 0)")
                    pg.locator(sel).scroll_into_view_if_needed()
                    if self.row(pg, sel)["sw"] <= self.row(pg, sel)["cw"]:
                        continue
                    self.assertTrue(self.wheel_to_end(pg, sel)["lastIn"])

    def test_thin_scrollbar_on_fine_pointer_only(self):
        pg, _ = self.page(800)
        r = self.row(pg)
        self.assertEqual(r["sbw"], "thin", "마우스 환경: 얇은 가로 스크롤 막대")
        pg, _ = self.page(390, touch=True)
        self.assertFalse(pg.evaluate("matchMedia('(hover:hover) and (pointer:fine)').matches"))
        r = self.row(pg)
        self.assertEqual(r["sbw"], "none", "터치: 스크롤 막대 숨김 그대로")
        self.assertEqual(r["oh"], r["ch"])
        self.assertEqual(r["oh"], 36, "터치: 칩 줄 높이 그대로(36)")

    def test_tab_focus_keeps_chip_visible(self):
        pg, _ = self.page(800)
        pg.focus(TOPIC + " button")
        n = pg.evaluate("document.querySelectorAll('%s button').length" % TOPIC.replace("'", "\\'"))
        for _ in range(n - 1):
            pg.keyboard.press("Tab")
            pg.wait_for_timeout(30)
            vis = pg.evaluate("""() => { const b = document.activeElement, g = b.closest('.chips');
              if (!g) return null; const r = b.getBoundingClientRect(), gr = g.getBoundingClientRect();
              return r.right <= gr.right + 1 && r.left >= gr.left - 1; }""")
            self.assertTrue(vis, "포커스 칩이 줄 안에 보인다")
        self.assertTrue(self.row(pg)["lastIn"])

    def test_pc_1280_layout_unchanged(self):
        pg, _ = self.page(1280)
        r = self.row(pg)
        self.assertLessEqual(r["sw"], r["cw"], "1024+: 칩은 줄바꿈(넘침 없음)")
        self.assertEqual(r["sbw"], "none")


if __name__ == "__main__":
    unittest.main()
