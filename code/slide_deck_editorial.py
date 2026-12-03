"""Editorial Academic Keynote 12-slide HTML/SVG generator for IT160IU Group Presentation.

Replaces the cramped web-card + dot-grid template with a human-art-directed
Swiss Technical Monograph / Keynote system:
  - Warm archival paper (#F6F4EF) on content slides; Deep Carbon (#111315) on pivot slides (1, 4, 12)
  - 2 semantic accents only: Petrol (#0B6E63 / #2DD4BF) and Vermilion (#C83E2B / #F87171)
  - Classroom-legible scale: 48px/29px Source Serif 4 titles, 14-16px Plus Jakarta Sans body,
    tabular JetBrains Mono figures, Swiss booktabs hairlines (no thick colored accent borders,
    no pastel pill badges, no macOS traffic-light chrome, no raw matplotlib PNG screenshots).
  - 100% bespoke inline vector SVGs built directly from verified JSON + CSV/ARFF data.
"""
import csv
import html
import json
import math
import pathlib

import numpy as np
import pandas as pd

import generate_report as gr
import generate_slides as gs


GFONTS_EDITORIAL = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?'
    'family=Source+Serif+4:opsz,wght@8..60,500;8..60,600;8..60,700&'
    'family=Plus+Jakarta+Sans:wght@400;500;600;700&'
    'family=JetBrains+Mono:wght@400;500;600;700&display=swap">'
)

LOCAL_FONT_FALLBACKS = """
@font-face{font-family:'Be Vietnam Pro';src:url('assets/fonts/bvp300.woff2') format('woff2');font-weight:300;font-style:normal;font-display:swap;}
@font-face{font-family:'Be Vietnam Pro';src:url('assets/fonts/bvp400.woff2') format('woff2');font-weight:400;font-style:normal;font-display:swap;}
@font-face{font-family:'Be Vietnam Pro';src:url('assets/fonts/bvp600.woff2') format('woff2');font-weight:600;font-style:normal;font-display:swap;}
@font-face{font-family:'Cormorant Garamond';src:url('assets/fonts/cg.woff2') format('woff2');font-weight:600;font-style:normal;font-display:swap;}
"""

