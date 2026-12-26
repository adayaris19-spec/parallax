// PARALLAX email templates: the weekly email (everyone) and the goal update alert (Plus).
// Pure functions of their data, so the digest function and the local mockups render the same HTML.
// Tables and inline styles for Gmail and Outlook; a small <style> adds dark mode where the client
// supports prefers-color-scheme (Apple Mail, iOS Mail, Outlook apps), and others keep the light look.

export const esc = (s: unknown) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]!));

// Numbers in a claim, separators removed; years are ignored. Every number shown must be in the post.
export const numbersIn = (s: string) => [...String(s ?? "").matchAll(/\d[\d,.\u202f\u00a0]*\d|\d/g)].map((m) => m[0].replace(/[,\u202f\u00a0]/g, "").replace(/\.$/, "")).filter((n) => !/^(19|20)\d\d$/.test(n));
const flat = (s: string) => String(s ?? "").replace(/(\d)[,\u202f\u00a0 ](?=\d{3}\b)/g, "$1");
export const backed = (claim: string, ...texts: string[]) => { const have = new Set(numbersIn(flat(texts.join(" ")))); return numbersIn(flat(claim)).every((n) => have.has(n)); }; // whole numbers only: "2" is not backed by "200"

const F = "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif";
const MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace";
const C = { bg: "#EEF0F6", card: "#FFFFFF", ink: "#111214", ink2: "#3C3F45", muted: "#73767E", line: "#E7E8EE", sunk: "#F4F5F9", acc: "#3D4BF2", red: "#D9434A", amber: "#B26A00", green: "#14804F" };

// Dark mode: classes on the elements, colours swapped with !important (inline styles stay the light fallback).
const STYLE = `<style>
:root{color-scheme:light dark;supported-color-schemes:light dark}
@media (prefers-color-scheme:dark){
 .px-bg{background:#0C0D11 !important;background-image:radial-gradient(120% 60% at 50% 0%,#1B1E33 0%,#0C0D11 70%) !important}
 .px-card{background:#17181E !important;border-color:#2A2C35 !important;box-shadow:none !important}
 .px-sunk{background:#1F2028 !important;border-color:#2A2C35 !important}
 .px-ink{color:#F2F3F7 !important}.px-ink2{color:#C9CBD3 !important}.px-muted{color:#8E919B !important}
 .px-line{border-color:#2A2C35 !important}.px-acc{color:#8F99FF !important}
 .px-btn{background:#F2F3F7 !important;color:#111214 !important}
 .px-chip{background:#262833 !important}
 .px-k-acc{color:#9AA3FF !important}.px-k-red{color:#FF8A8F !important}.px-k-amber{color:#F2B451 !important}.px-k-green{color:#5FD69B !important}.px-k-ink{color:#C9CBD3 !important}
}
@media (max-width:480px){.px-pad{padding-left:20px !important;padding-right:20px !important}.px-h1{font-size:23px !important}.px-num{font-size:40px !important}}
</style>`;

const kicker = (s: string, color = C.muted) => `<div class="${color === C.acc ? "px-acc" : "px-muted"}" style="font:600 11px/1.4 ${MONO};letter-spacing:.12em;text-transform:uppercase;color:${color};margin:0 0 10px">${s}</div>`;
const KCLASS: Record<string, string> = { [C.acc]: "px-k-acc", [C.red]: "px-k-red", [C.amber]: "px-k-amber", [C.green]: "px-k-green" };
const chip = (s: string, color = C.ink2) => `<span class="px-chip ${KCLASS[color] ?? "px-k-ink"}" style="display:inline-block;font:600 11.5px/1 ${F};padding:5px 9px;border-radius:999px;background:${C.sunk};color:${color}">${s}</span>`;
const button = (href: string, text: string) => `<a class="px-btn" href="${esc(href)}" style="display:inline-block;background:${C.ink};color:#FFFFFF;text-decoration:none;font:600 15px/1 ${F};padding:15px 26px;border-radius:999px">${text}</a>`;
const row = (inner: string, top = 26) => `<tr><td class="px-pad" style="padding:${top}px 28px 0">${inner}</td></tr>`;
const rule = `<tr><td class="px-pad" style="padding:26px 28px 0"><div class="px-line" style="border-top:1px solid ${C.line};height:1px;line-height:1px;font-size:0">&nbsp;</div></td></tr>`;

