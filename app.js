
function fitSrc(){
  // 孝瓏 2026-11-07：所有來源網站內嵌視窗一律「固定高度」
  // ＝正常瀏覽器去掉網址列與下方工具列後的可視範圍（樣張 1920×869 物理 = CSS 1536×695，2.21:1）
  var H_FIX=695;
  var fr=document.querySelectorAll('.srcframe');
  for(var i=0;i<fr.length;i++){
    var f=fr[i], ifr=f.getElementsByTagName('iframe')[0];
    if(!ifr) continue;
    if(f.getAttribute('data-nofit')){        // 對方網站拒絕內嵌：維持原比例填滿框，不再縮放
      ifr.style.width='100%'; ifr.style.height='100%'; ifr.style.transform='none';
      continue;
    }
    var fw=f.clientWidth;
    if(!fw) continue;
    var src=(ifr.getAttribute('src')||'');
    var W=1536;
    if(src.indexOf('groove-musicsearch')>=0) W=1280;      // Groovers 滿版對齊（孝瓏 2026-10-18）
    if(src.indexOf('reliable-source.co.uk')>=0) W=1920;   // RSM 樣張 1920×918
    if(src.indexOf('euromusicro')>=0) W=1140;              // euromusicro 用 Bootstrap 4 容器 1140，避免右側多一塊白
    ifr.style.width=W+'px'; ifr.style.height=H_FIX+'px';
    var s=fw/W;
    ifr.style.transform='scale('+s+')'; ifr.style.transformOrigin='top left';
    f.style.height=Math.round(H_FIX*s)+'px';
  }
}
document.addEventListener('DOMContentLoaded',fitSrc);
window.addEventListener('load',fitSrc);
window.addEventListener('resize',fitSrc);
function fitWin(){
  // 來源網站「窗口」：固定設計寬度 1200 內部渲染，再等比縮放 + 垂直裁切到起始區段
  // 用法：<div class="srcwin" data-design="1200" data-offset="340" data-fh="2400">
  // 2026-11-21 孝瓏：「跳轉之後，還能再滑動」→ 窗口內可再上下滑動看更多內容
  var ws=document.querySelectorAll('.srcwin');
  for(var i=0;i<ws.length;i++){
    var w=ws[i], f=w.getElementsByTagName('iframe')[0];
    if(!f) continue;
    var cw=w.clientWidth; if(!cw) continue;
    var view=w.clientHeight; if(!view) continue;
    var design=parseFloat(w.getAttribute('data-design'))||1200;
    var off=parseFloat(w.getAttribute('data-offset'))||0;
    var fh=parseFloat(w.getAttribute('data-fh'))||2400;
    // 可滑動範圍：起始位置 off → 最多滑到 iframe 底部（留一屏可視高度）
    var maxOff=Math.max(0, fh-view/(cw/design));
    if(off>maxOff) off=maxOff;
    w.setAttribute('data-off', off);
    w.setAttribute('data-maxoff', maxOff);
    w.setAttribute('data-scale', cw/design);
    if(!w.getAttribute('tabindex')) w.setAttribute('tabindex','0');
    var s=cw/design;
    f.style.width=design+'px';
    f.style.height=fh+'px';
    f.style.transformOrigin='top left';
    f.style.transform='translateY('+(-off*s)+'px) scale('+s+')';
  }
}
// 窗口滾動：滑鼠滾輪 / 拖曳 / 方向鍵 → 在窗口範圍內上下移動 iframe（頁面捲動不受影響
(function(){
  function bind(w){
    if(w.getAttribute('data-wbind')) return;
    w.setAttribute('data-wbind','1');
    // 一次滾輪只移動「滾輪量 × 0.6」（除以縮放比換算成來源頁像素），
    // 並限制單次上限，避免一次滑到底（2026-11-21 實測：deltaY 400 會直接跳到最底）
    w.addEventListener('wheel', function(e){
      var d=e.deltaY;
      if(e.deltaMode===1) d*=20; else if(e.deltaMode===2) d*=w.clientHeight;
      var step=Math.max(-240, Math.min(240, d*0.6));
      if(shift(w, step)) e.preventDefault();
    }, {passive:false});
    var down=false, lastY=0;
    w.addEventListener('mousedown', function(e){ down=true; lastY=e.clientY; w.style.cursor='grabbing'; });
    w._mousemove=function(e){ if(!down) return; shift(w, lastY-e.clientY); lastY=e.clientY; };
    w._mouseup=function(){ if(down){ down=false; w.style.cursor=''; } };
    window.addEventListener('mousemove', w._mousemove);
    window.addEventListener('mouseup', w._mouseup);
    w.addEventListener('keydown', function(e){
      if(e.key==='ArrowDown'){ if(shift(w,120)) e.preventDefault(); }
      else if(e.key==='ArrowUp'){ if(shift(w,-120)) e.preventDefault(); }
      else if(e.key==='PageDown'){ if(shift(w,w.clientHeight)) e.preventDefault(); }
      else if(e.key==='PageUp'){ if(shift(w,-w.clientHeight)) e.preventDefault(); }
    });
  }
  function boot(){
    var ws=document.querySelectorAll('.srcwin');
    for(var i=0;i<ws.length;i++) bind(ws[i]);
  }
  document.addEventListener('DOMContentLoaded',boot);
  window.addEventListener('load',boot);

  // ── 2026-11-21 修正：來源網站「有自己捲軸的區塊」會把滾輪事件吃光，頁面上攔不到 ──
  // 做法：在窗口外面蓋一層透明「捲動罩」，滑鼠在窗口上時一律由我方接管滾輪/拖曳，
  //       要點播放器時點罩子 = 穿過同一點到 iframe（同一位置元素，座標一致 → 點擊命中同一目標）
  // 關鍵：罩子只有在 iframe 跨網域無法讀取時才加（同源照舊直接作用）
  function overbox(){
    var ws=document.querySelectorAll('.srcwin');
    for(var i=0;i<ws.length;i++){
      var w=ws[i]; if(w.getAttribute('data-ov')) continue;
      var f=w.getElementsByTagName('iframe')[0]; if(!f) continue;
      var box=document.createElement('div');
      box.className='srcov';   // 一律加罩（跨網域時頁面上的 wheel 攔不到，只有罩子可靠）
      box.style.cssText='position:absolute;left:0;top:0;right:0;bottom:0;z-index:5;background:transparent;cursor:grab';
      w.appendChild(box);
      w.setAttribute('data-ov','1');
      w._wheel=function(e){
        var d=e.deltaY;
        if(e.deltaMode===1) d*=20; else if(e.deltaMode===2) d*=w.clientHeight;
        var step=Math.max(-240, Math.min(240, d*0.6));
        shift(w, step);
        e.preventDefault(); e.stopPropagation();
      };
      (function(w,box){
        // 2026-11-22 孝瓏：罩子上的點擊會被擋住 iframe 自己的滑鼠事件（游標變手但點不動）→ 一律穿透
        // 做法：罩子本身 pointer-events:none（滑鼠事件直接落到 iframe），滾輪改在「外層」攔截；
        //      拖曳＝在窗口內按住移動時暫時把罩子打開（吃掉拖曳）→ 放開後立刻收回，iframe 不受影響
        box.style.pointerEvents='none';
        w.style.touchAction='pan-y';
        w.addEventListener('wheel', w._wheel, {passive:false});
        var down=false,lastY=0,moved=0;
        function grab(e){
          if(!down) return;
          moved+=Math.abs(e.clientY-lastY);
          shift(w, lastY-e.clientY); lastY=e.clientY; e.preventDefault();
        }
        function rel(e){
          if(!down) return; down=false;
          window.removeEventListener('mousemove', grab); window.removeEventListener('mouseup', rel);
        }
        // 只有「按住後移動」才視為拖曳：mousedown 不攔，讓 iframe 自己處理點擊/播放
        w.addEventListener('mousedown', function(e){
          if(e.button!==0) return;
          if(e.target && e.target.tagName==='IFRAME'){
            lastY=e.clientY; moved=0; down=true;
            window.addEventListener('mousemove', grab); window.addEventListener('mouseup', rel);
          }
        });
      })(w,box);
    }
  }
  document.addEventListener('DOMContentLoaded',overbox);
  window.addEventListener('load',overbox);
})();
document.addEventListener('DOMContentLoaded',fitWin);
window.addEventListener('load',fitWin);
window.addEventListener('resize',fitWin);
function openWin(u){
  try{
    var w=Math.min(1200,Math.round(screen.availWidth*0.8));
    var h=Math.min(800,Math.round(screen.availHeight*0.8));
    var t=Math.max(0,Math.round((screen.availHeight-h)/2));
    var l=Math.max(0,Math.round((screen.availWidth-w)/2));
    window.open(u,'ofiiiWin','width='+w+',height='+h+',top='+t+',left='+l+',resizable=yes,scrollbars=yes');
  }catch(e){ window.open(u,'_blank'); }
  return false;
}
(function(){
  var q=document.getElementById('q'); if(!q) return;
  var idx=null, box=document.createElement('div');
  box.className='sresults'; q.parentNode.appendChild(box);
  function injectBase(){
    var m=location.pathname.indexOf('/music');
    return m>=0? location.pathname.slice(0,m)+'/' : '/';
  }
  function load(){
    if(idx) return Promise.resolve(idx);
    return fetch(injectBase()+'search-index.json?v=20261030b').then(function(r){return r.json();}).then(function(j){idx=j;return j;});
  }
  q.addEventListener('input',function(){    var s=q.value.trim().toLowerCase();
    if(s.length<1){ box.innerHTML=''; return; }
    load().then(function(list){
      var hits=list.filter(function(x){return (x.t+' '+(x.k||'')).toLowerCase().includes(s);}).sort(function(a,b){return (b.t.toLowerCase().includes(s)?1:0)-(a.t.toLowerCase().includes(s)?1:0);}).slice(0,40);
      box.innerHTML=hits.map(function(x){
        var q0=String(x.p||'');
        var u;
        if(q0.indexOf('../music/')===0){ u='/Knowledge-platform.com/music/'+q0.slice('../music/'.length); }
        else if(q0.indexOf('../')===0){ u='/Knowledge-platform.com/'+q0.slice(3); }
        else { u='/'+q0; }
        return '<a href="'+u+'">'+x.t+'</a>';
      }).join('')||'<span class="muted">無結果</span>';
    });
  });
})();