EDITORIAL_SLIDES_CSS = LOCAL_FONT_FALLBACKS + """
:root{
  --paper:#F6F4EF;
  --paper-alt:#EFECE4;
  --paper-rule:#D6D1C4;
  --carbon:#111315;
  --carbon-alt:#181B1F;
  --carbon-rule:#2A2F36;
  --ink:#111315;
  --ink-2:#4A4E54;
  --ink-3:#686D75;
  --petrol:#0B6E63;
  --petrol-soft:#E3F1EE;
  --vermilion:#C83E2B;
  --vermilion-soft:#F9E6E3;
  --slate-bar:#7A828C;
  --dark-ink:#F4F2EC;
  --dark-2:#B8BDC5;
  --dark-3:#8A919C;
  --dark-petrol:#2DD4BF;
  --dark-vermilion:#F87171;
  --serif:'Source Serif 4','Cormorant Garamond',Georgia,serif;
  --sans:'Plus Jakarta Sans','Be Vietnam Pro','Segoe UI',system-ui,sans-serif;
  --mono:'JetBrains Mono','Cascadia Mono',Consolas,monospace;
}
*{box-sizing:border-box}
html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
html,body{margin:0;height:100%;}
body{
  background:#090A0C;
  font-family:var(--sans);
  color:var(--ink);
  overflow:hidden;
  line-height:1.42;
}
#deck{position:fixed;inset:0;display:grid;place-items:center;}
#stage{width:1280px;height:720px;position:relative;transform:scale(var(--deck-scale,1));transform-origin:center center;}

/* ---- Canvas framing ---- */
.slide{
  position:absolute;inset:0;width:1280px;height:720px;
  display:none;flex-direction:column;overflow:hidden;
  background:var(--paper);color:var(--ink);
  padding:22px 56px 18px;
}
.slide.active{display:flex;}
.slide.dark{background:var(--carbon);color:var(--dark-ink);}

/* ---- Editorial running header (anchored, zero navbar chrome) ---- */
.rhead{
  flex:0 0 22px;display:flex;align-items:center;justify-content:space-between;
  font-size:11.5px;letter-spacing:.08em;text-transform:uppercase;
  color:var(--ink-3);font-weight:600;
}
.slide.dark .rhead{color:var(--dark-3);}
.rhead .who{font-family:var(--mono);letter-spacing:.02em;text-transform:none;font-weight:500;font-variant-numeric:tabular-nums;}
.rhead .who strong{color:var(--ink);font-weight:600;}
.slide.dark .rhead .who strong{color:var(--dark-ink);}

.stitle{margin:10px 0 0;flex:0 0 auto;}
.stitle h2{
  margin:0;font-family:var(--serif);font-size:29px;font-weight:600;
  line-height:1.12;letter-spacing:-0.02em;color:var(--ink);
}
.slide.dark .stitle h2{color:var(--dark-ink);}
.stitle .lead{
  margin:5px 0 0;font-size:14.5px;color:var(--ink-2);line-height:1.35;font-weight:400;
}
.slide.dark .stitle .lead{color:var(--dark-2);}
.head-rule{
  flex:0 0 1px;height:1px;background:var(--paper-rule);margin:12px 0 16px;
}
.slide.dark .head-rule{background:var(--carbon-rule);}

.sbody{flex:1;min-height:0;display:flex;flex-direction:column;gap:18px;}

/* ---- Footer ---- */
.foot{
  flex:0 0 26px;margin-top:12px;padding-top:8px;
  border-top:1px solid var(--paper-rule);
  display:flex;align-items:center;justify-content:space-between;
  font-family:var(--mono);font-size:11.5px;color:var(--ink-3);
  font-variant-numeric:tabular-nums;
}
.slide.dark .foot{border-top-color:var(--carbon-rule);color:var(--dark-3);}
.foot .pg{color:var(--ink);font-weight:600;}
.slide.dark .foot .pg{color:var(--dark-petrol);}

/* ---- Typography & Helpers ---- */
.mono{font-family:var(--mono);font-variant-numeric:tabular-nums;}
.serif{font-family:var(--serif);}
.petrol{color:var(--petrol);}
.vermilion{color:var(--vermilion);}
.slide.dark .petrol{color:var(--dark-petrol);}
.slide.dark .vermilion{color:var(--dark-vermilion);}

.sec-h{
  margin:0 0 8px;font-size:12px;font-weight:700;letter-spacing:.08em;
  text-transform:uppercase;color:var(--ink-3);
}
.slide.dark .sec-h{color:var(--dark-petrol);}

.grid-2{display:grid;flex:1;min-height:0;gap:32px;}
.grid-3{display:grid;grid-template-columns:repeat(3,1fr);flex:1;min-height:0;gap:0;}
.col-rule{border-left:1px solid var(--paper-rule);padding-left:28px;}
.slide.dark .col-rule{border-left-color:var(--carbon-rule);}
.stack{display:flex;flex-direction:column;min-height:0;min-width:0;}
.divider-h{height:1px;background:var(--paper-rule);margin:12px 0;}
.slide.dark .divider-h{background:var(--carbon-rule);}

/* ---- Stat Ledger (top KPI bands) ---- */
.ledger{
  display:grid;border-top:1.5px solid var(--ink);border-bottom:1px solid var(--paper-rule);
  padding:11px 0;flex:0 0 auto;
}
.ledger.cols-5{grid-template-columns:repeat(5,1fr);}
.ledger.cols-4{grid-template-columns:repeat(4,1fr);}
.litem{padding:0 16px;border-left:1px solid var(--paper-rule);}
.litem:first-child{padding-left:0;border-left:none;}
.litem .v{
  font-family:var(--mono);font-variant-numeric:tabular-nums;
  font-size:25px;font-weight:600;line-height:1.1;color:var(--ink);letter-spacing:-0.02em;
}
.litem.petrol .v{color:var(--petrol);}
.litem.vermilion .v{color:var(--vermilion);}
.litem .k{font-size:12px;font-weight:600;color:var(--ink-2);margin-top:4px;}
.litem .s{font-family:var(--mono);font-size:11px;color:var(--ink-3);margin-top:2px;}

/* ---- Academic Booktabs Tables ---- */
table.bt{width:100%;border-collapse:collapse;font-size:14px;}
table.bt th{
  font-family:var(--sans);font-size:12px;font-weight:700;text-transform:uppercase;
  letter-spacing:.05em;color:var(--ink-2);padding:7px 8px;text-align:right;
  border-top:1.5px solid var(--ink);border-bottom:1px solid var(--ink);
}
table.bt td{
  padding:7px 8px;text-align:right;border-bottom:1px solid var(--paper-rule);
  color:var(--ink);line-height:1.28;
}
table.bt tbody tr:last-child td{border-bottom:1.5px solid var(--ink);}
table.bt th.l,table.bt td.l{text-align:left;}
table.bt td.m{font-family:var(--mono);font-variant-numeric:tabular-nums;font-size:13.5px;}
table.bt tr.win td{background:var(--petrol-soft);color:var(--petrol);font-weight:600;}
table.bt tr.warn td{background:var(--vermilion-soft);color:var(--vermilion);font-weight:600;}
table.bt td.wincol{color:var(--petrol);font-weight:700;}

/* ---- Slide 1 Hero Cover ---- */
.cover-grid{
  flex:1;min-height:0;display:grid;grid-template-columns:60fr 40fr;gap:32px;padding-top:8px;
}
.cover-left{display:flex;flex-direction:column;justify-content:space-between;min-width:0;}
.cover-course{
  font-family:var(--mono);font-size:12px;letter-spacing:.08em;text-transform:uppercase;
  color:var(--dark-petrol);font-weight:600;
}
.cover-left h1{
  margin:14px 0 12px;font-family:var(--serif);font-size:46px;font-weight:600;
  line-height:1.05;letter-spacing:-0.025em;color:var(--dark-ink);
}
.cover-left .sub{
  margin:0;font-size:16px;color:var(--dark-2);line-height:1.45;max-width:640px;
}
.roster-tbl{width:100%;border-collapse:collapse;margin-top:14px;}
.roster-tbl th{
  font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.08em;
  color:var(--dark-3);text-align:left;padding:6px 0;border-bottom:1px solid var(--carbon-rule);
}
.roster-tbl td{
  padding:8px 4px 8px 0;border-bottom:1px solid var(--carbon-rule);font-size:13.5px;color:var(--dark-ink);white-space:nowrap;
}
.roster-tbl td.id{font-family:var(--mono);font-size:12.5px;color:var(--dark-petrol);padding-right:10px;}
.roster-tbl td.role{font-size:12.2px;color:var(--dark-2);text-align:right;white-space:normal;}
.cover-right{
  border-left:1px solid var(--carbon-rule);padding-left:34px;
  display:flex;flex-direction:column;justify-content:space-between;min-width:0;
}
.cover-star{flex:0 0 218px;display:flex;align-items:center;justify-content:center;}
.cover-star svg{width:100%;height:100%;}
.bigstat{border-top:1px solid var(--carbon-rule);padding:12px 0 2px;}
.bigstat .n{
  font-family:var(--serif);font-size:44px;font-weight:600;line-height:1.0;
  letter-spacing:-0.025em;font-variant-numeric:tabular-nums;
}
.bigstat .lbl{font-size:14px;font-weight:600;color:var(--dark-ink);margin-top:4px;}
.bigstat .meta{font-family:var(--mono);font-size:12px;color:var(--dark-3);margin-top:2px;}

/* ---- Slide 2 Physics prose ---- */
.note-block{margin-top:14px;padding-top:12px;border-top:1px solid var(--paper-rule);}
.note-block p{margin:0 0 8px;font-size:15px;color:var(--ink);line-height:1.46;}
.note-block p:last-child{margin-bottom:0;}

/* ---- Slide 4 Dark Architecture Columns ---- */
.arch-cols .acol{padding:0 24px;border-left:1px solid var(--carbon-rule);display:flex;flex-direction:column;}
.arch-cols .acol:first-child{padding-left:0;border-left:none;}
.arch-num{font-family:var(--mono);font-size:12.5px;color:var(--dark-petrol);font-weight:600;margin-bottom:6px;}
.arch-title{font-family:var(--serif);font-size:20px;font-weight:600;color:var(--dark-ink);margin:0 0 8px;}
.arch-body{font-size:14.5px;color:var(--dark-2);line-height:1.48;margin:0;}
.arch-code{
  margin-top:auto;padding-top:10px;border-top:1px solid var(--carbon-rule);
  font-family:var(--mono);font-size:13px;color:var(--dark-ink);
}

/* ---- Slide 5 Steps ---- */
.step-row{padding:11px 0;border-top:1px solid var(--paper-rule);}
.step-row:first-child{border-top:none;padding-top:0;}
.step-idx{font-family:var(--mono);font-size:12px;font-weight:600;color:var(--petrol);margin-bottom:3px;}
.step-t{font-family:var(--serif);font-size:17.5px;font-weight:600;color:var(--ink);margin:0 0 4px;}
.step-p{font-size:14px;color:var(--ink-2);line-height:1.44;margin:0;}

/* ---- Slide 6 Confusion Matrix ---- */
.cm-grid{
  display:grid;grid-template-columns:1fr 1fr;gap:0;
  border-top:1.5px solid var(--ink);border-bottom:1.5px solid var(--ink);
  margin-top:6px;
}
.cm-cell{
  padding:16px 14px;text-align:center;border-right:1px solid var(--paper-rule);
  border-bottom:1px solid var(--paper-rule);
}
.cm-cell:nth-child(even){border-right:none;}
.cm-cell:nth-child(3),.cm-cell:nth-child(4){border-bottom:none;}
.cm-cell.good{background:var(--petrol-soft);}
.cm-cell.err{background:var(--vermilion-soft);}
.cm-cell .num{
  font-family:var(--mono);font-variant-numeric:tabular-nums;font-size:32px;font-weight:700;
  line-height:1.05;color:var(--petrol);
}
.cm-cell.err .num{color:var(--vermilion);}
.cm-cell .tag{font-size:13.5px;font-weight:700;color:var(--ink);margin-top:4px;}
.cm-cell .sub{font-family:var(--mono);font-size:12px;color:var(--ink-2);margin-top:3px;}

/* ---- Slide 8 Mechanism Rows ---- */
.mech-row{
  display:grid;grid-template-columns:138px 1fr;gap:18px;
  padding:16px 0;border-top:1px solid var(--paper-rule);align-items:start;
}
.mech-row:first-child{border-top:none;padding-top:4px;}
.mech-delta{font-family:var(--serif);font-size:31px;font-weight:600;line-height:1.05;font-variant-numeric:tabular-nums;}
.mech-sub{font-family:var(--mono);font-size:12px;color:var(--ink-3);margin-top:5px;}
.mech-name{font-size:16px;font-weight:700;color:var(--ink);margin:0 0 4px;}
.mech-desc{font-size:14.5px;color:var(--ink-2);line-height:1.46;margin:0;}

/* ---- Slide 12 CLI & Oral Defense ---- */
.cli-panel{
  background:var(--carbon-alt);border:1px solid var(--carbon-rule);padding:16px 20px;
}
.cli-head{
  font-family:var(--mono);font-size:12px;color:var(--dark-3);
  padding-bottom:10px;margin-bottom:10px;border-bottom:1px solid var(--carbon-rule);
  display:flex;justify-content:space-between;
}
.cli-pre{
  margin:0;font-family:var(--mono);font-size:11.4px;line-height:1.52;color:var(--dark-ink);
  white-space:pre-wrap;word-break:break-word;
}
.cli-pre .out{color:var(--dark-petrol);font-weight:600;}
.cli-pre .cmd{color:var(--dark-2);}
.qa-grid{
  display:grid;grid-template-columns:1fr 1fr;border-top:1px solid var(--carbon-rule);
  border-bottom:1px solid var(--carbon-rule);margin-top:4px;
}
.qa-row{
  padding:8px 10px 8px 0;border-bottom:1px solid var(--carbon-rule);
  font-size:13.5px;color:var(--dark-2);display:flex;gap:10px;align-items:baseline;
}
.qa-row:nth-child(5),.qa-row:nth-child(6){border-bottom:none;}
.qa-row .idx{font-family:var(--mono);font-size:11.5px;color:var(--dark-petrol);font-weight:600;}
.conc-list{margin:0;padding-left:18px;font-size:14.5px;color:var(--dark-ink);line-height:1.5;}
.conc-list li{margin-bottom:8px;}
.conc-list li:last-child{margin-bottom:0;}

/* ---- SVG wrapper ---- */
.svg-wrap{flex:1;min-height:0;display:flex;flex-direction:column;}
.svg-wrap svg{width:100%;height:100%;display:block;}
.fig-cap{margin:8px 0 0;font-size:13px;color:var(--ink-2);line-height:1.38;}

/* ---- Screen HUD / notes / overview ---- */
#hud{
  position:fixed;left:50%;bottom:14px;transform:translateX(-50%);
  display:flex;gap:8px;align-items:center;background:rgba(17,19,21,.92);
  border:1px solid #2A2F36;border-radius:999px;padding:6px 14px;
  z-index:60;color:#F4F2EC;font-family:var(--mono);font-size:12px;
}
#hud button{
  background:transparent;border:1px solid #2A2F36;color:#F4F2EC;
  min-width:30px;height:28px;border-radius:999px;font-size:12px;font-weight:600;
  cursor:pointer;font-family:var(--mono);
}
#hud button:hover,#hud button.on{background:#0B6E63;border-color:#0B6E63;}
#hud .count{min-width:56px;text-align:center;font-weight:600;}
#hud .sep{width:1px;height:18px;background:#2A2F36;}
#hud a.pdf{
  color:#F4F2EC;text-decoration:none;border:1px solid #2A2F36;
  border-radius:999px;padding:4px 11px;font-weight:600;font-size:11px;
}
#hud a.pdf:hover{background:#0B6E63;border-color:#0B6E63;}
#notes{
  position:fixed;left:0;right:0;bottom:0;max-height:40vh;overflow:auto;
  background:rgba(17,19,21,.97);border-top:1px solid #2A2F36;color:#F4F2EC;
  padding:16px 32px 62px;z-index:55;display:none;
}
#notes.open{display:block;}
#notes h4{margin:0 0 8px;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#2DD4BF;font-family:var(--mono);}
#notes .nb{font-size:14px;line-height:1.6;max-width:1100px;color:#D4D8DF;}
#overview{position:fixed;inset:0;background:rgba(9,10,12,.96);z-index:70;display:none;place-items:center;}
#overview.open{display:grid;}
.ov-grid{display:grid;grid-template-columns:repeat(4,288px);gap:18px;transform:scale(var(--ov-scale,1));}
.ov-cell{width:288px;cursor:pointer;}
.ov-cell .ov-thumb{
  position:relative;width:1280px;height:720px;transform:scale(0.225);transform-origin:top left;
  overflow:hidden;border:1px solid #2A2F36;pointer-events:none;
}
.ov-cell .ov-thumb .slide{display:flex!important;position:absolute;inset:0;}
.ov-cell .ov-lab{margin-top:4px;font-family:var(--mono);font-size:11px;color:#A3A8B0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.ov-cell.cur .ov-lab{color:#2DD4BF;font-weight:700;}
.ov-cell.cur .ov-thumb{border-color:#2DD4BF;}

@media print{
  @page{size:13.3333in 7.5in;margin:0;}
  html,body{width:1280px;height:auto!important;overflow:visible!important;margin:0;padding:0;background:#111315;}
  #deck{position:static!important;display:block!important;}
  #stage{width:1280px;height:auto!important;transform:none!important;}
  .slide{
    position:relative!important;inset:auto!important;display:flex!important;
    width:1280px!important;height:720px!important;min-height:720px!important;max-height:720px!important;
    overflow:hidden!important;box-shadow:none!important;
    break-inside:avoid;break-after:page;page-break-after:always;
  }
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
    document.getElementById('notes-title').textContent='Slide '+(i+1)+' — '+slides[i].getAttribute('data-title');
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
      lab.textContent=(k+1)+' — '+s.getAttribute('data-title');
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


def _load_train_arff(work_root):
    """Read the canonical 8,000-row ARFF train split cleanly for Slide 5 empirical densities."""
    p = pathlib.Path(work_root) / "data" / "clean" / "grid_stability_train.arff"
    cols = []
    rows = []
    in_data = False
    for line in p.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("%"):
            continue
        low = s.lower()
        if low.startswith("@attribute"):
            cols.append(s.split()[1])
        elif low.startswith("@data"):
            in_data = True
        elif in_data:
            parts = s.split(",")
            vals = [float(x) for x in parts[:-1]] + [parts[-1]]
            rows.append(vals)
    return pd.DataFrame(rows, columns=cols)


def _load_raw_csv(work_root):
    p = pathlib.Path(work_root) / "data" / "raw" / "Data_for_UCI_named.csv"
    return pd.read_csv(p)


# ---------------------------------------------------------------------------
# Bespoke Vector SVG Visualizations
# ---------------------------------------------------------------------------

def svg_star_topology(dark=False, width=500, height=340, detailed=True):
    """Precision 4-node DSGC star schematic with directional flow and Greek tspan subscripts."""
    bg_node = "#181B1F" if dark else "#EFECE4"
    stroke_node = "#3B424D" if dark else "#111315"
    prod_fill = "#0B6E63" if not dark else "#0D9488"
    line_c = "#495260" if dark else "#686D75"
    ink_c = "#F4F2EC" if dark else "#111315"
    muted_c = "#A3A8B0" if dark else "#4A4E54"
    accent_c = "#2DD4BF" if dark else "#0B6E63"

    cx, cy = 250, 152
    nodes = [
        (82, 54, "2", "Consumer 2", "2", "< 0"),
        (418, 54, "3", "Consumer 3", "3", "< 0"),
        (250, 272, "4", "Consumer 4", "4", "< 0"),
    ]
    marker_id = "arrow-dark" if dark else "arrow-light"
    defs = (
        f'<defs><marker id="{marker_id}" viewBox="0 0 10 10" refX="8" refY="5" '
        f'markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
        f'<path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="{line_c}"/></marker></defs>'
    )
    edges = []
    for nx, ny, _, _, _, _ in nodes:
        dx, dy = nx - cx, ny - cy
        dist = math.hypot(dx, dy)
        sx, sy = cx + dx / dist * 40, cy + dy / dist * 40
        ex, ey = nx - dx / dist * 33, ny - dy / dist * 33
        edges.append(
            f'<line x1="{sx:.1f}" y1="{sy:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" '
            f'stroke="{line_c}" stroke-width="1.8" marker-end="url(#{marker_id})"/>'
        )

    circles = [
        f'<circle cx="{cx}" cy="{cy}" r="36" fill="{prod_fill}"/>',
        f'<text x="{cx}" y="{cy+7}" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="22" font-weight="700" fill="#FFFFFF">1</text>',
    ]
    labels = [
        f'<text x="{cx + 50}" y="{cy + 4}" text-anchor="start" font-family="Plus Jakarta Sans,sans-serif" font-size="13.5" font-weight="700" fill="{ink_c}">Producer 1</text>',
        f'<text x="{cx + 50}" y="{cy + 22}" text-anchor="start" font-family="JetBrains Mono,monospace" font-size="12" fill="{accent_c}">'
        f'τ<tspan dy="3" font-size="9.5">1</tspan><tspan dy="-3"> · p</tspan><tspan dy="3" font-size="9.5">1</tspan><tspan dy="-3"> &gt; 0 · γ</tspan><tspan dy="3" font-size="9.5">1</tspan></text>',
    ]
    if detailed:
        labels.append(
            f'<text x="{cx}" y="31" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="12" fill="{muted_c}">Star Power Flow · 4 Coupled Swing Nodes</text>'
        )
    for nx, ny, num_s, name, idx_s, sign_s in nodes:
        circles.append(f'<circle cx="{nx}" cy="{ny}" r="27" fill="{bg_node}" stroke="{stroke_node}" stroke-width="1.5"/>')
        circles.append(f'<text x="{nx}" y="{ny+6}" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="17" font-weight="600" fill="{ink_c}">{num_s}</text>')
        ly = ny + 44 if ny < cy else ny + 42
        labels.append(f'<text x="{nx}" y="{ly}" text-anchor="middle" font-family="Plus Jakarta Sans,sans-serif" font-size="13" font-weight="700" fill="{ink_c}">{name}</text>')
        labels.append(
            f'<text x="{nx}" y="{ly + 17}" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="11.5" fill="{muted_c}">'
            f'τ<tspan dy="3" font-size="9">{idx_s}</tspan><tspan dy="-3"> · p</tspan><tspan dy="3" font-size="9">{idx_s}</tspan><tspan dy="-3"> {sign_s} · γ</tspan><tspan dy="3" font-size="9">{idx_s}</tspan></text>'
        )

    vb_h = 342
    return (
        f'<svg viewBox="0 0 {width} {vb_h}" preserveAspectRatio="xMidYMid meet" '
        f'role="img" aria-label="DSGC 4-node star power network">{defs}{"".join(edges)}{"".join(circles)}{"".join(labels)}</svg>'
    )


def svg_leakage_hist(raw_df, F):
    """Bespoke zero-baselined 44-bin histogram proving sign(stab) == stabf with 0/10,000 exceptions."""
    stab = raw_df["stab"].to_numpy()
    y = raw_df["stabf"].to_numpy()
    hi = max(abs(float(stab.min())), abs(float(stab.max()))) * 1.04
    bins_neg = np.linspace(-hi, 0.0, 23)
    bins_pos = np.linspace(0.0, hi, 23)
    cnt_neg, _ = np.histogram(stab[y == "stable"], bins=bins_neg)
    cnt_pos, _ = np.histogram(stab[y == "unstable"], bins=bins_pos)
    ymax = max(int(cnt_neg.max()), int(cnt_pos.max()), 1)
    ymax_tick = int(math.ceil(ymax / 100.0) * 100)

    W, H = 560, 355
    ml, mr, mt, mb = 54, 20, 34, 48
    pw, ph = W - ml - mr, H - mt - mb

    def sx(v):
        return ml + (v + hi) / (2 * hi) * pw

    def sy(c):
        return mt + ph - (c / ymax_tick) * ph

    elems = []
    # Horizontal zero-baselined gridlines
    step = 200 if ymax_tick >= 600 else 100
    for tick in range(0, ymax_tick + 1, step):
        yy = sy(tick)
        sw = "1.4" if tick == 0 else "0.8"
        col = "#111315" if tick == 0 else "#D6D1C4"
        elems.append(f'<line x1="{ml}" y1="{yy:.1f}" x2="{W-mr}" y2="{yy:.1f}" stroke="{col}" stroke-width="{sw}"/>')
        elems.append(f'<text x="{ml-8}" y="{yy+4:.1f}" text-anchor="end" font-family="JetBrains Mono,monospace" font-size="11.5" fill="#4A4E54">{tick}</text>')

    # Zero separator razor
    xz = sx(0.0)
    # Left bars (stable)
    for k, c in enumerate(cnt_neg):
        x0, x1 = sx(bins_neg[k]), sx(bins_neg[k + 1])
        y0 = sy(c)
        bh = sy(0) - y0
        if bh > 0.5:
            elems.append(f'<rect x="{x0+0.6:.1f}" y="{y0:.1f}" width="{max(1.0, x1-x0-1.2):.1f}" height="{bh:.1f}" fill="#0B6E63"/>')
    # Right bars (unstable)
    for k, c in enumerate(cnt_pos):
        x0, x1 = sx(bins_pos[k]), sx(bins_pos[k + 1])
        y0 = sy(c)
        bh = sy(0) - y0
        if bh > 0.5:
            elems.append(f'<rect x="{x0+0.6:.1f}" y="{y0:.1f}" width="{max(1.0, x1-x0-1.2):.1f}" height="{bh:.1f}" fill="#C83E2B"/>')

    # Threshold line at stab = 0
    elems.append(f'<line x1="{xz:.1f}" y1="{mt-4}" x2="{xz:.1f}" y2="{mt+ph}" stroke="#111315" stroke-width="1.8" stroke-dasharray="5 3"/>')
    elems.append(f'<text x="{xz:.1f}" y="{mt-10}" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="12" font-weight="700" fill="#111315">stab = 0 boundary (0 exceptions)</text>')

    # Group labels on chart
    elems.append(f'<text x="{(ml+xz)/2:.1f}" y="{mt+18}" text-anchor="middle" font-family="Plus Jakarta Sans,sans-serif" font-size="13.5" font-weight="700" fill="#0B6E63">stable · {F["stable_n"]:,} ({F["stable_pct"]})</text>')
    elems.append(f'<text x="{(xz+W-mr)/2:.1f}" y="{mt+18}" text-anchor="middle" font-family="Plus Jakarta Sans,sans-serif" font-size="13.5" font-weight="700" fill="#C83E2B">unstable · {F["unstable_n"]:,} ({F["unstable_pct"]})</text>')

    # X axis ticks
    for xv in (-0.08, -0.04, 0.0, 0.04, 0.08):
        if abs(xv) <= hi:
            xx = sx(xv)
            elems.append(f'<line x1="{xx:.1f}" y1="{mt+ph}" x2="{xx:.1f}" y2="{mt+ph+5}" stroke="#111315" stroke-width="1"/>')
            elems.append(f'<text x="{xx:.1f}" y="{mt+ph+19}" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="11.5" fill="#4A4E54">{xv:+.2f}</text>')

    elems.append(f'<text x="{ml + pw/2:.1f}" y="{H-6}" text-anchor="middle" font-family="Plus Jakarta Sans,sans-serif" font-size="12.5" font-weight="600" fill="#111315">stab (dominant eigenvalue real part, s⁻¹) — Removed via Weka Remove</text>')
    elems.append(f'<text x="16" y="{mt + ph/2:.1f}" text-anchor="middle" transform="rotate(-90 16 {mt+ph/2:.1f})" font-family="Plus Jakarta Sans,sans-serif" font-size="12" font-weight="600" fill="#4A4E54">Episodes (N = 10,000)</text>')

    return f'<svg id="svg-leakage" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Histogram of stab showing 100 percent target leakage">{"".join(elems)}</svg>'


def svg_collinearity_proof(clean_df, F):
    """Power-block Pearson correlation matrix + log10 conservation residual gauge."""
    pcols = ["p1", "p2", "p3", "p4"]
    corr = clean_df[pcols].corr().to_numpy()
    res = clean_df[pcols].sum(axis=1).abs()
    max_res = float(res.max())

    W, H = 584, 355
    # Left zone: 4x4 heatmap matrix (p1..p4)
    mx0, my0, cell = 42, 46, 52
    elems = []
    elems.append(f'<text x="{mx0}" y="24" font-family="Plus Jakarta Sans,sans-serif" font-size="13" font-weight="700" fill="#111315">Power-block Pearson r (p₁..p₄)</text>')
    for i, name in enumerate(pcols):
        elems.append(f'<text x="{mx0 + i*cell + cell/2:.1f}" y="{my0 - 8}" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="12.5" font-weight="600" fill="#111315">p<tspan dy="3" font-size="9.5">{i+1}</tspan></text>')
        elems.append(f'<text x="{mx0 - 10}" y="{my0 + i*cell + cell/2 + 4:.1f}" text-anchor="end" font-family="JetBrains Mono,monospace" font-size="12.5" font-weight="600" fill="#111315">p<tspan dy="3" font-size="9.5">{i+1}</tspan></text>')
        for j in range(4):
            r = float(corr[i, j])
            x, y = mx0 + j * cell, my0 + i * cell
            if i == j:
                fill, tc = "#111315", "#F4F2EC"
            elif i == 0 or j == 0:
                fill, tc = "#F9E6E3", "#C83E2B"
            else:
                fill, tc = "#EFECE4", "#4A4E54"
            elems.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="{fill}" stroke="#F6F4EF" stroke-width="2"/>')
            elems.append(f'<text x="{x + cell/2:.1f}" y="{y + cell/2 + 5:.1f}" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="12" font-weight="700" fill="{tc}">{r:+.2f}</text>')

    elems.append(f'<text x="{mx0}" y="{my0 + 4*cell + 26}" font-family="JetBrains Mono,monospace" font-size="11.5" fill="#4A4E54">Max |r| across 12 vars = {F["max_corr"]}</text>')
    elems.append(f'<text x="{mx0}" y="{my0 + 4*cell + 45}" font-family="Plus Jakarta Sans,sans-serif" font-size="12" fill="#4A4E54">Pairwise correlation stays &lt; 0.60</text>')

    # Right zone: exact conservation residual proof vs correlation threshold
    rx = 296
    elems.append('<line x1="274" y1="16" x2="274" y2="335" stroke="#D6D1C4" stroke-width="1"/>')
    elems.append(f'<text x="{rx}" y="24" font-family="Plus Jakarta Sans,sans-serif" font-size="13" font-weight="700" fill="#111315">Algebraic Conservation Residual</text>')
    elems.append(f'<text x="{rx}" y="58" font-family="JetBrains Mono,monospace" font-size="15" font-weight="700" fill="#111315">p₁ + p₂ + p₃ + p₄ = 0</text>')
    elems.append(f'<text x="{rx}" y="80" font-family="Plus Jakarta Sans,sans-serif" font-size="12.5" fill="#4A4E54">Max observed |Σp| over 10,000 rows:</text>')
    elems.append(f'<text x="{rx}" y="114" font-family="JetBrains Mono,monospace" font-size="27" font-weight="700" fill="#C83E2B">{max_res:.2e}</text>')
    elems.append(f'<text x="{rx}" y="136" font-family="JetBrains Mono,monospace" font-size="11.5" fill="#4A4E54">IEEE-754 machine epsilon residual</text>')

    # Log10 magnitude comparison bar (order of magnitude 10^-16 to 10^0)
    gy = 176
    gw = 266
    elems.append(f'<text x="{rx}" y="{gy-10}" font-family="Plus Jakarta Sans,sans-serif" font-size="12" font-weight="600" fill="#111315">Log₁₀ Residual vs Screening Cutoff</text>')
    def sx_log(exp):
        return rx + (exp + 16.0) / 16.0 * gw

    elems.append(f'<rect x="{rx}" y="{gy}" width="{gw}" height="18" fill="#EFECE4"/>')
    exp_res = max(-15.9, math.log10(max_res))
    elems.append(f'<rect x="{rx}" y="{gy}" width="{sx_log(exp_res)-rx:.1f}" height="18" fill="#C83E2B"/>')
    elems.append(f'<line x1="{sx_log(-1.0):.1f}" y1="{gy-5}" x2="{sx_log(-1.0):.1f}" y2="{gy+23}" stroke="#0B6E63" stroke-width="2" stroke-dasharray="3 2"/>')
    elems.append(f'<text x="{rx}" y="{gy+36}" font-family="JetBrains Mono,monospace" font-size="11" fill="#C83E2B">observed ~10⁻¹⁵</text>')
    elems.append(f'<text x="{rx+gw}" y="{gy+36}" text-anchor="end" font-family="JetBrains Mono,monospace" font-size="11" fill="#0B6E63">cutoff 10⁻¹</text>')

    # Verdict box clean hairline
    elems.append(f'<line x1="{rx}" y1="242" x2="{rx+gw}" y2="242" stroke="#111315" stroke-width="1.2"/>')
    elems.append(f'<text x="{rx}" y="264" font-family="Plus Jakarta Sans,sans-serif" font-size="13" font-weight="700" fill="#111315">Why both traps matter:</text>')
    elems.append(f'<text x="{rx}" y="285" font-family="Plus Jakarta Sans,sans-serif" font-size="12" fill="#4A4E54">1. Drop stab before split (zero leakage).</text>')
    elems.append(f'<text x="{rx}" y="305" font-family="Plus Jakarta Sans,sans-serif" font-size="12" fill="#4A4E54">2. Keep p₁..p₄ in ARFF for Step 1–2,</text>')
    elems.append(f'<text x="{rx}" y="323" font-family="Plus Jakarta Sans,sans-serif" font-size="12" fill="#4A4E54">   then ablate full vs no_p₁ vs no_p.</text>')

    return f'<svg id="svg-collinearity" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Power block correlation matrix and conservation residual proof">{"".join(elems)}</svg>'


def svg_pipeline_arch(F):
    """Dark-theme 4-stage crisp pipeline schematic for Slide 4."""
    W, H = 1168, 184
    stages = [
        ("01", "Input Schema", "Data_for_UCI_named.csv → ARFF", f"{F['n_full']} numeric + nominal stabf", ""),
        ("02", "DmClassifier.java CLI", "Single modular Java entrypoint", "preprocess · train · eval", "predict · cluster · seqmine"),
        ("03", f"Weka {F['weka']} Core", "FilteredClassifier wrapper", "FixedSeedClassifier (-S 1 lock)", ""),
        ("04", "Artifact & Telemetry", "SerializationHelper.writeAll", "{Model, Header} + JSON logs", ""),
    ]
    bw, gap = 256, 48
    elems = [
        '<defs><marker id="arr-arch" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
        '<path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#2DD4BF"/></marker></defs>'
    ]
    for i, (num_s, title, line1, line2, line3) in enumerate(stages):
        x = i * (bw + gap)
        is_cli = (i == 1)
        is_out = (i == 3)
        fill = "#181B1F"
        stroke = "#2DD4BF" if is_out else ("#F4F2EC" if is_cli else "#2A2F36")
        elems.append(f'<rect x="{x}" y="10" width="{bw}" height="162" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>')
        elems.append(f'<text x="{x+18}" y="36" font-family="JetBrains Mono,monospace" font-size="12" font-weight="600" fill="#2DD4BF">STAGE {num_s}</text>')
        elems.append(f'<text x="{x+18}" y="66" font-family="Source Serif 4,Georgia,serif" font-size="20" font-weight="600" fill="#F4F2EC">{esc(title)}</text>')
        elems.append(f'<text x="{x+18}" y="98" font-family="Plus Jakarta Sans,sans-serif" font-size="13" fill="#B8BDC5">{esc(line1)}</text>')
        elems.append(f'<text x="{x+18}" y="128" font-family="JetBrains Mono,monospace" font-size="11.5" fill="{"#2DD4BF" if is_out else "#8A919C"}">{esc(line2)}</text>')
        if line3:
            elems.append(f'<text x="{x+18}" y="148" font-family="JetBrains Mono,monospace" font-size="11.5" fill="#8A919C">{esc(line3)}</text>')
        if i < 3:
            ax0, ax1 = x + bw + 6, x + bw + gap - 8
            elems.append(f'<line x1="{ax0}" y1="91" x2="{ax1}" y2="91" stroke="#2DD4BF" stroke-width="1.6" marker-end="url(#arr-arch)"/>')

    return f'<svg id="svg-arch" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Four stage DmClassifier Java pipeline">{"".join(elems)}</svg>'


def svg_predictor_signal(train_df, eda):
    """Combined class density strips (tau1, g1, p1 on 8,000 train rows) + |r_pb| signal bar chart."""
    W, H = 710, 445
    elems = []

    # Left half (x=0..360): 3 density panels from canonical 8,000 train rows
    feats = [
        ("tau1", "Reaction Time τ₁ [s]", "Strong separation"),
        ("g1", "Price Elasticity γ₁ [s⁻¹]", "Moderate shift"),
        ("p1", "Producer Power p₁ [s⁻²]", "Complete overlap"),
    ]
    elems.append('<text x="0" y="18" font-family="Plus Jakarta Sans,sans-serif" font-size="13" font-weight="700" fill="#111315">Train Class Densities (N = 8,000)</text>')
    # Legend top-right of density col
    elems.append('<line x1="210" y1="14" x2="228" y2="14" stroke="#0B6E63" stroke-width="2.5"/>')
    elems.append('<text x="233" y="18" font-family="Plus Jakarta Sans,sans-serif" font-size="12" font-weight="600" fill="#0B6E63">stable</text>')
    elems.append('<line x1="286" y1="14" x2="304" y2="14" stroke="#C83E2B" stroke-width="2.5"/>')
    elems.append('<text x="309" y="18" font-family="Plus Jakarta Sans,sans-serif" font-size="12" font-weight="600" fill="#C83E2B">unstable</text>')

    px0, pw = 8, 344
    for idx, (col, label, verdict) in enumerate(feats):
        top_y = 38 + idx * 136
        base_y = top_y + 92
        v_all = train_df[col].to_numpy()
        vmin, vmax = float(v_all.min()), float(v_all.max())
        bins = np.linspace(vmin, vmax, 29)
        h_st, _ = np.histogram(train_df.loc[train_df["stabf"] == "stable", col], bins=bins, density=True)
        h_un, _ = np.histogram(train_df.loc[train_df["stabf"] == "unstable", col], bins=bins, density=True)
        dmax = max(float(h_st.max()), float(h_un.max()), 1e-9) * 1.12
        xs = [(px0 + (0.5 * (bins[k] + bins[k + 1]) - vmin) / (vmax - vmin) * pw) for k in range(len(h_st))]

        vcol = "#0B6E63" if idx == 0 else ("#4A4E54" if idx == 1 else "#C83E2B")
        elems.append(f'<text x="{px0}" y="{top_y + 10}" font-family="Plus Jakarta Sans,sans-serif" font-size="12.5" font-weight="700" fill="#111315">{esc(label)}</text>')
        elems.append(f'<text x="{px0+pw}" y="{top_y + 10}" text-anchor="end" font-family="JetBrains Mono,monospace" font-size="11.5" font-weight="600" fill="{vcol}">{esc(verdict)}</text>')
        elems.append(f'<line x1="{px0}" y1="{base_y}" x2="{px0+pw}" y2="{base_y}" stroke="#111315" stroke-width="1"/>')

        for cls_h, stroke_c, fill_c in [(h_un, "#C83E2B", "rgba(200,62,43,0.14)"), (h_st, "#0B6E63", "rgba(11,110,99,0.16)")]:
            pts = [(xs[k], base_y - (cls_h[k] / dmax) * 68) for k in range(len(cls_h))]
            poly = f"M {pts[0][0]:.1f} {base_y} " + " ".join(f"L {x:.1f} {y:.1f}" for x, y in pts) + f" L {pts[-1][0]:.1f} {base_y} Z"
            line_d = f"M {pts[0][0]:.1f} {pts[0][1]:.1f} " + " ".join(f"L {x:.1f} {y:.1f}" for x, y in pts[1:])
            elems.append(f'<path d="{poly}" fill="{fill_c}"/>')
            elems.append(f'<path d="{line_d}" fill="none" stroke="{stroke_c}" stroke-width="2.2"/>')

        elems.append(f'<text x="{px0}" y="{base_y+14}" font-family="JetBrains Mono,monospace" font-size="10.5" fill="#686D75">{vmin:.2f}</text>')
        elems.append(f'<text x="{px0+pw}" y="{base_y+14}" text-anchor="end" font-family="JetBrains Mono,monospace" font-size="10.5" fill="#686D75">{vmax:.2f}</text>')

    # Vertical divider
    elems.append('<line x1="376" y1="6" x2="376" y2="435" stroke="#D6D1C4" stroke-width="1"/>')

    # Right half (x=396..705): zero-baselined |r_pb| correlation with stabf across all 12 predictors
    rx0, rbw = 446, 200
    pb = eda["point_biserial_with_target"]
    ordered = sorted(pb.items(), key=lambda kv: abs(kv[1]), reverse=True)
    elems.append('<text x="396" y="18" font-family="Plus Jakarta Sans,sans-serif" font-size="13" font-weight="700" fill="#111315">Target Signal |r_pb| (Zero-Baselined)</text>')
    elems.append(f'<line x1="{rx0}" y1="36" x2="{rx0}" y2="416" stroke="#111315" stroke-width="1.2"/>')
    max_r = 0.28
    for row_i, (feat, rval) in enumerate(ordered):
        y = 44 + row_i * 31
        ar = abs(rval)
        bw_val = max(1.5, (ar / max_r) * rbw)
        if feat.startswith("tau"):
            fc = "#0B6E63"
        elif feat.startswith("g"):
            fc = "#4A4E54"
        else:
            fc = "#C83E2B"
        elems.append(f'<text x="{rx0-8}" y="{y+14}" text-anchor="end" font-family="JetBrains Mono,monospace" font-size="12" font-weight="600" fill="{fc if feat.startswith("p") else "#111315"}">{feat}</text>')
        elems.append(f'<rect x="{rx0}" y="{y+2}" width="{bw_val:.1f}" height="16" fill="{fc}"/>')
        elems.append(f'<text x="{rx0 + bw_val + 6:.1f}" y="{y+14}" font-family="JetBrains Mono,monospace" font-size="11.5" font-weight="600" fill="{fc}">{ar:.3f}</text>')

    elems.append(f'<text x="{rx0}" y="434" font-family="JetBrains Mono,monospace" font-size="10.5" fill="#686D75">0.00</text>')
    elems.append(f'<text x="{rx0 + (0.125/max_r)*rbw:.1f}" y="434" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="10.5" fill="#686D75">0.125</text>')
    elems.append(f'<text x="{rx0 + (0.25/max_r)*rbw:.1f}" y="434" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="10.5" fill="#686D75">0.25</text>')

    return f'<svg id="svg-signal" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Class densities and point biserial correlation across 12 predictors">{"".join(elems)}</svg>'


def svg_j48_gap(F):
    """Zero-baselined 0-100% bar chart highlighting the -11.51 pp J48 overfitting gap + ZeroR."""
    W, H = 580, 314
    ml, mr, mt, mb = 148, 72, 26, 46
    pw, ph = W - ml - mr, H - mt - mb
    zeror = float(F["zeror"].rstrip("%"))
    items = [
        ("Resubstitution", float(F["j48_resub"].rstrip("%")), F["j48_resub"], "#C83E2B"),
        (f"{F['folds']}-Fold CV", float(F["j48_cv"].rstrip("%")), F["j48_cv"], "#111315"),
        ("Unseen Holdout", float(F["j48_ho"].rstrip("%")), F["j48_ho"], "#0B6E63"),
    ]

    def sx(v):
        return ml + (v / 100.0) * pw

    elems = []
    # 0..100 gridlines
    for tick in (0, 20, 40, 60, 80, 100):
        xx = sx(tick)
        sw = "1.4" if tick == 0 else "0.8"
        col = "#111315" if tick == 0 else "#D6D1C4"
        elems.append(f'<line x1="{xx:.1f}" y1="{mt}" x2="{xx:.1f}" y2="{mt+ph}" stroke="{col}" stroke-width="{sw}"/>')
        elems.append(f'<text x="{xx:.1f}" y="{mt+ph+18}" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="11.5" fill="#4A4E54">{tick}%</text>')

    # ZeroR baseline line
    xz = sx(zeror)
    elems.append(f'<line x1="{xz:.1f}" y1="{mt-4}" x2="{xz:.1f}" y2="{mt+ph}" stroke="#686D75" stroke-width="1.6" stroke-dasharray="4 3"/>')
    elems.append(f'<text x="{xz:.1f}" y="{mt-10}" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="11.5" font-weight="600" fill="#4A4E54">ZeroR {F["zeror"]}</text>')

    row_y = []
    for i, (lab, val, disp, col) in enumerate(items):
        y = mt + 14 + i * 76
        row_y.append(y)
        bw = (val / 100.0) * pw
        elems.append(f'<text x="{ml-12}" y="{y+20}" text-anchor="end" font-family="Plus Jakarta Sans,sans-serif" font-size="14" font-weight="600" fill="#111315">{esc(lab)}</text>')
        elems.append(f'<rect x="{ml}" y="{y}" width="{bw:.1f}" height="28" fill="{col}"/>')
        elems.append(f'<text x="{ml+bw+8:.1f}" y="{y+20}" font-family="JetBrains Mono,monospace" font-size="15" font-weight="700" fill="{col}">{esc(disp)}</text>')

    # Clean bracket gap inside the 48px band between bar 0 and bar 1
    x_resub = sx(items[0][1])
    x_cv = sx(items[1][1])
    y_br = row_y[0] + 44
    elems.append(f'<line x1="{x_cv:.1f}" y1="{y_br}" x2="{x_resub:.1f}" y2="{y_br}" stroke="#C83E2B" stroke-width="1.6"/>')
    elems.append(f'<line x1="{x_cv:.1f}" y1="{y_br-5}" x2="{x_cv:.1f}" y2="{y_br+5}" stroke="#C83E2B" stroke-width="1.6"/>')
    elems.append(f'<line x1="{x_resub:.1f}" y1="{y_br-5}" x2="{x_resub:.1f}" y2="{y_br+5}" stroke="#C83E2B" stroke-width="1.6"/>')
    elems.append(f'<text x="{(x_cv+x_resub)/2:.1f}" y="{y_br+18}" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="12" font-weight="700" fill="#C83E2B">−{F["gap"]} pp overfit gap</text>')
    elems.append(f'<text x="{ml+pw/2:.1f}" y="{H-6}" text-anchor="middle" font-family="Plus Jakarta Sans,sans-serif" font-size="12" fill="#4A4E54">Accuracy (%) — Zero-baselined scale (0% to 100%)</text>')

    return f'<svg id="svg-j48-gap" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="J48 zero-baselined generalization gap">{"".join(elems)}</svg>'


def svg_matrix_18(d, F):
    """Zero-baselined 0-100% grouped horizontal bar chart of all 18 CV runs + ZeroR line."""
    cells = {(c["clf"], c["variant"]): c["accuracyPct"] for c in d["matrix"]["cells"]}
    zeror = float(d["zeror"]["accuracyPct"])
    learners = [
        ("rf", "RandomForest"),
        ("ibk_K5", "IBk (K = 5)"),
        ("j48", "J48 (C4.5)"),
        ("j48_M10", "J48 -M 10"),
        ("nb", "NaiveBayes"),
        ("smo", "SMO (Linear)"),
    ]
    variants = [
        ("no_p", "no_p (8 feats)", "#0B6E63"),
        ("no_p1", "no_p₁ (11 feats)", "#7A828C"),
        ("full", "full (12 feats)", "#2C3137"),
    ]

    W, H = 710, 470
    ml, mr, mt, mb = 122, 68, 42, 46
    pw, ph = W - ml - mr, H - mt - mb

    def sx(v):
        return ml + (v / 100.0) * pw

    elems = []
    # Top legend
    lx = ml
    for _, vlabel, col in variants:
        elems.append(f'<rect x="{lx}" y="8" width="14" height="14" fill="{col}"/>')
        elems.append(f'<text x="{lx+20}" y="19" font-family="Plus Jakarta Sans,sans-serif" font-size="12.5" font-weight="600" fill="#111315">{vlabel}</text>')
        lx += 145
    elems.append(f'<line x1="{lx}" y1="15" x2="{lx+18}" y2="15" stroke="#C83E2B" stroke-width="1.8" stroke-dasharray="4 3"/>')
    elems.append(f'<text x="{lx+24}" y="19" font-family="Plus Jakarta Sans,sans-serif" font-size="12.5" font-weight="600" fill="#C83E2B">ZeroR {F["zeror"]}</text>')

    # 0..100 gridlines
    for tick in (0, 20, 40, 60, 80, 100):
        xx = sx(tick)
        sw = "1.4" if tick == 0 else "0.8"
        col = "#111315" if tick == 0 else "#D6D1C4"
        elems.append(f'<line x1="{xx:.1f}" y1="{mt}" x2="{xx:.1f}" y2="{mt+ph}" stroke="{col}" stroke-width="{sw}"/>')
        elems.append(f'<text x="{xx:.1f}" y="{mt+ph+18}" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="11.5" fill="#4A4E54">{tick}%</text>')

    # Groups
    grp_h = ph / len(learners)
    bar_h = 13.5
    for gi, (clf, label) in enumerate(learners):
        gy = mt + gi * grp_h + 6
        if gi > 0:
            elems.append(f'<line x1="0" y1="{mt+gi*grp_h:.1f}" x2="{W-10}" y2="{mt+gi*grp_h:.1f}" stroke="#E5E0D5" stroke-width="1"/>')
        elems.append(f'<text x="{ml-10}" y="{gy + 28:.1f}" text-anchor="end" font-family="Plus Jakarta Sans,sans-serif" font-size="13.5" font-weight="700" fill="{"#0B6E63" if clf=="rf" else "#111315"}">{esc(label)}</text>')
        for vi, (var, _, col) in enumerate(variants):
            val = cells[(clf, var)]
            by = gy + vi * (bar_h + 3)
            bw = (val / 100.0) * pw
            is_best = (clf == "rf" and var == "no_p")
            elems.append(f'<rect x="{ml}" y="{by:.1f}" width="{bw:.1f}" height="{bar_h:.1f}" fill="{col}"/>')
            elems.append(
                f'<text x="{ml+bw+6:.1f}" y="{by+11:.1f}" font-family="JetBrains Mono,monospace" '
                f'font-size="11.5" font-weight="{"700" if is_best else "500"}" fill="{"#0B6E63" if is_best else "#2C3137"}">{gs.pc(val, 2)}</text>'
            )

    # ZeroR dashed vertical baseline
    xz = sx(zeror)
    elems.append(f'<line x1="{xz:.1f}" y1="{mt-4}" x2="{xz:.1f}" y2="{mt+ph+2}" stroke="#C83E2B" stroke-width="1.8" stroke-dasharray="5 3"/>')
    elems.append(f'<text x="{ml+pw/2:.1f}" y="{H-5}" text-anchor="middle" font-family="Plus Jakarta Sans,sans-serif" font-size="12" fill="#4A4E54">10-Fold Stratified Cross-Validation Accuracy (%) — Honest Zero-Baselined Axis (0% to 100%)</text>')

    return f'<svg id="svg-matrix18" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Zero-baselined 18-run CV accuracy comparison">{"".join(elems)}</svg>'


def svg_wrapper_flow(F):
    """Crisp schema-safe FilteredClassifier inference flow diagram for Slide 8."""
    W, H = 500, 430
    steps = [
        ("INPUT ARFF", f"Native {F['n_full']}-Feature File", "grid_stability_test.arff (2,000 rows)", "#EFECE4", "#111315", "#111315"),
        ("SCHEMA GUARD", "equalHeadersMsg() Check", "Mismatch prints SCHEMA_MISMATCH · exit 2", "#F9E6E3", "#C83E2B", "#C83E2B"),
        ("INTERNAL FILTER", f"Remove(p₁..p₄) · {F['n_full']} → {F['n_no_p']}", "Executed INSIDE FilteredClassifier", "#EFECE4", "#111315", "#4A4E54"),
        ("ENSEMBLE OUTPUT", "FixedSeedRandomForest (-I 100 -S 1)", f"Holdout {F['rf_ho']} ({F['rf_ho_ok']:,} / {F['test_rows']:,})", "#E3F1EE", "#0B6E63", "#0B6E63"),
    ]
    elems = [
        '<defs><marker id="arr-wrap" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
        '<path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#111315"/></marker></defs>'
    ]
    bh, gap, x0, bw = 82, 26, 20, 460
    for i, (kicker, title, sub, bg, bdr, subc) in enumerate(steps):
        y = 10 + i * (bh + gap)
        elems.append(f'<rect x="{x0}" y="{y}" width="{bw}" height="{bh}" fill="{bg}" stroke="{bdr}" stroke-width="1.3"/>')
        elems.append(f'<text x="{x0+18}" y="{y+22}" font-family="JetBrains Mono,monospace" font-size="11" font-weight="600" fill="{subc}">{esc(kicker)}</text>')
        elems.append(f'<text x="{x0+18}" y="{y+46}" font-family="Plus Jakarta Sans,sans-serif" font-size="16" font-weight="700" fill="#111315">{esc(title)}</text>')
        elems.append(f'<text x="{x0+18}" y="{y+67}" font-family="JetBrains Mono,monospace" font-size="12" fill="{subc}">{esc(sub)}</text>')
        if i < 3:
            ym = y + bh
            elems.append(f'<line x1="{x0+bw/2:.1f}" y1="{ym+2}" x2="{x0+bw/2:.1f}" y2="{ym+gap-4}" stroke="#111315" stroke-width="1.5" marker-end="url(#arr-wrap)"/>')

    return f'<svg id="svg-wrapper" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Schema-safe FilteredClassifier inference pipeline">{"".join(elems)}</svg>'


def svg_seqmine_cascade():
    """Crisp 4-step intra-episode reaction-cascade flow for Slide 9."""
    W, H = 560, 96
    nodes = [
        ("Producer", "τ₁ · γ₁"),
        ("Consumer", "τ₍₂₎ · γ"),
        ("Consumer", "τ₍₃₎ · γ"),
        ("Consumer", "τ₍₄₎ · γ"),
        ("Class", "stabf"),
    ]
    elems = [
        '<defs><marker id="arr-seq" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto">'
        '<path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#111315"/></marker></defs>'
    ]
    bw, gap = 92, 22
    for i, (r, sp) in enumerate(nodes):
        x = i * (bw + gap)
        is_last = (i == 4)
        fill = "#0B6E63" if is_last else "#EFECE4"
        bdr = "#0B6E63" if is_last else "#111315"
        tc1 = "#E3F1EE" if is_last else "#4A4E54"
        tc2 = "#FFFFFF" if is_last else "#111315"
        elems.append(f'<rect x="{x}" y="14" width="{bw}" height="64" fill="{fill}" stroke="{bdr}" stroke-width="1.2"/>')
        elems.append(f'<text x="{x+bw/2:.1f}" y="38" text-anchor="middle" font-family="Plus Jakarta Sans,sans-serif" font-size="11.5" font-weight="700" fill="{tc1}">{esc(r)}</text>')
        elems.append(f'<text x="{x+bw/2:.1f}" y="60" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="13" font-weight="600" fill="{tc2}">{esc(sp)}</text>')
        if i < 4:
            elems.append(f'<line x1="{x+bw+3}" y1="46" x2="{x+bw+gap-5}" y2="46" stroke="#111315" stroke-width="1.4" marker-end="url(#arr-seq)"/>')

    return f'<svg id="svg-seqcascade" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Intra-episode 4-step physical reaction cascade">{"".join(elems)}</svg>'


def svg_cm_compare(F):
    """Side-by-side 2x2 holdout confusion matrix comparison: J48 vs RandomForest (N=2,000)."""
    cm_dt = F["cm_dt"]
    cm_rf = F["cm_rf"]
    W, H = 640, 384
    elems = []

    panels = [
        (36, "Step 2: DECISIONTREE (J48)", f"{F['dt']['acc']} · {F['dt_err']} errors", cm_dt, False),
        (356, "Step 3: RANDOMFOREST (no_p)", f"{F['rf']['acc']} · {F['rf_err']} errors", cm_rf, True),
    ]
    cell = 104
    for px, title, sub, cm, is_win in panels:
        tc = "#0B6E63" if is_win else "#111315"
        elems.append(f'<text x="{px}" y="22" font-family="Plus Jakarta Sans,sans-serif" font-size="14" font-weight="700" fill="{tc}">{esc(title)}</text>')
        elems.append(f'<text x="{px}" y="42" font-family="JetBrains Mono,monospace" font-size="12.5" font-weight="600" fill="#4A4E54">{esc(sub)}</text>')
        gx, gy = px + 36, 70
        elems.append(f'<text x="{gx + cell/2}" y="{gy - 8}" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="11.5" font-weight="600" fill="#4A4E54">pred stable</text>')
        elems.append(f'<text x="{gx + cell*1.5}" y="{gy - 8}" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="11.5" font-weight="600" fill="#4A4E54">pred unstable</text>')
        elems.append(f'<text x="{gx - 8}" y="{gy + cell/2 + 4}" text-anchor="end" font-family="JetBrains Mono,monospace" font-size="11" font-weight="600" fill="#4A4E54">act S</text>')
        elems.append(f'<text x="{gx - 8}" y="{gy + cell*1.5 + 4}" text-anchor="end" font-family="JetBrains Mono,monospace" font-size="11" font-weight="600" fill="#4A4E54">act U</text>')

        cell_meta = [
            (0, 0, True, "TP · stable"),
            (0, 1, False, "FN · missed stable"),
            (1, 0, False, "FP · false alarm"),
            (1, 1, True, "TN · unstable"),
        ]
        for r, c, ok, tag in cell_meta:
            x, y = gx + c * cell, gy + r * cell
            bg = "#E3F1EE" if ok else "#F9E6E3"
            vc = "#0B6E63" if ok else "#C83E2B"
            elems.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="{bg}" stroke="#F6F4EF" stroke-width="3"/>')
            elems.append(f'<text x="{x+cell/2}" y="{y+51}" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="25" font-weight="700" fill="{vc}">{cm[r][c]:,}</text>')
            elems.append(f'<text x="{x+cell/2}" y="{y+74}" text-anchor="middle" font-family="Plus Jakarta Sans,sans-serif" font-size="10.5" font-weight="600" fill="#4A4E54">{tag}</text>')

        srec = cm[0][0] / (cm[0][0] + cm[0][1]) * 100
        urec = cm[1][1] / (cm[1][0] + cm[1][1]) * 100
        ry0 = gy + 2 * cell + 22
        elems.append(f'<text x="{gx}" y="{ry0}" font-family="JetBrains Mono,monospace" font-size="12" fill="{"#0B6E63" if is_win else "#C83E2B"}" font-weight="700">Stable recall: {srec:.2f}%</text>')
        elems.append(f'<text x="{gx}" y="{ry0 + 18}" font-family="JetBrains Mono,monospace" font-size="12" fill="#4A4E54">Unstable recall: {urec:.2f}%</text>')

    # Delta summary strip cleanly below recall lines
    elems.append('<line x1="36" y1="336" x2="620" y2="336" stroke="#111315" stroke-width="1.2"/>')
    fn_delta = cm_dt[0][1] - cm_rf[0][1]
    fp_delta = cm_dt[1][0] - cm_rf[1][0]
    elems.append(
        f'<text x="36" y="360" font-family="Plus Jakarta Sans,sans-serif" font-size="13" font-weight="700" fill="#0B6E63">'
        f'Error reduction breakdown (N = 2,000): +{fn_delta} stable episodes recovered · −{fp_delta} false alarms</text>'
    )

    return f'<svg id="svg-cm-compare" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Holdout confusion matrices comparison J48 vs RandomForest">{"".join(elems)}</svg>'


def svg_runtime_pareto(d, F):
    """Log-scale Pareto frontier plot of 10-fold CV runtime (ms) vs CV accuracy (%) on no_p."""
    rows = [r for r in d["matrix"]["cells"] if r["variant"] == "no_p"]
    names = {
        "nb": ("NaiveBayes", 14, 4, "#111315"),
        "j48_M10": ("J48 -M 10", 14, 12, "#4A4E54"),
        "j48": ("J48", -14, -14, "#111315"),
        "ibk_K5": ("IBk K=5", 14, 12, "#111315"),
        "smo": ("SMO (dominated)", -14, -10, "#C83E2B"),
        "rf": ("RandomForest (champion)", -14, -22, "#0B6E63"),
    }

    W, H = 640, 440
    ml, mr, mt, mb = 64, 34, 34, 62
    pw, ph = W - ml - mr, H - mt - mb
    x_lo, x_hi = math.log10(200), math.log10(35000)
    y_lo, y_hi = 79.0, 94.5

    def sx(ms):
        return ml + (math.log10(ms) - x_lo) / (x_hi - x_lo) * pw

    def sy(acc):
        return mt + ph - (acc - y_lo) / (y_hi - y_lo) * ph

    elems = []
    # Gridlines
    for ytick in (80, 82, 84, 86, 88, 90, 92, 94):
        yy = sy(ytick)
        elems.append(f'<line x1="{ml}" y1="{yy:.1f}" x2="{W-mr}" y2="{yy:.1f}" stroke="#D6D1C4" stroke-width="0.9"/>')
        elems.append(f'<text x="{ml-8}" y="{yy+4:.1f}" text-anchor="end" font-family="JetBrains Mono,monospace" font-size="11.5" fill="#4A4E54">{ytick}%</text>')

    for ms_tick, lbl in [(300, "300 ms"), (1000, "1,000"), (3000, "3,000"), (10000, "10,000"), (30000, "30,000 ms")]:
        xx = sx(ms_tick)
        elems.append(f'<line x1="{xx:.1f}" y1="{mt}" x2="{xx:.1f}" y2="{mt+ph}" stroke="#D6D1C4" stroke-width="0.9"/>')
        elems.append(f'<text x="{xx:.1f}" y="{mt+ph+18}" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="11.5" fill="#4A4E54">{lbl}</text>')

    # Axes frame
    elems.append(f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt+ph}" stroke="#111315" stroke-width="1.3"/>')
    elems.append(f'<line x1="{ml}" y1="{mt+ph}" x2="{W-mr}" y2="{mt+ph}" stroke="#111315" stroke-width="1.3"/>')

    # Pareto frontier line (nb -> j48 -> ibk_K5 -> rf)
    by_clf = {r["clf"]: r for r in rows}
    frontier = ["nb", "j48", "ibk_K5", "rf"]
    fpath = "M " + " L ".join(f"{sx(by_clf[c]['cvMs']):.1f} {sy(by_clf[c]['accuracyPct']):.1f}" for c in frontier)
    elems.append(f'<path d="{fpath}" fill="none" stroke="#0B6E63" stroke-width="1.8" stroke-dasharray="5 4"/>')

    # Points & labels
    for r in rows:
        clf = r["clf"]
        cx, cy = sx(r["cvMs"]), sy(r["accuracyPct"])
        lbl, ox, oy, col = names[clf]
        rad = 8 if clf == "rf" else 6
        elems.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad}" fill="{col}" stroke="#F6F4EF" stroke-width="2"/>')
        anchor = "end" if ox < 0 else "start"
        elems.append(f'<text x="{cx+ox:.1f}" y="{cy+oy:.1f}" text-anchor="{anchor}" font-family="Plus Jakarta Sans,sans-serif" font-size="13" font-weight="700" fill="{col}">{esc(lbl)}</text>')
        elems.append(
            f'<text x="{cx+ox:.1f}" y="{cy+oy+15:.1f}" text-anchor="{anchor}" font-family="JetBrains Mono,monospace" '
            f'font-size="11.5" fill="#4A4E54">{gs.pc(r["accuracyPct"], 2)} · {r["cvMs"]:,} ms</text>'
        )

    elems.append(f'<text x="{ml}" y="20" font-family="Plus Jakarta Sans,sans-serif" font-size="12.5" font-weight="700" fill="#111315">Pareto Accuracy–Latency Frontier (no_p feature set, N_train = 8,000)</text>')
    elems.append(f'<text x="{ml+pw/2:.1f}" y="{H-24}" text-anchor="middle" font-family="Plus Jakarta Sans,sans-serif" font-size="12.5" font-weight="600" fill="#111315">10-Fold CV Runtime (ms, log₁₀ scale)</text>')
    elems.append(f'<text x="{ml}" y="{H-6}" font-family="JetBrains Mono,monospace" font-size="11" fill="#686D75">Y-axis zooms 79–94.5% to resolve Pareto steps · ZeroR reference baseline = {F["zeror"]}</text>')
    elems.append(f'<text x="16" y="{mt+ph/2:.1f}" text-anchor="middle" transform="rotate(-90 16 {mt+ph/2:.1f})" font-family="Plus Jakarta Sans,sans-serif" font-size="12" font-weight="600" fill="#4A4E54">10-Fold CV Accuracy (%)</text>')

    return f'<svg id="svg-pareto" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Pareto scatter of CV accuracy versus log runtime">{"".join(elems)}</svg>'


# ---------------------------------------------------------------------------
# Booktabs Table Helper
# ---------------------------------------------------------------------------

def _booktabs(head, rows, left=(0,), mono=(), win_rows=(), warn_rows=(), win_col=None):
    ths = "".join(
        f'<th class="{"l" if i in left else ""}">{h}</th>' for i, h in enumerate(head)
    )
    trs = []
    for r_i, row in enumerate(rows, 1):
        rc = "win" if r_i in win_rows else ("warn" if r_i in warn_rows else "")
        tds = []
        for c_i, cell in enumerate(row):
            cls = []
            if c_i in left:
                cls.append("l")
            if c_i in mono:
                cls.append("m")
            if win_col is not None and c_i == win_col:
                cls.append("wincol")
            cstr = f' class="{" ".join(cls)}"' if cls else ""
            tds.append(f"<td{cstr}>{cell}</td>")
        trs.append(f'<tr class="{rc}">{"".join(tds)}</tr>')
    return f'<table class="bt"><thead><tr>{ths}</tr></thead><tbody>{"".join(trs)}</tbody></table>'


# ---------------------------------------------------------------------------
# Build All 12 Editorial Slides
# ---------------------------------------------------------------------------

ACTS = {
    1: "COVER · PROJECT OVERVIEW",
    2: "ACT I — DOMAIN, AUDIT & CLI ARCHITECTURE",
    3: "ACT I — DOMAIN, AUDIT & CLI ARCHITECTURE",
    4: "ACT I — DOMAIN, AUDIT & CLI ARCHITECTURE",
    5: "ACT II — BASELINE & 18-RUN OPTIMIZATION",
    6: "ACT II — BASELINE & 18-RUN OPTIMIZATION",
    7: "ACT II — BASELINE & 18-RUN OPTIMIZATION",
    8: "ACT II — BASELINE & 18-RUN OPTIMIZATION",
    9: "ACT III — UNSUPERVISED, HOLDOUT & DEFENSE",
    10: "ACT III — UNSUPERVISED, HOLDOUT & DEFENSE",
    11: "ACT III — UNSUPERVISED, HOLDOUT & DEFENSE",
    12: "ACT III — UNSUPERVISED, HOLDOUT & DEFENSE",
}

PRESENTERS_WITH_ID = {
    1: ("Huỳnh Quốc An", "ITDSIU24001"),
    2: ("Huỳnh Quốc An", "ITDSIU24001"),
    3: ("Huỳnh Quốc An", "ITDSIU24001"),
    4: ("Huỳnh Quốc An", "ITDSIU24001"),
    5: ("Bùi Tuấn Đạt", "ITDSIU24013"),
    6: ("Bùi Tuấn Đạt", "ITDSIU24013"),
    7: ("Bùi Tuấn Đạt", "ITDSIU24013"),
    8: ("Bùi Tuấn Đạt", "ITDSIU24013"),
    9: ("Lê Hoàng Ngọc Triển", "ITDSIU23025"),
    10: ("Lê Hoàng Ngọc Triển", "ITDSIU23025"),
    11: ("Lê Hoàng Ngọc Triển", "ITDSIU23025"),
    12: ("Lê Hoàng Ngọc Triển", "ITDSIU23025"),
}


def slide_sections(F, d, work_root):
    raw_df = _load_raw_csv(work_root)
    train_df = _load_train_arff(work_root)
    S = []

    # ---- Slide 1 · Cover Monograph (Dark, An) ----
    roster_rows = "".join(
        f'<tr><td><b>{esc(nm)}</b></td><td class="id">{sid}</td><td class="role">{esc(gs.MODULE_TAGS[nm])}</td></tr>'
        for nm, sid in gr.ROSTER
    )
    S.append(dict(
        dark=True,
        title="Smart Grid Stability Prediction Framework",
        lead="",
        body=f"""
