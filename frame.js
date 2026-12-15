/* ═══════════════════════════════════════════════════════════════
   全站共用「曲目視窗」載入器（2026-12-15 孝瓏定案）
   用途：頁面上只要放 <div class="ytframe" data-src="…"></div>
            或 <div class="srcframe" data-src="…"></div>
        本檔自動補上 <iframe>（樣式全站同一份 = style.css 的 .ytframe / .srcframe）
        → 以後要改視窗外觀只改 style.css 一處；
          頁面只留「哪一種視窗＋網址」，不再每頁重複 iframe 標籤。

   ※ 已內嵌寫死 iframe 的舊頁仍照舊顯示（本檔只在 div 內沒有 iframe 時才補）
   ═══════════════════════════════════════════════════════════════ */
(function(){
  var YT='ytframe', SRC='srcframe';
  function fill(cls, title, extraAllow){
    var els = document.querySelectorAll('.'+cls+'[data-src]');
    for(var i=0;i<els.length;i++){
      var d=els[i];
      if(d.getElementsByTagName('iframe').length) continue;   /* 舊頁已有 iframe → 不動 */
      var u=d.getAttribute('data-src');
      if(!u) continue;
      var f=document.createElement('iframe');
      f.setAttribute('src', u);
      f.setAttribute('title', d.getAttribute('data-title') || title);
      f.setAttribute('loading','lazy');
      if(cls===SRC) f.setAttribute('referrerpolicy','no-referrer');
      f.setAttribute('allow','accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share');
      f.setAttribute('allowfullscreen','');
      d.appendChild(f);
    }
  }
  function run(){ fill(YT,'YouTube',false); fill(SRC,'來源網站',true); }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',run); else run();
  window.addEventListener('load',run);
})();
