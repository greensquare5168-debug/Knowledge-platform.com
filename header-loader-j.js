/* ═══════════════════════════════════════════════════════════════
   全站共用頁眉載入器 v2（2026-12-07）
   用途：所有單元（music-library / multi-language / first-origins /
        animal-knowledge）都只放 <div id="u4h"></div>，
        由本檔去抓「唯一一份」header.html 注入。
   → 改 Knowledge-platform.com/header.html 一次 = 全站同步。

   各單元差異靠 <html data-u4pad="1"> 控制：
       有設 data-u4pad 的（例：語言學習區 body 有 padding:16px）
       → 自動量測頁眉高度並補 body padding-top，內容不會被壓住。

   作者：U4
   ═══════════════════════════════════════════════════════════════ */
(function(){
  var box = document.getElementById('u4h');
  if(!box) return;

  /* 共用的 header.html 永遠在 music-library 站根（唯一正本） */
  var HBASE = 'https://greensquare5168-debug.github.io/Knowledge-platform.com/';
  var HV = '20261207j';   /* 改 header.html 後把這個版本號 +1，強迫瀏覽器重抓 */

  /* ① 樣式：所有單元共用同一份 style.css，確保頁眉外觀一致 */
  if(!document.getElementById('u4h-style')){
    var l = document.createElement('link');
    l.id = 'u4h-style'; l.rel = 'stylesheet';
    l.href = HBASE + 'style.css?v=196';
    document.head.appendChild(l);
  }
  /* ①-b 頁眉保險樣式（2026-12-07）：各單元自己的 CSS 會蓋掉 style.css 的頁眉樣式
        （例：first-origins 的 .navbtn 設成透明）→ 這裡用 ID 選擇器＋!important 鎖住，全站一律同一套外觀 */
  if(!document.getElementById('u4h-css')){
    var css=document.createElement('style');
    css.id='u4h-css';
    css.textContent=[
      '#u4h .site-head{background:#fff !important;border-bottom:1px solid #e3ecf3 !important;padding:14px 0 !important;position:fixed !important;top:0 !important;left:0 !important;right:0 !important;z-index:9999 !important;margin:0 !important;box-shadow:0 1px 0 rgba(16,24,40,.06) !important}',
      '#u4h .site-head .head-row{display:flex !important;align-items:center !important;gap:10px !important;flex-wrap:nowrap !important}',
      '#u4h .site-head .site-name{font-weight:700 !important;font-size:15px !important;color:#0f1720 !important;text-decoration:none !important;margin-right:6px !important;white-space:nowrap !important}',
      '#u4h .site-head .brand{font-size:15px !important;color:#0f1720 !important;text-decoration:none !important;white-space:nowrap !important;margin-left:6px !important}',
      '#u4h .site-head .topnav{display:flex !important;align-items:center !important;gap:4px !important;margin:0 !important;padding:0 !important}',
      '#u4h .site-head .navgrp{margin-left:auto !important}',
      '#u4h .site-head .navbtn{display:inline-flex !important;align-items:center !important;padding:7px 12px !important;border-radius:9px !important;font-size:14px !important;line-height:1.3 !important;color:#1f2733 !important;text-decoration:none !important;background:transparent !important;border:1px solid transparent !important;white-space:nowrap !important;box-sizing:border-box !important}',
      '#u4h .site-head .navbtn:hover{background:#eef7f1 !important;color:#15803d !important;text-decoration:none !important}',
      '#u4h .site-head .navbtn.on,#u4h .site-head .navbtn.on:hover{background:#43a047 !important;color:#fff !important;border-color:#43a047 !important;font-weight:700 !important}',
      '#u4h .site-head .navsep{color:#c6d2de !important;margin:0 4px !important}',
      '#u4h .site-head .navtoggle{display:none !important;border:0 !important;background:transparent !important;font-size:20px !important;line-height:1 !important;cursor:pointer !important;padding:4px 8px !important;margin-left:auto !important}',
      '@media(max-width:860px){#u4h .site-head .navtoggle{display:inline-block !important}#u4h .site-head .head-row{flex-wrap:wrap !important}#u4h .site-head .topnav{display:none !important;width:100% !important;flex-direction:column !important;align-items:stretch !important;gap:2px !important;padding:8px 0 0 !important}#u4h .site-head.nav-open .topnav{display:flex !important}#u4h .site-head .navgrp{margin-left:0 !important;width:100% !important;flex-direction:row !important;padding-top:6px !important;border-top:1px solid #eef2f6 !important;margin-top:6px !important}#u4h .site-head .navbtn{padding:10px 12px !important}}'
    ].join('\n');
    document.head.appendChild(css);
  }

  /* ② 頁眉本體 */
  fetch(HBASE + 'header.html?v=' + HV, {cache:'no-cache'})
    .then(function(r){ return r.ok ? r.text() : ''; })
    .then(function(t){
      if(!t) return;
      box.innerHTML = t;
      var hdr = box.querySelector('header');
      if(!hdr) return;

      /* ③ 標記「目前所在單元」→ 該選單按鈕 highlight（.on） */
      var p = location.pathname.toLowerCase();
      var sec = document.documentElement.getAttribute('data-sec') || '';
      if(!sec){
        if(p.indexOf('/multi-language/') >= 0) sec = 'lang';
        else if(/\/origin\//.test(p)) sec = 'origin';
        else if(/\/nature\//.test(p)) sec = 'nature';
        else if(p.indexOf('/Knowledge-platform.com/') >= 0) sec = 'lib';
      }
      if(sec){
        var cur = hdr.querySelector('.topnav a[data-sec="'+sec+'"]');
        if(cur){ cur.classList.add('on'); cur.setAttribute('aria-current','page'); }
      }

      /* ④ 手機漢堡選單 */
      var tg = hdr.querySelector('.navtoggle');
      if(tg){
        tg.addEventListener('click', function(e){
          e.preventDefault(); e.stopPropagation();
          hdr.classList.toggle('nav-open');
        });
        document.addEventListener('click', function(e){
          if(!hdr.contains(e.target)) hdr.classList.remove('nav-open');
        });
      }

      /* ⑤ 內容留白：頁眉固定後（fixed），所有單元都要補 body 留白，否則內容會被蓋住 */
      {
        var pad = function(){
          var h = hdr.getBoundingClientRect().height || 84;
          var want = h + 10;
          var cur = parseFloat(getComputedStyle(document.body).paddingTop) || 0;
          /* data-u4pad 的單元 body 本身有留白（例：16px）→ 以現值為底再往上加；否則直接設 want */
          document.body.style.setProperty("padding-top", (document.documentElement.hasAttribute('data-u4pad') ? want + 16 : want) + "px", "important");
        };
        pad();
        window.addEventListener('resize', pad);
        if(document.fonts && document.fonts.ready) document.fonts.ready.then(pad);
        setTimeout(pad, 300); setTimeout(pad, 1200);
      }

      /* ⑥ 登入狀態：讀 Supabase localStorage（各單元共用同一個登入） */
      var SB = 'https://lgsijyfahyoceicqehwf.supabase.co';
      var ROOT = HBASE;
      function session(){
        try{
          for(var i=0;i<localStorage.length;i++){
            var k=localStorage.key(i)||'';
            if(k.indexOf('sb-')===0 && /-auth-token/.test(k)){
              var o=JSON.parse(localStorage.getItem(k)||'null');
              var cand=[o];
              if(o){['currentSession','session','data'].forEach(function(x){ if(o[x]) cand.push(o[x]); });}
              for(var j=0;j<cand.length;j++){
                var tt=cand[j];
                if(tt&&tt.user&&tt.user.email) return tt;
              }
            }
          }
        }catch(e){}
        return null;
      }
      function applyAuth(){
        var s=session();
        /* 2026-12-07 孝瓏：「名字和登入/註冊不應該同時出現」
           → 已登入：強制藏住登入｜註冊（不管有沒有 chip，每次重建頁眉都先藏）
           → 未登入：把殘留的 chip 移除，讓登入｜註冊回來 */
        if(s){
          /* 2026-12-07：不能用 style.display='none'（loader 自己的 CSS 用 #u4h ID + !important 鎖 display:flex，會把它再顯示回來）
             → 直接移除節點，並記下來以便登出時還原 */
          hdr.querySelectorAll('a[href*="login.html"]').forEach(function(x){
            if(x.parentNode){ x.setAttribute('data-u4h-hidden','1'); x.parentNode.removeChild(x); }
          });
          hdr.querySelectorAll('.navsep').forEach(function(x){
            if(x.parentNode){ x.parentNode.removeChild(x); }
          });
        }else{
          var stale=hdr.querySelector('.authchip.user');
          if(stale) stale.remove();
          return;
        }
        if(hdr.querySelector('.authchip.user')) return;
        var grp=hdr.querySelector('.navgrp')||hdr.querySelector('.topnav');
        if(!grp) return;
        var meta=s.user.user_metadata||{};
        var name=(meta.name||meta.full_name||meta.display_name||'').trim()||(s.user.email||'').split('@')[0]||'我的帳號';
        var wrap=document.createElement('div');
        wrap.className='authchip user';
        wrap.style.cssText='position:relative;display:inline-flex;align-items:center';
        wrap.innerHTML='<button type="button" class="navbtn userbtn" style="display:inline-flex;align-items:center;gap:6px">'
          +'<span class="uname"></span><span class="ucaret">▾</span></button>'
          +'<div class="usermenu" style="display:none;position:absolute;right:0;top:100%;margin-top:6px;background:#fff;'
          +'border:1px solid #e3e8ee;border-radius:10px;box-shadow:0 6px 20px rgba(16,24,40,.12);min-width:130px;padding:6px;z-index:10000">'
          +'<a href="'+ROOT+'member.html" style="display:block;padding:8px 10px;border-radius:8px;color:#1f2733">個人資料</a>'
          +'<a href="#" class="ulogout" style="display:block;padding:8px 10px;border-radius:8px;color:#1f2733">登出</a></div>';
        wrap.querySelector('.uname').textContent=name;
        var menu=wrap.querySelector('.usermenu');
        wrap.querySelector('.userbtn').addEventListener('click',function(e){
          e.stopPropagation(); menu.style.display=(menu.style.display==='none'?'block':'none');
        });
        document.addEventListener('click',function(e){ if(!wrap.contains(e.target)) menu.style.display='none'; });
        wrap.querySelector('.ulogout').addEventListener('click',function(e){
          e.preventDefault();
          try{ for(var i=localStorage.length-1;i>=0;i--){var k=localStorage.key(i)||''; if(k.indexOf('sb-')===0) localStorage.removeItem(k);} }catch(err){}
          fetch(SB+'/auth/v1/logout',{method:'POST',headers:{'apikey':window.SUPABASE_ANON_KEY||'','Authorization':'Bearer '+(s.access_token||'')}})
            .catch(function(){}).then(function(){ location.href=ROOT+'login.html'; });
        });
        grp.appendChild(wrap);
      }
      applyAuth();
      [300,1200,2500].forEach(function(t){ setTimeout(applyAuth,t); });

      /* ⑦ 通知 app.js／其他腳本：頁眉已經畫好了 */
      try{ document.dispatchEvent(new CustomEvent('u4h:ready')); }catch(e){}
    })
    .catch(function(){});
})();
