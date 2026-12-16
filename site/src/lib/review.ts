// 주간·월간 회고 마크다운(결정론적 생성물)에서 목록용 숫자만 뽑는다. 형식이 달라지면 "–"로 남는다.
export type ReviewSummary = {
  start: string;
  end: string;
  records: number | null;
  kospi: number | null;
  nasdaq: number | null;
  top: { name: string; pct: number } | null;
  bottom: { name: string; pct: number } | null;
};

const toNum = (s: string | undefined) => {
  if (!s) return null;
  const n = Number(s.replace(/[,%\s]/g, "").replace("−", "-"));
  return Number.isFinite(n) ? n : null;
};

function tableAfter(body: string, heading: string) {
  const i = body.indexOf(heading);
  if (i < 0) return [] as string[][];
  const rest = body.slice(i + heading.length).split("\n## ")[0];
  return rest
    .split("\n")
    .filter((l) => l.trim().startsWith("|") && !/^\|\s*-/.test(l.trim()))
    .slice(1)
    .map((l) => l.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim()));
}

const isStock = (name: string) => !/\((\^|[A-Z]+=X)/.test(name);
const shortName = (name: string) => name.replace(/\s*\([^)]*\)\s*$/, "");

export function summarizeReview(body = ""): ReviewSummary {
  const period = /기준 기간:\*\*\s*([\d-]+)\s*~\s*([\d-]+)/.exec(body);
  const records = /(\d+)개 수집 기록/.exec(body);
  const idx = tableAfter(body, "## 주요 지수·환율 기록");
  const chg = (ticker: string) => toNum(idx.find((r) => r[0].includes(ticker))?.at(-1));
  const pick = (heading: string) => {
    const row = tableAfter(body, heading).find((r) => isStock(r[0]));
    const pct = toNum(row?.at(-1));
    return row && pct != null ? { name: shortName(row[0]), pct } : null;
  };
  return {
    start: period?.[1] ?? "",
    end: period?.[2] ?? "",
    records: records ? Number(records[1]) : null,
    kospi: chg("^KS11"),
    nasdaq: chg("^IXIC"),
    top: pick("## 변화폭 상위 종목"),
    bottom: pick("## 변화폭 하위 종목"),
  };
}