<div class="cover-grid">
  <div class="cover-left">
    <div>
      <div class="cover-course">IT160IU — Principles of Data Mining · HCMIU · Fall 2026</div>
      <h1>Smart Grid Stability Prediction Framework</h1>
      <p class="sub">Leakage-safe Java / Weka {F['weka']} pipeline, 18-run feature ablation, clustering, and intra-episode reaction-cascade mining on UCI Dataset 471.</p>
    </div>
    <table class="roster-tbl">
      <thead><tr><th>Member</th><th>Student ID</th><th style="text-align:right">Assigned Module</th></tr></thead>
      <tbody>{roster_rows}</tbody>
    </table>
    <div style="font-family:var(--mono);font-size:11.5px;color:var(--dark-3);">
      Verified provenance · Seed-{F['seed']} split (8k / 2k) · CV seed {F['cv_seed']} · 4-4-4 Speaker Split · Duy: Lead Engineering (0 Slides)
    </div>
  </div>
  <div class="cover-right">
    <div class="cover-star">{svg_star_topology(dark=True, width=480, height=340, detailed=False)}</div>
    <div class="bigstat">
      <div class="n petrol">{F['rf_ho']}</div>
      <div class="lbl">Unseen Holdout Accuracy (RandomForest no_p)</div>
      <div class="meta">{F['rf_ho_ok']:,} / {F['test_rows']:,} correct episodes · ROC AUC {F['rf']['auc']}</div>
    </div>
    <div class="bigstat">
      <div class="n vermilion">-{F['red']}</div>
      <div class="lbl">Relative Error Reduction vs Baseline J48</div>
      <div class="meta">{F['dt_err']} → {F['rf_err']} errors · stable recall {F['dt']['srec']} → {F['rf']['srec']}</div>
    </div>
    <div class="bigstat">
      <div class="n" style="color:var(--dark-ink);">{len(F['modes'])} Modes</div>
      <div class="lbl">Single Modular DmClassifier.java CLI</div>
      <div class="meta">preprocess · train · eval · predict · cluster · seqmine</div>
    </div>
  </div>
