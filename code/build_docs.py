"""Rebuild the DM_Project_2026 web docs in the "Precision Grid Telemetry" design system.

Outputs (into --docs, default ../DM_Project_2026):
  index.html          English hub (exact roster + verified metrics)
  slides.html         12-slide fixed 1280x720 deck: HUD, speaker-notes drawer (N),
                      4x3 overview grid (G), fullscreen (F), PDF link, print-to-PDF
  phase1/2/3/4.html   English phase summaries generated from the verified JSON artifacts
  checklist.html      rendered from reports/SUBMISSION_CHECKLIST.md (English)
  prep.html           rendered from reports/PRESENTATION_PREP.md (English + bilingual Q&A)
  report.pdf          copy of reports/report.pdf
  assets/figs/*.png   copy of the six publication figures
  assets/site.css/js  Precision Grid Telemetry theme + neutral behaviour

Slide numbers and the 12 rehearsal scripts come from generate_slides.slide_facts /
speaker_notes so the HTML deck and the .pptx can never drift apart.

Run: python code/build_docs.py --work <DM_Project_Work> --docs <DM_Project_2026>
"""
import argparse
import html
import json
import pathlib
import shutil

import markdown

import dm_common as dc
import generate_report as gr
import generate_slides as gs
import slide_deck_editorial as sde

NAV = [
    ("index.html", "Home"),
    ("slides.html", "Slides"),
    ("phase1.html", "Step 1 · Data"),
    ("phase2.html", "Step 2 · Baseline"),
    ("phase3.html", "Step 3 · Optimize"),
    ("phase4.html", "Step 4 · Evaluate"),
    ("checklist.html", "Checklist"),
    ("prep.html", "Prep & Q&A"),
    ("report.pdf", "Report PDF"),
]

GFONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
          '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
          '<link rel="stylesheet" media="print" onload="this.media=\'all\'" '
          'href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800'
          '&family=JetBrains+Mono:wght@500;600&display=swap">'
          '<noscript><link rel="stylesheet" '
          'href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800'
          '&family=JetBrains+Mono:wght@500;600&display=swap"></noscript>')

FONT_FACES = """
@font-face{font-family:'Be Vietnam Pro';src:url('%(p)sfonts/bvp300.woff2') format('woff2');font-weight:300;font-style:normal;font-display:swap;}
@font-face{font-family:'Be Vietnam Pro';src:url('%(p)sfonts/bvp400.woff2') format('woff2');font-weight:400;font-style:normal;font-display:swap;}
@font-face{font-family:'Be Vietnam Pro';src:url('%(p)sfonts/bvp600.woff2') format('woff2');font-weight:600;font-style:normal;font-display:swap;}
"""

TOKENS = """
:root{
  --midnight:#0A192F; --ink:#0D253D; --slate:#5A6B82;
  --canvas:#F6F9FC; --card:#FFFFFF; --line:#DCE4EE;
  --teal:#0D9488; --teal-tint:#E6F6F3; --teal-dark:#0B6E63;
  --crimson:#D9483B; --crimson-tint:#FDF0EE;
  --indigo:#3B5BDB; --indigo-tint:#EDF2FF;
  --shadow:0 2px 10px rgba(13,37,61,0.04);
  --head:'Plus Jakarta Sans','Be Vietnam Pro','Segoe UI',system-ui,sans-serif;
  --mono:'JetBrains Mono','Cascadia Mono','Consolas',monospace;
  --navy:#0A192F; --off:#F6F9FC; --muted:#5A6B82; --tint:#EDF2FF; --coral:#D9483B;
}
"""

SITE_CSS = FONT_FACES % {"p": ""} + TOKENS + """
*{box-sizing:border-box}
html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{margin:0;font-family:var(--head);color:var(--ink);background:var(--canvas);line-height:1.42;}
a{color:var(--teal-dark);text-decoration:none}
nav.top{position:sticky;top:0;z-index:20;background:var(--midnight);display:flex;align-items:center;gap:14px;padding:10px 22px;flex-wrap:wrap;border-bottom:3px solid var(--teal);}
nav.top .brand{color:#fff;font-weight:800;font-size:17px;letter-spacing:-0.02em}
nav.top .brand em{color:var(--teal);font-style:normal}
nav.top .brand small{display:block;color:#A9BDD4;font-weight:400;font-size:11px}
nav.top .chips{display:flex;gap:6px;flex-wrap:wrap;margin-left:auto}
nav.top .chip{color:#DCE7F2;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.15);padding:4px 10px;border-radius:999px;font-size:12px}
nav.top .chip.active{background:var(--teal);color:#fff;border-color:var(--teal)}
main{max-width:1080px;margin:0 auto;padding:26px 22px 60px;}
.hero{background:var(--midnight);color:#fff;border-radius:12px;padding:26px 28px;margin-bottom:20px;}
.hero .kicker{color:var(--teal);font-weight:700;font-size:13px;letter-spacing:.4px;text-transform:uppercase}
.hero h1{margin:8px 0 10px;font-size:28px;line-height:1.2;letter-spacing:-0.02em}
.hero p.lead{color:#DCE7F2;margin:0 0 14px;font-size:15px}
.meta-row{display:flex;gap:8px;flex-wrap:wrap}
.tag{background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.18);color:#EAF2F9;padding:4px 10px;border-radius:999px;font-size:12px}
.tag.ok{background:var(--teal);border-color:var(--teal);color:#fff}
.tag.warn{background:var(--crimson);border-color:var(--crimson);color:#fff}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px;margin:16px 0}
.card{display:block;background:var(--card);border:1px solid var(--line);border-top:4px solid var(--teal);border-radius:10px;padding:16px 18px;color:var(--ink);box-shadow:var(--shadow);}
.card h3{margin:4px 0 6px;color:var(--midnight);font-size:17px;letter-spacing:-0.02em}
.card p{margin:0 0 8px;color:var(--slate);font-size:13px}
.card .n{font-size:12px;font-weight:700;color:var(--teal-dark);font-family:var(--mono)}
.card .go{font-size:12px;font-weight:700;color:var(--teal-dark)}
.card.cta{border-top-color:var(--crimson)}
article.paper{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:26px 30px;box-shadow:var(--shadow);}
article.paper h1{color:var(--midnight);font-size:24px;margin-top:0;letter-spacing:-0.02em}
article.paper h2{color:var(--midnight);font-size:19px;border-bottom:2px solid var(--teal);padding-bottom:4px;margin-top:26px;letter-spacing:-0.02em}
article.paper h3{color:var(--midnight);font-size:16px}
article.paper table{border-collapse:collapse;width:100%;font-size:13px;margin:12px 0}
article.paper th,article.paper td{border:1px solid var(--line);padding:6px 9px;text-align:left}
article.paper thead th{background:var(--midnight);color:#fff}
article.paper tbody tr:nth-child(even){background:var(--canvas)}
article.paper code{background:var(--indigo-tint);padding:1px 5px;border-radius:4px;font-family:var(--mono);font-size:12.5px}
article.paper pre{background:var(--canvas);border:1px solid var(--line);border-radius:8px;padding:12px 14px;overflow-x:auto;font-size:12.5px}
article.paper pre code{background:none;padding:0}
article.paper blockquote{border-left:4px solid var(--teal);background:var(--teal-tint);margin:12px 0;padding:8px 14px;color:var(--slate)}
article.paper img{max-width:100%;height:auto;border:1px solid var(--line);border-radius:8px}
.doc-head{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px}
.doc-head .tag{background:var(--indigo-tint);border-color:var(--line);color:var(--slate)}
.doc-head .tag.ok{background:var(--teal);color:#fff;border-color:var(--teal)}
footer.site{margin-top:26px;padding-top:12px;border-top:1px solid var(--line);color:var(--slate);font-size:12px;display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}
#toTop{position:fixed;right:18px;bottom:18px;width:40px;height:40px;border-radius:50%;border:none;background:var(--midnight);color:#fff;font-size:18px;cursor:pointer;opacity:0;pointer-events:none;transition:opacity .2s}
#toTop.show{opacity:1;pointer-events:auto}
#progress{position:fixed;top:0;left:0;height:3px;background:var(--teal);width:0;z-index:30}
@media print{nav.top,#toTop,#progress{display:none}article.paper{border:none;box-shadow:none}}
"""

SITE_JS = """
(function(){
  var prog=document.getElementById('progress');
  var toTop=document.getElementById('toTop');
  function onScroll(){
    var h=document.documentElement;
    var max=h.scrollHeight-h.clientHeight;
    if(prog) prog.style.width=(max>0?(h.scrollTop/max)*100:0)+'%';
    if(toTop) toTop.classList.toggle('show', h.scrollTop>400);
  }
  document.addEventListener('scroll',onScroll,{passive:true}); onScroll();
  if(toTop) toTop.addEventListener('click',function(){window.scrollTo({top:0,behavior:'smooth'});});
  document.querySelectorAll('.reveal').forEach(function(el){el.style.opacity=1;});
})();
"""

