import json,html,math
d=json.load(open('data.json'));e=html.escape;mb=d['mb'];k=d['kpis']
FONT='<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Geist:wght@300;400;500;600;700&family=Geist+Mono:wght@400;500&display=swap">'
CSS='''
*{box-sizing:border-box}body{margin:0;font:15px/1.5 Geist,system-ui,sans-serif;-webkit-font-smoothing:antialiased;background:var(--bg);color:var(--ink)}
.A{--bg:#FBFBFA;--card:#fff;--ink:#0C0D10;--ink2:#3C3F45;--mut:#7A7D85;--line:rgba(12,13,16,.09);--acc:#3D4BF2;--up:#14955F;--dn:#C2410C;--mv:#B8955A;--sunk:#F1F1EF}
.B{--bg:#07080B;--card:#0E1016;--ink:#F2F3F7;--ink2:#B9BDC9;--mut:#7D8293;--line:rgba(255,255,255,.08);--acc:#8B95FF;--up:#4ADE9A;--dn:#FB923C;--mv:#D6B477;--sunk:#161922}
.B body,body.B{background:radial-gradient(1200px 600px at 70% -10%,rgba(139,149,255,.14),transparent 60%),#07080B}
.top{display:flex;align-items:center;gap:14px;padding:14px 20px;border-bottom:1px solid var(--line)}.logo{width:22px;height:22px;border-radius:7px;background:var(--ink)}.srch{flex:1;max-width:420px;height:36px;border-radius:12px;background:var(--sunk);color:var(--mut);font-size:13.5px;display:flex;align-items:center;padding:0 12px}.chip{font:600 12.5px Geist;padding:6px 12px;border-radius:99px;border:1px solid var(--line);color:var(--acc)}
main{max-width:1120px;margin:0 auto;padding:22px 20px 60px}
.k{font:500 11px/1.3 "Geist Mono",monospace;letter-spacing:.09em;text-transform:uppercase;color:var(--mut);display:flex;align-items:center;gap:8px}.k::before{content:"";width:6px;height:6px;border-radius:50%;background:var(--acc)}
.h1{font-weight:500;letter-spacing:-.045em;line-height:.98;margin:10px 0 0;font-size:clamp(38px,7vw,84px)}
.num{font-weight:300;letter-spacing:-.06em;line-height:.9}.mono{font-family:"Geist Mono",monospace}
.up{color:var(--up)}.dn{color:var(--dn)}.sub{color:var(--ink2);max-width:560px;margin:10px 0 0;font-size:16px}
.row{display:grid;gap:0;border-top:1px solid var(--line);border-bottom:1px solid var(--line);margin:26px 0}.row>div{padding:18px 18px 16px;border-left:1px solid var(--line)}.row>div:first-child{border-left:0;padding-left:0}
.row b{display:block;font-size:44px}.row small{color:var(--mut);font-size:12.5px}
.cards{display:grid;gap:14px}.card{background:var(--card);border:1px solid var(--line);border-radius:22px;padding:18px 18px 16px;position:relative;overflow:hidden}
.B .card{background:linear-gradient(180deg,rgba(255,255,255,.035),rgba(255,255,255,.01));box-shadow:inset 0 1px 0 rgba(255,255,255,.06)}
.card:hover{transform:translateY(-2px)}
.ins{display:grid;grid-template-columns:auto 1fr;gap:4px 14px;align-items:end}.ins .big{font-size:52px}.ins .ch{font-size:13px}.act{margin-top:12px;display:inline-flex;font:600 13px Geist;padding:8px 14px;border-radius:99px;background:var(--ink);color:var(--bg)}
.act.ghost{background:none;color:var(--ink);border:1px solid var(--line)}
.list a{display:grid;grid-template-columns:86px 1fr auto;gap:12px;padding:12px 0;border-top:1px solid var(--line);color:inherit;text-decoration:none;align-items:baseline}.list a b{font-weight:600;font-size:15px;line-height:1.35}.list .t{font:500 11px "Geist Mono";color:var(--mut);text-transform:uppercase;letter-spacing:.06em}
.seg{display:flex;gap:2px;height:10px;border-radius:99px;overflow:hidden}.seg i{display:block}
.hero{position:relative;padding:28px 0 8px}
.B .hero.full{margin:0 -20px;padding:40px 20px 30px;background:radial-gradient(800px 400px at 80% 20%,rgba(139,149,255,.18),transparent 60%),linear-gradient(180deg,#0B0D14,#07080B);border-bottom:1px solid var(--line)}
.grid2{display:grid;gap:14px}
@media(min-width:900px){.grid2{grid-template-columns:1.2fr 1fr}.cards.c3{grid-template-columns:repeat(3,1fr)}.cards.c2{grid-template-columns:1fr 1fr}main{padding:30px 40px 80px}}
@media(max-width:899px){.row{grid-template-columns:1fr 1fr!important}.row>div:nth-child(3){border-left:0;padding-left:0}.row>div:nth-child(n+3){border-top:1px solid var(--line)}.row b{font-size:34px}}
.ticks{display:flex;gap:4px;flex-wrap:wrap}.ticks i{width:10px;height:26px;border-radius:3px;display:block}
.gauge text{font-family:Geist}
.tl{position:relative;height:auto}.bar2{display:grid;grid-template-columns:10.5em 1fr auto;gap:10px;align-items:center;padding:6px 0;font-size:13px}.bar2 .t2{display:grid;gap:2px}.bar2 .t2 i{display:block;border-radius:3px}
.grid-bg{position:absolute;inset:0;background-image:linear-gradient(var(--line) 1px,transparent 1px),linear-gradient(90deg,var(--line) 1px,transparent 1px);background-size:40px 40px;mask-image:radial-gradient(ellipse at 70% 30%,#000,transparent 70%);pointer-events:none}
'''
def page(cls,title,body): return f'<!doctype html><html class="{cls}"><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">{FONT}<style>{CSS}</style><body class="{cls}"><div class="top"><span class="logo"></span><span class="srch">Search any goal</span><span class="chip">Plus</span></div><main>{body}</main></body></html>'
st=mb['st'];T=mb['total'];sol=st.get('solved',0);mov=st.get('in_progress',0);blk=st.get('blocked',0);opn=T-sol-mov-blk
def segbar(): return f'<div class="seg"><i style="flex:{max(sol,0.001)};background:var(--up)"></i><i style="flex:{mov};background:var(--mv)"></i><i style="flex:{max(blk,0.001)};background:var(--dn)"></i><i style="flex:{max(opn,0.001)};background:var(--sunk)"></i></div>'
def gauge(n,tot,lab,size=220):
  r=size/2-14;C=2*math.pi*r;seg=''
  cols={'solved':'var(--up)','in_progress':'var(--mv)','blocked':'var(--dn)','open':'var(--sunk)'}
  order=['solved']*sol+['in_progress']*mov+['blocked']*blk+['open']*opn
  for i,s_ in enumerate(order):
    a0=-90+i*360/tot+1.2;a1=-90+(i+1)*360/tot-1.2
    x0=size/2+r*math.cos(math.radians(a0));y0=size/2+r*math.sin(math.radians(a0));x1=size/2+r*math.cos(math.radians(a1));y1=size/2+r*math.sin(math.radians(a1))
    seg+=f'<path d="M{x0:.1f},{y0:.1f} A{r},{r} 0 0 1 {x1:.1f},{y1:.1f}" stroke="{cols[s_]}" stroke-width="12" fill="none" stroke-linecap="butt"/>'
  return f'<svg class="gauge" viewBox="0 0 {size} {size}" width="{size}" height="{size}">{seg}<text x="50%" y="48%" text-anchor="middle" font-size="64" font-weight="300" fill="var(--ink)" letter-spacing="-3">{n}<tspan font-size="24" fill="var(--mut)"> / {tot}</tspan></text><text x="50%" y="63%" text-anchor="middle" font-size="11" fill="var(--mut)" font-family="Geist Mono" letter-spacing="1.5">{lab}</text></svg>'
