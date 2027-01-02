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
// Colours are the site's own live theme tokens (index.html, "5A"), light here and dark in STYLE:
// accent = --accent, tint = --accent-soft and tintLine = --accent-line (both flattened onto the card colour,
// since Outlook ignores rgba), solved = --solved (the site's green), progress = --progress, blocked = --blocked.
const C = { bg: "#EEF0F6", card: "#FFFFFF", ink: "#111214", ink2: "#3C3F45", muted: "#73767E", line: "#E7E8EE", sunk: "#F4F5F9", acc: "#4F57E8", tint: "#F1F2FD", tintLine: "#CACDF8", red: "#B83B3A", amber: "#8F6C2C", green: "#3E9C78", solved: "#3E9C78", progress: "#8F6C2C", blocked: "#B83B3A" };
// Kind colours, from the site's status tokens: advances and solved problems --solved (green), setbacks and
// new bottlenecks --blocked, promise checks --progress.
const KIND_COLOR: Record<string, string> = { advance: C.solved, setback: C.blocked, bottleneck: C.blocked, promise: C.progress, solved: C.solved };
const KIND_LABEL: Record<string, string> = { advance: "Advance", setback: "Setback", bottleneck: "New bottleneck", promise: "Promise check", solved: "Problem solved" };

// Dark mode: classes on the elements, colours swapped with !important (inline styles stay the light fallback).
const STYLE = `<style>
:root{color-scheme:light dark;supported-color-schemes:light dark}
@media (prefers-color-scheme:dark){
 .px-bg{background:#0C0D11 !important;background-image:radial-gradient(120% 60% at 50% 0%,#1B1E33 0%,#0C0D11 70%) !important}
 .px-card{background:#17181E !important;border-color:#2A2C35 !important;box-shadow:none !important}
 .px-sunk{background:#1F2028 !important;border-color:#2A2C35 !important}
 .px-ink{color:#F2F3F7 !important}.px-ink2{color:#C9CBD3 !important}.px-muted{color:#8E919B !important}
 .px-line{border-color:#2A2C35 !important}.px-acc{color:#8F96FF !important}
 .px-btn{background:#F2F3F7 !important;color:#111214 !important}
 .px-chip{background:#262833 !important}
 .px-k-acc{color:#8F96FF !important}.px-tint{background:#191928 !important;border-color:#262856 !important}.px-num{color:#8F96FF !important}
 .px-cta{background:#8F96FF !important;color:#0B0B0D !important}
 .px-kc-advance,.px-kc-solved{color:#5BC79C !important;border-color:#5BC79C !important}.px-kc-setback,.px-kc-bottleneck{color:#F07B7A !important;border-color:#F07B7A !important}.px-kc-promise{color:#D6B477 !important;border-color:#D6B477 !important}.px-k-red{color:#F07B7A !important}.px-k-amber{color:#D6B477 !important}.px-k-green{color:#5BC79C !important}.px-k-ink{color:#C9CBD3 !important}
}
@media (max-width:480px){.px-pad{padding-left:20px !important;padding-right:20px !important}.px-h1{font-size:23px !important}.px-big{font-size:48px !important}.px-thumb{width:64px !important;height:64px !important}}
</style>`;

const kicker = (s: string, color = C.muted) => `<div class="${color === C.acc ? "px-acc" : "px-muted"}" style="font:600 11px/1.4 ${MONO};letter-spacing:.12em;text-transform:uppercase;color:${color};margin:0 0 10px">${s}</div>`;
const KCLASS: Record<string, string> = { [C.acc]: "px-k-acc", [C.red]: "px-k-red", [C.amber]: "px-k-amber", [C.green]: "px-k-green" };
const chip = (s: string, color = C.ink2) => `<span class="px-chip ${KCLASS[color] ?? "px-k-ink"}" style="display:inline-block;font:600 11.5px/1 ${F};padding:5px 9px;border-radius:999px;background:${C.sunk};color:${color}">${s}</span>`;
const button = (href: string, text: string) => `<a class="px-cta" href="${esc(href)}" style="display:inline-block;background:${C.acc};color:#FFFFFF;text-decoration:none;font:600 15px/1 ${F};padding:15px 26px;border-radius:999px">${text}</a>`;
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