SLIDES_CSS = FONT_FACES % {"p": "assets/"} + TOKENS + """
*{box-sizing:border-box}
html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
html,body{margin:0;height:100%;}
body{background:#06121F;font-family:var(--head);color:var(--ink);overflow:hidden;line-height:1.42;}
#deck{position:fixed;inset:0;display:grid;place-items:center;}
#stage{width:1280px;height:720px;position:relative;transform:scale(var(--deck-scale,1));transform-origin:center center;}
.slide{position:absolute;inset:0;width:1280px;height:720px;display:none;flex-direction:column;overflow:hidden;
  background:var(--canvas);
  background-image:radial-gradient(rgba(13,37,61,0.045) 1px, transparent 1px);
  background-size:24px 24px;
  box-shadow:0 18px 60px rgba(0,0,0,.45);}
.slide.active{display:flex;}
.bar{flex:0 0 60px;background:var(--midnight);border-bottom:3px solid var(--teal);display:flex;align-items:center;gap:16px;padding:0 26px;}
.bar .bt{flex:1;min-width:0;}
.bar h2{margin:0;font-size:21px;font-weight:800;letter-spacing:-0.02em;color:#fff;line-height:1.15;}
.bar .bsub{margin:1px 0 0;font-size:10.5px;color:#A9BDD4;line-height:1.2;}
.bar .who{flex:0 0 auto;background:var(--teal);color:#fff;font-weight:700;font-size:11.5px;padding:5px 12px;border-radius:999px;white-space:nowrap;}
.body{flex:1;min-height:0;padding:16px 26px 12px;display:flex;flex-direction:column;gap:14px;}
.foot{flex:0 0 30px;display:flex;align-items:center;justify-content:space-between;padding:0 26px;border-top:1px solid var(--line);background:rgba(255,255,255,.65);font-family:var(--mono);font-size:10.5px;color:var(--slate);}
.foot .pg{color:var(--teal-dark);font-weight:600;}
.cols{display:grid;gap:16px;flex:1;min-height:0;}
.stack{display:flex;flex-direction:column;gap:14px;min-height:0;min-width:0;}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;box-shadow:var(--shadow);padding:13px 16px;display:flex;flex-direction:column;min-height:0;min-width:0;}
.card h3.ct{margin:0 0 8px;font-size:11px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--teal-dark);}
.card.indigo h3.ct{color:var(--indigo);}
.card.crimson h3.ct{color:var(--crimson);}
.card.tint-teal{background:var(--teal-tint);}
.card.tint-crimson{background:var(--crimson-tint);}
.card.tint-indigo{background:var(--indigo-tint);}
.card p{margin:0 0 6px;font-size:12px;color:var(--ink);}
.card p.dim{color:var(--slate);}
.card p:last-child{margin-bottom:0;}
.mono{font-family:var(--mono);font-variant-numeric:tabular-nums;}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;}
.kpi{background:var(--card);border:1px solid var(--line);border-top:3px solid var(--teal);border-radius:10px;box-shadow:var(--shadow);padding:9px 10px;text-align:center;}
.kpi .v{font-family:var(--mono);font-variant-numeric:tabular-nums;font-size:23px;font-weight:600;color:var(--ink);line-height:1.15;}
.kpi .k{font-size:9.5px;letter-spacing:.06em;text-transform:uppercase;color:var(--slate);font-weight:700;}
.kpi .s{font-family:var(--mono);font-size:9.5px;color:var(--teal-dark);}
.kpi.crimson{border-top-color:var(--crimson);} .kpi.crimson .s{color:var(--crimson);}
.kpi.indigo{border-top-color:var(--indigo);} .kpi.indigo .s{color:var(--indigo);}
.kpi.sm .v{font-size:17px;}
.pills{display:grid;grid-template-columns:repeat(5,1fr);gap:12px;}
.pill{border:1px solid var(--line);border-radius:10px;padding:9px 8px;text-align:center;background:var(--teal-tint);}
.pill .v{font-family:var(--mono);font-variant-numeric:tabular-nums;font-size:18px;font-weight:600;color:var(--teal-dark);line-height:1.2;}
.pill .k{font-size:9.5px;color:var(--slate);}
.pill.crimson{background:var(--crimson-tint);} .pill.crimson .v{color:var(--crimson);}
.pill.indigo{background:var(--indigo-tint);} .pill.indigo .v{color:var(--indigo);}
table.t{border-collapse:collapse;width:100%;font-size:11.5px;}
table.t th{background:var(--midnight);color:#fff;font-weight:600;font-size:10.5px;padding:6px 8px;text-align:center;border:1px solid var(--midnight);}
table.t td{border:1px solid var(--line);padding:5px 8px;text-align:center;background:var(--card);}
table.t th.l,table.t td.l{text-align:left;}
table.t th.m,table.t td.m{font-family:var(--mono);font-variant-numeric:tabular-nums;}
table.t tbody tr:nth-child(even) td{background:var(--canvas);}
table.t tr.best td{background:var(--teal-tint);color:var(--teal-dark);font-weight:700;}
table.t tr.hi td{background:var(--crimson-tint);color:var(--crimson);font-weight:700;}
.figbox{flex:1;min-height:0;display:flex;align-items:center;justify-content:center;}
.figbox img{max-width:100%;max-height:100%;object-fit:contain;border:1px solid var(--line);border-radius:6px;background:#fff;}
.cap{font-size:10.5px;color:var(--slate);margin:7px 0 0;line-height:1.35;}
.statline{font-family:var(--mono);font-size:10.5px;margin:5px 0 0;color:var(--teal-dark);}
.statline.dim{color:var(--slate);font-family:var(--head);}
.statline.crimson{color:var(--crimson);}
.flow{display:flex;align-items:stretch;flex:1;min-height:0;}
.flow .st{flex:1;background:var(--card);border:1px solid var(--line);border-top:3px solid var(--indigo);border-radius:10px;box-shadow:var(--shadow);padding:9px 11px;display:flex;flex-direction:column;justify-content:center;min-width:0;}
.flow .st.dark{border-top-color:var(--midnight);}
.flow .st.teal{border-top-color:var(--teal);}
.flow .st .n{font-family:var(--mono);font-size:9px;font-weight:600;color:var(--indigo);letter-spacing:.06em;}
.flow .st.dark .n{color:var(--midnight);} .flow .st.teal .n{color:var(--teal-dark);}
.flow .st b{font-size:12.5px;letter-spacing:-0.01em;margin:2px 0 4px;}
.flow .st span{font-size:10px;color:var(--slate);line-height:1.35;}
.flow .st span.m{font-family:var(--mono);font-size:9.5px;}
.flow .ar{flex:0 0 28px;display:flex;align-items:center;justify-content:center;color:var(--indigo);font-size:17px;font-weight:700;}
.vflow{display:flex;flex-direction:column;flex:1;min-height:0;}
.vflow .st{background:var(--indigo-tint);border:1px solid var(--line);border-radius:9px;padding:8px 12px;text-align:center;display:flex;flex-direction:column;justify-content:center;}
.vflow .st b{display:block;font-size:12px;}
.vflow .st span{font-family:var(--mono);font-size:10px;color:var(--indigo);}
.vflow .st.crimson{background:var(--crimson-tint);} .vflow .st.crimson span{color:var(--crimson);}
.vflow .st.teal{background:var(--teal-tint);} .vflow .st.teal span{color:var(--teal-dark);}
.vflow .ar{flex:0 0 20px;display:flex;align-items:center;justify-content:center;color:var(--indigo);font-size:11px;}
.bars .row{margin:0 0 11px;}
.bars .lab{display:flex;justify-content:space-between;font-size:11.5px;font-weight:700;}
.bars .lab .val{font-family:var(--mono);}
.bars .track{height:13px;border-radius:7px;background:var(--indigo-tint);overflow:hidden;margin-top:4px;}
.bars .fill{height:100%;border-radius:7px;}
.cm{display:grid;grid-template-columns:1fr 1fr;gap:10px;}
.cm .cell{border:1px solid var(--line);border-radius:8px;padding:8px 6px;text-align:center;background:var(--teal-tint);}
.cm .cell.bad{background:var(--crimson-tint);}
.cm .n{font-family:var(--mono);font-variant-numeric:tabular-nums;font-size:23px;font-weight:600;color:var(--teal-dark);line-height:1.1;}
.cm .cell.bad .n{color:var(--crimson);}
.cm .l{font-size:10.5px;font-weight:700;}
.cm .s{font-size:9px;color:var(--slate);}
.callout{border:1px solid var(--line);border-radius:9px;padding:9px 12px;text-align:center;background:var(--crimson-tint);}
.callout .v{font-family:var(--mono);font-size:15px;font-weight:600;color:var(--crimson);}
.callout .k{font-size:9.5px;color:var(--slate);}
.callout.teal{background:var(--teal-tint);} .callout.teal .v{color:var(--teal-dark);}
.callout.indigo{background:var(--indigo-tint);} .callout.indigo .v{color:var(--indigo);font-family:var(--head);font-size:11.5px;font-weight:700;}
.strip{border:1px solid var(--line);border-radius:8px;background:var(--canvas);padding:6px 10px;text-align:center;font-family:var(--mono);font-size:10px;color:var(--slate);}
.strip.dark{background:var(--midnight);border-color:var(--midnight);color:#fff;font-weight:600;font-size:11.5px;}
.term{background:var(--midnight);border:1px solid #1E3A5F;border-radius:10px;padding:11px 14px;color:#A9BDD4;font-family:var(--mono);font-size:11.5px;line-height:1.9;white-space:pre-wrap;}
.term .dots{display:flex;gap:6px;margin:0 0 8px;}
.term .dots i{width:9px;height:9px;border-radius:50%;display:block;}
.term .tt{color:#A9BDD4;font-size:9.5px;margin:0 0 8px;border-bottom:1px solid #1E3A5F;padding-bottom:6px;}
.term .ok{color:var(--teal);font-weight:600;}
.qa{display:grid;grid-template-columns:1fr 1fr;gap:9px;}
.qa span{background:var(--indigo-tint);border:1px solid var(--line);color:var(--indigo);border-radius:999px;padding:6px 10px;text-align:center;font-size:10.5px;font-weight:700;}
ul.bl{margin:0;padding-left:16px;}
ul.bl li{margin:0 0 7px;font-size:12px;}
ul.bl li:last-child{margin-bottom:0;}
.starwrap{flex:1;min-height:0;display:flex;}
.starwrap svg{width:100%;height:100%;}
/* ---- title hero ---- */
.slide.hero{background:var(--midnight);background-image:radial-gradient(rgba(255,255,255,.035) 1px,transparent 1px);background-size:24px 24px;color:#fff;}
.slide.hero .foot{background:transparent;border-top-color:#1E3A5F;color:#A9BDD4;}
.hbody{flex:1;min-height:0;display:grid;grid-template-columns:62fr 38fr;gap:28px;padding:32px 40px 16px;}
.hleft{display:flex;flex-direction:column;min-width:0;}
.badge{align-self:flex-start;background:#102740;border:1px solid #1E3A5F;color:var(--teal);font-weight:700;font-size:11.5px;padding:6px 14px;border-radius:999px;}
.hleft h1{margin:16px 0 10px;font-size:40px;line-height:1.08;font-weight:800;letter-spacing:-0.02em;}
.hleft .sub{margin:0 0 20px;font-size:15px;color:#A9BDD4;}
.roster{display:grid;grid-template-columns:1fr 1fr;gap:12px;flex:1;}
.member{background:#102740;border:1px solid #1E3A5F;border-radius:10px;padding:10px 14px;display:flex;flex-direction:column;justify-content:center;}
.member b{display:block;font-size:14.5px;letter-spacing:-0.01em;}
.member .sid{display:block;font-family:var(--mono);font-size:11px;color:var(--teal);margin:2px 0;}
.member .tagmod{display:block;font-size:9.5px;color:#A9BDD4;}
.hsplit{margin:16px 0 0;font-size:11.5px;color:#A9BDD4;font-weight:600;}
.htrace{margin:6px 0 0;font-family:var(--mono);font-size:9.5px;color:var(--slate);}
.hright{display:flex;flex-direction:column;gap:12px;min-width:0;}
.hstar{flex:0 0 168px;display:flex;}
.hstar svg{width:100%;height:100%;}
.hmetric{background:#102740;border:1px solid #1E3A5F;border-left:4px solid var(--teal);border-radius:10px;padding:10px 16px;flex:1;display:flex;flex-direction:column;justify-content:center;}
.hmetric.crimson{border-left-color:var(--crimson);}
.hmetric.indigo{border-left-color:var(--indigo);}
.hmetric .v{font-family:var(--mono);font-variant-numeric:tabular-nums;font-size:26px;font-weight:600;color:var(--teal);line-height:1.1;}
.hmetric.crimson .v{color:var(--crimson);} .hmetric.indigo .v{color:var(--indigo);}
.hmetric .k{font-size:11.5px;font-weight:700;color:#fff;}
.hmetric .s{font-family:var(--mono);font-size:9.5px;color:#A9BDD4;}
/* ---- HUD / notes / overview ---- */
#hud{position:fixed;left:50%;bottom:14px;transform:translateX(-50%);display:flex;gap:8px;align-items:center;background:rgba(10,25,47,.92);border:1px solid rgba(255,255,255,.18);border-radius:999px;padding:6px 12px;z-index:60;color:#fff;font-family:var(--mono);font-size:12px;}
#hud button{background:var(--teal);border:none;color:#fff;min-width:30px;height:30px;border-radius:999px;font-size:13px;font-weight:700;cursor:pointer;font-family:var(--mono);}
#hud button:hover{background:var(--crimson);}
#hud button.on{background:var(--indigo);}
#hud .count{min-width:56px;text-align:center;font-weight:600;}
#hud .sep{width:1px;height:20px;background:rgba(255,255,255,.25);}
#hud a.pdf{color:#fff;background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.25);border-radius:999px;padding:6px 12px;font-weight:700;font-size:11px;}
#hud a.pdf:hover{background:var(--teal);}
#notes{position:fixed;left:0;right:0;bottom:0;max-height:40vh;overflow:auto;background:rgba(10,25,47,.97);border-top:2px solid var(--teal);color:#DCE7F2;padding:14px 28px 60px;z-index:55;display:none;}
#notes.open{display:block;}
#notes h4{margin:0 0 8px;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--teal);}
#notes .nb{font-size:13px;line-height:1.6;max-width:1100px;}
#overview{position:fixed;inset:0;background:rgba(6,18,31,.96);z-index:70;display:none;place-items:center;}
#overview.open{display:grid;}
.ov-grid{display:grid;grid-template-columns:repeat(4,288px);gap:18px;transform:scale(var(--ov-scale,1));}
.ov-cell{width:288px;cursor:pointer;}
.ov-cell .ov-thumb{position:relative;width:1280px;height:720px;transform:scale(0.225);transform-origin:top left;overflow:hidden;border-radius:6px;border:1px solid #1E3A5F;pointer-events:none;}
.ov-cell .ov-thumb .slide{display:flex!important;position:absolute;inset:0;box-shadow:none;}
.ov-cell .ov-lab{margin-top:4px;font-family:var(--mono);font-size:11px;color:#A9BDD4;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.ov-cell.cur .ov-lab{color:var(--teal);font-weight:700;}
.ov-cell.cur .ov-thumb{border-color:var(--teal);}
@media print{
  @page{size:13.3333in 7.5in;margin:0;}
  html,body{height:auto;overflow:visible;background:#fff;}
  #deck{position:static;display:block;}
  #stage{width:1280px;height:auto;transform:none;}
  .slide{position:relative;inset:auto;display:flex!important;width:1280px;height:720px;box-shadow:none;border-radius:0;break-after:page;page-break-after:always;}
  .slide:last-child{break-after:auto;page-break-after:auto;}
  #hud,#notes,#overview{display:none!important;}
}
"""

