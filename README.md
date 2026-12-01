# 금융권 사업공고 보드

나라장터(조달청)에 게시된 금융 공공기관 12곳의 일반용역 사업공고를 최신 공고·최신 사전규격·기관별·검색으로 정리한 정적 페이지입니다.

- 페이지: `docs/` (바닐라 HTML/CSS/JS, 빌드 도구 없음). 데이터는 `docs/data/bids.json` 하나이며, 운영 수집기(`fin_bid_watch`)의 `fbw export`가 만듭니다.
- 출처: **나라장터(국가종합전자조달) 공개 입찰공고 정보**. 자동 수집·분류 결과이므로 정확한 내용은 각 공고의 '나라장터에서 보기' 원문을 확인해 주세요.
- 공개 필드만 싣습니다(사업명·기관·발주부서·금액·낙찰방법·게시/마감일시·공고번호·주제). 담당자명·원문 데이터·첨부파일은 싣지 않습니다.
- 검색엔진 수집 차단: `<meta name="robots" content="noindex">` + `docs/robots.txt`(`Disallow: /`).
- 주제는 사업명 키워드 규칙으로 분류한 참고값입니다(미일치 = 기타). 주제 칩 10개(건수 표시, 0건 주제도 유지)의 순서는 `bids.json`의 `topics` 배열을 따르고, 없으면 페이지 내장 목록을 씁니다.
- D-day는 보는 사람의 브라우저가 한국 시간(KST) 기준으로 계산합니다.

## 바로가기(해시 라우팅)
- `#/latest` 최신 공고(게시일 묶음, 첫 화면)
- `#/prespec` · `#/prespec/<사전규격등록번호>` 최신 사전규격(공개일 묶음, 기본 게시중만 + '마감 포함' 토글) · 상세 (예: `#/prespec/R26BD00303154`)
  - 데이터 = `bids.json`의 `prespecs[]`. 게시중/마감은 저장값 `status`, D-day는 의견등록마감일시 기준(KST). 기관별·검색에는 사전규격을 넣지 않습니다.
  - 상세: `url`이 있으면 [나라장터에서 보기](사전규격상세조회, 무로그인), 없으면 '나라장터 › 발주목록에서 사전규격등록번호로 검색' 안내 + [등록번호 복사].
- `#/org` · `#/org/<기관 ID>` 기관별 (예: `#/org/kdb`)
- `#/search?q=<검색어>` 검색(공고명·기관·발주부서·공고번호)
- `#/bid/<공고번호-차수>` 공고 상세 (예: `#/bid/R26BK01801206-000`)

## EY 대상 필터·출처(3단계, 시안 t_20de06cf)
- 최신 공고·기관별·검색 머리에 [EY 대상 n · 전체 n] 세그먼트(선택은 탭 사이에서 유지, 기본 EY 대상, 새로 열면 다시 EY 대상 — 저장하지 않음). `?ey=all`로 전체 보기로 열 수 있습니다.
- 데이터 계약: `bids[]`의 `ey`('대상'|'비대상')·`ey_reason`·`source`('g2b'|'web')·`site`·`kind`·`sector`·`closes_text`·`period`·`menu_path`, 최상위 `meta.sectors`(업권 순서). 판정값이 없는 공고는 숨기지 않습니다. 사전규격에는 판정이 없어 세그먼트를 표시하지 않습니다.
- 기관별은 업권(`meta.sectors` 순) 묶음, EY 대상 0건 기관은 흐리게 'EY 대상 공고 없음'. `orgs[]`에 없는 기관·업권은 공고 값으로 보정합니다.

## 검증
- `/usr/bin/python3 tests/ey_board_check.py --out <폴더>` — 시험본 `tests/fixtures/bids_ey.json`(§8 계약)을 응답으로 바꿔 390·1280 × 라이트/다크에서 S-1~S-10·대비 4.5:1·카드 높이·콘솔 오류를 점검하고 화면을 캡처합니다(운영 `bids.json`은 그대로).
`/usr/bin/python3 tests/verify_board.py --db <fbw.db 읽기 전용 사본> --out <폴더>` — Playwright(Chromium)로 390·1280px × 라이트/다크 캡처, 콘솔 오류, 렌더 건수, 검색 건수(DB 대조), 라우트 직접 진입, 사전규격 탭(게시중 수·마감 포함 수·상세 S-1·PC 전체 폭·기관별/검색 미포함), 하단 탭바 대비(시안 값 이상), 새 HEX 0을 점검합니다.

## 라이선스
- 글꼴: [Pretendard](https://github.com/orioncactus/pretendard) (SIL Open Font License 1.1, jsDelivr CDN)
- 아이콘: [Material Symbols Rounded](https://fonts.google.com/icons) (Apache License 2.0, Google Fonts)
- 디자인 토큰: 토스 TDS 3.0 색상값(금융권 인사 보드 `fin-promo-board`와 동일). 하단 탭바는 ① 반전 면(라이트 grey900 면·다크 grey100 면, 2026-11-25 승인)