export type Photo = { url: string; credit?: string; license?: string; source_url?: string };
export type Post = { id: number; goal: string; kind: string; headline: string; why?: string; url: string; source?: { label: string; url: string }; photo?: Photo };
// visitor: a confirmed email signup without an account (digest_subscribers): the free email, its own footer, no settings.
type Common = { site: string; weekOf: string; plus: boolean; unsub: string; settings: string; address?: string; visitor?: boolean };
export type WeeklyA = Common & { mode: "number"; value: string; line: string; catch: string | null; subject: string; preview: string; post: Post; more: Post[] };
export type WeeklyB = Common & { mode: "scoreboard"; counts: { advance: number; setback: number; promise: number }; win?: Post; flop?: Post; wrong?: Post; more?: Post[]; subject: string; preview: string };

// "Why it matters": the last sentence of the post's own text (posts end with why the result matters).
export const whyLine = (body: string) => { const parts = String(body ?? "").trim().split(/(?<=[.!?])\s+(?=[A-Z])/); return parts.length > 1 ? parts[parts.length - 1] : ""; };

const credit = (p: Photo) => `${p.source_url ? `<a href="${esc(p.source_url)}" class="px-muted" style="color:${C.muted}">${esc(p.credit ?? "Photo")}</a>` : esc(p.credit ?? "Photo")}${p.license ? ` · ${esc(p.license)}` : ""}`;
const tag = (kind: string, label?: string) => `<span class="px-kc-${esc(kind)}" style="font:700 10.5px/1 ${MONO};letter-spacing:.1em;text-transform:uppercase;color:${KIND_COLOR[kind] ?? C.acc}">${esc(label ?? KIND_LABEL[kind] ?? "Update")}</span>`;
const meta = (p: Post) => `<div style="margin-top:5px"><span class="px-muted" style="font:600 12.5px/1.4 ${F};color:${C.muted}">@${esc(p.goal.replace(/^@/, ""))}</span>${p.source ? ` · <a href="${esc(p.source.url)}" class="px-muted" style="font:12.5px/1.4 ${F};color:${C.muted}">${esc(p.source.label)}</a>` : ""}</div>`;
// One story: a colour bar for its kind, tag, headline, why it matters, goal and source; a small credited photo if it has one.
const story = (p: Post, label?: string) => `<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 16px"><tr>
  <td width="3" class="px-kc-${esc(p.kind)}" style="border-left:3px solid ${KIND_COLOR[p.kind] ?? C.acc};font-size:0;line-height:0">&nbsp;</td>
  <td valign="top" style="padding:1px 0 1px 13px">${tag(p.kind, label)}
    <a href="${esc(p.url)}" class="px-ink" style="display:block;font:600 16px/1.38 ${F};color:${C.ink};text-decoration:none;margin-top:6px">${esc(p.headline)}</a>
    ${p.why ? `<div class="px-ink2" style="font:14px/1.5 ${F};color:${C.ink2};margin-top:4px">${esc(p.why)}</div>` : ""}${meta(p)}${p.photo ? `<div class="px-muted" style="font:11px/1.4 ${F};color:${C.muted};margin-top:3px">Photo: ${credit(p.photo)}</div>` : ""}</td>
  ${p.photo ? `<td width="84" valign="top" align="right" style="padding-left:12px"><a href="${esc(p.url)}"><img class="px-thumb" src="${esc(p.photo.url)}" width="72" height="72" alt="" style="display:block;width:72px;height:72px;object-fit:cover;border-radius:12px;border:0"></a></td>` : ""}</tr></table>`;
// The lead photo: full width, credited underneath.
const hero = (p?: Post) => p?.photo ? `<tr><td class="px-pad" style="padding:22px 28px 0"><a href="${esc(p.url)}"><img src="${esc(p.photo.url)}" width="504" alt="" style="display:block;width:100%;max-width:504px;height:200px;object-fit:cover;border-radius:16px;border:0"></a>
  <div class="px-muted" style="font:11.5px/1.4 ${F};color:${C.muted};margin-top:6px">Photo: ${credit(p.photo)}</div></td></tr>` : "";