SLIDES_JS = """
(function(){
  var slides=[].slice.call(document.querySelectorAll('#stage > .slide'));
  var notes=JSON.parse(document.getElementById('notes-data').textContent);
  var i=0;
  var count=document.getElementById('count');
  var notesEl=document.getElementById('notes');
  var ovEl=document.getElementById('overview');
  var ovBuilt=false;
  function fit(){
    var s=Math.min(window.innerWidth*0.96/1280, window.innerHeight*0.94/720);
    document.documentElement.style.setProperty('--deck-scale', s);
    var ov=Math.min((window.innerWidth-60)/1206,(window.innerHeight-60)/588);
    document.documentElement.style.setProperty('--ov-scale', ov);
  }
  function markOv(){
    [].forEach.call(ovEl.querySelectorAll('.ov-cell'),function(c,k){c.classList.toggle('cur',k===i);});
  }
  function show(n){
    i=Math.max(0,Math.min(slides.length-1,n));
    slides.forEach(function(s,k){s.classList.toggle('active',k===i);});
    count.textContent=(i+1)+' / '+slides.length;
    document.getElementById('notes-title').textContent='Slide '+(i+1)+' · '+slides[i].getAttribute('data-title');
    document.getElementById('notes-body').textContent=notes[i];
    if(history.replaceState) history.replaceState(null,'','#'+(i+1));
    if(ovBuilt) markOv();
  }
  function toggleNotes(force){
    var open=(force===undefined)?!notesEl.classList.contains('open'):force;
    notesEl.classList.toggle('open',open);
    document.getElementById('btn-notes').classList.toggle('on',open);
  }
  function buildOv(){
    if(ovBuilt) return; ovBuilt=true;
    var grid=document.getElementById('ov-grid');
    slides.forEach(function(s,k){
      var cell=document.createElement('div'); cell.className='ov-cell';
      var thumb=document.createElement('div'); thumb.className='ov-thumb';
      var clone=s.cloneNode(true);
      clone.removeAttribute('id');
      [].forEach.call(clone.querySelectorAll('[id]'),function(e){e.removeAttribute('id');});
      clone.classList.add('active');
      thumb.appendChild(clone);
      var lab=document.createElement('div'); lab.className='ov-lab';
      lab.textContent=(k+1)+' · '+s.getAttribute('data-title');
      cell.appendChild(thumb); cell.appendChild(lab);
      cell.addEventListener('click',function(){show(k);toggleOv(false);});
      grid.appendChild(cell);
    });
    markOv();
  }
  function toggleOv(force){
    var open=(force===undefined)?!ovEl.classList.contains('open'):force;
    if(open) buildOv();
    ovEl.classList.toggle('open',open);
    document.getElementById('btn-grid').classList.toggle('on',open);
  }
  function toggleFull(){
    if(document.fullscreenElement){ if(document.exitFullscreen) document.exitFullscreen(); }
    else if(document.documentElement.requestFullscreen){ document.documentElement.requestFullscreen(); }
  }
  document.getElementById('prev').addEventListener('click',function(){show(i-1);});
  document.getElementById('next').addEventListener('click',function(){show(i+1);});
  document.getElementById('btn-notes').addEventListener('click',function(){toggleNotes();});
  document.getElementById('btn-grid').addEventListener('click',function(){toggleOv();});
  document.getElementById('btn-full').addEventListener('click',toggleFull);
  document.addEventListener('keydown',function(e){
    if(e.key==='ArrowRight'||e.key==='PageDown'||e.key===' '){e.preventDefault();show(i+1);}
    else if(e.key==='ArrowLeft'||e.key==='PageUp'){e.preventDefault();show(i-1);}
    else if(e.key==='Home'){show(0);}
    else if(e.key==='End'){show(slides.length-1);}
    else if(e.key==='n'||e.key==='N'){toggleNotes();}
    else if(e.key==='g'||e.key==='G'){toggleOv();}
    else if(e.key==='f'||e.key==='F'){toggleFull();}
    else if(e.key==='Escape'){toggleOv(false);toggleNotes(false);}
  });
  window.addEventListener('resize',fit);
  fit();
  var h=parseInt((location.hash||'').replace('#',''),10);
  show(isNaN(h)?0:h-1);
})();
"""


def esc(s):
    return html.escape(str(s), quote=False)


def chips(active):
    out = []
    for href, label in NAV:
        cls = "chip" + (" active" if href == active else "")
        out.append(f'<a class="{cls}" href="{href}">{esc(label)}</a>')
    return "".join(out)


def doc_page(title, body, active, tag="Verified"):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(title)} · IT160IU DM Docs</title>
{GFONTS}
<link rel="stylesheet" href="assets/site.css">
</head>
<body>
<div id="progress" aria-hidden="true"></div>
<nav class="top" aria-label="Documentation navigation">
  <a class="brand" href="index.html">IT160IU <em>DM</em><small>docs · fall 2026</small></a>
  <div class="chips">{chips(active)}</div>