// 左側清單：收合箭頭 + 分組收合（孝瓏 2026-10-08）
(function(){
  // 2026-11-04 孝瓏：「點左欄畫面會閃一下」
  // 原因：頁面靜態左欄先畫出來 → app.js 用 tree.json 重畫時把整塊清空再長出來（＝閃 2 次）
  // 解法：CSS 先隱藏左欄內容（背景卡片留著，版面不跳），等樹畫好才加 .ktree-ready 一次顯示
  function treeReady(){ document.documentElement.classList.add('ktree-ready'); try{ if(window.__markStaticCur) window.__markStaticCur(); }catch(e){} }
  var box=document.querySelector('.treebox');
  if(!box){ treeReady(); return; }
  var btn=document.createElement('button');
  btn.type='button'; btn.className='navtoggle';
  box.parentNode.insertBefore(btn, box);
  function apply(c){
    document.body.classList.toggle('nav-collapsed', c);
    btn.textContent = c ? '▶' : '◀';
    btn.title = c ? '展開左側清單' : '收合左側清單';
  }
  var st=false; try{ st=localStorage.getItem('kmtNav')==='1'; }catch(e){}
  apply(st);
  btn.addEventListener('click', function(){
    var c=!document.body.classList.contains('nav-collapsed');
    try{ localStorage.setItem('kmtNav', c?'1':'0'); }catch(e){}
    apply(c);
    if(!c && window.kmtCenterCur) setTimeout(window.kmtCenterCur, 30);
  });
  // ── 由 tree.json 畫「每一層父節點都可展開」的樹（孝瓏 2026-10-08）──
  var rawseg=location.pathname.split('/').filter(Boolean);
  if(rawseg.length && rawseg[rawseg.length-1]==='index.html') rawseg.pop();
  var segs=rawseg.map(function(x){ try{ return decodeURIComponent(x); }catch(e){ return x; } });
  var ROOTS=['music','company','使用公司','知識補給站','語言學習區'], idx=-1;
  for(var i=0;i<segs.length;i++){ if(ROOTS.indexOf(segs[i])>=0){ idx=i; break; } }
  if(idx>=0){
    var base='/'+rawseg.slice(0,idx).join('/')+(idx?'/':'');   // 抓 tree.json 用原始（已編碼）路徑
    var cur=segs.slice(idx).join('/')+'/';
    var pathIsLib=/\/library\//.test(cur);
    var OPENKEY='kmt_open_nodes_v1';
    var OPEN={};
    // 2026-11-09 孝瓏：重新整理後手動展開的要收起（不讀 localStorage），只留目前頁面的路徑展開
    function saveOpen(){}   // 不持久化展開狀態
    var pathKey={};   // 由 build() 填入「當前頁的祖先鏈」，render() 共用
    var curAbs=decodeURIComponent(location.pathname).replace(/\/index\.html$/,'/');
    if(curAbs.slice(-1)!=='/') curAbs+='/';
    var linkBase=base, inLib=pathIsLib;
    function absOf(h){
      if(!h) return '';
      try{ return decodeURIComponent(new URL(linkBase+h, location.origin).pathname); }catch(e){ return h; }
    }
    // 子項標題去掉與父項重複的前綴（例：父「大頭小狀元 第3季」→ 子只顯示「第08集 洋芋片」）
    function labelOf(node,pname){
      var n=node.n||'';
      if(pname && n.indexOf(pname)===0){
        var rest=n.slice(pname.length).replace(/^[\s\-｜:：]+/,'');
        if(rest) return rest;
      }
      return n;
    }
    function render(node,ul,depth,pname){
      var li=document.createElement('li'); li.className='tnode';
      // 2026-11-29 孝瓏：季集(現 episode)/單元是純分類頁（13 家／21 單元整包炸開左欄）→ 一律不展開、不畫子項
      var _flatCur=/\/YOYO-Roll-Call\/(episode|unit|單元)(\/index\.html)?\/?$/.test(decodeURIComponent(location.pathname));
      var hasC=!!(node.c&&node.c.length) && !_flatCur;
      var label=labelOf(node,pname);
      var key=node.h||node.n;
      if(hasC){
        var arw=document.createElement('span'); arw.className='arw';
        arw.textContent='▸'; li.appendChild(arw);
      }else{
        // 2026-11-09 孝瓏：「最小的分頁不用加展開箭頭」→ 沒子項只留空白對齊
        var pad=document.createElement('span');
        pad.setAttribute('style','display:inline-block;width:12px;margin-right:3px');
        li.appendChild(pad);
      }
      if(node.h){
        var a=document.createElement('a'); a.href=linkBase+node.h; a.textContent=label; a.title=node.n;
        if(absOf(node.h)===curAbs || (window.__kmtCurHref && node.h===window.__kmtCurHref)) a.className='curlink';
        // 2026-11-25 孝瓏：品牌/專輯節點帶 yt 徽章（tree-lib 節點有 b:'yt'/'ytdots' 才顯示）
        if(node.b){
          var _bd=document.createElement('span'); _bd.className='tbadge';
          if(node.b==='ytdots'){
            _bd.title='YouTube 尚未上線，曲目頁連結為 DL 官網';
            _bd.innerHTML='<img src="'+base+'assets/ytdots.png" alt="YouTube（尚未上線）" style="display:block;max-width:15px;max-height:13px;width:auto;height:auto">';
          }else{
            _bd.title='YouTube';
            _bd.innerHTML='<img src="'+base+'assets/yt-logo.png" alt="YouTube" style="display:block;max-width:16px;max-height:13px;width:auto;height:auto">';
          }
          var _bs=_bd.style;
          _bs.display='inline-flex'; _bs.alignItems='center'; _bs.justifyContent='center';
          _bs.width='20px'; _bs.height='13px'; _bs.marginLeft='5px'; _bs.flex='0 0 20px';
          _bs.position='relative'; _bs.verticalAlign='middle'; _bs.lineHeight='0';
          a.appendChild(_bd);
        }
        li.appendChild(a);
        try{ a.style.display='inline-flex'; a.style.alignItems='center'; }catch(e){}
      }else{
        var sp=document.createElement('span'); sp.className='dh'; sp.textContent=label; sp.title=node.n; li.appendChild(sp);
      }
      ul.appendChild(li);
      var kids=null;
      function toggle(open){
        if(!hasC) return;
        if(!kids){
          kids=document.createElement('ul'); kids.className='tree'; kids.style.display='none'; li.appendChild(kids);
          for(var q=0;q<node.c.length;q++){ var _k=node.c[q]; if(!inLib && _k && _k.n==='音樂圖書館') continue; render(_k,kids,depth+1,node.n); }
        }
        var show=(open===undefined)?(kids.style.display==='none'):open;
        kids.style.display=show?'':'none';
        var arw=li.querySelector('.arw');
        if(arw) arw.textContent=show?'▾':'▸';
        if(show) li.classList.add('open'); else li.classList.remove('open');
        if(show){ OPEN[key]=1; } else { delete OPEN[key]; }
        saveOpen();
      }
      if(hasC && li.querySelector('.arw')) li.querySelector('.arw').addEventListener('click',function(e){ e.preventDefault(); e.stopPropagation(); toggle(); });
      if(hasC && (OPEN[key] || pathKey[key])) toggle(true);   // 沿途父節點一律展開（緊貼）
    }
    // 只在清單「可見」時把當前那頁置中（收合狀態不動作，避免展開時跑到最下面）
    function centerCur(){
      try{
        if(!box.clientHeight){ return; }          // 清單收合中 → 不要動
        var ce=box.querySelector('a.curlink');
        if(!ce){ box.scrollTop=0; return; }
        var t=ce.offsetTop-box.clientHeight/2, mx=box.scrollHeight-box.clientHeight;
        if(t<0)t=0; if(t>mx)t=mx;
        box.scrollTop=t;
      }catch(e){}
    }
    function build(t){
      // 用「解析後的真實網址」在整棵樹裡找當前頁（最長前綴），沿途父節點自動展開
      function walk(node, chain){
        var best=null, me=chain.concat([node]), u=absOf(node.h);
        if(u && curAbs.indexOf(u)===0) best={len:u.length, chain:me};
        var kids=node.c||[];
        for(var q=0;q<kids.length;q++){
          var r=walk(kids[q], me);
          if(r && (!best || r.len>best.len)) best=r;
        }
        return best;
      }
      var hit=null;
      for(var j=0;j<t.length;j++){
        var r=walk(t[j], []);
        if(r && (!hit || r.len>hit.len)) hit=r;
      }
      // 2026-11-09 孝瓏：若只比對到很淺的節點，再用「最後一段路徑」比對（如 使用公司/公視 ↔ music/公視）
      {
        var segsNow=curAbs.replace(/\/$/,'').split('/').filter(Boolean);
        var tail2=segsNow.slice(-1).join('/');
        function walk2(node, chain){
          var best=null, me=chain.concat([node]), u=absOf(node.h).replace(/\/$/,'');
          if(u && u.slice(-tail2.length-1)===('/'+tail2)) best={len:u.length, chain:me};
          var kids=node.c||[];
          for(var q=0;q<kids.length;q++){ var rr=walk2(kids[q], me); if(rr && (!best || rr.len>best.len)) best=rr; }
          return best;
        }
        var hit2=null;
        for(var j2=0;j2<t.length;j2++){ var r2=walk2(t[j2], []); if(r2 && (!hit2 || r2.len>hit2.len)) hit2=r2; }
        if(hit2 && (!hit || hit2.chain.length>hit.chain.length)) hit=hit2;
      }
      // 2026-11-10：音樂圖書館首頁（品牌總覽）本身不在節點裡 → 用根節點畫（否則只剩無箭頭的靜態左欄）
      if(!hit && inLib && t && t.length){ hit={chain:[t[0]]}; }
      // 2026-11-10：靜態左欄也要標示目前所在頁（比對 pathname）
      function markStaticCur(){
        try{
          var here=decodeURIComponent(location.pathname).replace(/\/index\.html$/,'/');
          if(here.slice(-1)!=='/') here+='/';
          var as=box.querySelectorAll('a[href]');
          for(var i=0;i<as.length;i++){
            var a=as[i];
            try{
              var p=new URL(a.getAttribute('href'),location.href).pathname;
              p=decodeURIComponent(p); if(p.slice(-1)!=='/') p+='/';
              if(p===here){ a.classList.add('curlink'); }
            }catch(e){}
          }
        }catch(e){}
      }
      window.__markStaticCur=markStaticCur;
      if(!hit) return false;                  // 這頁不在樹裡 → 保留原本靜態左欄
      var root=hit.chain[0];
      window.__kmtCurHref=hit.chain[hit.chain.length-1].h||'';
      pathKey={};
      for(var q=0;q<hit.chain.length;q++){ pathKey[hit.chain[q].h||hit.chain[q].n]=1; }
      // 先在「畫面外」把整棵樹組好，最後才一次換上（避免清空→長出的中間空窗）
      var ul0=document.createElement('ul'); ul0.className='tree';
      // 2026-11-09 孝瓏：左欄不要「音樂圖書館」那一層，直接從品牌開始
      // 2026-11-10 孝瓏：左欄也不要「使用公司」那一層，直接從公司開始
      var flatten=((!root.h && root.n==='音樂圖書館') || root.n==='使用公司');
      if(flatten && root.c){
        for(var bi=0;bi<root.c.length;bi++) render(root.c[bi], ul0, 0);
      }else{
        render(root,ul0,0);
      }
      box.innerHTML=''; box.appendChild(ul0);
      treeReady();
      // 2026-11-09 孝瓏：左欄要顯示「現在這一頁」→ 畫好後置中
      try{ setTimeout(centerCur, 30); }catch(e){}
      window.kmtCenterCur=centerCur;   // 2026-11-04 不再自動捲動（避免左欄每次換頁跑位）
      return true;
    }
    if(pathIsLib){
      // 音樂圖書館：改用 tree-lib.json（品牌 → 專輯 → 曲目）
      linkBase=base+'music/library/';
      fetch(base+'tree-lib.json?v=20261128g',{cache:'no-store'}).then(function(r){return r.json();}).then(function(t){
        if(!build(t)) treeReady();
      }).catch(function(){ treeReady(); });
    }else{
      fetch(base+'tree.json?v=20261128g',{cache:'no-store'}).then(function(r){return r.json();}).then(function(t){
        if(!build(t)) treeReady();
      }).catch(function(){ treeReady(); });
    }
  }else{
    treeReady();
  }
  // 2026-11-07 孝瓏：左欄品牌／專輯就地展開（點箭頭收合）
  Array.prototype.forEach.call(box.querySelectorAll('.tree li > .arw'), function(arw){
    arw.addEventListener('click', function(e){
      e.preventDefault(); e.stopPropagation();
      var li=arw.parentNode;
      var open=li.classList.toggle('open');
      arw.textContent = open ? '\u25be' : '\u25b8';
    });
  });
  Array.prototype.forEach.call(box.querySelectorAll('.tree-h'), function(h){
    var ul=h.nextElementSibling;
    if(!ul||!ul.classList||ul.className.indexOf('tree')<0) return;
    h.classList.add('tree-h-toggle');
    var arw=document.createElement('span');
    arw.className='arw'; arw.textContent='▾';
    h.insertBefore(arw, h.firstChild);
    arw.addEventListener('click', function(ev){
      ev.preventDefault(); ev.stopPropagation();
      var closed=h.classList.toggle('closed');
      arw.textContent = closed ? '▸' : '▾';
      ul.style.display = closed ? 'none' : '';
    });
  });
})();