</div>"""
    ))

    # ---- Slide 2 · Problem & Physics (Paper, An) ----
    tbl_s2 = _booktabs(
        ["Attribute", "Physical Role in DSGC Star", "Unit"],
        [
            ["<code>tau1..4</code>", "Participant reaction delay (τ<sub>1</sub> producer)", "[s]"],
            ["<code>p1..4</code>", "Nominal power · Σp = 0 conservation", "[s<sup>−2</sup>]"],
            ["<code>g1..4</code>", "Price elasticity γ — NOT mechanical damping", "[s<sup>−1</sup>]"],
            ["<code>stab</code>", "LEAKAGE: sign(stab) = stabf → Removed", "[s<sup>−1</sup>]"],
            ["<code>stabf</code>", f"Target class {{stable {F['stable_pct']}, unstable {F['unstable_pct']}}}", "nominal"],
        ],
        left=(0, 1), mono=(2,), warn_rows=(4, 5),
    )
    S.append(dict(
        dark=False,
        title="Coupled-Oscillator Physics Define Every Modeling Constraint",
        lead="Understanding the 4-node DSGC star equation prevents both target leakage and collinearity traps.",
        body=f"""
<div class="grid-2" style="grid-template-columns:46fr 54fr;">
  <div class="stack" style="justify-content:space-between;">
    <div class="svg-wrap">{svg_star_topology(dark=False, width=500, height=342, detailed=True)}</div>
    <div style="border-top:1.5px solid var(--ink);border-bottom:1px solid var(--paper-rule);padding:10px 0;">
      <div class="mono" style="font-size:18px;font-weight:700;color:var(--petrol);">p<sub>1</sub> + p<sub>2</sub> + p<sub>3</sub> + p<sub>4</sub> = 0</div>
      <div style="font-size:14.5px;color:var(--ink-2);margin-top:4px;line-height:1.42;">
        Large reaction lag (τ) + steep price elasticity (γ) triggers instability (<code>stab &gt; 0</code>). Power balance makes p<sub>1</sub> redundant.
      </div>
    </div>
  </div>
  <div class="stack col-rule" style="justify-content:space-between;">
    <div>
      <div class="sec-h">Physical Variable Contract (UCI Dataset 471)</div>
      {tbl_s2}
    </div>
    <div class="note-block">
      <div class="sec-h vermilion">Critical Domain Corrections</div>
      <p><b>Elasticity, not damping:</b> <code>g1..g4</code> measure economic <b>price elasticity γ</b> [s<sup>−1</sup>] (demand response to price).</p>
      <p class="vermilion" style="font-weight:600;">Zero-tolerance leak removal: <code>stab</code> deterministically leaks the label on {F['leak_pct']} of rows → dropped before splitting.</p>
    </div>
  </div>