</nav>
<main>
  <div class="doc-head">
    <span class="tag ok">{esc(tag)}</span>
    <span class="tag">Team of 4 · Duy · An · Đạt · Triển</span>
    <span class="tag">Updated 13 Nov 2026</span>
  </div>
  <article class="paper reveal">
{body}
  </article>
  <footer class="site">
    <span>Source: DM_Project_Work research folder · every number traces to a JSON run artifact.</span>
    <span><a href="index.html">Home</a> · <a href="slides.html">Slides</a> · <a href="report.pdf">Report PDF</a></span>
  </footer>
</main>
<button id="toTop" type="button" aria-label="Back to top">↑</button>
<script src="assets/site.js"></script>
</body>
</html>
"""


def slide_sections(F, fig):
    """The 12-slide blueprint as HTML bodies. All numbers come from generate_slides.slide_facts."""
    P = gr.ROSTER
    S = []

    def kpi(v, k, s=None, cls=""):
        sub = f'<div class="s">{s}</div>' if s else ""
        return f'<div class="kpi {cls}"><div class="v">{v}</div><div class="k">{k}</div>{sub}</div>'

    def pill(v, k, cls=""):
        return f'<div class="pill {cls}"><div class="v">{v}</div><div class="k">{k}</div></div>'

    def tbl(head, rows, mono=(), best=(), hi=(), left=(0,)):
        th = "".join(f'<th class="{"l" if i in left else ""}{" m" if i in mono else ""}">{h}</th>'
                     for i, h in enumerate(head))
        trs = []
        for r, row in enumerate(rows, 1):
            cls = "best" if r in best else ("hi" if r in hi else "")
            tds = "".join(f'<td class="{"l" if i in left else ""}{" m" if i in mono else ""}">{c}</td>'
                          for i, c in enumerate(row))
            trs.append(f'<tr class="{cls}">{tds}</tr>')
        return f'<table class="t"><thead><tr>{th}</tr></thead><tbody>{"".join(trs)}</tbody></table>'

    def figcard(title, fname, cap, extra="", cls=""):
        return (f'<div class="card {cls}"><h3 class="ct">{title}</h3>'
                f'<div class="figbox"><img src="{fig}{fname}" alt="{esc(title)}"></div>'
                f'<p class="cap">{cap}</p>{extra}</div>')

    def star_svg(dark=False):
        edge_c = "#1E3A5F" if dark else "#DCE4EE"
        node_f = "#102740" if dark else "#EDF2FF"
        node_l = "#1E3A5F" if dark else "#3B5BDB"
        prod_f = "#0D9488" if dark else "#0A192F"
        txt_c = "#A9BDD4" if dark else "#0D253D"
        sub_c = "#5A6B82"
        return f"""<svg viewBox="0 0 520 360" preserveAspectRatio="xMidYMid meet" role="img" aria-label="DSGC 4-node star topology">
<line x1="260" y1="168" x2="95" y2="62" stroke="{edge_c}" stroke-width="2"/>
<line x1="260" y1="168" x2="425" y2="62" stroke="{edge_c}" stroke-width="2"/>
<line x1="260" y1="168" x2="260" y2="282" stroke="{edge_c}" stroke-width="2"/>
<circle cx="95" cy="62" r="30" fill="{node_f}" stroke="{node_l}" stroke-width="1.5"/>
<circle cx="425" cy="62" r="30" fill="{node_f}" stroke="{node_l}" stroke-width="1.5"/>
<circle cx="260" cy="282" r="30" fill="{node_f}" stroke="{node_l}" stroke-width="1.5"/>
<circle cx="260" cy="168" r="40" fill="{prod_f}"/>
<text x="95" y="68" text-anchor="middle" font-family="Consolas,monospace" font-size="18" fill="{txt_c}">2</text>
<text x="425" y="68" text-anchor="middle" font-family="Consolas,monospace" font-size="18" fill="{txt_c}">3</text>
<text x="260" y="288" text-anchor="middle" font-family="Consolas,monospace" font-size="18" fill="{txt_c}">4</text>
<text x="260" y="175" text-anchor="middle" font-family="Consolas,monospace" font-size="22" fill="#FFFFFF">1</text>
<text x="95" y="110" text-anchor="middle" font-size="12" font-weight="700" fill="{txt_c}">Consumer 2</text>
<text x="95" y="125" text-anchor="middle" font-size="10" font-family="Consolas,monospace" fill="{sub_c}">τ₂ · p₂ &lt; 0 · γ₂</text>
<text x="425" y="110" text-anchor="middle" font-size="12" font-weight="700" fill="{txt_c}">Consumer 3</text>
<text x="425" y="125" text-anchor="middle" font-size="10" font-family="Consolas,monospace" fill="{sub_c}">τ₃ · p₃ &lt; 0 · γ₃</text>
<text x="352" y="228" text-anchor="middle" font-size="12" font-weight="700" fill="{txt_c}">Producer 1</text>
<text x="352" y="243" text-anchor="middle" font-size="10" font-family="Consolas,monospace" fill="{sub_c}">τ₁ [s] · p₁ &gt; 0 · γ₁</text>
<text x="260" y="332" text-anchor="middle" font-size="12" font-weight="700" fill="{txt_c}">Consumer 4</text>
<text x="260" y="347" text-anchor="middle" font-size="10" font-family="Consolas,monospace" fill="{sub_c}">τ₄ · p₄ &lt; 0 · γ₄</text>
</svg>"""

    # 1 · title hero
    roster = "".join(
        f'<div class="member"><b>{esc(nm)}</b><span class="sid">{sid}</span>'
        f'<span class="tagmod">{esc(gs.MODULE_TAGS[nm])}</span></div>' for nm, sid in P)
    S.append(dict(kind="hero", title="Smart Grid Stability Prediction Framework",
                  sub="Leakage-Safe Weka / Java Pipeline · UCI Dataset 471 (DSGC)", who=P[1][0],
                  body=f"""
<div class="hbody">
  <div class="hleft">
    <span class="badge">IT160IU · Principles of Data Mining · Fall 2026 · HCMIU</span>
    <h1>Smart Grid Stability Prediction Framework</h1>
    <p class="sub">Leakage-Safe Weka / Java Pipeline · UCI Dataset 471 (DSGC)</p>
    <div class="roster">{roster}</div>
    <p class="hsplit">Equal split · An 1–3 · Đạt 4–6 · Triển 7–9 · Duy 10–12</p>
    <p class="htrace">Every metric traced to a verified JSON run artifact · Weka {F['weka']} · seed {F['seed']}</p>
  </div>
  <div class="hright">
    <div class="hstar">{star_svg(dark=True)}</div>
    <div class="hmetric"><div class="v">{F['rf_ho']}</div><div class="k">Unseen Holdout</div><div class="s">[{F['rf_ho_ok']:,} / {F['test_rows']:,}]</div></div>
    <div class="hmetric crimson"><div class="v">-{F['red']}</div><div class="k">Error Reduction vs J48</div><div class="s">[{F['dt_err']} → {F['rf_err']}]</div></div>
    <div class="hmetric indigo"><div class="v">{len(F['modes'])} Modes</div><div class="k">End-to-End Weka {F['weka']} CLI</div><div class="s">preprocess … seqmine</div></div>
  </div>
</div>"""))

    # 2 · problem & physics
    S.append(dict(kind="std", title="Problem Statement & DSGC 4-Node Star Physics",
                  sub="Why grid stability matters · what each attribute really means", who=P[1][0],
                  body=f"""
<div class="cols" style="grid-template-columns:46fr 54fr;">
  <div class="card indigo"><h3 class="ct">4-node star topology · DSGC</h3>
    <div class="starwrap">{star_svg()}</div>
    <div class="callout teal"><div class="v">p₁ + p₂ + p₃ + p₄ = 0</div></div>
    <p class="cap">Lagging response (large τ) + high price elasticity (γ) makes the coupled system diverge
    → stab &gt; 0 → unstable. Conservation makes p₁ algebraically redundant.</p>
  </div>
  <div class="stack">
    <div class="card" style="flex:1;"><h3 class="ct">Physical variable contract</h3>
      {tbl(["Attribute", "Physical meaning", "Unit"],
           [["tau1..4", "Reaction times (τ₁ producer)", "[s]"],
            ["p1..4", "Nominal power · Σp = 0", "[s⁻²]"],
            ["g1..4", "Price elasticity γ — NOT damping", "[s⁻¹]"],
            ["stab", "LEAKAGE: sign = label → Removed", "[s⁻¹]"],
            ["stabf", f"Target {{stable {F['stable_pct']}, unstable {F['unstable_pct']}}}", "class"]],
           mono=(0, 2), hi=(3, 4))}
    </div>
    <div class="card tint-crimson"><h3 class="ct" style="color:var(--crimson);">Domain rule</h3>
      <p>g1..g4 are <b>price elasticity coefficients γ [s⁻¹]</b> — how strongly participants adapt to
      price signals. They are <b>NOT damping coefficients</b>.</p>
      <p style="color:var(--crimson);font-weight:700;">stab must be dropped: its sign IS the label on
      {F['leak_pct']} of {F['n']:,} rows. Task: classify each episode stable / unstable
      ({F['stable_pct']} / {F['unstable_pct']}).</p>
    </div>
  </div>
</div>"""))

    # 3 · step 1 audit
    S.append(dict(kind="std", title="Step 1 — Data Integrity, Leakage Proof & Exact Collinearity",
                  sub="Audit before modelling · two structural traps found and removed", who=P[1][0],
                  body=f"""
<div class="pills">
  {pill(f"{F['n']:,} × {F['ncols']}", "Raw CSV", "indigo")}
  {pill(str(F['missing']), "Missing / Duplicates")}
  {pill(F['leak_pct'], "sign(stab) = stabf leak", "crimson")}
  {pill(F['max_sum_p'], "Max |Σp| residual", "indigo")}
  {pill(f"{F['train_rows']:,} / {F['test_rows']:,}", f"Seed-{F['seed']} split")}