/* 站內搜尋：導覽列搜尋框（2026-10-28） */
(function(){
  function go(inp){
    var url=inp.getAttribute('data-go')||'/Knowledge-platform.com/搜尋/';
    location.href=url+'?q='+encodeURIComponent(inp.value.trim());
  }
  document.querySelectorAll('.navsearch').forEach(function(box){
    var inp=box.querySelector('.navq'), btn=box.querySelector('.navgo');
    if(!inp) return;
    if(btn) btn.onclick=function(){ go(inp); };
    inp.addEventListener('keydown',function(e){ if(e.key==='Enter'){ e.preventDefault(); go(inp);} });
  });
})();

/* 2026-12-02 09:54 孝瓏：「圖書館音樂研究所」按鈕展開的地方不要了
   → 品牌只當回首頁連結，不再有 ▾ 展開選單（語言學習區／知識補給站已直接放頁首右上，不用再從這裡切）
   保留：清除舊版可能殘留的展開面板／箭頭（避免瀏覽器快取舊版 app.js 時還看得到） */
(function(){
  var brand=document.querySelector('.site-head .brand');
  if(!brand) return;
  try{ delete brand.dataset.navReady; }catch(e){}
  document.querySelectorAll('.site-head .brand~button, .site-head button[title="切換分區"]').forEach(function(b){
    if(b.textContent==='▾'||b.getAttribute('title')==='切換分區'){ try{ b.parentNode.removeChild(b); }catch(e){} }
  });
})();

/* 2026-11-09 孝瓏：手機版漢堡選單 */
(function(){
  if(window.innerWidth>860) return;
  var head=document.querySelector('.site-head .head-row');
  if(!head || document.querySelector('.mnav')) return;
  var btn=document.createElement('button');
  btn.type='button'; btn.className='mnav'; btn.setAttribute('aria-label','開啟選單');
  btn.textContent='☰';
  head.insertBefore(btn, head.firstChild);
  function close(){ document.body.classList.remove('mnav-open'); }
  btn.addEventListener('click', function(e){
    e.preventDefault(); e.stopPropagation();
    document.body.classList.toggle('mnav-open');
  });
  var tb=document.querySelector('.treebox');
  if(tb){ tb.addEventListener('click', function(e){ if(e.target.closest('a')) close(); }); }
  document.addEventListener('click', function(e){
    if(!document.body.classList.contains('mnav-open')) return;
    if(e.target.closest('.treebox')||e.target.closest('.mnav')) return;
    close();
  });
  window.addEventListener('resize', function(){ if(window.innerWidth>860) close(); });
})();

/* 音樂圖書館：右上隱藏「語言學習區」「知識補給站」（全站；2026-11-11 孝瓏：分開） */
(function(){
  var p;
  try { p = decodeURIComponent(location.pathname); } catch(e){ p = location.pathname; }
  var inLib = p.indexOf('/Knowledge-platform.com/') >= 0;
  document.querySelectorAll('nav.topnav a.navbtn').forEach(function(a){
    var h = '';
    try { h = decodeURIComponent(a.getAttribute('href')||''); } catch(e){ h = a.getAttribute('href')||''; }
    var isLang = h.indexOf('multi-language') >= 0 || h.indexOf('語言學習區') >= 0;
    var isKnow = h.indexOf('知識補給站') >= 0;
    /* 2026-12-02 09:47 孝瓏基準頁（YOYO 點點名專輯列表）＝語言學習區/知識補給站「顯示」
       → 全站一律顯示，不再依路徑隱藏（頁首不一致的元兇） */
    if(false && (isLang || isKnow)){ a.style.display = 'none'; }
  });
})();