pcol={'kept':'var(--up)','partly':'var(--mv)','broken':'var(--dn)','pending':'transparent'}
def ticks(): return '<div class="ticks">'+''.join(f'<i style="background:{pcol[p["status"]]};{"box-shadow:inset 0 0 0 1.5px var(--mut)" if p["status"]=="pending" else ""}" title="{p["made_year"]}→{p["due_year"]}"></i>' for p in sorted(mb['proms'],key=lambda x:x['due_year']))+'</div>'
def latest(posts):
  return '<div class="list">'+''.join(f'<a><span class="t">{"Advance" if p["kind"]=="advance" else p["kind"].title()} · {p["created_at"][8:10]}/{p["created_at"][5:7]}</span><b>{e(p.get("plain_headline") or p["headline"])}</b><span class="t">→</span></a>' for p in posts)+'</div>'
mv=d['movers']
# HOME
def home(cls):
  B=cls=='B'
  hero=f'''<section class="hero {'full' if B else ''}">{'<div class="grid-bg"></div>' if B else ''}<div class="k">The feed of human progress · week of 21 Dec</div>
  <h1 class="h1">{k['advances30']} steps forward.<br><span style="color:var(--mut)">{k['setbacks30']} setbacks.</span></h1><p class="sub">Across {k['goals']} goals in the last 30 days, every claim linked to its papers.</p>
  <div class="row" style="grid-template-columns:repeat(4,1fr)">{''.join(f'<div><span class="k" style="font-size:10.5px">Most movement</span><b class="num up">+{m["net"]}</b><small>@{e(m["h"])}</small></div>' for m in mv)}</div></section>'''
  card=lambda g,big,lab,ch,act: f'<div class="card"><div class="k">@{e(g)}</div><div class="ins" style="margin-top:10px"><b class="num big">{big}</b><span class="ch">{lab}<br><span class="mono" style="font-size:12px">{ch}</span></span></div><a class="act {"ghost" if B else ""}">{act}</a></div>'
  cards=f'''<div class="k" style="margin-top:8px">Your goals</div><div class="cards c3" style="margin-top:12px">
   {card('MoonBase',f'{sol}<small style="font-size:20px;color:var(--mut)">/{T}</small>','problems solved',f'<span class="up">+{mb["a30"]}</span> · <span class="dn">−{mb["s30"]}</span> in 30 days','Watch the bottleneck')}
   {card(mv[0]['h'],f"+{mv[0]['net']}",'net this week',f'<span class="up">{mv[0]["a"]} advances · {mv[0]["s"]} setbacks</span>','Open the goal')}
   {card(mv[1]['h'],f"+{mv[1]['net']}",'net this week',f'<span class="up">{mv[1]["a"]} advances · {mv[1]["s"]} setbacks</span>','Open the goal')}</div>
   <div class="k" style="margin-top:30px">Latest on @Fusion</div>{latest(d['fposts'])}'''
  return page(cls,'home',hero+cards)