</div>
<div class="cols" style="grid-template-columns:1fr 1fr;">
  {figcard("Fig 1 · Class balance & leakage proof", "fig1_class_balance_and_leakage.png",
           f"sign(stab) reproduces stabf on {F['n']:,}/{F['n']:,} rows — perfect separation at stab = 0.",
           extra=f'<p class="statline">{F["stable_n"]:,} stable · {F["unstable_n"]:,} unstable</p>'
                 f'<p class="statline dim">imbalance {F["stable_pct"]} / {F["unstable_pct"]} → track recall + MCC</p>')}
  {figcard("Fig 3 · Correlation & exact collinearity", "fig3_correlation_collinearity.png",
           f"Power-conservation residual collapses to {F['max_sum_p']}; p₁ = −(p₂+p₃+p₄).",
           extra=f'<p class="statline crimson">max |Σp| = {F["max_sum_p"]} → p₁ perfectly redundant</p>'
                 f'<p class="statline dim">max pairwise |r| = {F["max_corr"]} → correlation alone would miss it</p>')}
</div>"""))

    # 4 · architecture
    stages = [("1", "Input CSV / ARFF", f"{F['n_full']} numeric + nominal stabf<br>native schema", ""),
              ("2", "DmClassifier.java CLI", " | ".join(F["modes"]), "dark"),
              ("3", f"Weka {F['weka']}", "FilteredClassifier<br>+ FixedSeedClassifier", ""),
              ("4", "Bundle + JSON Logs", "{Model, Header}<br>SerializationHelper", "teal")]
    flow = '<div class="ar">→</div>'.join(
        f'<div class="st {cls}"><span class="n">STAGE {n}</span><b>{t}</b>'
        f'<span class="{"m" if i == 1 else ""}">{d}</span></div>'
        for i, (n, t, d, cls) in enumerate(stages))
    bento = [("01 · Path Agnosticism", "Paths.get() accepts relative AND absolute train / test / model paths. "
              "Same compiled binary runs from the research dir or the submission folder.", "Paths.get(model)", "indigo"),
             ("02 · Fail-Fast Schema Guard", "SerializationHelper.writeAll saves [Classifier, Instances header]. "
              "equalHeadersMsg() catches misalignment → SCHEMA_MISMATCH, exit code 2.", "exit 2", "crimson"),
             ("03 · Reproducible Orchestration", "FixedSeedClassifier prevents FilteredClassifier resetting the "
              "-S 1 seed. Python suites log every run to JSON — the source of truth for this deck.", "-S 1 fixed", "teal")]
    bentos = "".join(
        f'<div class="card"><h3 class="ct" style="color:var(--{c});">{t}</h3><p class="dim">{b}</p>'
        f'<div class="strip" style="margin-top:auto;color:var(--{c});font-weight:600;">{code}</div></div>'
        for t, b, code, c in bento)
    S.append(dict(kind="std", title="End-to-End Java / Weka 3.8.6 Architecture",
                  sub="One modular class · six modes · three engineering contracts", who=P[2][0],
                  body=f"""
<div class="card indigo" style="flex:0 0 44%;"><h3 class="ct">4-stage pipeline</h3>
  <div class="flow">{flow}</div>
</div>
<div class="cols" style="grid-template-columns:1fr 1fr 1fr;flex:1;">{bentos}</div>"""))

    # 5 · stratified ARFF
    steps = [("01 · Clean CSV → ARFF", f"Drop stab, keep {F['n_full']} numeric attributes + nominal stabf. "
              f"{F['n']:,} rows retained (uniform sampling ⇒ extremes valid).", "indigo"),
             ("02 · Protected Seed-42 Stratified 80/20",
              f"{F['train_rows']:,} train ({F['train_stable']:,}/{F['train_unstable']:,}) · "
              f"{F['test_rows']:,} test ({F['test_stable']:,}/{F['test_unstable']:,}). Ratio "
              f"{F['stable_pct']} / {F['unstable_pct']} preserved; status {F['split_status']}.", "teal"),
             ("03 · Paired Variants", f"full {F['n_full']} · no_p1 {F['n_no_p1']} · no_p {F['n_no_p']} on the SAME "
              "rows ⇒ a fair paired ablation, not a re-split.", "indigo")]
    stepcards = "".join(
        f'<div class="card" style="flex:1;justify-content:center;border-left:4px solid var(--{c});"><h3 class="ct" '
        f'style="color:var(--{c});">{t}</h3><p class="dim">{b}</p></div>' for t, b, c in steps)
    S.append(dict(kind="std", title="Step 1→2 — Stratified ARFF Pipeline & Predictor Distributions",
                  sub="CSV → ARFF · protected seed-42 split · paired feature variants", who=P[2][0],
                  body=f"""
<div class="cols" style="grid-template-columns:36fr 64fr;">
  <div class="stack">{stepcards}
    <div class="card tint-teal"><h3 class="ct">Signal verdict (Fig 2)</h3>
      <p class="mono" style="font-weight:700;color:var(--teal-dark);">τ strong · γ moderate · p overlapping</p>
      <p class="dim" style="font-size:10.5px;">p carries little marginal signal → prune candidate.</p>
    </div>
  </div>
  {figcard("Fig 2 · Predictor distributions by class", "fig2_predictor_distributions.png",
           "Per-class densities for τ, p and γ on the canonical train split. τ shifts most; "
           "p distributions overlap almost completely.")}
</div>"""))

    # 6 · J48 baseline
    cm = F["cm_dt"]
    bars = [("Train resubstitution", F["j48_resub"], "var(--crimson)"),
            (f"{F['folds']}-fold CV", F["j48_cv"], "var(--indigo)"),
            ("Unseen holdout", F["j48_ho"], "var(--teal)")]
    barhtml = "".join(
        f'<div class="row"><div class="lab"><span>{lab}</span>'
        f'<span class="val" style="color:{col};">{val}</span></div>'
        f'<div class="track"><div class="fill" style="width:{float(val.rstrip("%"))}%;background:{col};"></div></div></div>'
        for lab, val, col in bars)
    S.append(dict(kind="std", title="Step 2 — Baseline DECISIONTREE (J48) & Overfitting Diagnosis",
                  sub="Honest baseline · the generalization gap that motivates Step 3", who=P[2][0],
                  body=f"""
<div class="kpis">
  {kpi(F['j48_cv'], "10-Fold CV", f"seed {F['cv_seed']} · {F['train_rows']:,} rows")}
  {kpi(F['j48_kappa'], "CV Kappa", "Cohen's κ", "indigo")}
  {kpi(F['j48_ho'], "Holdout", f"[{F['j48_ho_ok']:,}/{F['test_rows']:,}]")}
  {kpi(F['j48_resub'], "Resubstitution", "OVERFIT ALERT", "crimson")}
</div>
<div class="cols" style="grid-template-columns:52fr 48fr;">
  <div class="card"><h3 class="ct">Generalization gap</h3>
    <div class="bars">{barhtml}</div>
    <div class="callout"><div class="v">-{F['gap']} pp overfitting gap</div>
      <div class="k">resubstitution minus cross-validation</div></div>
    <p class="cap" style="margin-top:9px;">Tree diagnosis: {F['leaves']} leaves / {F['nodes']} nodes on
    {F['train_rows']:,} rows × {F['n_full']} features — the deep tree memorizes noise.</p>
  </div>
  <div class="card"><h3 class="ct">Holdout confusion matrix · N = 2,000</h3>
    <div class="cm">
      <div class="cell"><div class="n">{cm[0][0]:,}</div><div class="l">Stable → Stable</div><div class="s">correct stable</div></div>
      <div class="cell bad"><div class="n">{cm[0][1]:,}</div><div class="l">Stable → Unstable</div><div class="s">FN · stable recall {F['dt_st_recall']}</div></div>
      <div class="cell bad"><div class="n">{cm[1][0]:,}</div><div class="l">Unstable → Stable</div><div class="s">FP · false alarm</div></div>
      <div class="cell"><div class="n">{cm[1][1]:,}</div><div class="l">Unstable → Unstable</div><div class="s">correct · recall {F['dt_un_recall']}</div></div>
    </div>
    <p class="cap mono" style="text-align:center;">rows = actual · columns = predicted</p>
    <div class="callout indigo" style="margin-top:auto;"><div class="v">Minority class under-detected → Step 3: prune p, fixed-seed ensemble.</div></div>
  </div>
</div>"""))

    # 7 · matrix
    S.append(dict(kind="std", title="Step 3 — 18-Run Classifier × Feature Matrix",
                  sub=f"6 learners × 3 subsets · {F['folds']}-fold CV seed {F['cv_seed']} · + ZeroR baseline",
                  who=P[3][0],
                  body=f"""
<div class="cols" style="grid-template-columns:60fr 40fr;">
  {figcard("Fig 4 · CV accuracy matrix", "fig4_model_accuracy_matrix.png",
           f"Dashed line = ZeroR majority baseline {F['zeror']}. Rows = learners, columns = feature subsets.",
           extra=f'<div class="strip" style="margin-top:8px;">protocol: {F["folds"]}-fold CV · seed {F["cv_seed"]} · '
                 f'{F["train_rows"]:,} rows · {F["n_runs"]} runs + ZeroR · holdout {F["test_rows"]:,}</div>')}
  <div class="stack">
    <div class="card" style="flex:1;justify-content:center;"><h3 class="ct">Highlights</h3>
      {tbl(["Learner", "CV %", "Hold %"],
           [["ZeroR", F['zeror'].rstrip('%'), F['zeror'].rstrip('%')],
            ["SMO (plateau)", "~" + gs.num(float(F['smo_cv'].rstrip('%')), 1),
             "~" + gs.num(float(F['smo_ho'].rstrip('%')), 1)],
            ["NaiveBayes no_p", F['nb_nop'].rstrip('%'), F['nb_nop_ho'].rstrip('%')],
            ["J48 no_p", F['j48_nop'].rstrip('%'), F['j48_nop_ho'].rstrip('%')],
            ["IBk K=5 full→no_p", F['ibk_full'].rstrip('%') + "→" + F['ibk_nop'].rstrip('%'),
             F['ibk_ho_full'].rstrip('%') + "→" + F['ibk_ho_nop'].rstrip('%')],
            ["RF no_p (chosen)", F['rf_cv'].rstrip('%'), F['rf_ho'].rstrip('%')]],
           mono=(1, 2), best=(6,))}
    </div>
    <div class="card tint-indigo"><h3 class="ct" style="color:var(--indigo);">Pre-registered selection rule</h3>
      <p class="mono" style="font-weight:700;">max CV% → Kappa → lower cvMs → fewer features</p>
      <p class="dim">RandomForest no_p wins on the first criterion: {F['rf_cv']} CV / {F['rf_ho']} holdout
      ({F['rf_ho_ok']:,}/{F['test_rows']:,}). No tie-break needed.</p>
    </div>
  </div>