/* 全站會員登入入口（2026-11-17 孝瓏：登入不是只有音樂圖書館）
   在每個頁面的 header 右上角插入「登入／登出」。
   2026-11-25 修：改讀真正的 Supabase 登入態（login.html 登入後留下的 sb-*-auth-token）
   → 已登入時按鈕文字就是「登出」，點下去呼叫 Supabase 登出並回登入頁（Shift+點 = 進會員中心） */
(function(){
  var sc=document.currentScript;
  var root=(sc&&sc.src)?sc.src.replace(/app\.js.*$/,''):'/';
  /* 2026-12-02 孝瓏「登入沒顯示名字」：Supabase 存法有好幾代 →
     {user,session} / {access_token,user} / {currentSession:{...}} 都要能讀到，
     否則已登入卻讀成未登入 → 右上角一直卡在「登入｜註冊」 */
  function u4SessionFrom(o){
    if(!o||typeof o!=='object') return null;
    var c=candidates(o);
    function candidates(x){
      var out=[x];
      ['currentSession','session','data'].forEach(function(k){ if(x&&x[k]) out.push(x[k]); });
      return out;
    }
    for(var i=0;i<c.length;i++){
      var t=c[i];
      if(t&&t.user&&t.user.email) return t;
    }
    return null;
  }
  function sbSession(){
    try{
      for(var i=0;i<localStorage.length;i++){
        var k=localStorage.key(i)||'';
        if(k.indexOf('sb-')===0 && /-auth-token/.test(k)){
          var o=JSON.parse(localStorage.getItem(k)||'null');
          var s=u4SessionFrom(o);
          if(s) return s;
        }
      }
    }catch(e){}
    return null;
  }
  /* 2026-12-02 20:40 孝瓏：已登入 → 把靜態「登入 | 註冊」藏起來（改由動態「名字 ▾」顯示） */
  function hideStaticAuth(){
    try{
      document.querySelectorAll('header a[href*="login.html"]').forEach(function(x){
        if(x.closest('.authchip')) return;
        x.style.display='none';
        var sibs=[];
        var prev=x.previousElementSibling;
        while(prev && (prev.classList&&prev.classList.contains('navsep') || (prev.textContent||'').trim()==='|')){ sibs.push(prev); prev=prev.previousElementSibling; }
        var nx=x.nextElementSibling;
        while(nx && (nx.classList&&nx.classList.contains('navsep') || (nx.textContent||'').trim()==='|')){ sibs.push(nx); nx=nx.nextElementSibling; }
        sibs.forEach(function(sep){ sep.style.display='none'; sep.classList.add('is-hidden'); sep.setAttribute('hidden',''); });
      });
    }catch(e){}
  }
  function clearCachedSession(){
    try{
      for(var i=localStorage.length-1;i>=0;i--){
        var k=localStorage.key(i)||'';
        if(k.indexOf('sb-')===0) localStorage.removeItem(k);
      }
    }catch(e){}
  }
  function add(){
    /* 2026-12-01 孝瓏：頁首已有「登入 | 註冊」靜態按鈕 → 不再動態插第二顆登入（必須掃整個 header，
       不能只看第一個 .topnav，否則「登入 | 註冊」那組獨立 navgrp 會被漏掉而多插一顆） */
    var hdr=document.querySelector('header');
    var nav=document.querySelector('header .navgrp')||document.querySelector('header .topnav');
    if(!nav) return;
    /* 2026-12-02 20:40 孝瓏：已登入時必須把頁首「登入／註冊」換成名字 → 只在『未登入』時才跳過 */
    if(hdr&&hdr.querySelector('a[href*="login.html"]') && !sbSession() && !(hdr.querySelector('.authchip.user'))) return;
    /* 2026-12-02 孝瓏：登入後要回「登入前那一頁」→ 靜態按鈕補上 next=目前頁面
       root = app.js 所在目錄（例 https://…/Knowledge-platform.com/ 或 …/Knowledge-platform.com/）
       目前頁面相對站根的路徑 = root 路徑之後的那一串 */
    try{
      var cur=location.pathname||'/';
      if(/\/$/.test(cur)||!/\.[a-z0-9]+$/i.test(cur)) cur+='index.html';
      var rp=root.replace(/^https?:\/\/[^/]+/,'');
      var inner=(cur.indexOf(rp)===0)?cur.slice(rp.length):'';
      if(!inner) inner=cur.replace(/^\//,'');
      var nxt=inner||'index.html';
      if(hdr) hdr.querySelectorAll('a[href*="login.html"]').forEach(function(x){
        if(x.dataset.u4next) return;
        var m=(x.getAttribute('href')||'').match(/^((?:\.\.\/)*)login\.html/);
        if(!m) return;
        var keep=/mode=reg/.test(x.getAttribute('href'))?'&mode=reg':'';
        x.setAttribute('href', m[1]+'login.html?next='+nxt.replace(/^\//,'')+keep);
        x.dataset.u4next='1';
      });
    }catch(e){}
    var _onNow=!!sbSession();
    if(hdr&&hdr.querySelector('a[href*="login.html"]') && !_onNow) return;   /* 已有靜態登入／註冊 → 不再插第二顆（已登入時要換成名字，不可在這裡 return） */
    /* 2026-12-01 孝瓏：左上要「登入 ｜ 註冊」→ 這頁沒有靜態按鈕時，動態長一組在最右（淺色純文字樣式） */
    if(nav.querySelector('.authchip')){   /* 重畫：先移除舊的（含註冊），避免重複 */
      nav.querySelectorAll('.authchip').forEach(function(o){ o.parentNode.removeChild(o); });
    }
    var s=sbSession();
    var on=!!s;
    if(on) hideStaticAuth();
    var who=on?((s.user.user_metadata&&s.user.user_metadata.name)||s.user.email):'';
    /* 2026-12-01 孝瓏：未登入 → 先長出「註冊」一顆（與登入排在一起，樣式同頁首純文字按鈕） */
    if(!on && !nav.querySelector('.authchip.reg')){
      var reg=document.createElement('a');
      reg.className='authchip reg navbtn';
      reg.href=root+'login.html?mode=reg&next='+nxt;
      reg.textContent='註冊';
      reg.title='註冊會員';
      reg.dataset.u4done='1';
      var spReg=nav.querySelector('.navsearch');
      if(spReg) nav.insertBefore(reg,spReg); else nav.appendChild(reg);
    }
    if(on){ var oldReg=nav.querySelector('.authchip.reg'); if(oldReg) oldReg.parentNode.removeChild(oldReg); }
    var a=document.createElement('a');
    a.className='authchip';
    a.href=root+(on?'member.html':('login.html?next='+nxt));
    a.textContent=on?'登出':'登入';
    a.title=on?('已登入：'+who+'（按一下登出）'):'登入會員';
    a.style.cssText='display:inline-flex;align-items:center;gap:6px;text-decoration:none;'
      +'border:1px solid '+(on?'#cfe9d8':'#cfd8e3')+';background:'+(on?'#f0faf3':'#fff')+';'
      +'color:'+(on?'#15803d':'#1f2733')+';'+(on?'font-weight:600;':'')
      +'border-radius:10px;padding:9px 14px;font-size:14px;white-space:nowrap';
    var sp=nav.querySelector('.navsearch');
    if(on){
      /* 2026-12-02 孝瓏：已登入 → 「登入／註冊」換成「我的名字 ▾」；箭頭點開有「個人資料／登出」 */
      a=document.createElement('div');
      a.className='authchip user';
      a.style.cssText='position:relative;display:inline-flex;align-items:center;';
      /* 2026-12-02 孝瓏「登入沒顯示名字」：優先用註冊時填的顯示名稱；其次 email 前綴；
         都拿不到就顯示「我的帳號」（不要空白） */
      var metaName=(s.user.user_metadata&&(s.user.user_metadata.name||s.user.user_metadata.full_name||s.user.user_metadata.display_name))||'';
      var showName=(metaName||'').trim();
      if(!showName){ showName=(s.user.email||who||'').split('@')[0]; }
      if(!showName){ showName='我的帳號'; }
      var trig=document.createElement('button');
      trig.type='button';
      trig.className='navbtn userbtn';
      trig.setAttribute('aria-haspopup','true');
      trig.setAttribute('aria-expanded','false');
      trig.innerHTML='<span class="uname"></span><span class="ucaret" aria-hidden="true">▾</span>';
      trig.querySelector('.uname').textContent=showName||'我的帳號';
      trig.title='已登入：'+who;
      var menu=document.createElement('div');
      menu.className='usermenu';
      menu.innerHTML='<a href="'+root+'member.html">個人資料</a>'
        +'<a href="#" class="ulogout">登出</a>';
      a.appendChild(trig); a.appendChild(menu);
      function close(){ a.classList.remove('open'); trig.setAttribute('aria-expanded','false'); }
      trig.addEventListener('click', function(e){
        e.stopPropagation();
        var open=a.classList.toggle('open');
        trig.setAttribute('aria-expanded', open?'true':'false');
      });
      document.addEventListener('click', function(e){ if(!a.contains(e.target)) close(); });
      document.addEventListener('keydown', function(e){ if(e.key==='Escape') close(); });
      menu.querySelector('.ulogout').addEventListener('click', function(e){
        e.preventDefault();
        clearCachedSession();
        var SB=(window.SUPABASE_URL||'').trim(), KEY=(window.SUPABASE_ANON_KEY||'').trim();
        if(SB&&KEY){
          fetch(SB.replace(/\/$/,'')+'/auth/v1/logout',{method:'POST',
            headers:{'apikey':KEY,'Authorization':'Bearer '+(s.access_token||'')}})
            .catch(function(){}).then(function(){ location.href=root+'login.html'; });
        } else { location.href=root+'login.html'; }
      });
    } else {
    var a=document.createElement('a');
    a.className='authchip';
    a.href=root+'login.html';
    a.textContent='登入';
    a.title='登入會員';
    a.style.cssText='display:inline-flex;align-items:center;gap:6px;text-decoration:none;'
      +'border:1px solid #cfd8e3;background:#fff;color:#1f2733;'
      +'border-radius:10px;padding:9px 14px;font-size:14px;white-space:nowrap';
    }
    a.dataset.u4done='1';
    var sp2=nav.querySelector('.navsearch');
    if(sp2) nav.insertBefore(a,sp2); else nav.appendChild(a);
  }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',add); else add();
  /* 登入態可能比 app.js 晚成立：再補畫幾次 */
  [200,800,2000].forEach(function(t){ setTimeout(add,t); });
  /* 2026-12-07：頁眉改由 header-loader.js 非同步注入 → 注入完成後再跑一次 */
  document.addEventListener('u4h:ready', function(){ add(); });
  document.addEventListener('visibilitychange', function(){ if(!document.hidden) add(); });
  window.addEventListener('focus', add);
})();

/* ---------- 站主聊天框（2026-11-18）：2026-11-25 孝瓏「右下角跟U4說也不要了」→ 停用（勿再啟用） ---------- */
(function () {
  try {
    var has = false;          /* 2026-11-25 再次確認：停用右下角聊天球 */
    try{ document.querySelectorAll('#u4chat-btn,#u4chat-panel').forEach(function(b){ b.remove(); }); }catch(e){}
    if (has) import('/Knowledge-platform.com/chat-owner.js').catch(function () {});
  } catch (e) {}
})();

/* ---------- 2026-11-27 17:58：把「目前登入帳號」寫進 window.__U4_ME ----------
   讓就地編輯（inline-edit.js）判斷身分時有確定的答案，不必再猜 localStorage 格式。 */
(function(){
  try{
    if(!window.__U4_ME && /^https:\/\/.+\.supabase\.co$/.test(String(window.SUPABASE_URL||''))){
      import('https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2/+esm').then(function(M){
        var sb=M.createClient(window.SUPABASE_URL, window.SUPABASE_ANON_KEY, {auth:{persistSession:true,autoRefreshToken:true,detectSessionInUrl:true}});
        window.__U4_SB=sb;
        sb.auth.getSession().then(function(r){ var ss=r&&r.data&&r.data.session; window.__U4_ME = ss&&ss.user?{email:ss.user.email,id:ss.user.id}:null; });
        sb.auth.onAuthStateChange(function(ev,ss){ window.__U4_ME = ss&&ss.user?{email:ss.user.email,id:ss.user.id}:null; });
      }).catch(function(){});
    }
  }catch(e){}
})();

/* ---------- 左側固定兩顆：音樂圖書館／使用公司（2026-12-01 孝瓏：只要左邊有就好）----------
   首頁原本的 inline .sidebtns 已移除 → 這裡統一補一組固定的，每頁都有、不重複。 */
(function(){
  function build(){
    if(document.getElementById('u4-sidebtns')) return;
    /* 2026-12-18 22:5x 孝瓏：「yoyotv 頁裡的按鈕連結沒換」→
       頁面內 inline 的 .sidebtns 只有「使用公司」一顆（少了「音樂圖書館」），
       而且舊 app.js 看到 inline 就 return → 兩顆按鈕永遠補不進來。
       修正：一律移除頁面 inline 的舊 .sidebtns（含 hidden 的空殼），由這裡統一建兩顆。 */
    document.querySelectorAll('.sidebtns:not(#u4-sidebtns)').forEach(function(n){ try{ n.parentNode.removeChild(n); }catch(e){} });
    /* 只在「圖書館音樂研究所」範圍內補：/music/ 底下（library、company、music 首頁）＋舊路徑 */
    var pth; try{ pth=decodeURIComponent(location.pathname); }catch(e){ pth=location.pathname; }
    if(pth.indexOf('/music/')<0 && pth.indexOf('/音樂圖書館/')<0 && pth.indexOf('/使用公司/')<0 && pth.indexOf('/Knowledge-platform.com/')<0){ return; }
    var base='';
    var here; try{ here=decodeURIComponent(location.pathname+location.search); }catch(e){ here=location.pathname+location.search; }
    var qm=location.search.match(/[?&]mode=([a-z]+)/); var qmode=qm?qm[1]:'';
    var isLib=/\/music\/library\b/.test(location.pathname)||here.indexOf('圖書館音樂')>=0, isUse=(here.indexOf('使用公司')>=0 || here.indexOf('/music/company')>=0);
    if(!isLib && !isUse && /\/music\/?(index\.html)?$/.test(location.pathname)) isLib=true;
    /* 2026-12-01 孝瓏：登入/註冊頁也要 highlight「音樂圖書館」（/login.html 不含字樣 → 補上） */
    if(!isLib && !isUse && /login\.html/.test(here)) isLib=true;
    var d=document.createElement('div');
    d.id='u4-sidebtns'; d.className='sidebtns';
    d.innerHTML='<a class="navbtn'+(isLib?' on':'')+'" href="'+base+'/Knowledge-platform.com/music/library">音樂圖書館</a>'
      +'<a class="navbtn'+(isUse?' on':'')+'" href="'+base+'/Knowledge-platform.com/music/company">使用公司</a>';
    document.body.appendChild(d);
  }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',build); else build();
})();

/* ---------- 站主鉛筆：只有「站主本人」看得到（2026-11-23 孝瓏要求） ----------
   目的：每一頁右上角加一個 ✏️，點下去直接跳到 GitHub 該頁 index.html 的編輯畫面。
   - 判斷依據：瀏覽器裡有 Supabase 登入態（login.html 登入後會留下 sb-*-auth-token）
   - 訪客（沒登入）完全看不到，不會有亂點進入 GitHub 的問題
   - 真心話：GitHub 那邊本來就只有站主帳號能存檔；別人點進去看到 404 / 唯讀，也改不動
*/
(function(){
  var PENCIL_KEY='u4_pencil_v1';
  function sbEmail(){
    try{ if(window.__U4_ME && window.__U4_ME.email) return String(window.__U4_ME.email).toLowerCase(); }catch(e){}
    try{
      for(var i=0;i<localStorage.length;i++){
        var k=localStorage.key(i)||'';
        if(k.indexOf('sb-')===0 && k.slice(-11)==='-auth-token'){
          var o=JSON.parse(localStorage.getItem(k)||'null');
          var ss=u4SessionFrom(o);
          if(ss&&ss.user&&ss.user.email) return String(ss.user.email).toLowerCase();
        }
      }
    }catch(e){}
    return '';
  }
  function pagePath(){
    // 以 app.js 的位置推算站台根目錄，再取得目前頁面的相對路徑
    var sc=document.currentScript;
    var arr=(sc&&sc.src)?new URL(sc.src).pathname.split('/'):[];
    var root=arr.length?arr.slice(0,arr.length-1).join('/')+'/':'/Knowledge-platform.com/';
    var here=location.pathname;
    var rel=(here.indexOf(root)===0)?here.slice(root.length):here.replace(/^\//,'');
    if(rel===''||rel.slice(-1)==='/') rel+='index.html';
    return rel;
  }
  function add(){
    /* ===== 2026-12-07 孝瓏：「按了編輯器，所有字都不見了」=====
       她的情況：登入態晚到／localStorage 還沒寫好 → 就地編輯器沒載入，
       但她手上有本機編輯器捷徑網址（?local=1）→ 本機編輯器一定要能編輯，不必等登入判斷。
       → URL 帶 local=1／sessionStorage 記過本機編輯器 → 直接載入 inline-edit.js */
    try{
      var _q=new URLSearchParams(location.search);
      var _isLocal=_q.get('local')==='1' || sessionStorage.getItem('u4ie_local')==='1';
      if(_isLocal && !document.querySelector('.u4ie-btn') && !window.__U4IE_V2_LOADED){
        var _s=document.createElement('script');
        _s.src='/Knowledge-platform.com/_admin/inline-edit.js?local=1';
        _s.async=true; document.head.appendChild(_s);
        /* 本機站台（127.0.0.1:8899）→ 用相對路徑，避免路徑前綴不符 */
        if(location.hostname==='127.0.0.1' || location.hostname==='localhost'){
          _s.src='/_admin/inline-edit.js?local=1';
        }
        /* ===== 2026-12-09 v108：本機編輯器會自己供應最新版編輯腳本（/admin-ie）→
           不必等 GitHub Pages push，改了立刻生效。帶 ?v 避免快取。 ===== */
        try{
          if(_s.src.indexOf('/_admin/')>=0){
            _s.src=location.protocol+'//'+location.host+'/admin-ie?t='+Date.now();
          }
        }catch(e){}
      }
    }catch(e){}
    /* 2026-11-27 16:06 孝瓏：「還是跳新頁了，應該直接在頁上改」
       → 黃色鉛筆（會開 admin-edit.html 新頁）整段移除，也不再建立 editorBase/editUrl
       → 站主只留頁上就地編輯的綠色 ✏️（inline-edit.js） */
    try{
      if(!document.querySelector('.u4ie-btn')){
        var ie=document.createElement('script');
        ie.src=(function(){
          /* 2026-11-27 17:20 修：原本靠 document.currentScript 推算站台根目錄，
             但 add() 是 DOMContentLoaded／setTimeout 才呼叫 → currentScript 那時是 null
             → 退回相對路徑 '_admin/…'，在深層曲目頁會變 曲目/_admin/…（404），
             ✏️ 當然永遠不出現。改成「從 supabase-config.js／app.js 的 src 推站台根目錄」。 */
          var root='';
          var ss=document.querySelectorAll('script[src]');
          for(var q=0;q<ss.length;q++){
            var src=ss[q].src||'';
            if(/\/supabase-config\.js(\?|$)/.test(src)||/\/app\.js(\?|$)/.test(src)){
              root=src.replace(/[^\/]*$/,'');   /* 去掉檔名，留下結尾帶 / 的目錄 */
              break;
            }
          }
          var u=(root||'/Knowledge-platform.com/')+'_admin/inline-edit.js';
          /* 2026-12-09 v108：本機編輯器站台 → 直接取編輯器自己供應的最新腳本（不必等 push） */
          try{
            if(location.hostname==='127.0.0.1'||location.hostname==='localhost'){
              u=location.protocol+'//'+location.host+'/admin-ie?t='+Date.now();
            }
          }catch(e){}
          return u;
        })();
        ie.async=true;
        document.head.appendChild(ie);
      }
    }catch(e){}
    // 保險：舊版黃色鉛筆若還殘留，直接移除
    try{ document.querySelectorAll('a.pencil-edit').forEach(function(b){ b.remove(); }); }catch(e){}
    try{ document.querySelectorAll('#u4chat-btn,#u4chat-panel').forEach(function(b){ b.remove(); }); }catch(e){}
  }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',add); else add();
  /* 登入態可能晚到 → 補畫幾次 */
  [200,800,2000].forEach(function(t){ setTimeout(add,t); });
  window.addEventListener('focus', add);
})();

/* ===== 2026-12-11 15:47 孝瓏：「yt的迷你播放器不要做了，保留原本yt窗口」
   → 整段迷你播放器（右下角浮出小視窗、YT IFrame API 接管、每 400ms 巡邏搬移 iframe）停用。
   原本頁面上的 YouTube 視窗（.ytframe iframe）照舊，不做任何搬移。
   以下整段包在 if 內、預設不執行；要恢復把 window.U4_YT_MINI 設成 true（或改成 if(true)）。 */
if(window.U4_YT_MINI===true){
/* ===== 2026-12-01 孝瓏：YouTube 播放中往下捲 → 右下角浮出小視窗（不中斷播放）
   2026-12-06 孝瓏：「每頁的 yt 迷你播放器，只要畫面上下一動就停掉，應該要繼續播」
   改法：
     ① 判斷「有沒有在播」不再只依賴 YT IFrame API 的 onStateChange（實測該事件在部分頁面不會觸發），
        改用「iframe 內 <video> 是否真的在跑」：parent 直接讀子 frame 的 video（同源時）＋ YouTube
        postMessage（getCurrentTime）＋自家 iframe 傳來的心跳，三路交叉佐證。
     ② 偵測改成「每 400ms 巡邏」（同時監看 scroll、wheel、touchmove、keydown、resize），
        不再只在單一 scroll 事件上判斷。
     ③ 只搬移同一個 iframe 節點（不重載、不換 src），所以播放不中斷；
        搬回原位一定放回原本的 parent（翻頁/版面重排也不會跑到 root）。
     ④ 整段包 try/catch，前面任何錯誤都不會讓迷你播放器失效。 */
try{
  var YTAPI_SRC='https://www.youtube.com/iframe_api';
  var ytReady=false, pending=[], apiLoading=false, players=[], current=null, mini=null, miniSlot=null, cooldownUntil=0;
  var lastMoveAt=0, isDragging=false;

  function loadApi(cb){
    if(window.YT&&window.YT.Player){ ytReady=true; cb(); return; }
    pending.push(cb);
    if(apiLoading) return;
    apiLoading=true;
    var prev=window.onYouTubeIframeAPIReady;
    window.onYouTubeIframeAPIReady=function(){
      ytReady=true;
      if(typeof prev==='function'){ try{ prev(); }catch(e){} }
      var q=pending.slice(); pending.length=0;
      q.forEach(function(f){ try{ f(); }catch(e){} });
    };
    var s=document.createElement('script'); s.src=YTAPI_SRC; s.async=true;
    document.head.appendChild(s);
  }

  function ytIdOf(src){
    var m=/\/embed\/([A-Za-z0-9_-]{6,})/.exec(src||'');
    return m?m[1]:'';
  }
  function prep(ifr){
    var id=ytIdOf(ifr.getAttribute('src'));
    if(!id) return '';
    var src=ifr.getAttribute('src');
    var q=[];
    if(!/[?&]enablejsapi=/.test(src)) q.push('enablejsapi=1');
    if(!/[?&]origin=/.test(src)) q.push('origin='+encodeURIComponent(location.origin));
    if(!/[?&]playsinline=/.test(src)) q.push('playsinline=1');
    if(q.length){
      src+= (src.indexOf('?')<0?'?':'&')+q.join('&');
      ifr.setAttribute('src',src);
    }
    return id;
  }

  /* ===== 播放狀態偵測（三路佐證）===== */
  function postYT(ifr, func, args){
    try{
      ifr.contentWindow.postMessage(JSON.stringify({event:'command',func:func,args:args||[]}),'*');
    }catch(e){}
  }
  // ① iframe 是同源代理（部分頁面 in-frame 導覽）→ 直接讀它裡面的 <video> / YT.Player
  function readSameOrigin(ifr){
    try{
      var w=ifr.contentWindow;
      if(!w) return null;
      var v=w.document&&w.document.querySelector? w.document.querySelector('video'):null;
      if(v) return {playing: !v.paused && !v.ended && v.readyState>1, t: v.currentTime||0, src:'video'};
    }catch(e){}
    return null;
  }
  // ② YouTube 播放器 postMessage：listening + getCurrentTime，回覆落在 window 的 message 事件
  var probes={}, probeSeq=0;
  function postProbe(ifr){
    try{
      ifr.contentWindow.postMessage(JSON.stringify({event:'listening',id:'u4p'+(++probeSeq),channel:'widget'}),'*');
      ifr.contentWindow.postMessage(JSON.stringify({event:'command',func:'getCurrentTime'}),'*');
    }catch(e){}
  }
  function noteTime(item, t){
    if(typeof t!=='number' || !isFinite(t)) return;
    if(t>0.01) item.everPlayed=true;
    var prev=item.lastT;
    if(prev!==undefined && t>prev+0.02) item.tickAt=Date.now();
    item.lastT=t;
  }
  function apiState(item){
    try{ if(item.p && item.p.getPlayerState) return item.p.getPlayerState(); }catch(e){}
    return null;
  }
  /* 2026-12-06 修（孝瓏：「播放時卻沒出現」）：
     ⛔ 實測發現 YouTube 這邊 getPlayerState() 一直停在 5（cued），
        但播放時間其實在前進（getCurrentTime 一直變大）→ 舊寫法「st===5 直接判沒在播」
        就會把真正在播的影片判成沒播，迷你視窗永遠不出現。
     ✅ 改法：「時間在前進 / 同源 <video> 在播 / postMessage 回報 playing」＝最強證據，優先採信；
        只有「時間沒在前進」時，才用 API 狀態（2暫停 / 0結束）判沒在播。 */
  function isPlaying(item){
    var now=Date.now();
    /* ① postMessage（YouTube 播放器自己回報的狀態，最即時最可信，8 秒內有效）
       ⚠️ 實測：YT.Player 的 getPlayerState() 會一直卡在 5（cued），但 postMessage 回報 1（playing）
          → 所以 postMessage 的狀態一定要優先於 API 狀態 */
    if(item.msgStateAt && now-item.msgStateAt<8000){
      if(item.msgState===1) return true;
      if(item.msgState===2 || item.msgState===0 || item.msgState===5) return false;
    }
    var so=readSameOrigin(item.ifr);
    if(so){ noteTime(item, so.t); if(so.playing) return true; }
    if(item.tickAt && now-item.tickAt<6000) return true;      // 時間在前進＝真的在播
    if(item.msgPlayingAt && now-item.msgPlayingAt<6000) return true;
    var st=apiState(item);
    if(st===1) return true;
    return false;
  }

  /* 「明確停止」判定：只有收到明確的暫停(2)/結束(0)才成立。
     不用「證據過期」判斷，避免搬動 iframe 後 YouTube 不再回報而被誤收回。 */
  function explicitStopped(item){
    var now=Date.now();
    if(item.msgStateAt && now-item.msgStateAt<8000){
      if(item.msgState===2 || item.msgState===0) return true;
    }
    var st=apiState(item);
    if(st===2 || st===0) return true;
    return false;
  }

  function ensureMini(){
    if(mini) return mini;
    mini=document.createElement('div');
    mini.className='yt-mini';
    var bar=document.createElement('div');
    bar.className='yt-mini-bar';
    var b1=document.createElement('button');
    b1.type='button'; b1.textContent='⤢ 回頁面'; b1.title='放回頁面上';
    var b2=document.createElement('button');
    b2.type='button'; b2.className='yt-mini-close'; b2.textContent='✕'; b2.title='關閉小視窗（回頁面）';
    b2.setAttribute('aria-label','關閉小視窗');
    function back(e){ e.preventDefault(); e.stopPropagation(); restore(true); }
    b1.addEventListener('click',back);
    b2.addEventListener('click',back);
    bar.appendChild(b1); bar.appendChild(b2);
    mini.appendChild(bar);
    document.body.appendChild(mini);
    return mini;
  }

  function toMini(item){
    if(current===item) return;
    if(current) restore();
    if(inEditMode()) return;            /* 編輯模式不縮小，避免擋住編輯按鈕 */
    var m=ensureMini();
    var par=item.ifr.parentNode;
    if(!par) return;
    miniSlot=document.createElement('div');
    miniSlot.style.cssText='width:100%;height:100%';
    item.homeParent=par;
    item.homeNext=item.ifr.nextSibling;
    par.insertBefore(miniSlot,item.ifr);
    item.ifr.style.width='100%'; item.ifr.style.height='100%';
    item.ifr.style.position=''; item.ifr.style.inset='';
    m.appendChild(item.ifr);
    m.style.display='block';
    m.classList.add('show');
    current=item;
    lastMoveAt=Date.now();
    /* 搬進小視窗後不重置證據：postMessage 會持續回報 playerState=1，
       重置反而讓它被判成沒在播而被收回。只把「暫停類」殘留清掉。 */
  }
  function restore(userAsked){
    if(!current) return;
    var item=current;
    item.__playingBeforeRestore=isPlaying(item);
    current=null;
    if(item.ifr.parentNode && miniSlot && miniSlot.parentNode){
      var par=item.homeParent;
      if(par && par.isConnected){
        par.insertBefore(item.ifr, (item.homeNext && item.homeNext.parentNode===par)? item.homeNext : null);
      }else{
        var slot=document.querySelector('.ytframe');
        (slot||document.body).appendChild(item.ifr);
      }
      if(miniSlot.parentNode) miniSlot.parentNode.removeChild(miniSlot);
    }else if(item.ifr.parentNode===mini){
      var slot2=document.querySelector('.ytframe');
      (slot2||document.body).appendChild(item.ifr);
    }
    miniSlot=null;
    item.ifr.style.width=''; item.ifr.style.height='';
    if(mini){ mini.classList.remove('show'); mini.style.display='none'; }
    /* 2026-12-06 修：放回頁面後，iframe 會重新載入播放器狀態（postMessage 會短暫回 -1/3），
       若不讓舊的「播放中」證據繼續有效，短暫空窗就會被判成沒在播 → 再捲出去不再浮出。
       這裡保留 / 補回「播放中」證據 6 秒，等新的 postMessage 狀態接上。 */
    if(item.msgPlayingAt && Date.now()-item.msgPlayingAt<6000){
      /* 原本就在播 → 保留證據，不動 */
    }else if(item.__playingBeforeRestore){
      item.msgPlayingAt=Date.now();
    }
    try{ if(window.fitSrc) window.fitSrc(); }catch(e){}
    lastMoveAt=Date.now();
    /* ⚠️ 不要在這裡再呼叫 maybe()：剛放回頁面的那一瞬間版面還沒重排，
       iframe 位置可能仍在畫面外 → 會立刻又被縮回去，造成來回彈跳。
       把「最短停留」延後，之後只由 tick/scroll 決定。 */
    cooldownUntil=Date.now()+1500;
  }

  function bind(ifr){
    var id=prep(ifr);
    if(!id) return;
    var slot=ifr.parentNode;
    var item={ifr:ifr,slot:slot,id:id,lastT:undefined,tickAt:0,everPlayed:false,homeParent:null,homeNext:null};
    players.push(item);
    var mk=function(){
      /* 🔧 2026-12-06 修正：把「掛事件」跟「強制接管」分開。
         若直接 new YT.Player(iframe)，YouTube 會重建播放器 → 每次載入都中斷播放；
         只在第一次（尚未播放）掛事件，播放中絕不重建。 */
      if(!item.p && !item.everPlayed){
        try{
          item.p=new YT.Player(ifr,{
            events:{
              onStateChange:function(e){
                item.hasApi=true;
                var S=window.YT&&window.YT.PlayerState;
                if(S && e.data===S.PLAYING) item.msgPlayingAt=Date.now();
                if(S && (e.data===S.PAUSED||e.data===S.ENDED||e.data===S.UNSTARTED)) item.tickAt=0;
                maybe();
              }
            }
          });
        }catch(err){}
      }else{
        /* 已經播放過 → 絕不重建播放器（重建＝中斷播放）；改用 postMessage + 時間前進偵測 */
        try{ ifr.contentWindow.postMessage(JSON.stringify({event:'listening',id:'u4l'+item.id,channel:'widget'}),'*'); }catch(err){}
      }
      /* 保險：狀態一直讀不到（跟「有沒有在播」無關）→ 補一次重建，只在確定沒在播時做 */
      setTimeout(function(){
        if(item.p) return;
        if(item.tickAt && Date.now()-item.tickAt<4000) return;
        try{
          if(!item.p) item.p=new YT.Player(ifr,{events:{onStateChange:function(e){
            var S=window.YT&&window.YT.PlayerState;
            if(S && e.data===S.PLAYING) item.msgPlayingAt=Date.now();
            maybe();
          }}});
        }catch(err){}
      }, 3000);
    };
    if(ytReady) mk(); else loadApi(mk);
    return item;
  }

  /* ===== 2026-12-06 重寫：迷你播放器 =====
     ① 有一支在播放 → 它的一舉一動都算「使用者正在聽」：
        播放器被捲出畫面（露出 < 55%）就縮到右下，捲回來看得到就放回頁面。
     ② 「在播」判定放寬：只要曾經播過且沒被暫停/結束，就算在播（狀態讀不到時
        用這條，避免 YouTube 擋狀態就完全不縮）。
     ③ 一定用滑動位置直接算，不靠 scroll 事件（手機常常只發 touchmove）。 */
  function fullState(item){
    var st=apiState(item);
    return (st===2||st===0||st===5) ? st : null;   /* 2暫停 0結束 5已點播 */
  }
  /* 有「最近」的播放跡象才算在播（暫停後跡象會自己過期，不會卡住） */
  function recentPlay(item){
    var now=Date.now();
    if(item.tickAt && now-item.tickAt<6000) return true;       /* 播放時間在前進 */
    if(item.msgPlayingAt && now-item.msgPlayingAt<6000) return true;
    return false;
  }
  /* 判斷「這支是不是使用者正在聽」：
     2026-12-06 孝瓏：「迷你播放器不應該一直在，只有 yt 正在播放、而且往下滑到看不到
     yt 窗口時才出現」→ 判定一律採「正面證據」，讀不到狀態就當作沒在播（不縮）：
     ① 有在播的實證（時間在前進 / 同源 <video> 在播 / postMessage 回報 playing）→ 算在播
     ② 明確 2暫停 / 0結束 / 5已點播未播 → 不算
     ③ 完全讀不到狀態（API 未就緒、-1 未開始、3 緩衝）→ 不算（寧可不縮，也不要亂浮出來） */
  function looksPlaying(item){
    return isPlaying(item);
  }
  function pickTarget(){
    var vh=window.innerHeight||document.documentElement.clientHeight;
    var best=null, bestScore=-1e9;   /* 2026-12-06 修：原始值 -1 會讓「完全捲出畫面」的負比重永遠選不中 → 迷你視窗不出現 */
    for(var i=0;i<players.length;i++){
      var it=players[i];
      if(it===current) continue;
      if(!it.ifr.isConnected) continue;
      if(!looksPlaying(it)) continue;
      var r=it.ifr.getBoundingClientRect();
      var visible=Math.min(r.bottom,vh)-Math.max(r.top,0);
      var frac=(r.height>0)? visible/r.height : 0;
      if(frac>=0.55) continue;          /* 還看得到一半以上 → 不需要小視窗 */
      if(frac>bestScore){ bestScore=frac; best=it; }
    }
    return best;
  }

  /* 2026-12-06 孝瓏：「yt 迷你窗口…擋住了編輯按鈕」
     → 就地編輯模式（body.u4ie-mode）期間，一律不准進迷你視窗；
       若已經在迷你狀態才開編輯器，先放回頁面再繼續編輯。 */
  function inEditMode(){
    try{ return document.body.classList.contains('u4ie-mode'); }catch(e){ return false; }
  }

  function maybe(){
    if(isDragging) return;
    if(inEditMode()){ if(current) restore(true); return; }
    if(ticking && !tickTimer) return;        /* 由 tick 自己呼叫時才放行 */
    if(cooldownUntil && Date.now()<cooldownUntil) return;
    var target=pickTarget();
    if(target){ if(current!==target) toMini(target); return; }
    if(current){
      var cur=current;
      var r=cur.ifr.getBoundingClientRect();
      var vh=window.innerHeight||document.documentElement.clientHeight;
      var frac=(r.height>0)? (Math.min(r.bottom,vh)-Math.max(r.top,0))/r.height : 0;
      /* 捲回頁面看得到、或已經被暫停/結束/沒在播 → 放回原位 */
      if(frac>=0.55 || explicitStopped(cur)) restore();
    }
  }

  /* 800ms 巡邏（原本 400ms 太密，行動裝置每個 touchmove 都觸發 maybe 會拖慢） */
  var ticking=false, tickTimer=false;
  function tick(){
    tickTimer=false;
    ticking=true;          /* tick 執行期間 maybe() 不准再搬動（避免同輪又縮又還原） */
    try{
      for(var i=0;i<players.length;i++){
        var it=players[i];
        if(!it.ifr.isConnected) continue;
        var so=readSameOrigin(it.ifr);
        if(so) noteTime(it, so.t);
        /* 每一支都持續探測（包含正在小視窗裡的那支）：
           否則搬進小視窗後證據會過期 → 被判成沒在播 → 被收回頁面 */
        postProbe(it.ifr);
      }
      maybe();
      /* 2026-12-06：播完/暫停就自動收回去，但要有「明確停止」證據才收
         （postMessage/API 明確回報 2暫停或 0結束）
         ⚠️ 不能用「證據過期」當停止 → YouTube 搬動 iframe 後會停止主動回報，
            用過期判斷會讓小視窗自己無故消失。 */
      if(current && explicitStopped(current)) restore();
    }catch(e){}
    ticking=false;
    /* 只保留一個排程計時器（原本每次 kick 都可能多排一個 → 多個 tick 互相打架） */
    if(!tickTimer){ tickTimer=true; setTimeout(tick, 800); }
  }

  function kick(){
    if(tickTimer) return;
    tickTimer=true;
    setTimeout(tick, 0);
  }
  window.addEventListener('scroll',maybe,{passive:true});
  window.addEventListener('wheel',maybe,{passive:true});
  window.addEventListener('touchmove',maybe,{passive:true});
  window.addEventListener('keydown',maybe,{passive:true});
  window.addEventListener('resize',maybe);
  /* 抓 YouTube postMessage 回覆：{event:'infoDelivery', info:{currentTime, playerState}} */
  window.addEventListener('message',function(ev){
    var d=ev.data;
    if(typeof d==='string'){
      if(d.indexOf('infoDelivery')<0 && d.indexOf('onStateChange')<0) return;
      try{ d=JSON.parse(d); }catch(e){ return; }
    }
    if(!d||typeof d!=='object') return;
    if(d.event==='infoDelivery' && d.info){
      for(var i=0;i<players.length;i++){
        var it=players[i];
        try{ if(ev.source!==it.ifr.contentWindow) continue; }catch(e){ continue; }
        noteTime(it, d.info.currentTime);
        if(typeof d.info.playerState==='number'){
          it.msgState=d.info.playerState;          /* postMessage 回報的即時狀態＝最可信 */
          it.msgStateAt=Date.now();
          if(d.info.playerState===1) it.msgPlayingAt=Date.now();
        }
        break;
      }
      return;
    }
    if(d.event==='onStateChange' && typeof d.info==='number'){
      for(var j=0;j<players.length;j++){
        var it2=players[j];
        try{ if(ev.source!==it2.ifr.contentWindow) continue; }catch(e){ continue; }
        it2.msgState=d.info; it2.msgStateAt=Date.now();
        if(d.info===1) it2.msgPlayingAt=Date.now();
        if(d.info===2||d.info===0||d.info===-1) it2.tickAt=0;
        break;
      }
    }
  });
  /* 拖曳時不搬（避免拖到一半被抽走） */
  document.addEventListener('dragstart',function(){ isDragging=true; });
  document.addEventListener('dragend',function(){ isDragging=false; maybe(); });

  function init(){
    var fr=document.querySelectorAll('.ytframe iframe, iframe.ytframe');
    for(var i=0;i<fr.length;i++){
      if(fr[i].getAttribute('data-ytbound')) continue;
      fr[i].setAttribute('data-ytbound','1');
      bind(fr[i]);
    }
    kick();
  }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',init); else init();
  window.addEventListener('load',init);
  document.addEventListener('visibilitychange', function(){ if(!document.hidden) maybe(); });
  window.u4YtMini={restore:function(){ restore(true); }, players:players, tick:tick,
                   maybe:maybe,
                   debug:function(){ return {current:!!current, edit:inEditMode(),
                     targets:players.map(function(it){var r=it.ifr.getBoundingClientRect();
                       return {top:Math.round(r.top), playing:looksPlaying(it)};})};}};
}catch(e){ try{ console.warn('u4ytmini:',e); }catch(_){} }
}

/* 2026-12-18 孝瓏：「其它節目點進去都是這個畫面，鬼打牆」
   原因是舊連結（%A1%C2 之類亂碼）被 GitHub Pages 當查詢字串 → 安靜回上層索引頁。
   2026-12-19 改：不要只給「回首頁」→ 直接自動修正：
   ① 用 ?q= 導回首頁（清掉亂碼查詢字串）
   ② 首頁載入後若有 ?q=：拿關鍵字去搜尋索引比對，找到唯一最像的頁面就自動轉過去 */
(function(){
  try{
    if(!location.search) return;
    if(/[?&](v|mode|s|lang|local|edit|ref)=/.test(location.search)) return;
    var isMusic=/\/music\//.test(location.pathname);
    
    var q=new URLSearchParams(location.search);
    if(isMusic){
      /* 亂碼查詢字串 → 回首頁並帶著關鍵字（?q=）去找
         2026-12-18 23:30 修：URL 裡的 %A1（單獨的 %xx 無法解）→ decodeURIComponent 會丟 URIError
         → 整個 app.js 後面的區塊死掉，回首頁那段根本沒跑（鬼打牆沒被修正）
         → 改成先 try decode，失敗就退回原始字串 */
      var raw='';
      try{ raw=decodeURIComponent(location.search.replace(/^\?/,'')); }catch(e){ raw=location.search.slice(1).replace(/%[0-9A-Fa-f]{2}/g,''); }
      if(/[^\x00-\x7F]/.test(raw)){ location.replace('/Knowledge-platform.com/?q='+encodeURIComponent(raw)+'&from='+encodeURIComponent(location.pathname)); return; }
      /* 解不出中文的純 ASCII 亂碼（例 ??%A1%B1????%A2X???%80???/）→ 沒關鍵字可查
         → 直接回首頁（?from= 記著來源），不再停在這裡鬼打牆 */
      if(/[?%]/.test(raw)){ location.replace('/Knowledge-platform.com/?garbled=1&from='+encodeURIComponent(location.pathname)); return; }
      return;
    }
    var qq=(q.get('q')||'').trim();
    if(!qq) return;
    /* 只留中文／字母／數字 */
    var key=qq.replace(/[^\p{L}\p{N}]+/gu,'');
    if(key.length<2) return;
    fetch('/Knowledge-platform.com/search-index.json?v=20261219a').then(function(r){return r.json();}).then(function(j){
      var list=Array.isArray(j)?j:(j.items||j.list||[]);
      var best=null,bestScore=0;
      list.forEach(function(x){
        var t=(x.t||'').replace(/[^\p{L}\p{N}]+/gu,'');
        if(!t) return;
        var sc=0;
        if(t===key) sc=100;
        else if(t.indexOf(key)>=0) sc=80+key.length/Math.max(t.length,1)*10;
        else if(key.indexOf(t)>=0) sc=70+t.length/Math.max(key.length,1)*10;
        else{
          /* 單字重疊率 */
          var common=0; for(var i=0;i<key.length;i++){ if(t.indexOf(key[i])>=0) common++; }
          sc=common/Math.max(key.length,t.length,1)*60;
        }
        if(sc>bestScore){ bestScore=sc; best=x; }
      });
      if(best&&bestScore>=65&&best.p){
        var bar=document.createElement('div');
        bar.style.cssText='position:relative;z-index:9998;margin:0 0 10px;padding:10px 14px;border:1px solid #cfe9d8;background:#f0faf3;border-radius:8px;font-size:14px;color:#14532d';
        var _u=String(best.p||'');
        if(_u.indexOf('../music/')===0) _u='/Knowledge-platform.com/music/'+_u.slice(9);
        else if(_u.indexOf('../')===0) _u='/Knowledge-platform.com/'+_u.slice(3);
        bar.innerHTML='原來的連結有亂碼，已幫你找到最像的頁面：<a href="'+_u+'" style="color:#15803d;font-weight:700">'+best.t+'</a>（2 秒後自動前往）';
        document.body.insertBefore(bar,document.body.firstChild);
        setTimeout(function(){ location.href=_u; },2000);
      }
    }).catch(function(){});
  }catch(e){}
})();