function shell(o: { title: string; pre: string; label: string; body: string; footer: string }) {
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light dark"><meta name="supported-color-schemes" content="light dark"><title>${esc(o.title)}</title>${STYLE}</head>
<body class="px-bg" style="margin:0;padding:0;min-height:100vh;background:${C.bg};background-image:radial-gradient(120% 60% at 50% 0%,#DDE2FF 0%,${C.bg} 70%)">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;color:transparent">${esc(o.pre)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td align="center" style="padding:22px 12px 28px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px"><tr><td style="padding:0 6px 14px">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td class="px-ink" style="font:700 16px/1 ${F};color:${C.ink};letter-spacing:-.01em">Parallax</td><td align="right" class="px-muted" style="font:12.5px/1 ${F};color:${C.muted}">${esc(o.label)}</td></tr></table></td></tr></table>
<table class="px-card" role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;background:${C.card};border:1px solid ${C.line};border-radius:24px;box-shadow:0 12px 40px rgba(30,40,90,.10)">
${o.body}
<tr><td style="padding:0 0 30px"></td></tr></table>
<p class="px-muted" style="max-width:520px;font:12px/1.6 ${F};color:#9497A0;margin:18px auto 0;text-align:center">${o.footer}</p>
</td></tr></table></body></html>`;
}

export type Post = { id: number; goal: string; headline: string; url: string; source?: { label: string; url: string } };
type Common = { site: string; weekOf: string; plus: boolean; unsub: string; settings: string; address?: string };
export type WeeklyA = Common & { mode: "number"; value: string; line: string; catch: string | null; subject: string; preview: string; post: Post; more: Post[] };
export type WeeklyB = Common & { mode: "scoreboard"; counts: { advance: number; setback: number; promise: number }; win?: Post; flop?: Post; wrong?: Post; subject: string; preview: string };

const meta = (p: Post) => `<div style="margin-top:4px"><span class="px-muted" style="font:600 12.5px/1.4 ${F};color:${C.muted}">@${esc(p.goal.replace(/^@/, ""))}</span>${p.source ? ` · <a href="${esc(p.source.url)}" class="px-muted" style="font:12.5px/1.4 ${F};color:${C.muted}">${esc(p.source.label)}</a>` : ""}</div>`;
const item = (p: Post, first = true) => `<table role="presentation" width="100%" cellpadding="0" cellspacing="0"${first ? "" : ` class="px-line" style="border-top:1px solid ${C.line}"`}><tr><td style="padding:${first ? 2 : 13}px 0 13px">
  <a href="${esc(p.url)}" class="px-ink" style="font:600 16px/1.4 ${F};color:${C.ink};text-decoration:none">${esc(p.headline)}</a>${meta(p)}</td></tr></table>`;

// The weekly email: A "the number" (one surprising, sourced figure) or B "the scoreboard" (the week's
// counts, its best win, biggest flop and a forecast that missed). Under 100 words either way.
export function weeklyEmail(w: WeeklyA | WeeklyB) {
  const body: string[] = [];
  if (w.mode === "number") {
    body.push(row(`${kicker("Number of the week", C.acc)}<div class="px-ink" style="font:700 60px/1.02 ${MONO};color:${C.ink};letter-spacing:-.04em">${esc(w.value)}</div>
      <a href="${esc(w.post.url)}" class="px-ink" style="display:block;font:600 18px/1.36 ${F};color:${C.ink};margin:14px 0 0;text-decoration:none">${esc(w.line)}</a>
      ${w.catch ? `<div class="px-ink2" style="font:15px/1.5 ${F};color:${C.ink2};margin-top:6px">The catch: ${esc(w.catch.replace(/^the catch:\s*/i, ""))}</div>` : ""}${meta(w.post)}`, 30));
    if (w.more.length) body.push(row(`${kicker(w.more.length === 1 ? "One more" : "Two more")}${w.more.slice(0, 2).map((p, i) => item(p, !i)).join("")}`, 26));
  } else {
    const n = w.counts, tile = (v: number, l: string, color: string) => `<td class="px-sunk" style="background:${C.sunk};border-radius:16px;padding:16px 6px;text-align:center"><div class="px-ink" style="font:700 38px/1 ${MONO};color:${color}">${v}</div><div class="px-muted" style="font:12.5px/1.3 ${F};color:${C.muted};margin-top:6px">${l}</div></td>`;
    body.push(row(`${kicker("The week on Parallax", C.acc)}<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>${tile(n.advance, n.advance === 1 ? "advance" : "advances", C.ink)}<td width="8"></td>${tile(n.setback, n.setback === 1 ? "setback" : "setbacks", C.red)}<td width="8"></td>${tile(n.promise, n.promise === 1 ? "promise judged" : "promises judged", C.amber)}</tr></table>`, 30));
    for (const [label, p] of [["Best win", w.win], ["Biggest flop", w.flop], ["A forecast that missed", w.wrong]] as const) if (p) body.push(row(`${kicker(label)}${item(p)}`, 22));
  }
  body.push(row(`<div style="text-align:center">${button(`${w.site}#/`, "See the week on Parallax")}</div>`, 26));
  if (!w.plus) body.push(row(`<div class="px-muted" style="font:13px/1.5 ${F};color:${C.muted};text-align:center">Plus can email you the day a goal you follow moves.</div>`, 16));
  const footer = `Parallax, every Monday. You get this because you have a Parallax account.<br><a href="${esc(w.unsub)}" class="px-muted" style="color:${C.muted}">Unsubscribe</a> · <a href="${esc(w.settings)}" class="px-muted" style="color:${C.muted}">Email settings</a>${w.address ? `<br>Parallax · ${esc(w.address)}` : ""}`;
  return { subject: w.subject, html: shell({ title: w.subject, pre: w.preview, label: `Week of ${w.weekOf}`, body: body.join(""), footer }) };
}

export type Update = { kind: string; goal: string; headline: string; body: string; url: string; status?: string };
export type Alert = { site: string; date: string; updates: Update[]; unsub: string; settings: string; address?: string };
const KIND: Record<string, [string, string]> = {
  solved: ["Problem solved", C.green], bottleneck: ["New bottleneck", C.red], setback: ["Setback", C.red],
  advance: ["Advance", C.acc], promise: ["Promise check", C.amber],
};

export function alertEmail(a: Alert) {
  const n = a.updates.length;
  const goals = [...new Set(a.updates.map((u) => u.goal.replace(/^@/, "")))];
  const subject = n === 1 ? `@${goals[0]}: ${a.updates[0].headline}` : `${n} updates on ${goals.length === 1 ? `@${goals[0]}` : `${goals.length} goals you follow`}`;
  const body: string[] = [];
  body.push(row(`${kicker(n === 1 ? "An update on a goal you follow" : `Today on goals you follow · ${n} updates`, C.acc)}`, 28));
  a.updates.forEach((u, i) => {
    const [label, color] = KIND[u.kind] ?? ["Update", C.ink2];
    if (i) body.push(rule);
    body.push(row(`<div style="margin:0 0 10px">${chip(label, color)} <span class="px-muted" style="font:600 12.5px/1 ${F};color:${C.muted}">@${esc(u.goal.replace(/^@/, ""))}</span></div>
      <a href="${esc(u.url)}" class="px-ink" style="display:block;font:700 19px/1.32 ${F};color:${C.ink};text-decoration:none;letter-spacing:-.01em">${esc(u.headline)}</a>
      <div class="px-ink2" style="font:15px/1.55 ${F};color:${C.ink2};margin-top:8px">${esc(u.body)}</div>
      <div style="margin-top:10px"><a href="${esc(u.url)}" class="px-acc" style="font:600 14px/1 ${F};color:${C.acc};text-decoration:none">Sources and details →</a></div>`, i ? 22 : 4));
  });
  body.push(row(`<div style="text-align:center">${button(`${a.site}#/following`, "Open your goals")}</div>`, 28));
  const footer = `You get this because email alerts are on for the goals you follow (Parallax Plus). At most one email a day.<br><a href="${esc(a.unsub)}" class="px-muted" style="color:${C.muted}">Turn off alert emails</a> · <a href="${esc(a.settings)}" class="px-muted" style="color:${C.muted}">Email settings</a>${a.address ? `<br>Parallax · ${esc(a.address)}` : ""}`;
  return { subject, html: shell({ title: subject, pre: a.updates.map((u) => u.headline).join(" · "), label: a.date, body: body.join(""), footer }) };
}