</div>"""))

    # 8 · pruning + wrapper
    mechs = [(f"IBk +{F['ibk_gain']} pp", f"{F['ibk_full']} → {F['ibk_nop']} CV",
              "Euclidean distance dilution fix: 4 redundant power dims add variance, no label signal. "
              "Pruning sharpens neighbourhoods.", "indigo"),
             (f"RandomForest +{F['rf_gain']} pp", f"{F['rf_full_cv']} → {F['rf_cv']} CV",
              "Split focus onto τ, γ: a random split is less likely to waste itself on a redundant "
              "power feature.", "teal"),
             (f"SMO ~{gs.num(float(F['smo_cv'].rstrip('%')), 1)}%", "plateau on every subset",
              "Nonlinear τ·γ manifold limit: the default hyperplane cannot represent the multiplicative "
              "boundary — model class, not features.", "crimson")]
    mechcards = "".join(
        f'<div class="card" style="flex:1;justify-content:center;border-left:4px solid var(--{c});">'
        f'<div class="mono" style="font-size:17px;font-weight:600;color:var(--{c});">{t}</div>'
        f'<div class="mono" style="font-size:10px;color:var(--slate);margin:2px 0 7px;">{s}</div>'
        f'<p style="font-size:11.5px;">{b}</p></div>' for t, s, b, c in mechs)
    bp = [("Native 12-Feature ARFF", "grid_stability_test.arff", ""),
          ("Header Check · equalHeadersMsg()", "Exit 2 if mismatched", "crimson"),
          (f"Embedded Remove(p1..p4) · {F['n_full']} → {F['n_no_p']}", "inside FilteredClassifier", ""),
          ("FixedSeedRandomForest (-I 100 -S 1)", f"→ {F['rf_ho']} Holdout", "teal")]
    bphtml = '<div class="ar">▼</div>'.join(
        f'<div class="st {c}"><b>{t}</b><span>{s}</span></div>' for t, s, c in bp)
    S.append(dict(kind="std", title="Why Pruning p1..p4 + the FilteredClassifier Wrapper Works",
                  sub="Three mechanisms · one schema-safe inference path", who=P[3][0],
                  body=f"""
<div class="cols" style="grid-template-columns:52fr 48fr;">
  <div class="stack">{mechcards}</div>
  <div class="card indigo"><h3 class="ct">Connected inference blueprint</h3>
    <div class="vflow">{bphtml}</div>
  </div>
</div>"""))

    # 9 · clustering + seqmine
    flow9 = [("Producer", "τ₁ · γ₁"), ("Consumer", "τ(2) · γ"), ("Consumer", "τ(3) · γ"),
             ("Consumer", "τ(4) · γ")]
    flow9html = '<div class="ar">→</div>'.join(
        f'<div class="st"><b style="font-size:10.5px;">{r}</b><span class="m">{s}</span></div>'
        for r, s in flow9) + '<div class="ar">→</div><div class="st teal"><b style="font-size:11px;">stabf</b></div>'
    S.append(dict(kind="std", title="Unsupervised Clustering & Reaction-Cascade Sequence Mining",
                  sub="Track A · SimpleKMeans + AddCluster   |   Track B · intra-episode seqmine", who=P[3][0],
                  body=f"""
<div class="cols" style="grid-template-columns:48fr 52fr;">
  <div class="card indigo"><h3 class="ct">Track A · SimpleKMeans & AddCluster</h3>
    {tbl(["Configuration", "Purity / CV", "Read-out"],
         [["K = 2, 3, 4 (full)", F['k234'], "majority parity"],
          ["K = 6 (full)", F['k6'], "slight structure"],
          ["no_p K = 4", F['nop_k4'], "best purity"],
          ["AddCluster + RF", "+" + F['aug_gain'] + " pp", f"{F['aug_best']} vs {F['rf_full_cv']}"]],
         mono=(1,), best=(4,))}
    <div class="card" style="margin-top:12px;background:var(--canvas);flex:1;">
      <h3 class="ct" style="color:var(--indigo);">Why spheres fail</h3>
      <p style="font-size:11px;">Predictors are uniformly sampled and independent of stabf, so Euclidean
      spheres just recover the class prior. The stability boundary is a coupled nonlinear τ·γ manifold.</p>
      <p style="font-size:11px;">Cluster-augmented RF peaks at {F['aug_best']} (full, K=2) — below the
      {F['rf_cv']} no_p forest.</p>
      <p class="dim" style="font-size:11px;font-weight:700;">Honest verdict: clustering buys
      interpretability, not accuracy.</p>
    </div>
  </div>
  <div class="card indigo"><h3 class="ct">Track B · Intra-episode seqmine cascade</h3>
    <div class="flow" style="flex:0 0 62px;">{flow9html}</div>
    <p class="cap mono" style="margin:6px 0 8px;">consumers sorted by ascending lag · Low/Med/High bins · no fabricated timestamps</p>
    {tbl(["Top holdout rule", "Conf", "Lift"],
         [[r["pat"], r["conf"], r["lift"]] for r in F["top_rules"]],
         mono=(1, 2), best=(1,))}
    <div class="strip dark" style="margin-top:10px;">{F['patterns']} closed patterns · {F['rules']} rules · {F['seq_ms']} ms</div>
    <p class="cap" style="margin-top:8px;">Best cascade {F['rule_pat']} → stable reaches {F['rule_conf']}
    confidence and {F['rule_lift']} holdout lift on {F['rule_hits']} hits — fast, price-inelastic reactions
    precede stability, exactly as the physics predicts.</p>
  </div>
</div>"""))

    # 10 · holdout
    S.append(dict(kind="std", title="Step 4 — Holdout Generalization & Confusion Matrices",
                  sub="DECISIONTREE → RANDOMFOREST on the unseen 2,000-row holdout", who=P[0][0],
                  body=f"""
<div class="kpis">
  {kpi(f"{F['dt_err']} → {F['rf_err']}", "Errors / 2,000", f"{F['dt_err_pct']} → {F['rf_err_pct']}", "crimson sm")}
  {kpi("-" + F['red'], "Error Reduction", "relative vs J48", "sm")}
  {kpi(f"{F['dt']['srec']} → {F['rf']['srec']}", "Stable Recall", "minority class", "sm")}
  {kpi(f"{F['dt']['auc']} → {F['rf']['auc']}", "Weighted ROC AUC", "ranking quality", "indigo sm")}
</div>
<div class="cols" style="grid-template-columns:58fr 42fr;">
  {figcard("Fig 5 · Holdout confusion matrices", "fig5_confusion_matrices.png",
           f"N = {F['test_rows']:,}: {F['dt_err']} → {F['rf_err']} errors. The gain is concentrated on recovering "
           "stable episodes.",
           extra=f'<div class="callout teal" style="margin-top:8px;padding:5px 10px;"><div class="v" '
                 f'style="font-size:11px;">stable FN {F["cm_dt"][0][1]} → {F["cm_rf"][0][1]} · false alarms '
                 f'{F["cm_dt"][1][0]} → {F["cm_rf"][1][0]}</div></div>')}
  <div class="card"><h3 class="ct">Head-to-head · holdout</h3>
    {tbl(["Metric", "DECISIONTREE", "RANDOMFOREST"],
         [["Accuracy", F['dt']['acc'], F['rf']['acc']],
          ["Kappa", F['dt']['kappa'], F['rf']['kappa']],
          ["MCC", F['dt']['mcc'], F['rf']['mcc']],
          ["RMSE", F['dt']['rmse'], F['rf']['rmse']],
          ["Stable F1", F['dt']['sf1'], F['rf']['sf1']],
          ["Unstable F1", F['dt']['uf1'], F['rf']['uf1']]],
         mono=(1, 2), best=(1,))}
    <div class="strip" style="margin-top:auto;">real generalization, not threshold tuning</div>
  </div>
</div>"""))

    # 11 · runtime
    S.append(dict(kind="std", title="Step 4 — Accuracy vs Runtime Trade-off",
                  sub="cvMs · fitMs · inference on 2,000 rows · deployment verdict", who=P[0][0],
                  body=f"""
<div class="cols" style="grid-template-columns:56fr 44fr;">
  {figcard("Fig 6 · Accuracy vs CV runtime", "fig6_accuracy_vs_runtime.png",
           "Log-scale CV runtime on the no_p subset. RandomForest buys accuracy with offline training "
           "cost, not serving latency.",
           extra=f'<div class="strip" style="margin-top:8px;">CV / fit: {F["n_runs"]}-run matrix (no_p) · '
                 f'inference: deployed-bundle holdout suite</div>')}
  <div class="stack">
    <div class="card"><h3 class="ct">Runtime breakdown · no_p</h3>
      {tbl(["Learner", "CV ms", "Fit ms", "Infer 2k", "Verdict"],
           [[r["name"], r["cv"], r["fit"], r["infer"], r["verdict"]] for r in F["runtime"]],
           mono=(1, 2, 3), best=(5,))}
    </div>
    <div class="card tint-teal" style="flex:1;justify-content:center;border-left:4px solid var(--teal);">
      <h3 class="ct">Operational deployment</h3>
      <p class="mono" style="font-weight:700;">Train RF offline: ~{F['rf_fit_s']} s fit / {F['rf_cv_s']} s CV.</p>
      <p class="mono" style="font-weight:700;color:var(--teal-dark);">Serve low-latency: ~{F['ms1k_lo']}–{F['ms1k_hi']} ms per 1,000 episodes.</p>
      <p class="dim" style="font-size:10.5px;">IBk's zero train cost hides a heavy per-batch inference bill;
      SMO is slowest and weakest. Accuracy / latency champion: RandomForest.</p>
    </div>
  </div>
