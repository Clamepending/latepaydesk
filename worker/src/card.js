// Anonymous counts for the "Before I start" card (/tools/before-i-start/).
// A daily total per event and method. The card itself lives in the link's fragment and never
// reaches this server: an event with any other field is refused.
// Must match EVENTS in landing/_src/card.js (worker/test/card.test.js checks).
export const CARD_EVENTS = {
  card_create: ["copy", "mail", "native"], // how the freelancer took the link
  card_open: [""],                         // a question card was opened
  card_answer: ["text", "link"],           // how the client took the answers
  card_checklist: [""],                    // answers were turned into a checklist
};

// {"name":"card_create","method":"copy"} or {"name":"card_open"}. Returns null if malformed.
export function validCard(d) {
  if (!d || typeof d.name !== "string" || !Object.hasOwn(CARD_EVENTS, d.name)) return null;
  const methods = CARD_EVENTS[d.name];
  const plain = methods[0] === "";
  if (Object.keys(d).sort().join(",") !== (plain ? "name" : "method,name")) return null;
  if (plain) return { name: d.name, method: "" };
  return typeof d.method === "string" && methods.includes(d.method) ? { name: d.name, method: d.method } : null;
}

export async function logCard(env, c, now) {
  await env.DB.prepare(
    `INSERT INTO card_events (day, name, method, n) VALUES (?1, ?2, ?3, 1)
     ON CONFLICT (day, name, method) DO UPDATE SET n = n + 1`
  ).bind(new Date(now).toISOString().slice(0, 10), c.name, c.method).run();
}

const ratio = (a, b) => (b ? Math.round((a / b) * 1000) / 1000 : null);

// The "card" block of /api/count. ask_visits and reply_visits are arrivals through the two kinds of
// card link; "engaged" ones had a tap, key or scroll, so they leave out automated link checks.
export async function cardReport(DB) {
  const rows = (await DB.prepare("SELECT day, name, method, n FROM card_events ORDER BY day, name, method").all()).results || [];
  const out = { by_day: {} };
  for (const [name, methods] of Object.entries(CARD_EVENTS)) {
    const mine = rows.filter((r) => r.name === name);
    const block = { total: mine.reduce((n, r) => n + Number(r.n), 0) };
    if (methods[0] !== "") {
      for (const m of methods) block[m] = mine.filter((r) => r.method === m).reduce((n, r) => n + Number(r.n), 0);
    }
    out[name] = block;
  }
  for (const r of rows) {
    const day = (out.by_day[r.day] ||= {});
    day[r.name] = (day[r.name] || 0) + Number(r.n);
  }
  out.opens_per_create = ratio(out.card_open.total, out.card_create.total);
  out.answers_per_open = ratio(out.card_answer.total, out.card_open.total);
  for (const [key, source] of [["ask_visits", "card-ask"], ["reply_visits", "card-reply"]]) {
    const n = async (table) => Number((await DB.prepare(`SELECT COALESCE(SUM(n), 0) AS n FROM ${table} WHERE source = ?1`).bind(source).first())?.n ?? 0);
    out[key] = { total: await n("visits"), engaged: await n("engaged") };
  }
  return out;
}