</div>"""
    ))

    # ---- Slide 3 · Step 1 Integrity Audit (Paper, An) ----
    S.append(dict(
        dark=False,
        title="Step 1 Audit Uncovers Deterministic Leakage & Machine-Epsilon Redundancy",
        lead="Data inspection precedes modeling: two structural traps are diagnosed and isolated before any split.",
        body=f"""
<div class="ledger cols-5">
  <div class="litem"><div class="v">{F['n']:,} × {F['ncols']}</div><div class="k">Raw Dataset</div><div class="s">0 missing · 0 dups</div></div>
  <div class="litem petrol"><div class="v">{F['stable_pct']}</div><div class="k">Stable Prior</div><div class="s">{F['stable_n']:,} rows (minority)</div></div>
  <div class="litem vermilion"><div class="v">{F['leak_pct']}</div><div class="k">sign(stab) = stabf</div><div class="s">perfect separation</div></div>
  <div class="litem vermilion"><div class="v">{F['max_sum_p']}</div><div class="k">Max |Σp| Residual</div><div class="s">max pair |r| = {F['max_corr']}</div></div>
  <div class="litem petrol"><div class="v">8,000 / 2,000</div><div class="k">Seed-{F['seed']} 80/20</div><div class="s">stratified locked</div></div>
</div>
<div class="grid-2" style="grid-template-columns:1fr 1fr;">
  <div class="svg-wrap">
    {svg_leakage_hist(raw_df, F)}
    <p class="fig-cap"><b>Figure 1 · 100% leakage at <code>stab = 0</code>:</b> <code>stab &gt; 0</code> matches unstable on all 6,380/6,380 rows.</p>
  </div>
  <div class="svg-wrap col-rule">
    {svg_collinearity_proof(pd.read_csv(pathlib.Path(work_root) / 'data' / 'clean' / 'grid_stability_clean.csv'), F)}
    <p class="fig-cap"><b>Figure 2 · Exact rank deficiency:</b> max pair |r| = 0.585 hides p<sub>1</sub> = −(p<sub>2</sub>+p<sub>3</sub>+p<sub>4</sub>) at ~10<sup>−15</sup>.</p>
  </div>