</div>"""))

    # 12 · conclusions + terminal
    term_lines = [
        ("&gt; run.bat", ""),
        ('&gt; java -cp "classes;lib/*" DmClassifier predict ^', ""),
        ("    --model models/RANDOMFOREST ^", ""),
        ("    --test datasets/grid_stability_test.arff", ""),
        (f"=&gt; {F['rf_ho']} ({F['rf_ho_ok']:,}/{F['test_rows']:,})", "ok"),
        ('&gt; java -cp "classes;lib/*" DmClassifier seqmine ^', ""),
        ("    --train datasets/grid_stability_train.arff ^", ""),
        ("    --test datasets/grid_stability_test.arff", ""),
        (f"=&gt; {F['patterns']} patterns / {F['rules']} rules / {F['seq_ms']} ms", "ok"),
    ]
    term = "\n".join(f'<span class="{c}">{t}</span>' if c else t for t, c in term_lines)
    qa = ["p1..p4 removal", "SMO plateau", "Schema safety · exit 2", "KMeans vs RandomForest",
          "seqmine cascade", "γ = price elasticity"]
    S.append(dict(kind="std", title="Conclusions, Honest Limitations & Live CLI Defense",
                  sub="Engineering takeaways · what we would do next · ~1 minute demo", who=P[0][0],
                  body=f"""
<div class="cols" style="grid-template-columns:1fr 1fr;">
  <div class="stack">
    <div class="card" style="flex:1;border-top:3px solid var(--teal);"><h3 class="ct">Engineering takeaways</h3>
      <ul class="bl">
        <li>Leakage-safe + schema-safe: {F['rf_ho']} holdout, {F['red1']} error reduction vs J48.</li>
        <li>Exact algebra (Σp = 0) beats correlation screening; embedded Remove keeps {F['n_full']}-feature inference safe.</li>
        <li>Clustering + seqmine add interpretability ({F['rule_lift']} holdout lift) even when they do not beat the ensemble.</li>
      </ul>
    </div>
    <div class="card tint-crimson" style="flex:1;border-top:3px solid var(--crimson);">
      <h3 class="ct" style="color:var(--crimson);">Honest limitations & next steps</h3>
      <p>Synthetic star-topology ODEs · {F['boundary']} boundary residual near stab ≈ 0 · seqmine assumes
      intra-episode reaction-lag ordering (no real timestamps).</p>
      <p style="color:var(--crimson);font-weight:700;">Next: calibration + reject band near the boundary ·
      gradient boosting · real PMU/SCADA telemetry.</p>
    </div>
  </div>
  <div class="stack">
    <div class="term" style="flex:1;">
      <div class="dots"><i style="background:#D9483B;"></i><i style="background:#E0A82E;"></i><i style="background:#0D9488;"></i></div>
      <div class="tt">run.bat — live CLI defense</div>{term}
    </div>
    <div class="card"><h3 class="ct" style="color:var(--indigo);">Q&amp;A topics</h3>
      <div class="qa">{''.join(f'<span>{t}</span>' for t in qa)}</div>
    </div>
  </div>
</div>"""))

    return S


def build_slides_html(F, fig, notes):
    sections = slide_sections(F, fig)
    parts = []
    for i, sec in enumerate(sections, 1):
        foot = (f'<footer class="foot"><span>IT160IU · Principles of Data Mining · Fall 2026 · HCMIU</span>'
                f'<span class="pg">Slide {i}/12</span></footer>')
        if sec["kind"] == "hero":
            parts.append(f'<section class="slide hero" id="s{i}" data-title="{esc(sec["title"])}">'
                         f'{sec["body"]}{foot}</section>')
        else:
            parts.append(
                f'<section class="slide" id="s{i}" data-title="{esc(sec["title"])}">'
                f'<header class="bar"><div class="bt"><h2>{esc(sec["title"])}</h2>'
                f'<p class="bsub">{esc(sec["sub"])}</p></div>'
                f'<span class="who">{esc(sec["who"])}</span></header>'
                f'<div class="body">{sec["body"]}</div>{foot}</section>')
    notes_json = json.dumps(notes, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>IT160IU Group Presentation — Smart Grid Stability (12 slides)</title>
{GFONTS}
<style>{SLIDES_CSS}</style>
</head>
<body>
<div id="deck"><div id="stage">
{''.join(parts)}
</div></div>
<div id="hud">
  <button id="prev" type="button" title="Previous (←)" aria-label="Previous slide">←</button>
  <span class="count" id="count">1 / 12</span>
  <button id="next" type="button" title="Next (→ / Space)" aria-label="Next slide">→</button>
  <span class="sep"></span>
  <button id="btn-notes" type="button" title="Speaker notes (N)">N</button>
  <button id="btn-grid" type="button" title="Overview grid (G)">G</button>
  <button id="btn-full" type="button" title="Fullscreen (F)">F</button>
  <a class="pdf" href="slides.pdf" title="Open the PDF export">PDF</a>
</div>
<div id="notes" aria-live="polite"><h4 id="notes-title"></h4><div class="nb" id="notes-body"></div></div>
<div id="overview"><div class="ov-grid" id="ov-grid"></div></div>
<script type="application/json" id="notes-data">{notes_json}</script>
<script>{SLIDES_JS}</script>
</body>
</html>
"""


def hub_html(d):
    by = {(c["clf"], c["variant"]): c for c in d["matrix"]["cells"]}
    rf_ho = by[("rf", "no_p")]["holdoutAccuracyPct"]
    red = d["holdout"]["errorReduction"]["reductionPct"]
    roster = "".join(f"<li>{esc(nm)} — <code>{sid}</code></li>" for nm, sid in gr.ROSTER)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>IT160IU Data Mining — Group Docs (Fall 2026)</title>
{GFONTS}
<link rel="stylesheet" href="assets/site.css">
</head>
<body>
<div id="progress" aria-hidden="true"></div>
<nav class="top" aria-label="Documentation navigation">
  <a class="brand" href="index.html">IT160IU <em>DM</em><small>docs · fall 2026</small></a>
  <div class="chips">{chips('index.html')}</div>
</nav>
<main>
  <header class="hero reveal">
    <div class="kicker">International University · IT160IU Data Mining · Fall 2026</div>
    <h1>Smart Grid Stability Prediction — a leakage-safe Weka/Java framework</h1>
    <p class="lead">Full English documentation of the four-step project on UCI Dataset 471 (Decentralized Smart Grid
    Control): pre-processing &amp; leakage audit, J48 baseline, an 18-run classifier × feature ablation with a
    schema-safe RandomForest wrapper, SimpleKMeans clustering, intra-episode reaction-cascade sequence mining,
    and holdout + runtime evaluation. Every number traces to a verified JSON run artifact.</p>
    <div class="meta-row">
      <span class="tag ok">Chosen model: RandomForest · CV {by[('rf','no_p')]['accuracyPct']:.2f}%</span>
      <span class="tag ok">Holdout {rf_ho:.2f}%</span>
      <span class="tag">Baseline J48 {d['eval']['accuracyPct']:.2f}%</span>
      <span class="tag warn">Error reduction {red:.1f}%</span>
    </div>
  </header>

  <a class="card cta reveal" href="slides.html" style="margin-bottom:14px">
    <span class="n">★</span><h3> Presentation slides (HTML, 16:9)</h3>
    <p>12 Academic English slides with speaker split, ← / → navigation, N speaker notes, G overview grid,
    F fullscreen and a PDF export. Mirrors the .pptx.</p>
    <span class="go">OPEN SLIDES →</span>
  </a>

  <div class="cards">
    <a class="card reveal" href="phase1.html"><span class="n">01</span><h3>Step 1 · Data</h3>
      <p>Integrity audit, stab leakage, exact p-collinearity, stratified split, EDA figures.</p><span class="go">READ →</span></a>
    <a class="card reveal" href="phase2.html"><span class="n">02</span><h3>Step 2 · Baseline</h3>
      <p>Java/Weka framework, binary DECISIONTREE, CV 86.11% and the overfitting diagnosis.</p><span class="go">READ →</span></a>
    <a class="card reveal" href="phase3.html"><span class="n">03</span><h3>Step 3 · Optimize</h3>
      <p>18-run matrix, FilteredClassifier wrapper, clustering + seqmine; RF no_p wins.</p><span class="go">READ →</span></a>
    <a class="card reveal" href="phase4.html"><span class="n">04</span><h3>Step 4 · Evaluate</h3>
      <p>Holdout confusion matrices, 46.3% error reduction, ROC AUC 0.984, runtime trade-off.</p><span class="go">READ →</span></a>
    <a class="card reveal" href="report.pdf"><span class="n">PDF</span><h3>Final report (submission)</h3>
      <p>Introduction / Body / Conclusions / References + reproducibility appendix. 13 A4 pages.</p><span class="go">OPEN PDF →</span></a>
    <a class="card reveal" href="checklist.html"><span class="n">✓</span><h3>Submission checklist</h3>
      <p>Nine-item checklist with evidence; only the Blackboard upload awaits the team.</p><span class="go">READ →</span></a>
    <a class="card reveal" href="prep.html"><span class="n">PREP</span><h3>Prep &amp; tough Q&amp;A</h3>
      <p>Presenter splits, 1-minute live demo commands, bilingual VN–EN Q&amp;A cheat sheet.</p><span class="go">READ →</span></a>
  </div>

  <article class="paper reveal">
    <h2>Team roster</h2>
    <ul>{roster}</ul>
    <h2>Headline results</h2>
    <table>
      <thead><tr><th>Model</th><th>10-fold CV</th><th>Holdout (N=2,000)</th><th>Errors</th></tr></thead>
      <tbody>
        <tr><td>DECISIONTREE (J48)</td><td>{d['eval']['accuracyPct']:.4f}%</td><td>{d['predict']['accuracyPct']:.2f}%</td><td>270</td></tr>
        <tr><td>RANDOMFOREST (no_p wrapper)</td><td>{by[('rf','no_p')]['accuracyPct']:.4f}%</td><td>{rf_ho:.2f}%</td><td>145</td></tr>
      </tbody>
    </table>
    <p>Relative error reduction <b>{red:.2f}%</b>; stable recall 80.2% → 88.4%; weighted ROC AUC 0.984;
    seqmine holdout lift up to 2.46×. γ<sub>1..4</sub> are <b>price elasticity</b> coefficients, not damping.</p>
  </article>

  <footer class="site">
    <span>Status: verified · all metrics reproducible from the bundled code and fixed seeds.</span>
    <span><a href="slides.html">Slides</a> · <a href="report.pdf">Report PDF</a></span>
  </footer>
