/*!
 * KO/EN bilingual switch — dictionary overlay, zero network requests.
 *
 *   <script src="i18n.js" data-theme="light" data-slot=".topbar__inner" defer></script>
 *
 * Reads ?lang=en · writes <html lang="en" data-lang="en"> so hub-nav.js follows.
 * The KO/EN control sits in the page header (data-slot) and falls back to a fixed pill.
 * Dictionary keys are Korean strings exactly as rendered; values are the English edition.
 * Inline markup (<em>, <b>, <a>) is allowed in values.
 */
(function () {
  'use strict';

  var DICT = {
"# 1) 스펙 검사 — 넘침·누락을 렌더 전에": "# 1) check the spec — overflow and gaps before rendering",
"# 2) 카드 HTML 생성 + PNG 렌더 (8장 보증)": "# 2) build card HTML + render PNGs (eight, guaranteed)",
"# 3) 규격 검증 — 1080×1080 · 장수 · 빈 카드 · 중복": "# 3) verify the output — 1080×1080 · count · blank · duplicates",
"# 저장소에서 파일 받기": "# fetch the file from the repository",
"--check가 장수·필수 필드·텍스트 예산·출처 누락을 미리 잡습니다.": "<code>--check</code> catches card count, missing fields, text budget and missing credits before rendering.",
"1080×1080 카드의 안전영역과 콘텐츠 예산 도해": "Diagram of the safe area and content budget on a 1080×1080 card",
"1080×1080으로 그린 결과": "each 1080×1080, drawn here",
"12종": "12",
"190px 숫자 하나가 주인공": "One 190px number is the star",
"3가지 방법": "three ways",
"3단계 분류": "Three-tier grouping",
"3단계 분류 레이아웃": "Three-tier layout",
"8·15 광복 81주년 시리즈 등 실제 제작 캐러셀": "Carousels actually produced, including the 81st Liberation Day series",
"CTA 레이아웃": "CTA layout",
"Claude Code 프로젝트 스킬": "A Claude Code project skill",
"Claude 대화에 첨부": "Attach it to a Claude chat",
"JSON 복사": "Copy JSON",
"JSON 한 파일이면": "One JSON file is",
"JSON 한 파일이면 끝": "One JSON file is <span class=\"g\">all it takes</span>",
"JSON으로 조립되는 레이아웃 아키타입": "Layout archetypes assembled from JSON",
"carousel.json에 8장의 레이아웃·문구·이미지·출처를 적습니다.": "Put the layout, copy, image and source of eight cards into <code>carousel.json</code>.",
"h2 기준 2줄까지": "Up to two lines at h2",
"insta-carousel.skill 파일을 Claude 대화에 끌어다 놓으면 카드에 Save skill 버튼이 뜹니다. 가장 빠른 길.": "Drag the <code>insta-carousel.skill</code> file into a Claude chat and a <b>Save skill</b> button appears on the card. The fastest route.",
"korea-archive-marketplace의 korea-archive 플러그인(v1.13+)에 아카이브 검색 MCP 도구 20종과 함께 들어 있습니다.": "It ships inside the <code>korea-archive</code> plugin (v1.13+) of <a href=\"https://github.com/changgi/korea-archive-marketplace\" target=\"_blank\" rel=\"noopener\" style=\"border-bottom:1px solid var(--line);color:var(--gold)\">korea-archive-marketplace</a>, together with 20 archive-search MCP tools.",
"“○○ 관련 기록 찾아서 캐러셀 8장으로 만들어줘” — 그러면 이 스킬이": "“Find the records about X and turn them into an eight-card carousel” — and this skill runs",
"“○○ 관련 기록 찾아서 캐러셀 8장으로 만들어줘” — 그러면 이 스킬이 발굴조사 → 실물 이미지 소싱(라이선스 판정) → 서사 설계 → 카드 디자인 → 헤드리스 크롬 PNG 렌더 → 육안 검수 → 후킹형 캡션 까지 한 번에 끝냅니다.": "“Find the records about X and turn them into an eight-card carousel” — and this skill runs <b>discovery research → real-image sourcing (licence check) → narrative design → card design → headless-Chrome PNG render → visual review → a hook-first caption</b> in one pass.",
"← → 키 · 좌우로 밀기 · 점을 눌러 이동 ·": "← → keys · swipe sideways · tap a dot ·",
"검증": "Proof",
"구역": "Zone",
"규격": "Spec",
"규격 검증": "Verify the output",
"기록 목록": "Record list",
"까지 한 번에 끝냅니다.": "in one pass.",
"끝": "all it takes",
"넘겨 보세요": "real output",
"다듬어진": "refined in the field",
"다음 카드": "Next card",
"라이선스": "licence",
"레이아웃": "Layouts",
"레이아웃 레퍼토리": "Layout <span class=\"g\">repertoire</span>",
"레이아웃 문서": "Layout reference",
"레퍼토리": "repertoire",
"렌더": "Render",
"렌더 커맨드 — 임베드·분리·캡처·검증": "Render command — embed, split, capture, verify",
"렌더된 카드 장수 — 육안 검수까지 통과": "Rendered cards, all the way through visual review",
"를 그대로 줄였습니다. 한 세트를 고르면 카드 전체가 빌더에 올라옵니다.": " scaled down. Pick a set and its whole sequence loads into the builder.",
"릴스·스토리": "Reels & stories",
"링크드인 · 스레드 보기": "LinkedIn and Threads view",
"모든 카드의 콘텐츠는 .col 안에 넣으면 이 안전영역이 구조적으로 확보됩니다. credit에 margin-top:auto를 쓰면 내용이 짧은 카드에서 하단 표기와 충돌합니다 — 고정 마진을 쓰세요. 이 겹침이 실전에서 가장 잦은 결함이었습니다.": "Put every card's content inside <code>.col</code> and the safe area is secured by structure. Using <code>margin-top:auto</code> on the credit makes it collide with the footer on a short card — use a fixed margin. <b style=\"color:var(--gold)\">This overlap was the most frequent defect in real use.</b>",
"문서": "Docs",
"문서 버전 v1.2.0 · 최종 갱신 2026-12-06": "Docs v1.2.0 · last updated 2026-12-06",
"반복 결함(하단 겹침·세로 넘침·부정확한 출처)의 해법이 스킬에 규칙으로 박제되어 있습니다.": "The fixes for the recurring defects — footer overlap, vertical overflow, imprecise credits — are frozen into the skill as rules.",
"발굴조사 → 실물 이미지 소싱(라이선스 판정) → 서사 설계 → 카드 디자인 → 헤드리스 크롬 PNG 렌더 → 육안 검수 → 후킹형 캡션": "discovery research → real-image sourcing (licence check) → narrative design → card design → headless-Chrome PNG render → visual review → a hook-first caption",
"복사": "Copy",
"복사했습니다": "Copied",
"본문 캡션": "Body caption",
"부채꼴 스택": "Fan stack",
"부채꼴 스택 레이아웃": "Fan-stack layout",
"브랜드 컬러·톤 프리셋": "Brand colour and tone presets",
"빅넘버": "Big number",
"빅넘버 레이아웃": "Big-number layout",
"빌더": "Builder",
"사전 검사": "Pre-flight check",
"사진 2장 나란히, 살짝 어긋나게": "Two photos side by side, slightly offset",
"사진 단독 레이아웃": "Photo-only layout",
"상단 패딩": "Top padding",
"샘플 스펙 — 이 페이지의 8장을 만든 파일": "Sample spec — the file that built the eight cards on this page",
"샘플 캐러셀 JSON": "Sample carousel JSON",
"설치": "Install",
"설치 3가지 방법": "Install <span class=\"g\">three ways</span>",
"세로 예산": "Vertical budget",
"세로 예산 650px의 법칙": "The rule of a <span class=\"g\">650px vertical budget</span>",
"스킬 설치하기": "Install the skill",
"스펙 작성": "Write the spec",
"스펙 한 파일": "one spec file",
"스프로킷 테두리 안 연속 3컷": "Three consecutive frames inside a sprocket border",
"시작하기": "Get started",
"식별번호 + 제목 + 상태 배지": "Identifier + title + status badge",
"실물 이미지 전면 + 2줄 훅 + 도장": "Full-bleed real image + two-line hook + stamp",
"실전 예시": "Real work",
"실전 예시 프리셋 갤러리": "Preset gallery of real work",
"실전에서": "A workflow",
"실전에서 다듬어진 워크플로": "A workflow <span class=\"g\">refined in the field</span>",
"실제 렌더 결과 · 1 / 8": "Real render · 1 / 8",
"실제 출력 미리보기 →": "See the real output →",
"실제 출력을": "Flip through",
"실제 출력을 넘겨 보세요": "Flip through <span class=\"g\">real output</span>",
"실제 프로젝트 7종의 표지입니다 — 모두 이 페이지의 빌더가": "These are the covers of seven real projects — every one a card drawn by this page's builder",
"실제 프로젝트 7종의 표지입니다 — 모두 이 페이지의 빌더가 1080×1080으로 그린 결과를 그대로 줄였습니다. 한 세트를 고르면 카드 전체가 빌더에 올라옵니다.": "These are the covers of seven real projects — every one of them a 1080×1080 card drawn by this page's builder, scaled down. Pick a set and its whole card sequence loads into the builder.",
"아래 8장은 이 저장소의 렌더 파이프라인이 실제로 만든 PNG입니다. 화살표·점·키보드·스와이프로 넘길 수 있습니다.": "These eight are PNGs this repository's render pipeline actually produced. Move through them with the arrows, the dots, the keyboard or a swipe.",
"안전영역": "Safe area",
"어둡게 깐 이미지 + 행동 1개": "A darkened image + one action",
"역할": "Role",
"연도 마커 3~5개로 흐름 정리": "Three to five year markers to shape the flow",
"예시": "Examples",
"원문 + 현대어 병기": "Original text beside a modern reading",
"원본 PNG 열기": "Open the original PNG",
"의 법칙": " rule",
"의존성은 Python 3 + Pillow, 그리고 Chrome 또는 Edge. 그게 전부입니다.": "The dependencies are Python 3 + Pillow, and Chrome or Edge. That is all.",
"이미지 높이 합 + 캡션 + 리드": "Image heights + caption + lead",
"이미지 소싱": "Image sourcing",
"이전 카드": "Previous card",
"인라인 SVG + 마커 + 점선 경로": "Inline SVG + marker + dotted route",
"인용 레이아웃": "Quote layout",
"인용·조문 박스": "Quote and text box",
"장 캐러셀": "card carousel",
"저장소": "Repository",
"정사각": "square",
"제목": "Title",
"제품군 · 47": "Product family · 47",
"종이 카드 3~4장 겹침": "Three or four paper cards overlapping",
"주제 배지 — 한 줄": "Topic badge — one line",
"증거 단독": "Evidence alone",
"증거 듀오": "Evidence duo",
"지금 보는 카드": "Card on screen",
"지도 여정": "Map journey",
"지도 여정 레이아웃": "Map-journey layout",
"출처 · 라이선스 · 버전": "Sources · licence · version",
"카드 1 — 커버": "Card 1 — Cover",
"카드 HTML → 헤드리스 크롬 → 1080×1080 PNG. 장수는 --expect로 보증.": "Card HTML → headless Chrome → 1080×1080 PNG. The card count is guaranteed with <code>--expect</code>.",
"카드 HTML을 손으로 쓰지 않아도 됩니다. 스펙을 채우고, 검사하고, 렌더하고, 검증합니다.": "You never write card HTML by hand. Fill in the spec, check it, render it, verify it.",
"카드가 넘치는 이유는 대부분 하나입니다 — 하단 안전영역을 계산하지 않은 것.": "There is usually one reason a card overflows — the bottom safe area was never accounted for.",
"카드뉴스 8장": "an eight-card set",
"카드뉴스 미리보기": "Card-news preview",
"카드별 진단": "Per-card diagnosis",
"캡션 보기": "Caption view",
"커버": "cover",
"커버 레이아웃": "Cover layout",
"코드는 MIT License. 카드에 쓰인 콘텐츠 이미지의 라이선스는 별개이며, 이미지별 출처는 sources.txt에 남깁니다. 국가기록원 서식·표는 공공저작물로 출처를 밝혀 씁니다.": "The code is MIT licensed. The content images on the cards carry their own licences, and each image's source is recorded in <code>sources.txt</code>. National Archives of Korea forms and tables are used as public works with attribution.",
"콘텐츠": "Content",
"큰 사진 1장 + 캡션 + 리드": "One large photo + caption + lead",
"키커": "Kicker",
"타임라인": "Timeline",
"타임라인 레이아웃": "Timeline layout",
"파노라마 레이아웃": "Panorama layout",
"페이지번호·브랜드 — 비워 둔다": "Page number and brand — <b>left empty</b>",
"풀블리드 커버": "Full-bleed cover",
"프레임·코너 장식과의 여백": "Space against the frame and corner marks",
"프로젝트 프리셋": "Project presets",
"프로젝트의 .claude/skills/ 아래에 클론하면 그 프로젝트에서 항상 켜집니다.": "Clone it under the project's <code>.claude/skills/</code> and it stays on for that project.",
"프리뷰": "Preview",
"프리셋 갤러리": "preset gallery",
"플러그인으로": "As a plugin",
"픽셀·용량·단색·중복 카드까지 자동 확인. 그다음 눈으로 검수.": "Pixels, file size, blank cards and duplicates are all checked automatically — then you look at it yourself.",
"필름스트립": "Filmstrip",
"한 문장이면 1080×1080 카드뉴스 8장. 발굴조사·이미지 소싱·카드 디자인·PNG 렌더·검수·캡션을 한 흐름으로 끝냅니다.": "One sentence in, eight 1080×1080 card-news cards out. Discovery, image sourcing, card design, PNG render, review and caption in a single flow.",
"한 문장이면,": "One sentence in,",
"한 문장이면, 1080×1080 카드뉴스 8장": "One sentence in,<br><span class=\"g\">a 1080×1080<br>eight-card set</span>",
"한 캐러셀에 서로 다른 아키타입을 3종 이상 섞으세요. 같은 틀 반복은 스와이프를 죽입니다.": "Mix at least three different archetypes in one carousel. Repeating the same frame kills the swipe.",
"해시태그": "Hashtags",
"🟢🟡🔴 신호등 3열": "🟢🟡🔴 three traffic-light columns",
"신호등 3열": "three traffic-light columns",
"기록관리 제품군": "Records-management suite",
"구조 도판 3장": "3 architecture boards",
"제품군 허브 · 223점": "Suite hub · 223",
"플러그인 마켓": "Plugin marketplace",
"기록관리 MCP 3종 · 구조 도판": "Records management MCP suite · architecture",
"문서 버전 v1.3.0 · 최종 갱신 2026-12-11": "Docs v1.3.0 · last updated 2026-12-11",
"플러그인 마켓에서 설치": "Install from the plugin marketplace",
"KO 한국어": "KO"
};
  var RULES = [["^카드 (\\d+) — (.+)$", "g", "Card $1 — $2"], ["^(\\d+)장$", "g", "$1 cards"], ["^문서 버전 v([\\d.]+) · 최종 갱신 (\\d{4}-\\d{2}-\\d{2})$", "", "Docs v$1 · last updated $2"], ["^제품군 허브 · (\\d+)점$", "", "Suite hub · $1"]];
  var TITLE_EN = "insta-carousel — from archive discovery to an Instagram card-news carousel";
  var META_EN = {"description": "One sentence in, eight 1080×1080 Instagram carousel cards out. Discovery research, real-image sourcing, card design, PNG render, visual review and a hook-first caption, plus scripts for Instagram, LinkedIn and a blog and a publishing .ics — a Claude Agent Skill that finishes in the browser.", "og:title": "insta-carousel — from archive discovery to an Instagram card-news carousel", "og:description": "One sentence in, eight 1080×1080 Instagram carousel cards out. Discovery research, real-image sourcing, card design, PNG render, visual review and a hook-first caption, plus scripts for Instagram, LinkedIn and a blog and a publishing .ics — a Claude Agent Skill that finishes in the browser.", "twitter:title": "insta-carousel — from archive discovery to an Instagram card-news carousel", "twitter:description": "One sentence in, eight 1080×1080 Instagram carousel cards out. Discovery research, real-image sourcing, card design, PNG render, visual review and a hook-first caption, plus scripts for Instagram, LinkedIn and a blog and a publishing .ics — a Claude Agent Skill that finishes in the browser.", "og:image:alt": "insta-carousel — from archive discovery to an Instagram card-news carousel"};
  var SITE_CSS = "";

  var KO = /[\uac00-\ud7af]/;
  var KO_G = /[\uac00-\ud7af]/g;
  var script = document.currentScript || document.querySelector('script[src*="i18n.js"]');
  var ds = (script && script.dataset) || {};
  var theme = ds.theme || 'light';
  var slotSel = ds.slot || '';

  var params;
  try { params = new URLSearchParams(location.search); } catch (e) { params = null; }

  /* ── 접속 환경 자동 언어 (2026-12-08) ──────────────────────────────────────
     우선순위: ① ?lang=ko|en  ② KO|EN 을 직접 눌러 저장한 localStorage  ③ 자동 판별.
     시간대가 Asia/Seoul 이거나 브라우저 언어가 ko* 이면 한국어, 그 외(해외 시간대 +
     비한국어 브라우저)면 영어. 외부 네트워크 요청 없음 — Intl·localStorage 만 쓴다. */
  var LKEY = 'ls-lang:' + (location.pathname.split('/')[1] || 'root');
  var qLang = '', savedLang = '';
  try { qLang = String((params && params.get('lang')) || '').toLowerCase(); } catch (e) { qLang = ''; }
  try { savedLang = String(localStorage.getItem(LKEY) || '').toLowerCase(); } catch (e) { savedLang = ''; }

  function autoLang() {
    try {
      var tz = '';
      try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) { tz = ''; }
      var nl = ((navigator.languages && navigator.languages[0]) || navigator.language || '').toLowerCase();
      if (tz === 'Asia/Seoul' || nl.indexOf('ko') === 0) return 'ko';
    } catch (e) { /* noop */ }
    return 'en';
  }

  var LANG = (qLang === 'ko' || qLang === 'en') ? qLang
           : (savedLang === 'ko' || savedLang === 'en') ? savedLang
           : autoLang();
  var isEN = LANG === 'en';

  /* 자동으로 정한 언어도 주소에 반영한다 — 일부 앱 스크립트가 ?lang= 을 직접 읽어
     데이터 라벨·영문 스냅샷을 고르기 때문(예: regional-balance-finder·semi-dashboard).
     방문 기록을 늘리지 않도록 replaceState 로만 바꾼다. */
  if (!qLang) {
    try {
      var u0 = new URL(location.href);
      u0.searchParams.set('lang', LANG);
      history.replaceState(null, '', u0.pathname + (u0.search || '') + u0.hash);
    } catch (e) { /* noop */ }
  }

  /* KO|EN 을 직접 누르면 그 선택을 저장한다 — 해외에서도 한국어로 고정되고 다음 방문에도 유지된다 */
  document.addEventListener('click', function (ev) {
    var a = ev.target && ev.target.closest ? ev.target.closest('.ls a[lang], #lang-switch a[lang]') : null;
    if (!a) return;
    var v = String(a.getAttribute('hreflang') || a.getAttribute('lang') || '').toLowerCase();
    if (v !== 'ko' && v !== 'en') return;
    try { localStorage.setItem(LKEY, v); } catch (e) { /* noop */ }
  }, true);

  function norm(s) { return String(s == null ? '' : s).replace(/\s+/g, ' ').trim(); }

  function lookup(s) {
    var k = norm(s);
    if (!k || !KO.test(k)) return null;
    return Object.prototype.hasOwnProperty.call(DICT, k) ? DICT[k] : null;
  }

  /* Dynamic strings (counts, dates, numbers) — an ordered rule list per site. */
  /* 억원 → KRW with a readable magnitude (437억원 → KRW 43.7bn, 74,000억원 → KRW 7.4tn). */
  function eok(n) {
    if (!isFinite(n)) return null;
    var v, u;
    if (n >= 10000) { v = n / 10000; u = 'tn'; }
    else if (n >= 10) { v = n / 10; u = 'bn'; }
    else { v = n * 100; u = 'm'; }
    var d = v >= 100 ? 0 : 1;
    return 'KRW ' + v.toFixed(d).replace(/\.0$/, '') + u;
  }

  function ruleify(s) {
    if (!KO.test(s)) return null;
    var out = s;
    for (var i = 0; i < RULES.length; i++) {
      var r = RULES[i], fmt = r[3] || '';
      try {
        if (fmt === 'eok') {
          out = out.replace(new RegExp(r[0], r[1] || 'g'), function (m, g1) {
            var t = eok(parseFloat(String(g1).replace(/,/g, '')));
            return t == null ? m : t;
          });
        } else {
          out = out.replace(new RegExp(r[0], r[1] || 'g'), r[2]);
        }
      } catch (e) { /* noop */ }
    }
    /* Accept a partial rule pass when most of the Korean is gone — the echo of a
       user's own query (?q=진료기록부) legitimately stays in Korean. */
    if (out === s) return null;
    var before = (s.match(KO_G) || []).length, after = (out.match(KO_G) || []).length;
    return !after || after <= before * 0.4 ? out : null;
  }

  var ATTRS = ['placeholder', 'aria-label', 'title', 'alt', 'aria-description'];

  function applyAttrs(root) {
    var els = root.querySelectorAll('[placeholder],[aria-label],[title],[alt],[aria-description]');
    for (var i = 0; i < els.length; i++) {
      var el = els[i];
      for (var j = 0; j < ATTRS.length; j++) {
        var a = ATTRS[j], v = el.getAttribute(a);
        if (!v || !KO.test(v)) continue;
        var t = lookup(v) || ruleify(v);
        if (t != null) el.setAttribute(a, t);
      }
    }
  }

  /* A text node inside <pre>/<code> can hold several lines; translate line by line so the
     terminal layout and its indentation survive. */
  function applyLines(n) {
    var raw = n.nodeValue;
    if (raw.indexOf('\n') < 0) return null;
    var lines = raw.split('\n'), hit = false;
    for (var i = 0; i < lines.length; i++) {
      var m = lines[i].match(/^(\s*)([\s\S]*?)(\s*)$/);
      if (!m || !KO.test(m[2])) continue;
      var t = lookup(m[2]) || ruleify(m[2]);
      if (t != null) { lines[i] = m[1] + t + m[3]; hit = true; }
    }
    return hit ? lines.join('\n') : null;
  }

  function applyTextNodes(root) {
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null);
    var jobs = [], n, t, r;
    while ((n = walker.nextNode())) {
      if (!n.nodeValue || !KO.test(n.nodeValue)) continue;
      t = lookup(n.nodeValue);
      if (t != null) { jobs.push([n, t, 1]); continue; }
      var pl = applyLines(n);
      if (pl != null) { jobs.push([n, pl, 0]); continue; }
      r = ruleify(n.nodeValue);
      if (r != null) jobs.push([n, r, 0]);
    }
    for (var i = 0; i < jobs.length; i++) {
      if (!jobs[i][2]) { jobs[i][0].nodeValue = jobs[i][1]; continue; }
      var raw = jobs[i][0].nodeValue;
      var lead = (raw.match(/^\s*/) || [''])[0];
      var trail = (raw.match(/\s*$/) || [''])[0];
      jobs[i][0].nodeValue = lead + jobs[i][1] + trail;
    }
  }

  /* Block pass: a sentence split by inline markup (<b>, <br>, <em>) is matched whole.
     Interactive or media descendants are never replaced unless the EN edition carries
     its own <a> markup, so links, buttons, images and players keep working. */
  var BLOCK_SEL = 'h1,h2,h3,h4,h5,h6,p,li,td,th,summary,figcaption,dt,dd,blockquote,caption,label,div,strong,em,b,small';
  var GUARD = 'a,button,input,select,textarea,img,svg,video,iframe,audio,[role="button"],[onclick]';

  function applyBlocks(root) {
    var els = root.querySelectorAll(BLOCK_SEL);
    for (var i = 0; i < els.length; i++) {
      var el = els[i];
      if (!el.children.length) continue;
      if (!KO.test(el.textContent)) continue;
      var t = lookup(el.innerText) || lookup(el.textContent);
      if (t == null) continue;
      if (el.querySelector(GUARD) && t.indexOf('<a ') === -1 && t.indexOf('<button') === -1) continue;
      el.innerHTML = t;
    }
  }

  function setMeta() {
    if (!isEN) return;
    if (TITLE_EN && document.title !== TITLE_EN) document.title = TITLE_EN;
    for (var k in META_EN) {
      if (!Object.prototype.hasOwnProperty.call(META_EN, k)) continue;
      var el = document.querySelector('meta[name="' + k + '"],meta[property="' + k + '"]');
      if (el) el.setAttribute('content', META_EN[k]);
    }
  }

  function applyAll() {
    applyBlocks(document.body);
    applyTextNodes(document.body);
    applyAttrs(document.body);
    setMeta();
    document.documentElement.lang = 'en';
    document.documentElement.setAttribute('data-lang', 'en');
  }

  /* ── KO/EN control — header slot, fixed pill as fallback ─────────────────── */
  var CSS = '' +
    '.ls{--ls-line:rgba(127,127,127,.42);--ls-hover:rgba(127,127,127,.14);--ls-on:rgba(127,127,127,.20);' +
    '--ls-ink:#0f172a;color:var(--ls-ink);' +
    'display:inline-flex;align-items:center;gap:0;flex:0 0 auto;padding:2px;border:1px solid var(--ls-line);' +
    'border-radius:999px;font:800 12px/1 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;' +
    'letter-spacing:.04em;vertical-align:middle}' +
    '.ls[data-ink="light"]{--ls-ink:#f5f7fa;--ls-line:rgba(255,255,255,.30);--ls-hover:rgba(255,255,255,.12);--ls-on:rgba(255,255,255,.18)}' +
    '.ls a{display:inline-flex;align-items:center;justify-content:center;min-width:44px;min-height:44px;padding:0 10px;' +
    'border-radius:999px;color:var(--ls-ink);text-decoration:none;transition:background-color .18s,color .18s}' +
    '.ls a:hover{background:var(--ls-hover)}' +
    '.ls a:focus-visible{outline:2px solid currentColor;outline-offset:2px}' +
    '.ls a[aria-current="true"]{background:var(--ls-on);text-decoration:underline;text-underline-offset:3px;text-decoration-thickness:2px}' +
    '.ls-sep{width:1px;height:14px;background:var(--ls-line)}' +
    '.ls .ls-d{display:contents}' +
    '.ls .ls-m{display:none}' +
    '@media (max-width:640px){.ls .ls-d{display:none}.ls .ls-m{display:inline-flex}}' +
    '#ls-fixed{position:fixed;left:12px;bottom:calc(12px + env(safe-area-inset-bottom));z-index:2147483000;' +
    'background:rgba(18,22,30,.86);color:#f8fafc;--ls-ink:#f8fafc;--ls-line:rgba(255,255,255,.32);' +
    '--ls-hover:rgba(255,255,255,.14);--ls-on:rgba(255,255,255,.22);' +
    '-webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);box-shadow:0 6px 22px rgba(0,0,0,.28)}' +
    '#ls-fixed[data-inv="1"]{background:rgba(255,255,255,.92);color:#0f172a;--ls-ink:#0f172a;' +
    '--ls-line:rgba(15,23,42,.18);--ls-hover:rgba(15,23,42,.06);--ls-on:rgba(15,23,42,.12)}' +
    '@media print{.ls,#ls-fixed{display:none}}';

  function hrefFor(lang) {
    var u;
    try { u = new URL(location.href); } catch (e) { return lang === 'en' ? '?lang=en' : '?'; }
    /* KO 도 ?lang=ko 로 남긴다 — 해외 접속자가 링크를 복사·북마크해도 한국어로 고정된다 */
    u.searchParams.set('lang', lang === 'en' ? 'en' : 'ko');
    return u.pathname + (u.search || '') + u.hash;
  }

  function esc(s) { return String(s).replace(/"/g, '%22').replace(/</g, '%3C'); }

  function buildSwitch() {
    if (document.getElementById('ls-fixed') || document.querySelector('.ls')) return;
    var st = document.createElement('style');
    st.textContent = CSS + SITE_CSS;
    document.head.appendChild(st);

    var box = document.createElement('div');
    box.className = 'ls';
    box.setAttribute('data-ink', ds.ink || 'dark');
    box.setAttribute('role', 'group');
    box.setAttribute('aria-label', isEN ? 'Language' : 'Language / 언어');
    box.innerHTML =
      '<span class="ls-d">' +
      '<a href="' + esc(hrefFor('ko')) + '" lang="ko" hreflang="ko"' + (isEN ? '' : ' aria-current="true"') + '>KO</a>' +
      '<span class="ls-sep" aria-hidden="true"></span>' +
      '<a href="' + esc(hrefFor('en')) + '" lang="en" hreflang="en"' + (isEN ? ' aria-current="true"' : '') + '>EN</a>' +
      '</span>' +
      '<a class="ls-m" href="' + esc(hrefFor(isEN ? 'ko' : 'en')) + '" lang="' + (isEN ? 'ko' : 'en') + '"' +
      ' hreflang="' + (isEN ? 'ko' : 'en') + '" aria-label="' + (isEN ? 'View in Korean' : 'View in English') + '">' +
      (isEN ? 'KO' : 'EN') + '</a>';

    var host = null;
    if (slotSel) {
      try { host = document.querySelector(slotSel); } catch (e) { host = null; }
    }
    if (host) {
      host.appendChild(box);
    } else {
      box.id = 'ls-fixed';
      document.body.appendChild(box);
    }
  }

  function start() {
    if (isEN) applyAll();
    buildSwitch();
    if (!isEN) return;
    // dynamic content (React views, hub-nav, tab panels) — re-apply as it appears
    var pending = false;
    var obs = new MutationObserver(function () {
      if (pending) return;
      pending = true;
      setTimeout(function () { pending = false; applyAll(); }, 60);
    });
    obs.observe(document.body, { childList: true, subtree: true, characterData: true });
  }

  function boot() {
    var delay = Number(ds.delay || 0);
    if (ds.when === 'load') setTimeout(start, delay || 150);
    else start();
  }
  if (document.readyState === 'complete') boot();
  else if (ds.when === 'load') window.addEventListener('load', boot);
  else if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