</div>"""
    ))

    # ---- Slide 4 · Java / Weka Architecture (Dark Pivot, An) ----
    S.append(dict(
        dark=True,
        title="One Modular Java CLI Enforces Determinism & Fail-Fast Schema Safety",
        lead="DmClassifier.java wraps Weka 3.8.6 across six operational modes backed by machine-readable JSON logs.",
        body=f"""
<div style="flex:0 0 auto;">{svg_pipeline_arch(F)}</div>
<div class="grid-3 arch-cols" style="margin-top:6px;">
  <div class="acol">
    <div class="arch-num">CONTRACT 01</div>
    <h3 class="arch-title">Path Agnosticism</h3>
    <p class="arch-body">Java NIO <code>Paths.get()</code> resolves every file input cleanly — runs unchanged from any folder with relative or absolute paths.</p>
    <div class="arch-code">Paths.get(train / test / model)</div>
  </div>
  <div class="acol">
    <div class="arch-num" style="color:var(--dark-vermilion);">CONTRACT 02</div>
    <h3 class="arch-title">Fail-Fast Schema Guard</h3>
    <p class="arch-body">Bundles <code>[Classifier, Header]</code> via <code>SerializationHelper.writeAll</code>; predict verifies <code>equalHeadersMsg()</code> and aborts on mismatch.</p>
    <div class="arch-code" style="color:var(--dark-vermilion);">SCHEMA_MISMATCH → exit code 2</div>
  </div>
  <div class="acol">
    <div class="arch-num">CONTRACT 03</div>
    <h3 class="arch-title">Seed-Locked Reproducibility</h3>
    <p class="arch-body"><code>FixedSeedClassifier</code> shields <code>-S 1</code> inside <code>FilteredClassifier</code>; Python runners log every evaluation artifact to JSON.</p>
    <div class="arch-code petrol">10-fold CV · -S 1 locked → JSON SSoT</div>
  </div>
