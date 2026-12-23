// 홈 '한눈에'(컨트롤 센터) 공용 헬퍼.
// 시장 지도 배치·색은 뉴스톡 CapMap(주인 코드)의 방식을 옮겨 왔다:
//  - squarified treemap (Bruls·Huizing·van Wijk 2000) — 칸이 되도록 정사각형에 가깝게
//  - 등락 폭에 비례해 이어지는 진하기(12~90%), 글자 대비 4.5:1 을 못 맞추는 60~75% 구간은 건너뜀(이 사이트의 지도 색 기준으로 다시 잰 값)

export type Rect = { i: number; x: number; y: number; w: number; h: number };

/** 칸 나누기. values 는 큰 것부터. 돌려주는 값: [{ i, x, y, w, h }] (width·height 와 같은 단위) */
export function squarify(values: number[], width: number, height: number): Rect[] {
  const total = values.reduce((s, v) => s + v, 0);
  if (!total || width <= 0 || height <= 0) return [];
  const scale = (width * height) / total;
  const areas = values.map((v, i) => ({ i, a: v * scale }));
  const out: Rect[] = [];
  let x = 0, y = 0, w = width, h = height;
  const worst = (row: { a: number }[], len: number) => {
    const s = row.reduce((t, r) => t + r.a, 0);
    const mx = Math.max(...row.map((r) => r.a));
    const mn = Math.min(...row.map((r) => r.a));
    return Math.max((len * len * mx) / (s * s), (s * s) / (len * len * mn));
  };
  const place = (row: { i: number; a: number }[]) => {
    const s = row.reduce((t, r) => t + r.a, 0);
    if (w >= h) {
      const cw = s / h;
      let cy = y;
      row.forEach((r) => { const rh = r.a / cw; out.push({ i: r.i, x, y: cy, w: cw, h: rh }); cy += rh; });
      x += cw; w -= cw;
    } else {
      const rh = s / w;
      let cx = x;
      row.forEach((r) => { const rw = r.a / rh; out.push({ i: r.i, x: cx, y, w: rw, h: rh }); cx += rw; });
      y += rh; h -= rh;
    }
  };
  let row: { i: number; a: number }[] = [];
  let k = 0;
  while (k < areas.length) {
    const len = Math.min(w, h);
    const next = [...row, areas[k]];
    if (row.length === 0 || worst(next, len) <= worst(row, len)) { row = next; k += 1; }
    else { place(row); row = []; }
  }
  if (row.length) place(row);
  return out;
}

/** 등락률 → 지도 칸 색 단계. cls: up·down·flat·na, heat: 바탕에 섞는 비율(%), strong: 본문색 글자, deep: 흰 글자 */
export function capHeat(rate: number | null | undefined) {
  if (rate == null || !Number.isFinite(rate)) return { cls: "na", heat: 0, strong: false, deep: false };
  if (Math.abs(rate) < 0.05) return { cls: "flat", heat: 0, strong: false, deep: false };
  let heat = Math.round(12 + Math.pow(Math.min(1, Math.abs(rate) / 5), 0.8) * 78);
  if (heat > 59 && heat < 76) heat = heat < 68 ? 59 : 76;
  return { cls: rate > 0 ? "up" : "down", heat, strong: heat > 27, deep: heat >= 76 };
}

// 표기: 유니코드 마이너스(−)로 통일 (사이트 전체 등락 표기와 같음)
export const sgn = (v: number) => (v > 0 ? "+" : v < 0 ? "−" : "");
export const pct = (v: number | null | undefined, d = 2) =>
  typeof v === "number" && Number.isFinite(v) ? `${sgn(v)}${Math.abs(v).toFixed(d)}%` : "–";
export const tone = (v: number | null | undefined) =>
  typeof v === "number" && Number.isFinite(v) ? (v > 0 ? "up" : v < 0 ? "down" : "flat") : "flat";
export const md = (d?: string | null) => (d ? d.slice(5).replace("-", ".") : "");
const WD = ["일", "월", "화", "수", "목", "금", "토"];
export const weekday = (d: string) => {
  const t = new Date(d + "T00:00:00Z");
  return Number.isNaN(t.getTime()) ? "" : WD[t.getUTCDay()];
};

