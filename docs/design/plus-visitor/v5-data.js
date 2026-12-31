// Builds the fixed example data for v5 from public tables (in the build this is frozen into a constant).
window.pv5Data = async function (picks) {
  const all = await goals(), live = new Map(all.filter((g) => g.status === 'ready').map((g) => [g.id, g])), G = (id) => live.get(id);
  const cross = (await rest('crossovers?source=neq.rejected&select=goal_a,key_a,goal_b,key_b,shared_papers,source,why&limit=5000')).filter((c) => live.has(c.goal_a) && live.has(c.goal_b));
  const nodes = await rest('nodes?select=goal_id,key,title,plain_title,status&limit=5000'), NI = new Map(nodes.map((n) => [`${n.goal_id}/${n.key}`, n]));
  const nref = (gid, key) => { const g = G(gid), n = NI.get(`${gid}/${key}`); return g && n ? { goal: g.handle, slug: g.slug, key, title: n.plain_title || n.title, status: ['solved', 'in_progress', 'blocked'].includes(n.status) ? n.status : 'open' } : null; };
  const links = {};
  for (const c of cross) { const a = nref(c.goal_a, c.key_a), b = nref(c.goal_b, c.key_b); if (!a || !b) continue; for (const [x, y] of [[a, b], [b, a]]) { const k = `${x.slug}|${y.slug}`; (links[k] = links[k] || []).push({ a: x, b: y, why: c.why, papers: c.shared_papers, source: c.source }); } }
  const parent = new Map(), find = (x) => { let r = x; while (parent.get(r) && parent.get(r) !== r) r = parent.get(r); parent.set(x, r); return r; };
  const partners = new Map(); for (const c of cross) { const a = `${c.goal_a}/${c.key_a}`, b = `${c.goal_b}/${c.key_b}`; for (const [x, g, k] of [[a, c.goal_b, c.key_b], [b, c.goal_a, c.key_a]]) { if (!partners.has(x)) partners.set(x, []); partners.get(x).push({ gid: g, key: k, why: c.why }); } if (!parent.has(a)) parent.set(a, a); if (!parent.has(b)) parent.set(b, b); parent.set(find(a), find(b)); }
  const groups = new Map(); for (const k of parent.keys()) { const f = find(k); if (!groups.has(f)) groups.set(f, []); groups.get(f).push(k); }
  const ks = [...groups.values()].map((m) => { const mem = m.map((k) => { const [g, ...r] = k.split('/'); const x = nref(Number(g), r.join('/')); return x ? { ...x, links: partners.get(k)?.length || 0 } : null; }).filter(Boolean); if (mem.length < 2) return null;
    const hub = [...mem].sort((a, b) => b.links - a.links)[0]; const kl = cross.filter((c) => m.includes(`${c.goal_a}/${c.key_a}`)).map((c) => ({ a: nref(c.goal_a, c.key_a), b: nref(c.goal_b, c.key_b), why: c.why, papers: c.shared_papers, source: c.source })).filter((l) => l.a && l.b);
    return { title: hub.title, hub: { slug: hub.slug, key: hub.key, goal: hub.goal }, goals: new Set(mem.map((x) => x.slug)).size, handles: [...new Set(mem.map((x) => x.goal))], members: mem, links: kl, unsolved: mem.filter((x) => x.status !== 'solved').length, funding: 0, papers_last: 0, moves30: 0 }; }).filter(Boolean).sort((a, b) => b.goals - a.goals || b.members.length - a.members.length);
  const ph = new Set(picks.map((s) => all.find((g) => g.slug === s)?.handle));
  const [rp] = await rest('posts?select=id,goal_id,node_key,kind,headline,plain_headline,created_at&id=eq.369');
  const ripple = { kind: rp.kind, at: rp.created_at, post: rp.id, headline: rp.plain_headline || rp.headline, from: nref(rp.goal_id, rp.node_key), affects: (partners.get(`${rp.goal_id}/${rp.node_key}`) || []).map((x) => ({ ...nref(x.gid, x.key), why: x.why })).filter((x) => x.slug) };
  return { links, keystone: ks[0], nKeys: ks.length, nMine: ks.filter((k) => k.handles.some((h) => ph.has(h))).length, ripple };
};