</div>"""
    ))

    # ---- Slide 5 · Stratified ARFF Pipeline & Signal Geometry (Paper, Đạt) ----
    S.append(dict(
        dark=False,
        title="Protected Stratified Split Pairs Three Feature Sets Over Identical Rows",
        lead="Empirical densities and target correlations reveal that p₁..p₄ carry near-zero marginal class signal.",
        body=f"""
<div class="grid-2" style="grid-template-columns:38fr 62fr;">
  <div class="stack" style="justify-content:space-between;">
    <div>
      <div class="step-row">
        <div class="step-idx">STEP 01 · CLEAN CSV → ARFF</div>
        <div class="step-t">{F['n_full']} Numeric Predictors + Target</div>
        <p class="step-p">Drop <code>stab</code>; preserve all {F['n']:,} valid uniform design rows in ARFF.</p>
      </div>
      <div class="step-row">
        <div class="step-idx">STEP 02 · PROTECTED STRATIFIED SPLIT</div>
        <div class="step-t">Seed-{F['seed']} 80 / 20 Partition</div>
        <p class="step-p">{F['train_rows']:,} train ({F['train_stable']:,}/{F['train_unstable']:,}) · {F['test_rows']:,} test ({F['test_stable']:,}/{F['test_unstable']:,}) · <span class="mono">{F['split_status']}</span>.</p>
      </div>
      <div class="step-row">
        <div class="step-idx">STEP 03 · PAIRED FEATURE VARIANTS</div>
        <div class="step-t">full ({F['n_full']}) · no_p<sub>1</sub> ({F['n_no_p1']}) · no_p ({F['n_no_p']})</div>
        <p class="step-p">Built on identical row splits so ablation isolates feature signal cleanly.</p>
      </div>
    </div>
    <div style="border-top:1.5px solid var(--ink);padding-top:10px;">
      <div class="sec-h petrol">Empirical Signal Verdict</div>
      <div class="mono" style="font-size:15px;font-weight:700;color:var(--petrol);">τ strong · γ moderate · p overlapping</div>
      <p style="margin:4px 0 0;font-size:14px;color:var(--ink-2);">Dropping <code>p₁..p₄</code> is empirically tested in Step 3, never assumed.</p>
    </div>
  </div>
  <div class="svg-wrap col-rule">
    {svg_predictor_signal(train_df, d['eda'])}
    <p class="fig-cap"><b>Figure 3 · Train densities &amp; target signal (N = 8,000):</b> <code>p₁..p₄</code> overlap completely (|r_pb| ≤ 0.023).</p>
  </div>
</div>"""
    ))

    # ---- Slide 6 · J48 Baseline & Overfitting Diagnosis (Paper, Đạt) ----
    cm = F["cm_dt"]
    S.append(dict(
        dark=False,
        title="Step 2 J48 Baseline Overfits Training Noise (−11.51 pp Generalization Gap)",
        lead="With 367 leaves on 8,000 training rows, C4.5 hits 97.63% resubstitution while missing 19.75% of stable episodes.",
        body=f"""
<div class="ledger cols-4">
  <div class="litem"><div class="v">{F['j48_cv']}</div><div class="k">{F['folds']}-Fold CV (seed {F['cv_seed']})</div><div class="s">{F['train_rows']:,} train rows</div></div>
  <div class="litem"><div class="v">{F['j48_kappa']}</div><div class="k">CV Cohen’s κ</div><div class="s">fair agreement</div></div>
  <div class="litem petrol"><div class="v">{F['j48_ho']}</div><div class="k">Unseen Holdout</div><div class="s">{F['j48_ho_ok']:,} / {F['test_rows']:,} correct</div></div>
  <div class="litem vermilion"><div class="v">{F['j48_resub']}</div><div class="k">Train Resubstitution</div><div class="s">−{F['gap']} pp overfit gap</div></div>
</div>
<div class="grid-2" style="grid-template-columns:52fr 48fr;">
  <div class="stack" style="justify-content:space-between;">
    <div class="svg-wrap">{svg_j48_gap(F)}</div>
    <p style="margin:6px 0 0;font-size:14.5px;color:var(--ink-2);line-height:1.45;">
      <b>Diagnosis:</b> {F['leaves']} leaves / {F['nodes']} nodes staircase around curved boundaries and memorize training noise.
    </p>
  </div>
  <div class="stack col-rule" style="justify-content:space-between;">
    <div>
      <div class="sec-h">DECISIONTREE Holdout Confusion Matrix (N = 2,000)</div>
      <div class="cm-grid">
        <div class="cm-cell good"><div class="num">{cm[0][0]:,}</div><div class="tag">Actual Stable → Stable</div><div class="sub">Recall {F['dt_st_recall']}</div></div>
        <div class="cm-cell err"><div class="num">{cm[0][1]:,}</div><div class="tag">Actual Stable → Unstable</div><div class="sub">False Negative (FN)</div></div>
        <div class="cm-cell err"><div class="num">{cm[1][0]:,}</div><div class="tag">Actual Unstable → Stable</div><div class="sub">False Positive (FP)</div></div>
        <div class="cm-cell good"><div class="num">{cm[1][1]:,}</div><div class="tag">Actual Unstable → Unstable</div><div class="sub">Recall {F['dt_un_recall']}</div></div>
      </div>
    </div>
    <div style="border-top:1px solid var(--paper-rule);padding-top:12px;">
      <div class="sec-h vermilion">Operational Weakness</div>
      <p style="margin:0;font-size:14.5px;color:var(--ink);line-height:1.46;">
        <b>80.25% stable recall</b> (143 false alarms) motivates <code>p₁..p₄</code> pruning and ensemble variance reduction in Step 3.
      </p>
    </div>
  </div>
</div>"""
    ))

    # ---- Slide 7 · Step 3 18-Run Matrix (Paper, Đạt) ----
    tbl_s7 = _booktabs(
        ["Learner", "CV %", "Hold %"],
        [
            ["ZeroR (majority)", F["zeror"].rstrip("%"), F["zeror"].rstrip("%")],
            ["SMO (plateau)", "~" + gs.num(float(F["smo_cv"].rstrip("%")), 1), "~" + gs.num(float(F["smo_ho"].rstrip("%")), 1)],
            ["NaiveBayes no_p", F["nb_nop"].rstrip("%"), F["nb_nop_ho"].rstrip("%")],
            ["J48 no_p", F["j48_nop"].rstrip("%"), F["j48_nop_ho"].rstrip("%")],
            ["IBk K=5 (full→no_p)", F["ibk_full"].rstrip("%") + "→" + F["ibk_nop"].rstrip("%"), F["ibk_ho_full"].rstrip("%") + "→" + F["ibk_ho_nop"].rstrip("%")],
            ["RandomForest no_p", F["rf_cv"].rstrip("%"), F["rf_ho"].rstrip("%")],
        ],
        left=(0,), mono=(1, 2), win_rows=(6,),
    )
    S.append(dict(
        dark=False,
        title="RandomForest on Pruned 8 Features Leads All 18 Pre-Registered Runs",
        lead="Six learners crossed with three paired feature sets (10-fold CV seed 1, N = 8,000) confirm no_p superiority.",
        body=f"""
<div class="grid-2" style="grid-template-columns:61fr 39fr;">
  <div class="svg-wrap">
    {svg_matrix_18(d, F)}
  </div>
  <div class="stack col-rule" style="justify-content:space-between;">
    <div>
      <div class="sec-h">Ablation Highlights</div>
      {tbl_s7}
    </div>
    <div style="border-top:1.5px solid var(--ink);padding-top:12px;">
      <div class="sec-h petrol">Pre-Registered Selection Protocol</div>
      <p class="mono" style="margin:0 0 6px;font-size:13px;font-weight:700;color:var(--ink);">max CV% → κ → lower cvMs → fewer features</p>
      <p style="margin:0;font-size:14.5px;color:var(--ink-2);line-height:1.45;">
        <b>RandomForest no_p</b> wins Criterion 1 outright (<b>{F['rf_cv']} CV</b> / <b>{F['rf_ho']} holdout</b>) — zero post-hoc tie-breaking.
      </p>
    </div>
  </div>
</div>"""
    ))

    # ---- Slide 8 · Why Pruning & Wrapper Work (Paper, Đạt) ----
    S.append(dict(
        dark=False,
        title="Removing Power Redundancy & Embedding Remove Guarantees Safe Gains",
        lead="Algebraic pruning aids distance and tree splits alike, while FilteredClassifier keeps the 12-feature contract intact.",
        body=f"""
<div class="grid-2" style="grid-template-columns:53fr 47fr;">
  <div class="stack" style="justify-content:center;">
    <div class="mech-row">
      <div><div class="mech-delta petrol">+{F['ibk_gain']} pp</div><div class="mech-sub">{F['ibk_full']} → {F['ibk_nop']}</div></div>
      <div>
        <div class="mech-name">IBk (K = 5) Distance Dilution Recovery</div>
        <p class="mech-desc">Four noise-like <code>p</code> axes dilute Euclidean distances; dropping <code>p₁..p₄</code> sharpens neighborhoods immediately.</p>
      </div>
    </div>
    <div class="mech-row">
      <div><div class="mech-delta petrol">+{F['rf_gain']} pp</div><div class="mech-sub">{F['rf_full_cv']} → {F['rf_cv']}</div></div>
      <div>
        <div class="mech-name">RandomForest Feature-Subspace Focus</div>
        <p class="mech-desc">Random m-try splits stop wasting draws on <code>p</code>, focusing ensemble capacity on nonlinear τ and γ.</p>
      </div>
    </div>
    <div class="mech-row">
      <div><div class="mech-delta vermilion">~{gs.num(float(F['smo_cv'].rstrip('%')), 1)}%</div><div class="mech-sub">flat across all subsets</div></div>
      <div>
        <div class="mech-name">SMO Linear Kernel Manifold Ceiling</div>
        <p class="mech-desc">Flat hyperplanes cannot cut multiplicative <code>τ · γ</code> coupling — model family is the bottleneck.</p>
      </div>
    </div>
  </div>
  <div class="stack col-rule">
    <div class="sec-h">Schema-Safe Production Inference Blueprint</div>
    <div class="svg-wrap">{svg_wrapper_flow(F)}</div>
  </div>