// The weekly email: A "the number" (one surprising, sourced figure, then 3–4 more stories) or B "the
// scoreboard" (the week's counts, best win, biggest flop, a forecast that missed, 1–2 more). 150–250 words.
export function weeklyEmail(w: WeeklyA | WeeklyB) {
  const body: string[] = [];
  if (w.mode === "number") {
    body.push(hero(w.post));
    body.push(row(`<table class="px-tint" role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:${C.tint};border:1px solid ${C.tintLine};border-radius:20px"><tr><td style="padding:22px 22px 20px">
      ${kicker("Number of the week", C.acc)}<div class="px-num px-big" style="font:700 58px/1.02 ${MONO};color:${C.acc};letter-spacing:-.04em">${esc(w.value)}</div>
      <a href="${esc(w.post.url)}" class="px-ink" style="display:block;font:600 18px/1.36 ${F};color:${C.ink};margin:14px 0 0;text-decoration:none">${esc(w.line)}</a>
      ${w.catch ? `<div class="px-ink2" style="font:15px/1.5 ${F};color:${C.ink2};margin-top:6px"><b>The catch:</b> ${esc(w.catch.replace(/^the catch:\s*/i, ""))}</div>` : ""}${meta(w.post)}</td></tr></table>`, w.post.photo ? 16 : 30));
    if (w.more.length) body.push(row(`${kicker("Also this week")}${w.more.slice(0, 4).map((p) => story(p)).join("")}`, 26));
  } else {
    const n = w.counts, tile = (v: number, l: string, kind: string) => `<td class="px-sunk" style="background:${C.sunk};border-radius:16px;padding:16px 6px;text-align:center;border-top:3px solid ${KIND_COLOR[kind]}"><div class="px-kc-${kind}" style="font:700 38px/1 ${MONO};color:${KIND_COLOR[kind]};border:0">${v}</div><div class="px-muted" style="font:12.5px/1.3 ${F};color:${C.muted};margin-top:6px">${l}</div></td>`;
    body.push(row(`${kicker("The week on Parallax", C.acc)}<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>${tile(n.advance, n.advance === 1 ? "advance" : "advances", "advance")}<td width="8"></td>${tile(n.setback, n.setback === 1 ? "setback" : "setbacks", "setback")}<td width="8"></td>${tile(n.promise, n.promise === 1 ? "promise judged" : "promises judged", "promise")}</tr></table>`, 30));
    const lead = w.win ?? w.flop;
    body.push(hero(lead && lead.photo ? lead : undefined));
    const picks = ([["Best win", w.win], ["Biggest flop", w.flop], ["A forecast that missed", w.wrong]] as const).filter(([, p]) => p) as [string, Post][];
    body.push(row(picks.map(([label, p]) => story(p === lead && p.photo ? { ...p, photo: undefined } : p, label)).join(""), 24));
    if (w.more?.length) body.push(row(`${kicker("Also notable")}${w.more.slice(0, 2).map((p) => story(p)).join("")}`, 6));
  }
  body.push(row(`<div style="text-align:center">${button(`${w.site}#/`, "See the week on Parallax")}</div>`, 18));
  if (!w.plus) body.push(row(`<div class="px-muted" style="font:13px/1.5 ${F};color:${C.muted};text-align:center">Plus can email you the day a goal you follow moves.</div>`, 16));
  const footer = w.visitor
    ? `Parallax, every Monday. You get this because you signed up for the weekly email and confirmed your address.<br><a href="${esc(w.unsub)}" class="px-muted" style="color:${C.muted}">Unsubscribe</a> (this deletes your address)${w.address ? `<br>Parallax · ${esc(w.address)}` : ""}`
    : `Parallax, every Monday. You get this because you have a Parallax account.<br><a href="${esc(w.unsub)}" class="px-muted" style="color:${C.muted}">Unsubscribe</a> · <a href="${esc(w.settings)}" class="px-muted" style="color:${C.muted}">Email settings</a>${w.address ? `<br>Parallax · ${esc(w.address)}` : ""}`;
  return { subject: w.subject, html: shell({ title: w.subject, pre: w.preview, label: `Week of ${w.weekOf}`, body: body.join(""), footer }) };
}

export type Update = Post & { body: string };
export type Alert = { site: string; date: string; updates: Update[]; unsub: string; settings: string; address?: string };

export function alertEmail(a: Alert) {
  const n = a.updates.length;
  const goals = [...new Set(a.updates.map((u) => u.goal.replace(/^@/, "")))];
  const subject = n === 1 ? `@${goals[0]}: ${a.updates[0].headline}` : `${n} updates on ${goals.length === 1 ? `@${goals[0]}` : `${goals.length} goals you follow`}`;
  const lead = a.updates[0];
  const body: string[] = [row(kicker(n === 1 ? "An update on a goal you follow" : `Today on goals you follow · ${n} updates`, C.acc), 28)];
  body.push(hero(lead));
  // The lead keeps the post's full text; the rest get the why-it-matters line.
  body.push(row(`${story({ ...lead, photo: undefined, why: lead.body })}${a.updates.slice(1).map((u) => story(u)).join("")}`, 18));
  body.push(row(`<div style="text-align:center">${button(`${a.site}#/following`, "Open your goals")}</div>`, 10));
  const footer = `You get this because email alerts are on for the goals you follow (Parallax Plus). At most one email a day.<br><a href="${esc(a.unsub)}" class="px-muted" style="color:${C.muted}">Turn off alert emails</a> · <a href="${esc(a.settings)}" class="px-muted" style="color:${C.muted}">Email settings</a>${a.address ? `<br>Parallax · ${esc(a.address)}` : ""}`;
  return { subject, html: shell({ title: subject, pre: a.updates.map((u) => u.headline).join(" · "), label: a.date, body: body.join(""), footer }) };
}

// The double opt-in email for a visitor's signup: one button. Nothing is sent to the address again unless it's confirmed.
// It says what confirming gives: the weekly email, a place on the Plus waitlist, or both (the owner, Jan 2).
export function confirmEmail(c: { site: string; confirm: string; address?: string; weekly?: boolean; waitlist?: boolean }) {
  const weekly = c.weekly !== false, waitlist = !!c.waitlist;
  const subject = waitlist ? "Confirm your place on the Parallax Plus waitlist" : "Confirm your weekly Parallax email";
  const what = waitlist && weekly ? "Tap the button to join the Parallax Plus waitlist and to get Parallax every Monday: what moved on humanity’s biggest goals that week, each item linked to its source. You’ll get one email when Plus opens."
    : waitlist ? "Tap the button to join the Parallax Plus waitlist. You’ll get one email when Plus opens, and nothing else."
    : "Tap the button to get Parallax every Monday: what moved on humanity’s biggest goals that week, each item linked to its source.";
  const body = [
    row(`${kicker("One step left", C.acc)}<div class="px-ink px-h1" style="font:700 26px/1.25 ${F};color:${C.ink};letter-spacing:-.02em">Confirm your email</div>
      <div class="px-ink2" style="font:15px/1.55 ${F};color:${C.ink2};margin-top:10px">${what}</div>`, 30),
    row(`<div style="text-align:center">${button(c.confirm, "Confirm my email")}</div>`, 22),
    row(`<div class="px-muted" style="font:13px/1.5 ${F};color:${C.muted}">Didn’t ask for this? Ignore this email: nothing more will come, and the request is deleted in 7 days.</div>`, 20),
  ];
  const footer = `Parallax · <a href="${esc(c.site)}#/privacy" class="px-muted" style="color:${C.muted}">Privacy</a>${c.address ? `<br>Parallax · ${esc(c.address)}` : ""}`;
  return { subject, html: shell({ title: subject, pre: waitlist ? "One tap to join the Plus waitlist." : "One tap to get Parallax every Monday.", label: waitlist ? "Plus waitlist" : "Weekly email", body: body.join(""), footer }) };
}

// The plain-text part sent with every email (Jan 2, deliverability: HTML-only mail scores worse). Links are kept as
// "text (address)", rows and paragraphs become lines, the hidden preheader and the styles are left out.
export function textOf(html: string) {
  const ent: Record<string, string> = { amp: "&", lt: "<", gt: ">", quot: '"', "#39": "'", nbsp: " " };
  return String(html)
    .replace(/<style[\s\S]*?<\/style>/gi, "").replace(/<head[\s\S]*?<\/head>/gi, "")
    .replace(/<div style="display:none[^"]*">[\s\S]*?<\/div>/i, "")
    .replace(/<a [^>]*href="([^"]+)"[^>]*>([\s\S]*?)<\/a>/gi, (_m, u, t) => { const label = t.replace(/<[^>]+>/g, "").trim(); return label && label !== u ? `${label} (${u})` : u; })
    .replace(/<\/td>/gi, "  ").replace(/<br\s*\/?>/gi, "\n").replace(/<\/(p|div|tr|h\d|li|table)>/gi, "\n")
    .replace(/<[^>]+>/g, "").replace(/&(amp|lt|gt|quot|#39|nbsp);/g, (_m, k) => ent[k])
    .split("\n").map((l) => l.replace(/[ \t]+/g, " ").trim()).filter((l, i, a) => l || (a[i - 1] ?? "") !== "").join("\n").trim() + "\n";
}
