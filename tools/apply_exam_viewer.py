"""Bake the exam-occurrence viewer into index.html:
  - every "נבחן ×N" badge that has occurrences in exam-index becomes a <button class="ex … exb">
  - a "כל השאלות על התקן" pill at the top of each standard that has occurrences
  - the CSS (between /*examv-start*/ and /*examv-end*/) and the JS (<script id="examv-js">) that go with them.
Nothing is fetched until the first click: exam-index.js and the page images load lazily.
Safe to re-run: everything it inserts is removed first.

    python tools/apply_exam_viewer.py            (run from the MARKER_GUIDE folder)
"""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CSS = r'''
/*examv-start*/
button.ex.exb{font-family:inherit;margin-block:0;cursor:pointer;-webkit-appearance:none;appearance:none;text-align:center}
button.ex.exb::after{content:"▾";margin-inline-start:4px;font-size:.78em;font-weight:400;color:var(--ink2)}
button.ex.exb:hover,button.ex.exb:focus-visible,button.ex.exb[aria-expanded="true"]{background:var(--soft)}
button.ex.exb:focus-visible,.exall:focus-visible,.exo:focus-visible,.exv-x:focus-visible,.exv-nav button:focus-visible,.exv-tabs button:focus-visible{outline:2px solid var(--ink2);outline-offset:2px}
.exall-w{margin:2px 0 12px}
.exall{font-family:inherit;font-size:14.5px;font-weight:700;line-height:1.3;display:inline-flex;align-items:center;gap:8px;padding:6px 8px 6px 14px;border:1px solid var(--line);border-radius:999px;background:var(--card);color:var(--ink);cursor:pointer}
.exall:hover,.exall[aria-expanded="true"]{border-color:var(--ink2);background:var(--soft)}
.exall i{font-style:normal;font-size:12px;font-weight:700;background:var(--ink);color:#fff;border-radius:999px;padding:0 8px;line-height:1.6}

.exv-scrim{position:fixed;inset:0;z-index:39;background:rgba(17,24,32,.38)}
.exv-pop{position:absolute;top:0;left:0;z-index:40;box-sizing:border-box;width:min(440px,94vw);max-height:60vh;display:flex;flex-direction:column;background:var(--card);color:var(--ink);border:1px solid var(--line);border-radius:12px;box-shadow:0 12px 32px rgba(17,24,32,.16),0 2px 6px rgba(17,24,32,.08);direction:rtl;font-size:15px;line-height:1.4}
.exv-ph{display:flex;align-items:center;gap:8px;padding:8px 8px 8px 14px;border-bottom:1px solid var(--line)}
.exv-ph b{flex:1;min-width:0;font-size:15.5px;font-weight:900}
.exv-x{flex:none;width:34px;height:34px;display:inline-flex;align-items:center;justify-content:center;border:0;border-radius:8px;background:transparent;color:var(--ink2);font-size:17px;line-height:1;cursor:pointer;font-family:inherit}
.exv-x:hover{background:var(--soft);color:var(--ink)}
.exv-pb{flex:1;min-height:0;overflow:auto;padding:6px;overscroll-behavior:contain}
.exv-msg{padding:16px 12px;color:var(--ink2);text-align:center;font-size:14.5px}
.exo{display:flex;align-items:center;gap:8px;width:100%;box-sizing:border-box;padding:9px 10px;border:0;border-radius:8px;background:transparent;color:var(--ink);font-family:inherit;font-size:inherit;text-align:start;cursor:pointer}
.exo+.exo{margin-top:1px}
.exo:hover{background:var(--soft)}
.exo[disabled]{opacity:.5;cursor:default;background:transparent}
.exo-t{flex:1;min-width:0;display:flex;flex-direction:column;gap:1px}
.exo-t b{font-size:15px;font-weight:700}
.exo-t span{font-size:13.5px;color:var(--ink2)}
.exv-chip{flex:none;display:inline-block;font-size:12.5px;font-weight:700;line-height:1.5;padding:0 9px;border:1px solid var(--line);border-radius:999px;background:var(--soft);color:var(--ink);white-space:nowrap}
.exv-chip.sec{background:var(--card)}
.exv-pf{padding:8px 14px;border-top:1px solid var(--line);font-size:13px;color:var(--ink2)}

html.exv-lock{overflow:hidden}
.exv-dim{position:fixed;inset:0;z-index:49;background:rgba(17,24,32,.5)}
.exv-modal{position:fixed;inset:2vh 2vw;z-index:50;box-sizing:border-box;display:flex;flex-direction:column;overflow:hidden;background:var(--paper);color:var(--ink);border:1px solid var(--line);border-radius:14px;box-shadow:0 24px 70px rgba(0,0,0,.3);direction:rtl;font-size:15px;line-height:1.4}
.exv-modal:focus{outline:none}
.exv-top{display:flex;flex-wrap:wrap;align-items:center;gap:8px 16px;padding:10px 12px 10px 14px;background:var(--card);border-bottom:1px solid var(--line)}
.exv-ti{flex:1 1 300px;min-width:0}
.exv-title{display:block;font-size:17px;font-weight:900;line-height:1.3}
.exv-chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:5px}
.exv-top .exv-x{order:3}
.exv-nav{order:2;display:flex;align-items:center;gap:6px}
.exv-nav button{font-family:inherit;font-size:14px;font-weight:700;padding:5px 13px;border:1px solid var(--line);border-radius:999px;background:var(--card);color:var(--ink);cursor:pointer}
.exv-nav button:hover:not(:disabled){border-color:var(--ink2);background:var(--soft)}
.exv-nav button:disabled{opacity:.4;cursor:default}
.exv-zoom{display:flex;align-items:center;gap:4px;margin-inline-start:14px}
.exv-zoom button{font-family:inherit;width:32px;height:30px;padding:0;font-size:17px;font-weight:700;line-height:1;border:1px solid var(--line);border-radius:999px;background:var(--card);color:var(--ink);cursor:pointer}
.exv-zoom button:hover:not(:disabled){border-color:var(--ink2);background:var(--soft)}
.exv-zoom button:disabled{opacity:.4;cursor:default}
.exv-zoom span{min-width:42px;text-align:center;font-size:13.5px;color:var(--ink2);direction:ltr}
.exv-nav .exv-zoom button{padding:0;font-size:17px}
.exv-cnt{min-width:48px;text-align:center;font-size:14px;color:var(--ink2);direction:ltr}
.exv-tabs{display:none;gap:6px;padding:8px 12px;background:var(--card);border-bottom:1px solid var(--line)}
.exv-tabs button{flex:1;font-family:inherit;font-size:15px;font-weight:700;padding:7px 10px;border:1px solid var(--line);border-radius:999px;background:var(--card);color:var(--ink);cursor:pointer}
.exv-tabs button[aria-selected="true"]{background:var(--ink);border-color:var(--ink);color:#fff}
.exv-cols{flex:1;min-height:0;display:grid;grid-template-columns:1fr 1fr}
.exv-col{display:flex;flex-direction:column;min-width:0;min-height:0}
.exv-col+.exv-col{border-inline-start:1px solid var(--line)}
.exv-ch{display:flex;align-items:baseline;gap:10px;padding:8px 14px;background:var(--card);border-bottom:1px solid var(--line)}
.exv-ch b{font-size:16px;font-weight:900}
.exv-ch span{font-size:13px;color:var(--ink2)}
.exv-notes:empty{display:none}
.exv-notes{display:flex;flex-direction:column;gap:6px;padding:8px 12px 0;background:var(--soft)}
.exv-note{font-size:14px;line-height:1.4;padding:6px 10px;border-radius:8px;background:#FFF8DC;border:1px solid #E8D98F;color:#5A4A00}
.exv-sc{flex:1;min-height:0;overflow:auto;padding:12px;display:flex;flex-direction:column;align-items:flex-start;gap:12px;background:var(--soft);overscroll-behavior:contain}
.exv-pg{position:relative;flex:none;width:100%;box-sizing:border-box;background:#fff;border:1px solid var(--line);border-radius:4px;overflow:hidden}
.exv-cap{padding:2px 10px;font-size:12.5px;color:var(--ink2);background:var(--card);border-bottom:1px solid var(--line)}
.exv-im{position:relative;line-height:0}
.exv-im img{display:block;width:100%;height:auto;aspect-ratio:auto 1000/1295;background:#fff}
.exv-im .exv-err{display:flex;align-items:center;justify-content:center;min-height:160px;line-height:1.4;font-size:15px;color:var(--ink2)}
.exv-hl{position:absolute;box-sizing:border-box;background:rgba(255,230,0,.38);outline:2px solid #E0B400;border-radius:3px;mix-blend-mode:multiply;pointer-events:none}
.exv-foot{padding:6px 14px;background:var(--card);border-top:1px solid var(--line);font-size:12.5px;color:var(--ink2)}
@media (min-width:1024px){
  .exv-pop{font-size:16px}
  .exo-t b{font-size:16px} .exo-t span{font-size:14.5px} .exv-chip{font-size:13px}
  .exall{font-size:15px}
}
@media (max-width:1099.98px){
  .exv-tabs{display:flex}
  .exv-cols{grid-template-columns:1fr}
  .exv-col:not(.on){display:none}
  .exv-col+.exv-col{border-inline-start:0}
  .exv-ch{display:none}
}
@media (max-width:640px){
  .exv-pop{position:fixed;left:0;right:0;bottom:0;top:auto;width:auto;max-height:72vh;border-radius:14px 14px 0 0;border-bottom:0;font-size:15px}
  .exv-modal{inset:0;border-radius:0;border:0;font-size:14.5px}
  .exv-top{display:grid;grid-template-columns:1fr auto;align-items:start;padding:8px 8px 8px 12px;gap:6px 8px}
  .exv-ti{grid-column:1;grid-row:1}
  .exv-top .exv-x{grid-column:2;grid-row:1}
  .exv-title{font-size:16px}
  .exv-nav{grid-column:1/-1;grid-row:2}
  .exv-tabs{padding:6px 8px}
  .exv-tabs button{padding:5px 8px;font-size:14.5px}
  .exv-nav{gap:4px}
  .exv-nav>button{padding:5px 9px;font-size:13.5px}
  .exv-cnt{min-width:36px;font-size:13px}
  .exv-zoom{margin-inline-start:auto;gap:3px}
  .exv-zoom button{width:30px}
  .exv-zoom span{min-width:38px;font-size:13px}
  .exv-sc{padding:8px}
  .exo{padding:10px 8px}
}
@media print{
  .exall-w,.exv-pop,.exv-scrim,.exv-dim,.exv-modal{display:none!important}
  button.ex.exb::after{content:none}
}
/*examv-end*/
'''