def goal(cls):
  B=cls=='B'
  hz=f"{mb['horizon_low']}–{mb['horizon_high']}"
  hero=f'''<section class="hero {'full' if B else ''}">{'<div class="grid-bg"></div>' if B else ''}<div class="k">@MoonBase · updated 5h ago</div>
  <div class="grid2" style="align-items:center;margin-top:8px"><div><h1 class="h1" style="font-size:clamp(36px,6vw,68px)">{e(mb['name'])}</h1><p class="sub">{e(mb.get('tagline') or '')}</p>
  <div style="display:flex;gap:10px;margin-top:18px"><a class="act">Following</a><a class="act ghost">Briefing · 30 s</a></div></div>
  <div style="display:flex;justify-content:center">{gauge(sol,T,'PROBLEMS SOLVED',240)}</div></div></section>'''
  inst=f'''<div class="row" style="grid-template-columns:repeat(4,1fr)"><div><span class="k">Time to go</span><b class="num">{hz}<small style="font-size:18px"> yrs</small></b><small>at today’s pace</small></div>
  <div><span class="k">Moving</span><b class="num">{mov}</b><small>{blk} blocked · {opn} barely started</small></div><div><span class="k">30 days</span><b class="num"><span class="up">+{mb['a30']}</span> <span class="dn" style="font-size:30px">−{mb['s30']}</span></b><small>advances · setbacks</small></div>
  <div><span class="k">Promises</span><b class="num">{mb['pc'].get('kept',0)}<small style="font-size:18px;color:var(--mut)">/{len(mb['proms'])} kept</small></b><small>{mb['pc'].get('broken',0)} broken · {mb['pc'].get('partly',0)} partly</small></div></div>'''
  rn=f'''<div class="grid2"><div class="card"><div class="k" style="color:var(--dn)">Right now · what everything waits on</div><h2 style="font-size:26px;letter-spacing:-.03em;line-height:1.15;margin:10px 0 6px">{e(mb['bn'])}</h2><p class="sub" style="font-size:14.5px">Batteries and fuel cells can’t yet carry a crewed base through 354 hours of darkness.</p><a class="act">Watch this bottleneck</a></div>
  <div class="card"><div class="k">Promise record</div><div style="margin:14px 0 10px">{ticks()}</div><small style="color:var(--mut)">One mark per promise, by due year. Filled: kept, partly, broken. Outline: not due yet.</small><div class="k" style="margin-top:18px">Problems by status</div><div style="margin-top:10px">{segbar()}</div></div></div>
  <div class="k" style="margin-top:28px">Latest</div>{latest(d['mposts'])}'''
  return page(cls,'goal',hero+inst+rn)
