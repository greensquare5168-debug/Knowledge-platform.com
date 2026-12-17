/* ═══════════════════════════════════════════════════════════════
   全站共用「作品頁曲目列」載入器（2026-12-17 孝瓏定案）
   用途：作品頁的每一列只要寫
       <li><a href="#" data-wl="<曲目頁相對路徑>"></a></li>
     或保留舊版三個元素但加 data-wl → 本檔一律用 worklinks.json 的同一份資料覆寫
       （外部網址 href＝曲目頁 ytframe/srcframe 正本、曲名 - 作者、括號 編號 專輯名）
   → 同一首曲子全站幾百頁都是同一份文字＋網址，不再各頁自己寫、各頁不對。

   正本：worklinks.json（由 bin/gen_worklinks.py 產生）
   ※ 與頁眉同一個做法：只放一個資料指標，內容由 JS 注入。
   ═══════════════════════════════════════════════════════════════ */
(function(){
  var WL = null, CB = [];
  var HBASE = 'https://greensquare5168-debug.github.io/Knowledge-platform.com/';
  function base(){
    var s = document.querySelector('script[src*="worklinks.js"]');
    if(s){
      var a = s.getAttribute('src') || '';
      if(/^https?:/.test(a)) return a.replace(/worklinks\.js.*$/, '');
      var parts = a.split('/');
      parts.pop();
      var p = parts.length ? parts.join('/') + '/' : '';
      try { if(!p) return ''; } catch(e){}
      if(/^\/\//.test(p)) return location.protocol + p;
      if(/^\//.test(p)) return location.origin + p;
      return new URL(p || './', location.href).href;
    }
    return HBASE;
  }
  function key(){
    var u = decodeURI(location.pathname);
    var i = u.indexOf('library-music-lab/');
    var k = i >= 0 ? u.slice(i) : u.replace(/^\/+/, '');
    k = k.replace(/\/index\.html?$/i, '').replace(/\/+$/, '');
    return k;
  }
  function fill(WL){
    var li = document.querySelectorAll('li[data-wl], a[data-wl]');
    for(var n = 0; n < li.length; n++){
      var el = li[n];
      var tgt = el.getAttribute('data-wl');
      if(!tgt) continue;
      var rec = WL[tgt];
      if(!rec) continue;
      var url = rec[0] || '', name = rec[1] || '', lbl = rec[2] || '';
      var ovN = el.getAttribute('data-wl-name'), ovU = el.getAttribute('data-wl-url');
      if(ovN) name = ovN;
      if(ovU) url = ovU;
      var liEl = el.tagName === 'LI' ? el : (el.closest ? el.closest('li') : el.parentNode);
      if(!liEl) continue;
      var a = liEl.querySelector('a.wlname, a[data-wl]');
      if(!a || a.tagName !== 'A'){ a = null; }
      if(!a){
        var as = liEl.querySelectorAll('a');
        for(var j = 0; j < as.length; j++){ if(!/\bsame\b/.test(as[j].className)) { a = as[j]; break; } }
      }
      if(a){
        if(url) a.setAttribute('href', url);
        a.setAttribute('target', '_blank');
        a.setAttribute('rel', 'noopener');
        a.className = 'wlname';
        if(name) a.textContent = name;
      }
      var s = liEl.querySelector('span.lbl');
      if(s && lbl){ s.textContent = lbl; }
      var same = liEl.querySelector('a.same');
      if(same && !same.getAttribute('href')){ same.setAttribute('href', '/Knowledge-platform.com/' + tgt + '/'); }
    }
  }
  function load(cb){
    if(WL){ cb(WL); return; }
    CB.push(cb);
    if(CB.length > 1) return;
    fetch(base() + 'worklinks.json?v=' + (window.WL_VER || '20261217a'), {cache:'no-cache'})
      .then(function(r){ return r.ok ? r.json() : null; })
      .then(function(j){ WL = j || {}; CB.forEach(function(f){ try{ f(WL); }catch(e){} }); CB = []; })
      .catch(function(){ CB = []; });
  }
  window.u4worklinks = load;
  function run(){ load(fill); }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run); else run();
})();