JS = r'''<script id="examv-js">(function(){
  'use strict';
  var IDX=null, loading=false, waiters=[];
  var pop=null, popOpener=null, scrimP=null, V=null, lastW=window.innerWidth;
  var mqM=window.matchMedia('(max-width:640px)');
  var SRC='מקור: בחינות מועצת רואי חשבון, משרד המשפטים';

  function el(tag,cls,txt){ var e=document.createElement(tag); if(cls) e.className=cls; if(txt!=null) e.textContent=txt; return e; }
  function bdi(t){ var b=document.createElement('bdi'); b.textContent=t; return b; }

  function load(cb){
    if(window.EXAM_INDEX){ IDX=window.EXAM_INDEX; cb(true); return; }
    waiters.push(cb);
    if(loading) return;
    loading=true;
    var s=document.createElement('script'); s.src='exam-index.js';
    s.onload=function(){ loading=false; IDX=window.EXAM_INDEX||null; var w=waiters; waiters=[]; w.forEach(function(f){ f(!!IDX); }); };
    s.onerror=function(){ loading=false; if(s.parentNode) s.parentNode.removeChild(s); var w=waiters; waiters=[]; w.forEach(function(f){ f(false); }); };
    document.head.appendChild(s);
  }

  function ptsText(o){ if(o.pt!=null) return o.pt+" נק'"; if(o.qp!=null) return 'שאלה של '+o.qp+" נק'"; return ''; }
  function qText(o){ if(o.q==null) return 'מיקום לא זמין'; return 'שאלה '+o.q+(o.p!=null&&o.p!==''?', סעיף '+o.p:''); }
  function openable(o){ return o.q!=null && !!o.qg && !!o.sg; }
  function stdNo(sid){ var d=document.getElementById(sid), n=d&&d.querySelector('summary .no'); return n?n.textContent.trim():sid.replace(/^s-/,''); }
  function secLabel(btn){
    var tr=btn.closest('tr');
    while(tr){ var sn=tr.querySelector('td.sec .sn'); if(sn) return sn.textContent.trim(); tr=tr.previousElementSibling; }
    return '';
  }

  /* ---------- occurrence list (popover / bottom sheet) ---------- */
  function closePop(restore){
    if(!pop) return;
    pop.remove(); if(scrimP) scrimP.remove();
    var o=popOpener; pop=null; scrimP=null; popOpener=null;
    if(o){ o.setAttribute('aria-expanded','false'); if(restore) o.focus({preventScroll:true}); }
  }

  function place(){
    if(!pop||!popOpener) return;
    var mob=mqM.matches;
    if(mob){ pop.style.left=''; pop.style.top=''; return; }
    pop.style.left='0px'; pop.style.top='0px';
    var o=pop.getBoundingClientRect();
    var r=popOpener.getBoundingClientRect(), vw=document.documentElement.clientWidth, vh=window.innerHeight;
    var w=pop.offsetWidth, h=pop.offsetHeight;
    var left=Math.max(8,Math.min(r.right-w,vw-w-8));
    var below=vh-r.bottom-8, above=r.top-8;
    var top=(h<=below||below>=above)?r.bottom+6:r.top-6-h;
    pop.style.left=(left-o.left)+'px'; pop.style.top=(top-o.top)+'px';
    var pr=pop.getBoundingClientRect();
    if(pr.bottom>vh-8) window.scrollBy({top:Math.min(pr.bottom-vh+8,pr.top-8),behavior:'instant'});
    else if(pr.top<8) window.scrollBy({top:pr.top-8,behavior:'instant'});
  }

  function openList(btn){
    var same=(popOpener===btn);
    closePop(false);
    if(same) return;
    var isRow=btn.classList.contains('exb'), sid, key, N=0, title=document.createElement('b');
    if(isRow){
      key=btn.dataset.k; sid=key.split('|')[0]; N=+btn.dataset.n;
      title.appendChild(document.createTextNode("ס' ")); title.appendChild(bdi(secLabel(btn)));
      title.appendChild(document.createTextNode(' · ')); title.appendChild(bdi(stdNo(sid)));
    } else {
      sid=btn.dataset.sid;
      title.appendChild(document.createTextNode('כל השאלות · ')); title.appendChild(bdi(stdNo(sid)));
    }
    var p=el('div','exv-pop'); p.setAttribute('role','dialog'); p.setAttribute('aria-label',title.textContent);
    var hd=el('div','exv-ph'); hd.appendChild(title);
    var x=el('button','exv-x','✕'); x.type='button'; x.setAttribute('aria-label','סגירה'); x.addEventListener('click',function(){ closePop(true); });
    hd.appendChild(x);
    var body=el('div','exv-pb'); body.appendChild(el('div','exv-msg','טוען…'));
    p.appendChild(hd); p.appendChild(body);
    if(mqM.matches){ scrimP=el('div','exv-scrim'); document.body.appendChild(scrimP); }
    document.body.appendChild(p);
    pop=p; popOpener=btn; btn.setAttribute('aria-expanded','true');
    place();
    load(function(ok){
      if(pop!==p) return;
      body.textContent='';
      if(!ok){ body.appendChild(el('div','exv-msg','לא ניתן לטעון את רשימת הבחינות')); place(); return; }
      var list=(isRow?IDX.rows[key]:IDX.std[sid])||[];
      var opens=list.filter(function(i){ return openable(IDX.occ[i]); });
      list.forEach(function(i){
        var o=IDX.occ[i], ex=IDX.exams[o.e]||{l:o.e,k:''};
        var b=el('button','exo'); b.type='button';
        var t=el('span','exo-t'); t.appendChild(el('b',null,ex.l+' · '+ex.k)); t.appendChild(el('span',null,qText(o)));
        b.appendChild(t);
        if(!isRow) b.appendChild(el('span','exv-chip sec',o.sec!=null?"ס' "+o.sec:'כללי'));
        var pt=ptsText(o); if(pt) b.appendChild(el('span','exv-chip',pt));
        if(openable(o)){
          b.addEventListener('click',function(){ openViewer(opens,opens.indexOf(i),btn); });
        } else { b.disabled=true; b.title='אין עמודים זמינים להופעה זו'; }
        body.appendChild(b);
      });
      if(!list.length) body.appendChild(el('div','exv-msg','לא נמצאו הופעות'));
      if(isRow && list.length<N){ p.appendChild(el('div','exv-pf','אותרו '+list.length+' מתוך '+N+' הופעות')); }
      place();
      var f=body.querySelector('.exo:not([disabled])'); if(f) f.focus({preventScroll:true});
    });
  }

  /* ---------- viewer (modal) ---------- */
  var viewHost=null;
  function buildView(){
    var dim=el('div','exv-dim');
    var m=el('div','exv-modal'); m.setAttribute('role','dialog'); m.setAttribute('aria-modal','true'); m.setAttribute('aria-labelledby','exvT'); m.tabIndex=-1;
    m.innerHTML='<div class="exv-top"><div class="exv-ti"><b class="exv-title" id="exvT"></b><div class="exv-chips"></div></div>'
      +'<button type="button" class="exv-x" aria-label="סגירה">✕</button>'
      +'<div class="exv-nav"><button type="button" class="exv-prev">‹ הקודמת</button><span class="exv-cnt" aria-live="polite"></span><button type="button" class="exv-next">הבאה ›</button><span class="exv-zoom"><button type="button" class="exv-zo" aria-label="הקטנה">−</button><span class="exv-zl"></span><button type="button" class="exv-zi" aria-label="הגדלה">+</button></span></div></div>'
      +'<div class="exv-tabs" role="tablist"><button type="button" role="tab" data-t="q">השאלה</button><button type="button" role="tab" data-t="s">הפתרון</button></div>'
      +'<div class="exv-cols"><section class="exv-col q"><div class="exv-ch"><b>השאלה</b></div><div class="exv-sc"></div></section>'
      +'<section class="exv-col s"><div class="exv-ch"><b>הפתרון</b></div><div class="exv-notes"></div><div class="exv-sc"></div></section></div>'
      +'<div class="exv-foot"></div>';
    m.querySelector('.exv-foot').textContent=SRC;
    document.body.appendChild(dim); document.body.appendChild(m);
    return {dim:dim,m:m};
  }

  function openViewer(list,pos,opener){
    closePop(false);
    var first=!V;
    if(first){
      var h=buildView();
      V={dim:h.dim,m:h.m,list:list,pos:pos,opener:opener,tab:'s',y:window.pageYOffset,moved:false,hl:null,pg:null,sc:null,lastFocus:null};
      document.documentElement.classList.add('exv-lock');
      V.dim.addEventListener('click',closeViewer);
      ['wheel','touchmove','pointerdown'].forEach(function(ev){ V.m.querySelector('.exv-col.s .exv-sc').addEventListener(ev,function(){ V.moved=true; },{passive:true}); });
      V.m.querySelector('.exv-x').addEventListener('click',closeViewer);
      V.m.querySelector('.exv-zo').addEventListener('click',function(){ zoomBy(-1); });
      V.m.querySelector('.exv-zi').addEventListener('click',function(){ zoomBy(1); });
      V.m.querySelector('.exv-prev').addEventListener('click',function(){ step(-1); });
      V.m.querySelector('.exv-next').addEventListener('click',function(){ step(1); });
      [].forEach.call(V.m.querySelectorAll('.exv-tabs button'),function(b){ b.addEventListener('click',function(){ setTab(b.dataset.t); }); });
    } else { V.list=list; V.pos=pos; }
    if(first){ V.zoom=zload()||zdefault(); }
    render();
    V.m.focus({preventScroll:true});
  }

  var ZL=[100,125,150,200,250,300];
  function zmode(){ return window.innerWidth<=640?'p':'d'; }
  function zread(){ try{ return JSON.parse(localStorage.getItem('mg-exam-zoom')||'{}')||{}; }catch(e){ return {}; } }
  function zload(){ var v=zread()[zmode()]; return ZL.indexOf(v)>=0?v:null; }
  function zsave(v){ try{ var o=zread(); o[zmode()]=v; localStorage.setItem('mg-exam-zoom',JSON.stringify(o)); }catch(e){} }
  function zdefault(){
    if(zmode()==='p') return 250;
    var cw=V.m.querySelector('.exv-cols').clientWidth/(window.innerWidth>=1100?2:1);
    return cw>=800?100:(cw>=600?125:100);
  }
  function applyZoom(){
    [].forEach.call(V.m.querySelectorAll('.exv-pg'),function(w){ w.style.width=V.zoom+'%'; });
    var i=ZL.indexOf(V.zoom);
    V.m.querySelector('.exv-zl').textContent=V.zoom+'%';
    V.m.querySelector('.exv-zo').disabled=i<=0;
    V.m.querySelector('.exv-zi').disabled=i>=ZL.length-1;
  }
  function zoomBy(d){
    if(!V) return; var i=ZL.indexOf(V.zoom)+d; if(i<0||i>=ZL.length) return;
    var qc=V.m.querySelector('.exv-col.q .exv-sc'), ratio=qc.scrollHeight?qc.scrollTop/qc.scrollHeight:0;
    V.zoom=ZL[i]; zsave(V.zoom); applyZoom();
    qc.scrollTop=ratio*qc.scrollHeight; qc.scrollLeft=0;
    V.moved=false; V.solTop=null; align();
  }

  function step(d){
    if(!V) return; var n=V.pos+d; if(n<0||n>=V.list.length) return;
    V.pos=n; render();
  }

  function setTab(t){
    if(!V) return;
    var cs=V.m.querySelector('.exv-col.s .exv-sc');
    if(V.tab==='s') V.solTop=cs.scrollTop;
    V.tab=t;
    V.m.querySelector('.exv-col.q').classList.toggle('on',t==='q');
    V.m.querySelector('.exv-col.s').classList.toggle('on',t==='s');
    [].forEach.call(V.m.querySelectorAll('.exv-tabs button'),function(b){ b.setAttribute('aria-selected',String(b.dataset.t===t)); });
    if(t==='s'){ if(V.moved&&V.solTop!=null) cs.scrollTop=V.solTop; else align(); }
  }

  function pageBox(ex,page,cls,i,n){
    var pg=el('div','exv-pg'); pg.appendChild(el('div','exv-cap','עמוד '+i+' מתוך '+n));
    var im=el('div','exv-im'), img=document.createElement('img');
    img.alt='עמוד '+i+' מתוך '+n; img.width=1000; img.loading='lazy'; img.decoding='async';
    img.addEventListener('error',function(){ img.remove(); var e=el('div','exv-err','העמוד לא נטען'); im.insertBefore(e,im.firstChild); if(V&&V.hl&&im.contains(V.hl)) V.hl.style.display='none'; });
    img.addEventListener('load',function(){ if(cls==='s'&&V&&page<=V.cp) align(); });
    img.src='exams/'+ex.s+'/'+page+'.webp';
    im.appendChild(img); pg.appendChild(im);
    return {pg:pg,im:im};
  }

  function render(){
    var o=IDX.occ[V.list[V.pos]], ex=IDX.exams[o.e];
    V.moved=false; V.hl=null; V.pg=null; V.cp=o.cp;
    V.m.querySelector('.exv-title').textContent=ex.l+' · '+ex.k+' · '+qText(o);
    var chips=V.m.querySelector('.exv-chips'); chips.textContent='';
    var pt=ptsText(o); if(pt) chips.appendChild(el('span','exv-chip',pt));
    chips.appendChild(el('span','exv-chip sec','תקן '+stdNo(o.sid)+(o.sec!=null?" · ס' "+o.sec:'')));
    V.m.querySelector('.exv-cnt').textContent=(V.pos+1)+' / '+V.list.length;
    V.m.querySelector('.exv-prev').disabled=V.pos===0;
    V.m.querySelector('.exv-next').disabled=V.pos===V.list.length-1;
    var qc=V.m.querySelector('.exv-col.q .exv-sc'), sc=V.m.querySelector('.exv-col.s .exv-sc'), notes=V.m.querySelector('.exv-notes');
    qc.textContent=''; sc.textContent=''; notes.textContent=''; V.sc=sc; V.solTop=null;
    for(var p=o.qg[0];p<=o.qg[1];p++) qc.appendChild(pageBox(ex,p,'q',p-o.qg[0]+1,o.qg[1]-o.qg[0]+1).pg);
    for(var s=o.sg[0];s<=o.sg[1];s++){
      var b=pageBox(ex,s,'s',s-o.sg[0]+1,o.sg[1]-o.sg[0]+1);
      if(s===o.cp){
        V.pg=b.pg;
        if(o.cr){
          var h=el('div','exv-hl'), r=o.cr, padX=.006, padY=.003;
          h.style.left=Math.max(0,(r[0]-padX))*100+'%'; h.style.top=Math.max(0,(r[1]-padY))*100+'%';
          h.style.width=(Math.min(1,r[2]+padX)-Math.max(0,r[0]-padX))*100+'%'; h.style.height=(Math.min(1,r[3]+padY)-Math.max(0,r[1]-padY))*100+'%';
          b.im.appendChild(h); V.hl=h;
        }
      }
      sc.appendChild(b.pg);
    }
    if(!o.cr) notes.appendChild(el('div','exv-note','מיקום הציטוט בעמוד לא אותר – מוצג העמוד שבו התשובה מתחילה'));
    if(o.c&&o.c!=='h') notes.appendChild(el('div','exv-note','ההתאמה לסעיף אינה ודאית'));
    applyZoom();
    V.tab=V.tab||'s'; setTab(V.tab);
    qc.scrollTop=0; qc.scrollLeft=0;
    align();
  }

  function align(){
    if(!V||V.moved||!V.sc) return;
    var sc=V.sc, sr=sc.getBoundingClientRect(); if(!sr.height) return;
    var t=V.hl||V.pg; if(!t) return;
    var tr=t.getBoundingClientRect();
    var off=V.hl?sr.height/3:8;
    sc.scrollTop+=Math.round(tr.top-sr.top-off);
    var dx=0, m=12;
    if(V.hl){
      if(tr.width>sr.width-2*m) dx=(tr.left+tr.width/2)-(sr.left+sr.width/2);
      else if(tr.left<sr.left+m) dx=tr.left-sr.left-m;
      else if(tr.right>sr.right-m) dx=tr.right-sr.right+m;
    }
    if(V.hl){ if(dx) sc.scrollLeft+=Math.round(dx); } else sc.scrollLeft=0;
  }

  function closeViewer(){
    if(!V) return;
    var o=V.opener, y=V.y;
    V.dim.remove(); V.m.remove(); V=null;
    document.documentElement.classList.remove('exv-lock');
    if(window.pageYOffset!==y) window.scrollTo({top:y,behavior:'instant'});
    if(o&&document.contains(o)) o.focus({preventScroll:true});
  }

  /* ---------- events ---------- */
  document.addEventListener('click',function(e){
    var t=e.target.closest&&e.target.closest('button.exb,button.exall');
    if(t){ e.preventDefault(); e.stopPropagation(); openList(t); return; }
    if(pop&&!pop.contains(e.target)&&(!scrimP||e.target===scrimP)){ closePop(false); }
  },true);

  document.addEventListener('keydown',function(e){
    if(V){
      if(e.key==='Escape'){ e.preventDefault(); e.stopPropagation(); closeViewer(); }
      else if(e.key==='ArrowLeft'){ e.preventDefault(); step(1); }
      else if(e.key==='+'||e.key==='='){ e.preventDefault(); zoomBy(1); }
      else if(e.key==='-'||e.key==='_'){ e.preventDefault(); zoomBy(-1); }
      else if(e.key==='ArrowRight'){ e.preventDefault(); step(-1); }
      else if(e.key==='Tab'){
        var f=[].filter.call(V.m.querySelectorAll('button'),function(b){ return !b.disabled&&b.offsetParent!==null; });
        if(!f.length) return;
        var a=document.activeElement, i=f.indexOf(a);
        if(!V.m.contains(a)){ e.preventDefault(); f[0].focus(); }
        else if(e.shiftKey&&(a===V.m||i===0)){ e.preventDefault(); f[f.length-1].focus(); }
        else if(!e.shiftKey&&i===f.length-1){ e.preventDefault(); f[0].focus(); }
      }
      return;
    }
    if(pop&&e.key==='Escape'){ e.preventDefault(); e.stopPropagation(); closePop(true); }
  },true);

  window.addEventListener('resize',function(){
    var w=window.innerWidth;
    if(w!==lastW){ lastW=w; if(pop) closePop(false); if(V) align(); }
  });
})();
</script>'''