def plus(cls):
  B=cls=='B'
  sp=k['solved']/k['problems']
  ring=lambda pct,lab,val: f'<svg viewBox="0 0 120 120" width="120" height="120"><circle cx="60" cy="60" r="50" stroke="var(--sunk)" stroke-width="8" fill="none"/><circle cx="60" cy="60" r="50" stroke="var(--acc)" stroke-width="8" fill="none" stroke-dasharray="{pct*314:.1f} 314" transform="rotate(-90 60 60)" stroke-linecap="round"/><text x="60" y="64" text-anchor="middle" font-size="26" font-weight="300" fill="var(--ink)" font-family="Geist">{val}</text><text x="60" y="82" text-anchor="middle" font-size="8" fill="var(--mut)" font-family="Geist Mono" letter-spacing="1">{lab}</text></svg>'
  hero=f'''<section class="hero {'full' if B else ''}">{'<div class="grid-bg"></div>' if B else ''}<div class="k">Parallax Plus · every goal at once</div><h1 class="h1" style="font-size:clamp(34px,6vw,64px)">{e(d['brief']['headline'])}</h1>
  <div class="row" style="grid-template-columns:repeat(4,1fr)"><div><span class="k">Solved</span><b class="num">{k['solved']}<small style="font-size:18px;color:var(--mut)"> / {k['problems']}</small></b><small>{sp*100:.1f}% of all problems</small></div>
  <div><span class="k">30 days</span><b class="num"><span class="up">+{k['advances30']}</span></b><small><span class="dn">−{k['setbacks30']}</span> setbacks</small></div><div><span class="k">Catalysts ahead</span><b class="num">{d['ct']}</b><small>readouts and promises due</small></div><div><span class="k">Promises kept</span><b class="num">{round(k['promise_score']*100)}%</b><small>of {k['promises_judged']} judged</small></div></div></section>'''
  mvb=''.join(f'<div class="bar2"><span>@{e(m["h"])}</span><span class="t2"><i style="height:9px;width:{m["a"]/5*100:.0f}%;background:var(--up)"></i><i style="height:4px;width:{max(m["s"],0.05)/5*100:.0f}%;background:var(--dn)"></i></span><span class="mono up">+{m["a"]}</span></div>' for m in mv)
  body=f'''<div class="grid2"><div class="card"><div class="k">Who moved this week</div><div style="margin-top:10px">{mvb}</div><a class="act ghost">Read the brief</a></div>
  <div class="card" style="display:flex;gap:18px;justify-content:space-around;align-items:center;flex-wrap:wrap"><div style="text-align:center">{ring(sp,'SOLVED',f'{sp*100:.1f}%')}</div><div style="text-align:center">{ring(k['promise_score'],'KEPT',f"{round(k['promise_score']*100)}%")}</div></div></div>
  <div class="cards c2" style="margin-top:14px"><div class="card"><div class="k">Crossovers</div><b class="num" style="font-size:52px;display:block;margin-top:8px">{d['tot']['links']}</b><small style="color:var(--mut)">links between goals · {d['tot']['keystones']} keystone problems</small><br><a class="act ghost">Open the goal web</a></div>
  <div class="card"><div class="k">Calendar</div><b class="num" style="font-size:52px;display:block;margin-top:8px">{d['ct']}</b><small style="color:var(--mut)">trial readouts and promises ahead</small><br><a class="act ghost">See the timeline</a></div></div>'''
  return page(cls,'plus',hero+body)
for cls in 'AB':
  open(f'home-{cls}.html','w').write(home(cls));open(f'goal-{cls}.html','w').write(goal(cls));open(f'plus-{cls}.html','w').write(plus(cls))
print('ok')