</div>"""
    ))

    # ---- Slide 9 · Clustering & SeqMine (Paper, Triển) ----
    tbl_s9a = _booktabs(
        ["KMeans Config", "Purity / CV", "Read-out"],
        [
            ["K = 2, 3, 4 (full)", F["k234"], "majority prior"],
            ["K = 6 (full)", F["k6"], "marginal lift"],
            ["no_p K = 4", F["nop_k4"], "highest purity"],
            ["AddCluster + RF", f"+{F['aug_gain']} pp", f"{F['aug_best']} (vs {F['rf_cv']})"],
        ],
        left=(0, 2), mono=(1,), win_rows=(4,),
    )
    tbl_s9b = _booktabs(
        ["Holdout Cascade Pattern", "Conf", "Lift"],
        [[f"<code>{esc(r['pat'])}</code>", r["conf"], r["lift"]] for r in F["top_rules"]],
        left=(0,), mono=(1, 2), win_rows=(1,),
    )
    S.append(dict(
        dark=False,
        title="Clustering Recovers Priors; Reaction-Cascade Mining Quantifies Physics",
        lead="Unsupervised Euclidean spheres fail to beat supervised ensembles, whereas lag-ordered cascades explain stability.",
        body=f"""
<div class="grid-2" style="grid-template-columns:47fr 53fr;">
  <div class="stack" style="justify-content:space-between;">
    <div>
      <div class="sec-h">Track A — SimpleKMeans &amp; AddCluster (Seed 42)</div>
      {tbl_s9a}
    </div>
    <div class="note-block">
      <div class="sec-h">Why Euclidean Spheres Miss the Boundary</div>
      <p>Uniform 8D inputs cause Voronoi spheres to recover the <b>{F['zeror']} prior</b>.</p>
      <p style="font-weight:600;">Verdict: cluster features add +0.24 pp on full RF, trailing pruned RandomForest ({F['rf_cv']}).</p>
    </div>
  </div>
  <div class="stack col-rule" style="justify-content:space-between;">
    <div>
      <div class="sec-h petrol">Track B — Intra-Episode seqmine ({F['patterns']} closed · {F['rules']} rules · {F['seq_ms']} ms)</div>
      <div style="height:82px;margin:4px 0 6px;">{svg_seqmine_cascade()}</div>
      <div style="font-family:var(--mono);font-size:11.5px;color:var(--ink-3);margin-bottom:8px;">
        Sorted by ascending lag τ (Low/Med/High quantile bins · zero fabricated wall-clock timestamps)
      </div>
      {tbl_s9b}
    </div>
    <p style="margin:0;font-size:14.5px;color:var(--ink-2);line-height:1.44;">
      <b>Physics match:</b> Fast, low-elasticity cascades reach <b>{F['rule_conf']} holdout confidence</b> and <b>{F['rule_lift']} lift</b> ({F['rule_hits']} hits).
    </p>
  </div>
</div>"""
    ))

    # ---- Slide 10 · Holdout Generalization (Paper, Triển) ----
    tbl_s10 = _booktabs(
        ["Metric", "J48", "RandomForest"],
        [
            ["Accuracy", F["dt"]["acc"], F["rf"]["acc"]],
            ["Cohen’s κ", F["dt"]["kappa"], F["rf"]["kappa"]],
            ["Matthews MCC", F["dt"]["mcc"], F["rf"]["mcc"]],
            ["RMSE", F["dt"]["rmse"], F["rf"]["rmse"]],
            ["Stable F1", F["dt"]["sf1"], F["rf"]["sf1"]],
            ["Unstable F1", F["dt"]["uf1"], F["rf"]["uf1"]],
        ],
        left=(0,), mono=(1, 2), win_rows=(1,), win_col=2,
    )
    S.append(dict(
        dark=False,
        title="RandomForest Cuts Holdout Errors by 46.30% Across All Calibration Metrics",
        lead=f"Unseen 2,000-row evaluation proves true boundary generalization rather than threshold manipulation.",
        body=f"""
<div class="ledger cols-4">
  <div class="litem vermilion"><div class="v">{F['dt_err']} → {F['rf_err']}</div><div class="k">Errors / 2,000</div><div class="s">{F['dt_err_pct']} → {F['rf_err_pct']}</div></div>
  <div class="litem petrol"><div class="v">-{F['red']}</div><div class="k">Error Reduction</div><div class="s">relative to J48</div></div>
  <div class="litem petrol"><div class="v">{F['dt']['srec']} → {F['rf']['srec']}</div><div class="k">Stable Recall</div><div class="s">+59 episodes caught</div></div>
  <div class="litem"><div class="v">{F['dt']['auc']} → {F['rf']['auc']}</div><div class="k">Weighted ROC AUC</div><div class="s">ranking separation</div></div>
</div>
<div class="grid-2" style="grid-template-columns:56fr 44fr;">
  <div class="svg-wrap">{svg_cm_compare(F)}</div>
  <div class="stack col-rule" style="justify-content:space-between;">
    <div>
      <div class="sec-h">Head-to-Head Holdout Evaluation (N = 2,000)</div>
      {tbl_s10}
    </div>
    <p style="margin:0;font-size:14.5px;color:var(--ink-2);line-height:1.45;">
      <b>Every calibration score moves together:</b> κ/MCC (+0.136), RMSE (−0.111), fixing J48’s minority-class blind spot.
    </p>
  </div>
</div>"""
    ))

    # ---- Slide 11 · Accuracy vs Runtime Trade-off (Paper, Triển) ----
    tbl_s11 = _booktabs(
        ["Learner", "CV ms", "Fit ms", "Inf 2k", "Verdict"],
        [[r["name"], r["cv"], r["fit"], r["infer"], r["verdict"]] for r in F["runtime"]],
        left=(0, 4), mono=(1, 2, 3), win_rows=(5,),
    )
    S.append(dict(
        dark=False,
        title="RandomForest Trades Offline Training Seconds for Sub-100ms Serving",
        lead="Lazy IBk pays a 925 ms query tax per batch while SMO takes 10.7 s to stall near 81.3%.",
        body=f"""
<div class="grid-2" style="grid-template-columns:55fr 45fr;">
  <div class="svg-wrap">{svg_runtime_pareto(d, F)}</div>
  <div class="stack col-rule" style="justify-content:space-between;">
    <div>
      <div class="sec-h">no_p Timing Breakdown (CV/Fit on 8k · Infer on 2k)</div>
      {tbl_s11}
    </div>
    <div style="border-top:1.5px solid var(--ink);padding-top:12px;">
      <div class="sec-h petrol">Operational Deployment Verdict</div>
      <p class="mono" style="margin:0 0 6px;font-size:14px;font-weight:700;color:var(--ink);">
        Offline build: {F['rf_fit_s']} s fit / {F['rf_cv_s']} s 10-fold CV<br>
        <span class="petrol">Online batch: ~{F['ms1k_lo']}–{F['ms1k_hi']} ms per 1,000 episodes</span>
      </p>
      <p style="margin:0;font-size:14px;color:var(--ink-2);line-height:1.45;">
        Train RandomForest offline once; serve <code>[Classifier, Header]</code> online. Use NaiveBayes only for strict sub-second fit limits.
      </p>
    </div>
  </div>
</div>"""
    ))

    # ---- Slide 12 · Conclusions, Limitations & Live CLI Defense (Dark Closing, Triển) ----
    cli_lines = (
        '<span class="cmd">&gt; .\\run.bat</span>\n'
        '<span class="cmd">&gt; java "-Djava.util.logging.config.file=logging.properties" -cp "classes;lib/*" DmClassifier predict --model models/RANDOMFOREST --test datasets/grid_stability_test.arff</span>\n'
        f'<span class="out">=&gt; {F["rf_ho"]} ({F["rf_ho_ok"]:,} / {F["test_rows"]:,} correct · {F["rf_err"]} errors)</span>\n'
        '<span class="cmd">&gt; java "-Djava.util.logging.config.file=logging.properties" -cp "classes;lib/*" DmClassifier seqmine --train datasets/grid_stability_train.arff --test datasets/grid_stability_test.arff --bins 3 --min-support 0.06 --min-conf 0.72 --max-len 3</span>\n'
        f'<span class="out">=&gt; {F["patterns"]} closed patterns · {F["rules"]} rules · {F["seq_ms"]} ms</span>'
    )
    qa_topics = [
        ("01", "Exact Σp = 0 pruning"),
        ("02", "SMO linear hyperplane ceiling"),
        ("03", "Schema guard &amp; exit code 2"),
        ("04", "KMeans vs RandomForest gap"),
        ("05", "Lag-ordered seqmine cascades"),
        ("06", "Price elasticity γ vs damping"),
    ]
    qa_html = "".join(f'<div class="qa-row"><span class="idx">{idx}</span><span>{txt}</span></div>' for idx, txt in qa_topics)
    S.append(dict(
        dark=True,
        title="Verified Takeaways, Honest Boundaries & Live CLI Defense",
        lead="Reproducible from compiled archive · ready for ~1 minute terminal verification and oral defense.",
        body=f"""
<div class="grid-2" style="grid-template-columns:49fr 51fr;">
  <div class="stack" style="justify-content:space-between;">
    <div>
      <div class="sec-h">Engineering Takeaways</div>
      <ul class="conc-list">
        <li><b>{F['rf_ho']} holdout accuracy</b> (-{F['red1']} errors vs J48: {F['dt_err']} → {F['rf_err']}).</li>
        <li>Exact <code>Σp = 0</code> pruning sealed inside <code>FilteredClassifier</code> (12-feature safe).</li>
        <li>Lag-ordered <code>seqmine</code> cascades reach {F['rule_lift']} holdout lift ({F['rule_conf']} conf).</li>
      </ul>
    </div>
    <div style="border-top:1px solid var(--carbon-rule);padding-top:14px;">
      <div class="sec-h" style="color:var(--dark-vermilion);">Methodological Boundaries &amp; Next Work</div>
      <p style="margin:0 0 8px;font-size:14.5px;color:var(--dark-2);line-height:1.45;">
        Idealized 4-node ODEs without clock timestamps (<code>seqmine</code> uses reaction delay τ); {F['boundary']} residual near <code>stab ≈ 0</code>.
      </p>
      <p style="margin:0;font-size:14.5px;color:var(--dark-ink);font-weight:600;line-height:1.45;">
        Next: probability calibration + reject band, gradient boosting, and real PMU/SCADA telemetry.
      </p>
    </div>
  </div>
  <div class="stack col-rule" style="justify-content:space-between;">
    <div class="cli-panel">
      <div class="cli-head"><span>PowerShell / CMD · submission/code</span><span>~60s live verification</span></div>
      <pre class="cli-pre">{cli_lines}</pre>
    </div>
    <div>
      <div class="sec-h">Oral Defense Index</div>
      <div class="qa-grid">{qa_html}</div>
    </div>
  </div>
</div>"""
    ))

    return S


def build_slides_html(F, d, work_root, notes):
    sections = slide_sections(F, d, work_root)
    parts = []
    for i, sec in enumerate(sections, 1):
        nm, sid = PRESENTERS_WITH_ID[i]
        act = ACTS[i]
        cls = "slide dark" if sec["dark"] else "slide"
        foot = (
            f'<footer class="foot">'
            f'<span>IT160IU · Principles of Data Mining · Fall 2026 · HCMIU</span>'
            f'<span class="pg">Slide {i:02d} / 12 · {esc(nm)}</span>'
            f'</footer>'
        )
        if i == 1:
            parts.append(
                f'<section class="{cls}" id="s{i}" data-title="{esc(sec["title"])}">'
                f'{sec["body"]}{foot}</section>'
            )
        else:
            rhead = (
                f'<div class="rhead">'
                f'<span>{esc(act)}</span>'
                f'<span class="who"><strong>{esc(nm)}</strong> · {sid} · {i:02d} / 12</span>'
                f'</div>'
            )
            stitle = (
                f'<div class="stitle">'
                f'<h2>{esc(sec["title"])}</h2>'
                f'<p class="lead">{esc(sec["lead"])}</p>'
                f'</div><div class="head-rule"></div>'
            )
            parts.append(
                f'<section class="{cls}" id="s{i}" data-title="{esc(sec["title"])}">'
                f'{rhead}{stitle}<div class="sbody">{sec["body"]}</div>{foot}</section>'
            )
    notes_json = json.dumps(notes, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>IT160IU Group Presentation — Smart Grid Stability (12 slides)</title>
{GFONTS_EDITORIAL}
<style>{EDITORIAL_SLIDES_CSS}</style>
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
  <a class="pdf" href="slides.pdf" title="Open PDF export">PDF</a>
</div>
<div id="notes" aria-live="polite"><h4 id="notes-title"></h4><div class="nb" id="notes-body"></div></div>
<div id="overview"><div class="ov-grid" id="ov-grid"></div></div>
<script type="application/json" id="notes-data">{notes_json}</script>
<script>{SLIDES_JS}</script>
</body>
</html>
"""