def main():
    data = json.loads((ROOT / 'data' / 'exam-index.pretty.json').read_text(encoding='utf-8'))
    rows, std = data['rows'], data['std']
    p = ROOT / 'index.html'
    s = p.read_text(encoding='utf-8')

    # ---- remove anything from a previous run
    s = re.sub(r'<button type="button" class="(ex[^"]*?) exb" data-k="[^"]*" data-n="\d+" aria-haspopup="dialog">(.*?)</button>',
               r'<span class="\1">\2</span>', s, flags=re.S)
    s = re.sub(r'<div class="exall-w">.*?</div>\n', '', s, flags=re.S)
    s = re.sub(r'\n/\*examv-start\*/.*?/\*examv-end\*/\n', '', s, flags=re.S)
    s = re.sub(r'<script id="examv-js">.*?</script>', '', s, flags=re.S)

    # ---- badges + per-standard button
    stats = {'btn': 0, 'all': 0, 'rowkeys': set()}

    def patch(m):
        sid, block = m.group(1), m.group(0)
        bi = block.index('<div class="body">\n') + len('<div class="body">\n')
        ti = block.index('<table class="mk">')
        te = block.index('</table>', ti)
        table = block[ti:te]
        idx = [0]

        def row(r):
            i = idx[0]; idx[0] += 1
            key = '%s|%d' % (sid, i)
            if key not in rows:
                return r.group(0)
            sp = list(re.finditer(r'<span class="(ex[^"]*)">(.*?)</span>', r.group(0), re.S))
            assert len(sp) == 1, key
            cls, inner = sp[0].groups()
            n = re.search(r'<b>\D*(\d+)</b>', inner)
            assert n, key
            stats['btn'] += 1; stats['rowkeys'].add(key)
            new = '<button type="button" class="%s exb" data-k="%s" data-n="%s" aria-haspopup="dialog">%s</button>' % (cls, key, n.group(1), inner)
            return r.group(0)[:sp[0].start()] + new + r.group(0)[sp[0].end():]

        table = re.sub(r'<tr class="t[^>]*>.*?</tr>', row, table, flags=re.S)
        wrap = ''
        if sid in std:
            stats['all'] += 1
            wrap = ('<div class="exall-w"><button type="button" class="exall" data-sid="%s" aria-haspopup="dialog">'
                    'כל השאלות על התקן <i>%d</i></button></div>\n' % (sid, len(std[sid])))
        return block[:bi] + wrap + block[bi:ti] + table + block[te:]

    s, n = re.subn(r'<details class="std"[^>]*id="(s-[^"]+)">.*?</details>', patch, s, flags=re.S)
    assert n == 63, n
    assert stats['btn'] == len(rows) == 1306, (stats['btn'], len(rows))
    assert stats['rowkeys'] == set(rows)
    assert stats['all'] == len(std) == 57, stats['all']

    a = '\n@media print{'
    assert s.count(a) == 1
    s = s.replace(a, CSS + a)
    assert s.count('</body></html>') == 1
    s = s.replace('</body></html>', JS + '</body></html>')
    p.write_text(s, encoding='utf-8')
    print('badge buttons:', stats['btn'], '| per-standard buttons:', stats['all'])


if __name__ == '__main__':
    main()