/** 매체가 채우지 못한 템플릿 자리표시자 제목(예: META_TITLE_QUOTE). 수집 단계(fetch_data.py)와 같은 규칙 */
export const brokenTitle = (t?: string) => !t?.trim() || /^[A-Z0-9]+(?:_[A-Z0-9]+)+$/.test(t.trim()) || /\{\{|\$\{/.test(t);

/** 브리핑을 실제로 만든 시각(KST 'HH:MM'). 예약 실행이 밀릴 수 있어 고정된 07:00 대신 쓴다. 그 날 기록이 아니면 null */
export function madeAt(quality: any, date?: string): string | null {
  if (!date || quality?.dateKst !== date) return null;
  const t = Date.parse(quality?.llm?.generatedAt ?? quality?.generatedAt ?? "");
  return Number.isFinite(t) ? new Date(t + 9 * 36e5).toISOString().slice(11, 16) : null;
}

/** 이름 글자 폭(em): 한글 0.95, 영문·숫자 0.62 (CapMap 과 같은 셈) */
export const textEm = (s: string) => [...s].reduce((t, ch) => t + (/[가-힣]/.test(ch) ? 0.95 : 0.62), 0);

// ── 브리핑 마크다운 → 홈 요약 ─────────────────────────
const stripCites = (s: string) => s.replace(/\s*\[(?:N\d+(?:,\s*)?)+\]/g, "").replace(/\s+([.,])/g, "$1");
const inlineMd = (s: string) =>
  stripCites(s)
    .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")
    .replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[c] as string)
    .replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>")
    .replace(/\*([^*]+)\*/g, "$1")
    .trim();
const stripEmoji = (s: string) => s.replace(/^[^\p{L}\p{N}(]+/u, "").trim();

export type BriefSummary = {
  dataOnly: boolean;
  reason: string | null;
  points: string[]; // 안전한 HTML(굵게만)
  link: string | null; // '연결고리 한 줄'
  sections: { title: string; anchor: string }[];
};

/** 브리핑 본문에서 '1분 요약' 항목(없으면 첫 문단)과 절 제목 목록을 뽑는다 */
export function summarizeBriefing(body: string | undefined): BriefSummary {
  const text = body ?? "";
  const lines = text.split(/\r?\n/);
  const h2s: { title: string; idx: number }[] = [];
  lines.forEach((l, idx) => { const m = /^##\s+(.+)$/.exec(l); if (m) h2s.push({ title: stripEmoji(m[1]), idx }); });
  const sections = h2s.map((h, i) => ({ title: h.title, anchor: `sec-${i + 1}` }));
  const first = h2s[0];
  const dataOnly = /데이터만 표시/.test(first?.title ?? "");
  const reason = dataOnly ? (/\(([^—)]+)\s*—/.exec(first!.title)?.[1]?.trim() ?? "AI 분석 없음") : null;
  const sectionLines = (h: { idx: number } | undefined, next?: { idx: number }) =>
    h ? lines.slice(h.idx + 1, next ? next.idx : undefined) : [];
  const sum = h2s.find((h) => /요약/.test(h.title)) ?? first;
  const sumIdx = sum ? h2s.indexOf(sum) : -1;
  const body1 = sectionLines(sum, h2s[sumIdx + 1]);
  let points: string[] = [];
  if (!dataOnly) {
    points = body1.filter((l) => /^\s*(\d+\.|[-*])\s+/.test(l)).map((l) => inlineMd(l.replace(/^\s*(\d+\.|[-*])\s+/, "")));
    if (!points.length) points = body1.filter((l) => l.trim() && !/^[|>#-]/.test(l.trim())).slice(0, 2).map(inlineMd);
  }
  const linkLine = lines.find((l) => /^>\s*\*\*연결고리/.test(l));
  const link = linkLine ? inlineMd(linkLine.replace(/^>\s*/, "").replace(/\*\*연결고리 한 줄:?\*\*:?/, "")) : null;
  return { dataOnly, reason, points: points.slice(0, 5), link, sections };
}

/** 'Gemini (gemini-3.8-flash)' → 'Gemini 3.8 Flash' (Hero 의 엔진 라벨과 같은 규칙). '없음'·빈 값이면 null */
export function engineLabel(raw?: string | null) {
  if (!raw || raw === "없음") return null;
  const mid = (raw.match(/\(([^)]+)\)/)?.[1] ?? raw).trim();
  const cap = (w: string) => w.charAt(0).toUpperCase() + w.slice(1);
  const claude = mid.match(/^claude-([a-z]+)-(\d+)-(\d+)/i);
  if (claude) return `Claude ${cap(claude[1])} ${claude[2]}.${claude[3]}`;
  if (/^gemini-/i.test(mid)) return mid.split("-").map((w) => (/^\d/.test(w) ? w : cap(w))).join(" ").replace(/ Lite\b/, "-Lite");
  return raw;
}
