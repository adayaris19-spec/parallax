// PARALLAX email templates: the weekly email (everyone) and the goal update alert (Plus).
// Pure functions of their data, so the digest function and the local mockups render the same HTML.
// Tables and inline styles for Gmail and Outlook; a small <style> adds dark mode where the client
// supports prefers-color-scheme (Apple Mail, iOS Mail, Outlook apps), and others keep the light look.

export const esc = (s: unknown) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]!));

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
}
@media (max-width:480px){.px-pad{padding-left:20px !important;padding-right:20px !important}.px-h1{font-size:23px !important}.px-num{font-size:40px !important}}
</style>`;

const kicker = (s: string, color = C.muted) => `<div class="${color === C.acc ? "px-acc" : "px-muted"}" style="font:600 11px/1.4 ${MONO};letter-spacing:.12em;text-transform:uppercase;color:${color};margin:0 0 10px">${s}</div>`;
const chip = (s: string, color = C.ink2) => `<span class="px-chip" style="display:inline-block;font:600 11.5px/1 ${F};padding:5px 9px;border-radius:999px;background:${C.sunk};color:${color}">${s}</span>`;
const button = (href: string, text: string) => `<a class="px-btn" href="${esc(href)}" style="display:inline-block;background:${C.ink};color:#FFFFFF;text-decoration:none;font:600 15px/1 ${F};padding:15px 26px;border-radius:999px">${text}</a>`;
const row = (inner: string, top = 26) => `<tr><td class="px-pad" style="padding:${top}px 28px 0">${inner}</td></tr>`;
const rule = `<tr><td class="px-pad" style="padding:26px 28px 0"><div class="px-line" style="border-top:1px solid ${C.line};height:1px;line-height:1px;font-size:0">&nbsp;</div></td></tr>`;

function shell(o: { title: string; pre: string; label: string; body: string; footer: string }) {
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light dark"><meta name="supported-color-schemes" content="light dark"><title>${esc(o.title)}</title>${STYLE}</head>
<body class="px-bg" style="margin:0;padding:0;background:${C.bg};background-image:radial-gradient(120% 60% at 50% 0%,#DDE2FF 0%,${C.bg} 70%)">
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

export type Move = { goal: string; slug?: string; short: string; text?: string; url: string };
export type Num = { value: string; label: string; source: string; url: string; goal: string; goalUrl: string };
export type Mine = { goal: string; url: string; line: string; quiet: boolean; when?: string };
export type Weekly = {
  site: string; weekOf: string; headline: string; headlineUrl: string; tldr: string[]; moves: Move[];
  number: Num | null; mine: Mine[]; plus: boolean; unsub: string; settings: string; address?: string;
};

export function weeklyEmail(w: Weekly) {
  const subject = w.headline;
  const pre = w.tldr[0] ?? "The week in progress on Parallax.";
  const body: string[] = [];
  // The week's one biggest move.
  body.push(row(`${kicker("This week’s biggest move", C.acc)}<a href="${esc(w.headlineUrl)}" class="px-ink px-h1" style="display:block;font:800 26px/1.22 ${F};color:${C.ink};letter-spacing:-.02em;text-decoration:none">${esc(w.headline)}</a>`, 30));
  // In 30 seconds.
  if (w.tldr.length) body.push(row(`${kicker("This week in 30 seconds")}<table role="presentation" width="100%" cellpadding="0" cellspacing="0">${w.tldr.slice(0, 5).map((t) => `<tr><td width="18" valign="top" class="px-acc" style="font:700 15px/1.55 ${F};color:${C.acc};padding:5px 0">•</td><td class="px-ink2" style="font:15px/1.55 ${F};color:${C.ink2};padding:5px 0">${esc(t)}</td></tr>`).join("")}</table>`, 22));
  // Top moves: one line each, goal, link.
  if (w.moves.length) {
    body.push(rule);
    body.push(row(`${kicker("Top moves")}${w.moves.slice(0, 5).map((m, i) => `<table role="presentation" width="100%" cellpadding="0" cellspacing="0"${i ? ` class="px-line" style="border-top:1px solid ${C.line}"` : ""}><tr><td style="padding:${i ? 13 : 2}px 0 13px">
      <a href="${esc(m.url)}" style="text-decoration:none;display:block"><span class="px-muted" style="font:600 12.5px/1.4 ${F};color:${C.muted}">@${esc(m.goal.replace(/^@/, ""))}</span><br>
      <span class="px-ink" style="font:600 16px/1.4 ${F};color:${C.ink}">${esc(m.short)}</span> <span class="px-acc" style="font:600 15px/1 ${F};color:${C.acc}">→</span></a></td></tr></table>`).join("")}`, 22));
  }
  // Number of the week (a curated, sourced figure from a goal's briefing).
  if (w.number) {
    const n = w.number;
    body.push(row(`<table class="px-sunk" role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:${C.sunk};border:1px solid ${C.line};border-radius:18px"><tr><td style="padding:20px 22px">
      ${kicker("Number of the week")}<div class="px-ink px-num" style="font:700 46px/1.05 ${MONO};color:${C.ink};letter-spacing:-.03em">${esc(n.value)}</div>
      <div class="px-ink2" style="font:15px/1.5 ${F};color:${C.ink2};margin:8px 0 10px">${esc(n.label)} · <a href="${esc(n.goalUrl)}" class="px-acc" style="color:${C.acc};text-decoration:none">@${esc(n.goal.replace(/^@/, ""))}</a></div>
      <div class="px-muted" style="font:12.5px/1.4 ${F};color:${C.muted}">Source: <a href="${esc(n.url)}" class="px-muted" style="color:${C.muted}">${esc(n.source)}</a></div></td></tr></table>`, 24));
  }
  // The goals this reader follows.
  body.push(rule);
  body.push(row(`${kicker("Your goals")}${w.mine.length ? w.mine.map((m, i) => `<table role="presentation" width="100%" cellpadding="0" cellspacing="0"${i ? ` class="px-line" style="border-top:1px solid ${C.line}"` : ""}><tr><td style="padding:${i ? 12 : 2}px 0 12px">
      <a href="${esc(m.url)}" style="text-decoration:none;display:block"><span class="px-ink" style="font:600 15px/1.4 ${F};color:${C.ink}">@${esc(m.goal.replace(/^@/, ""))}</span> ${m.quiet ? chip("Quiet week", C.muted) : ""}<br>
      <span class="px-ink2" style="font:14.5px/1.5 ${F};color:${C.ink2}">${m.quiet ? `Last update${m.when ? ` (${esc(m.when)})` : ""}: ` : ""}${esc(m.line)}</span></a></td></tr></table>`).join("")
    : `<div class="px-ink2" style="font:15px/1.5 ${F};color:${C.ink2}">Follow a few goals and they show up here every week. <a href="${esc(w.site)}#/" class="px-acc" style="color:${C.acc}">Find goals →</a></div>`}`, 22));
  body.push(row(`<div style="text-align:center">${button(`${w.site}#/`, "See everything on Parallax")}</div>`, 28));
  if (!w.plus) body.push(row(`<div class="px-muted" style="font:13px/1.5 ${F};color:${C.muted};text-align:center">Parallax Plus can also email you when a goal you follow changes. <a href="${esc(w.site)}#/plus" class="px-muted" style="color:${C.muted}">About Plus</a></div>`, 18));
  const footer = `You get this because you have a Parallax account. One email a week, on Mondays.<br><a href="${esc(w.unsub)}" class="px-muted" style="color:${C.muted}">Unsubscribe</a> · <a href="${esc(w.settings)}" class="px-muted" style="color:${C.muted}">Email settings</a>${w.address ? `<br>Parallax · ${esc(w.address)}` : ""}`;
  return { subject, html: shell({ title: subject, pre, label: `Week of ${w.weekOf}`, body: body.join(""), footer }) };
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