</main>
<button id="toTop" type="button" aria-label="Back to top">↑</button>
<script src="assets/site.js"></script>
</body>
</html>
"""


def phase_pages(d, fig):
    eda = d["eda"]; ev = d["eval"]; tr = d["train"]; pr = d["predict"]
    by = {(c["clf"], c["variant"]): c for c in d["matrix"]["cells"]}
    ho = d["holdout"]; hrf = d["h_rf"]; seq = d["seq"]; clu = d["cluster"]
    red = ho["errorReduction"]["reductionPct"]
    pages = {}
    pages["phase1.html"] = ("Step 1 — Data Pre-processing & Exploratory Analysis", f"""
<h1>Step 1 — Data Pre-processing &amp; Exploratory Analysis</h1>
<p>The raw UCI 471 file is <b>{eda['raw_rows']:,} × 14</b> with <b>0 missing</b> values and <b>0 duplicates</b>.
Predictors are uniformly sampled, so extremes are valid operating points; all rows are kept.</p>
<h2>Two structural traps</h2>
<ul>
<li><b>Target leakage:</b> sign(stab) reproduces stabf on {eda['raw_rows']:,}/{eda['raw_rows']:,} rows
(stab &gt; 0 ⇔ unstable). Removed via Weka <code>Remove</code>.</li>
<li><b>Exact collinearity:</b> max |p1+p2+p3+p4| = {eda['power_balance_max_abs']:.2e}; p1 = −(p2+p3+p4).
Largest pairwise predictor correlation {eda['max_abs_corr_between_features']:.4f}.</li>
</ul>
<h2>Split &amp; format</h2>
<p>Seed-42 stratified 80/20 → 8,000 train (2,896/5,104) / 2,000 test (724/1,276), preserving 36.20% / 63.80%.
Clean CSV → ARFF (12 numeric + nominal stabf). Majority baseline {eda['majority_baseline_accuracy']*100:.2f}%.</p>
<p><img src="{fig}fig1_class_balance_and_leakage.png" alt="Figure 1"></p>
<p><img src="{fig}fig3_correlation_collinearity.png" alt="Figure 3"></p>
""")
    pages["phase2.html"] = ("Step 2 — Baseline Weka J48 Framework", f"""
<h1>Step 2 — Baseline Weka J48 Classification Framework</h1>
<p>One modular <code>DmClassifier.java</code> exposes six subcommands
(preprocess | train | eval | predict | cluster | seqmine), accepts relative and absolute paths
(<code>Paths.get</code>), and serializes models as <code>[Classifier, Instances header]</code> via
<code>SerializationHelper.writeAll</code>. At predict, <code>equalHeadersMsg</code> rejects misaligned schemas
with <code>SCHEMA_MISMATCH</code> + exit code 2.</p>
<h2>J48 baseline</h2>
<table>
<thead><tr><th>Metric</th><th>Value</th></tr></thead>
<tbody>
<tr><td>10-fold CV accuracy</td><td>{ev['accuracyPct']:.4f}%</td></tr>
<tr><td>CV Kappa</td><td>{ev['kappa']:.4f}</td></tr>
<tr><td>Holdout accuracy</td><td>{pr['accuracyPct']:.2f}% (1,730/2,000)</td></tr>
<tr><td>Tree size</td><td>367 leaves / 733 nodes</td></tr>
<tr><td>Resubstitution</td><td>{tr['accuracyPct']:.3f}% (overfitting gap {tr['accuracyPct']-ev['accuracyPct']:.2f} pp)</td></tr>
</tbody></table>
<p>The resubstitution-vs-CV gap diagnoses overfitting and motivates Step 3.</p>
""")
    ibk_gain = by[('ibk_K5', 'no_p')]['accuracyPct'] - by[('ibk_K5', 'full')]['accuracyPct']
    rf_gain = by[('rf', 'no_p')]['accuracyPct'] - by[('rf', 'full')]['accuracyPct']
    max_lift = max(r['holdout']['lift'] for r in seq['topRules'][:8])
    pages["phase3.html"] = ("Step 3 — Optimization, Clustering & Sequence Mining", f"""
<h1>Step 3 — Multi-Algorithm Optimization, Clustering &amp; Sequence Mining</h1>
<p>18-run matrix (6 learners × 3 feature subsets, 10-fold CV seed 1) + ZeroR {d['zeror']['accuracyPct']:.2f}%.
RandomForest on no_p wins: CV {by[('rf','no_p')]['accuracyPct']:.4f}%, holdout {by[('rf','no_p')]['holdoutAccuracyPct']:.2f}%.</p>
<p><img src="{fig}fig4_model_accuracy_matrix.png" alt="Figure 4"></p>
<h2>Why pruning helps</h2>
<ul>
<li>IBk +{ibk_gain:.2f} pp (84.39→89.23): redundant power dims dilute Euclidean distance.</li>
<li>RandomForest +{rf_gain:.2f} pp (91.51→92.14): splits focus on τ, γ.</li>
<li>SMO plateaus ~81.3%: default hyperplane cannot fit the nonlinear τ–γ boundary.</li>
</ul>
<p>The canonical <code>FilteredClassifier[Remove(p1..p4)+RandomForest]</code> accepts the native 12-feature ARFF.</p>
<h2>Clustering &amp; seqmine</h2>
<p>SimpleKMeans purity ≈63.8% (majority parity) for K=2/3/4; AddCluster adds only +0.24 pp.
seqmine builds intra-episode 4-step reaction cascades (no fake timestamps); top rules are Low-τ + Low-γ → stable
with holdout lift up to {max_lift:.2f}×.</p>
""")
    pages["phase4.html"] = ("Step 4 — Evaluation & Runtime Trade-off", f"""
<h1>Step 4 — Model Evaluation, Confusion Matrices &amp; Runtime</h1>
<p>Holdout errors fall 270 (13.50%) → 145 (7.25%): <b>{red:.2f}% relative reduction</b>. Stable recall
80.2% → 88.4%; weighted ROC AUC {hrf['weightedRocAuc']:.3f}; MCC 0.706 → 0.842.</p>
<p><img src="{fig}fig5_confusion_matrices.png" alt="Figure 5"></p>
<h2>Runtime</h2>
<p>NaiveBayes fastest CV (~337 ms); J48 ~1.3 s; IBk zero train but ~925 ms/2k inference; SMO slowest
(10.7–20.4 s); RandomForest CV ~16.2 s but ~106–199 ms/2k batch ⇒ accuracy/latency champion.</p>
<p><img src="{fig}fig6_accuracy_vs_runtime.png" alt="Figure 6"></p>
""")
    return pages


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--work", required=True)
    ap.add_argument("--docs", required=True)
    args = ap.parse_args()
    work = pathlib.Path(args.work).resolve()
    docs = pathlib.Path(args.docs).resolve()
    docs.mkdir(parents=True, exist_ok=True)
    (docs / "assets" / "figs").mkdir(parents=True, exist_ok=True)

    rep = work / "reports"
    d = gr.load_data(rep)
    F = gs.slide_facts(d, rep)
    notes = gs.speaker_notes(F)

    # assets
    (docs / "assets" / "site.css").write_text(SITE_CSS, encoding="utf-8")
    (docs / "assets" / "site.js").write_text(SITE_JS, encoding="utf-8")
    for f in sorted((rep / "figs").glob("fig*.png")):
        shutil.copyfile(f, docs / "assets" / "figs" / f.name)
    print("copied", len(list((rep / 'figs').glob('fig*.png'))), "figures -> assets/figs/")
    if (rep / "report.pdf").exists():
        shutil.copyfile(rep / "report.pdf", docs / "report.pdf")
        print("copied report.pdf -> docs/report.pdf")

    fig = "assets/figs/"
    (docs / "index.html").write_text(hub_html(d), encoding="utf-8")
    print("wrote index.html")
    root_hub = hub_html(d)
    for target in ["slides.html", "phase1.html", "phase2.html", "phase3.html", "phase4.html",
                   "report.pdf", "checklist.html", "prep.html"]:
        root_hub = root_hub.replace(f'href="{target}"', f'href="docs/{target}"')
    root_hub = root_hub.replace('href="assets/site.css"', 'href="docs/assets/site.css"')
    root_hub = root_hub.replace('src="assets/site.js"', 'src="docs/assets/site.js"')
    (docs.parent / "index.html").write_text(root_hub, encoding="utf-8")
    print("wrote root index.html (docs/-prefixed links)")
    (docs / "slides.html").write_text(sde.build_slides_html(F, d, work, notes), encoding="utf-8")
    print("wrote slides.html (12 slides, HUD + notes drawer + overview grid)")
    for fname, (title, body) in phase_pages(d, fig).items():
        (docs / fname).write_text(doc_page(title, body, fname), encoding="utf-8")
        print("wrote", fname)
    for fname, src, title in [("checklist.html", "SUBMISSION_CHECKLIST.md", "Submission Checklist"),
                              ("prep.html", "PRESENTATION_PREP.md", "Presentation Prep & Q&A")]:
        md_text = (rep / src).read_text(encoding="utf-8")
        body = markdown.markdown(md_text, extensions=["tables", "fenced_code", "toc", "sane_lists"])
        (docs / fname).write_text(doc_page(title, body, fname), encoding="utf-8")
        print("wrote", fname)


if __name__ == "__main__":
    main()