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
  var HV = '20261211aa';   /* 改 header.html 後把這個版本號 +1，強迫瀏覽器重抓 */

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
      '#u4h .site-head{background:#fff !important;border-bottom:0 none !important;padding:14px 0 !important;position:fixed !important;top:0 !important;left:0 !important;right:0 !important;z-index:9999 !important;margin:0 !important;box-shadow:none !important}',
      '#u4h .site-head .head-row{display:flex !important;align-items:center !important;gap:10px !important;flex-wrap:nowrap !important}',
      /* 2026-12-09 16:54 孝瓏：圖書館音樂研究所不要加框；滑過任何選單也不要有陰影 */
      '#u4h .site-head .head-row>div>a.brand,#u4h head.site-head .head-row>div>a.brand,#u4h .site-head .head-row>div .brand{background:transparent !important;border:0 !important;border-width:0 !important;box-shadow:none !important;border-radius:0 !important;padding:0 !important;outline:0 !important}',
      '#u4h .site-head .head-row>div>a.brand:hover,#u4h .site-head .head-row>div>a.brand:focus,#u4h .site-head .head-row>div>a.brand:active{background:transparent !important;border:0 !important;box-shadow:none !important;outline:0 !important}',
      '#u4h .site-head .head-row>div>a.brand:hover,#u4h .site-head .head-row>div>a.brand:focus{background:transparent !important;border:0 !important;box-shadow:none !important;text-decoration:none !important;color:#15803d !important}',
      '#u4h .site-head .head-row .site-name:hover,#u4h .site-head .head-row .site-name:focus,#u4h .site-head .head-row .site-name:active{background:transparent !important;box-shadow:none !important;text-shadow:none !important;border:0 !important;opacity:1 !important;text-decoration:none !important}',
      '#u4h header.site-head .head-row a.site-name:hover,#u4h header.site-head .head-row a.site-name:focus{color:#15803d !important}',
      /* 2026-12-09 18:42 孝瓏：登入/註冊 hover 只變綠字，不要底色/陰影/框 */
      '#u4h header.site-head .head-row nav.topnav.navgrp a:hover,#u4h header.site-head .head-row nav.topnav.navgrp a:focus,#u4h header.site-head .head-row nav.topnav.navgrp a:active{background:transparent !important;background-color:transparent !important;box-shadow:none !important;text-shadow:none !important;border:0 !important;outline:0 !important;color:#15803d !important;text-decoration:none !important}',
      '#u4h header.site-head .head-row nav.topnav .brandgrp .brandmore:hover{background:transparent !important;box-shadow:none !important;color:#15803d !important}',
      /* 用「#u4h header.site-head ... nav.topnav a.navbtn」四層特異度壓過 style.css 的 .site-head .head-row>nav... 規則 */
      '#u4h header.site-head .head-row nav.topnav a.navbtn,#u4h header.site-head .head-row nav.topnav a.navbtn:hover,#u4h header.site-head .head-row nav.topnav a.navbtn:focus,#u4h header.site-head .head-row nav.topnav a.navbtn:active,#u4h header.site-head .head-row nav.topnav a.navbtn.on,#u4h header.site-head .head-row nav.topnav a.navbtn.on:hover,#u4h header.site-head .head-row nav.topnav a.navbtn.current,#u4h header.site-head .head-row nav.topnav a.navbtn.u4-nav-cur{background:none !important;background-color:transparent !important;background-image:none !important;border:0 none !important;box-shadow:none !important;outline:0 !important;border-radius:0 !important;text-decoration:none !important}',
      '#u4h header.site-head .head-row nav.topnav a.navbtn:hover,#u4h header.site-head .head-row nav.topnav a.navbtn:focus,#u4h header.site-head .head-row nav.topnav a.navbtn.on:hover,#u4h header.site-head .head-row nav.topnav a.navbtn.on{color:#15803d !important;transform:none !important;translate:none !important;position:static !important;top:auto !important;margin-top:0 !important}',
      /* 2026-12-09 22:25 孝瓏：最早的起源頁 hover 會往上跳 → 各單元舊 .navbtn:hover{transform:translateY(-2px)} 要壓掉 */
      '#u4h header.site-head .head-row a,#u4h header.site-head .head-row a:hover,#u4h header.site-head .head-row a:focus,#u4h header.site-head .head-row nav.topnav a.navbtn:hover,#u4h header.site-head .head-row nav.topnav a.navbtn.on:hover,#u4h header.site-head .head-row nav.topnav a.navbtn.on{transform:none !important;translate:none !important;text-shadow:none !important;box-shadow:none !important}',
      '#u4h header.site-head .head-row nav.topnav a.navbtn.on{color:#1f2733 !important;font-weight:inherit !important}',
      /* 2026-12-09 22:22 孝瓏：所在頁按鈕（.on）hover 也要變綠（之前 .on 沒有 :hover 版本，壓遍 hover 綠） */
      '#u4h header.site-head .head-row nav.topnav a.navbtn.on:hover,#u4h header.site-head .head-row nav.topnav a.navbtn.on:focus,#u4h header.site-head .head-row nav.topnav a.navbtn.current:hover{color:#15803d !important;font-weight:inherit !important}',
      '#u4h .site-head .navbtn:hover{color:#15803d !important;text-decoration:none !important}',
      '#u4h .site-head .navbtn.on{color:#1f2733 !important;font-weight:inherit !important}',
      '#u4h .site-head .navbtn.on{color:#1f2733 !important;font-weight:inherit !important;background:transparent !important;border:0 !important;box-shadow:none !important}',
      '#u4h .site-head>.wrap{max-width:none !important;padding:0 20px !important}',
      '#u4h .site-head .brandmissing{}',
      '#u4h .site-head .site-name{font-weight:800 !important;font-size:17px !important;letter-spacing:.3px !important;color:#0f1720 !important;text-decoration:none !important;margin:0 4px 0 0 !important;white-space:nowrap !important}',
      /* 2026-12-09 19:37 孝瓏：名字（知識平台網）不要陰影/文字陰影/底色/框（含所有狀態） */
      '#u4h header.site-head .head-row .site-name,#u4h header.site-head .head-row .site-name:hover,#u4h header.site-head .head-row .site-name:focus,#u4h header.site-head .head-row .site-name:active,#u4h header.site-head .head-row .site-name:visited{text-shadow:none !important;box-shadow:none !important;background:transparent !important;background-image:none !important;border:0 none !important;outline:0 !important;text-decoration:none !important;opacity:1 !important}',
      /* 2026-12-09 20:31 孝瓏：知識平台網滑過不變色（保持原色），其他按鈕才變綠 */
      '#u4h header.site-head .head-row .site-name:hover,#u4h header.site-head .head-row .site-name:focus,#u4h header.site-head .head-row .site-name:active,#u4h header.site-head .head-row .site-name:visited,#u4h header.site-head .head-row>a.site-name:hover,#u4h header.site-head .head-row>a.site-name:focus,#u4h header.site-head .head-row>a.site-name:active{color:#0f1720 !important;background:transparent !important;box-shadow:none !important;text-shadow:none !important;border:0 !important;text-decoration:none !important;opacity:1 !important}',
      /* 2026-12-09 21:50 孝瓏：登入後的名字 ▾ hover 不要「灰色底＋框」（帶框的綠底 pill 一律 flatten） */
      '#u4h header.site-head .head-row .authchip .userbtn:hover{background:transparent !important;background-color:transparent !important;border:0 none !important;box-shadow:none !important;color:#15803d !important}',
      '#u4h header.site-head .head-row .authchip .userbtn .uname,#u4h header.site-head .head-row .authchip .userbtn .ucaret{color:inherit !important}',
      /* 2026-12-09 20:30 孝瓏：登入後「名字 ▾」也不要任何陰影/底色/框（含 hover 全狀態） */
      '#u4h header.site-head .head-row .authchip,#u4h header.site-head .head-row .authchip .userbtn,#u4h header.site-head .head-row .authchip .userbtn .uname,#u4h header.site-head .head-row .authchip .userbtn .ucaret,#u4h header.site-head .head-row .authchip .userbtn:hover,#u4h header.site-head .head-row .authchip .userbtn:focus,#u4h header.site-head .head-row .authchip .userbtn:active{text-shadow:none !important;box-shadow:none !important;background:transparent !important;background-color:transparent !important;background-image:none !important;border:0 none !important;outline:0 !important;text-decoration:none !important;opacity:1 !important;border-radius:0 !important}',
      '#u4h header.site-head .head-row .authchip .userbtn:hover,#u4h header.site-head .head-row .authchip .userbtn:hover .uname,#u4h header.site-head .head-row .authchip .userbtn:hover .ucaret{color:#15803d !important}',
      /* 品牌按鈕（圖書館音樂研究所／▾）也一樣不要陰影 */
      '#u4h header.site-head .head-row nav.topnav .brandgrp,#u4h header.site-head .head-row nav.topnav .brandgrp .brand,#u4h header.site-head .head-row nav.topnav .brandgrp .brandmore{text-shadow:none !important;box-shadow:none !important;background-image:none !important;border:0 none !important;outline:0 !important}',
      '#u4h .site-head .brand{font-size:15px !important;color:#1f2733 !important;text-decoration:none !important;white-space:nowrap !important;margin-left:2px !important}',
      '#u4h .site-head .topnav{display:flex !important;align-items:center !important;gap:4px !important;margin:0 !important;padding:0 !important}',
      '#u4h .site-head .navgrp{margin-left:auto !important}',
      '#u4h .site-head .navbtn{display:inline-flex !important;align-items:center !important;padding:7px 12px !important;border-radius:9px !important;font-size:14px !important;line-height:1.3 !important;color:#1f2733 !important;text-decoration:none !important;background:transparent !important;border:1px solid transparent !important;white-space:nowrap !important;box-sizing:border-box !important}',
      '#u4h .site-head .navbtn:hover{background:#eef7f1 !important;color:#15803d !important;text-decoration:none !important}',
      '#u4h .site-head .navbtn.on,#u4h .site-head .navbtn.on:hover{background:transparent !important;color:#1f2733 !important;border-color:transparent !important;font-weight:inherit !important}',
      /* 2026-12-09 17:15 孝瓏：圖書館音樂研究所按鈕格式要跟語言學習區（.navbtn）完全一樣 → 整顆當 navbtn 做 */
      '#u4h header.site-head .head-row nav.topnav .brandgrp{display:inline-flex !important;align-items:center !important;gap:0 !important;position:relative !important;padding:7px 12px !important;border-radius:9px !important;border:0 !important;background:transparent !important;box-shadow:none !important;outline:0 !important;box-sizing:border-box !important}',
      '#u4h header.site-head .head-row nav.topnav .brandgrp:hover{background:transparent !important;border:0 !important;border-color:transparent !important;box-shadow:none !important;outline:0 !important}',
      '#u4h header.site-head .head-row nav.topnav .brandgrp.on,#u4h header.site-head .head-row nav.topnav .brandgrp.on:hover{background:transparent !important;border:0 !important;border-color:transparent !important;box-shadow:none !important}',
      '#u4h header.site-head .head-row nav.topnav .brandgrp .brand{display:inline-flex !important;align-items:center !important;padding:0 !important;margin:0 !important;background:transparent !important;border:0 !important;box-shadow:none !important;font-size:14px !important;font-weight:400 !important;line-height:1.3 !important;color:#1f2733 !important;text-decoration:none !important;white-space:nowrap !important}',
      '#u4h header.site-head .head-row nav.topnav .brandgrp .brand:hover{color:#15803d !important}',
      '#u4h header.site-head .head-row nav.topnav .brandgrp.on .brand,#u4h header.site-head .head-row nav.topnav .brandgrp.on .brandmore{color:#1f2733 !important;font-weight:400 !important}',
      '#u4h header.site-head .head-row nav.topnav .brandgrp .brand:hover,#u4h header.site-head .head-row nav.topnav .brandgrp .brandmore:hover{color:#15803d !important}',
      /* 2026-12-09 18:51 孝瓏：hover 只能變綠「被碰到的」那一個，不可整組一起綠 */
      '#u4h header.site-head .head-row nav.topnav .brandgrp .brand:not(:hover),#u4h header.site-head .head-row nav.topnav .brandgrp .brandmore:not(:hover){color:#1f2733 !important}',
      '#u4h header.site-head .head-row nav.topnav .brandgrp.on .brand:not(:hover),#u4h header.site-head .head-row nav.topnav .brandgrp.on .brandmore:not(:hover){color:#1f2733 !important;font-weight:400 !important}',
      '#u4h header.site-head .head-row nav.topnav .brandgrp:hover .brand,#u4h header.site-head .head-row nav.topnav .brandgrp:hover .brandmore,#u4h header.site-head .head-row nav.topnav .brandgrp.on .brand,#u4h header.site-head .head-row nav.topnav .brandgrp.on .brandmore{font-weight:400 !important}',
      '#u4h header.site-head .head-row nav.topnav .brandgrp .brandmore{display:inline-flex !important;align-items:center !important;border:0 !important;background:transparent !important;box-shadow:none !important;color:#1f2733 !important;font-size:14px !important;line-height:1.3 !important;padding:0 0 0 4px !important;margin:0 !important;border-radius:0 !important;cursor:pointer !important}',
      '#u4h .site-head .navsep{color:#c6d2de !important;margin:0 4px !important}',
      '#u4h .site-head .navtoggle{display:none !important;border:0 !important;background:transparent !important;font-size:20px !important;line-height:1 !important;cursor:pointer !important;padding:4px 8px !important;margin-left:auto !important}',
      /* 2026-12-09 17:38 孝瓏：下拉兩行字不要陰影、不要粗體、不要標目前頁；只要 hover 變綠 */
      /* 2026-12-09 17:41 孝瓏：展開框寬度要跟「圖書館音樂研究所」文字一樣寬（不可左右撐寬） */
      '#u4h header.site-head .head-row nav.topnav .brandgrp .brandmenu{position:absolute !important;left:0 !important;right:0 !important;top:100% !important;margin-top:8px !important;background:#fff !important;border:1px solid #e3e8ee !important;border-radius:10px !important;box-shadow:none !important;min-width:0 !important;width:auto !important;max-width:none !important;padding:6px 0 !important;z-index:10001 !important;box-sizing:border-box !important}',
      '#u4h header.site-head .head-row nav.topnav .brandgrp .brandmenu a{display:block !important;padding:9px 12px !important;border-radius:8px !important;color:#1f2733 !important;text-decoration:none !important;font-size:14px !important;font-weight:400 !important;text-shadow:none !important;box-shadow:none !important;background:transparent !important;overflow:hidden !important;text-overflow:clip !important;white-space:nowrap !important}',
      /* 2026-12-09 18:17 孝瓏：下拉兩行 hover 要變綠（用四層特異度壓過 style.css 對 .brandmenu a 的規則） */
      '#u4h header.site-head .head-row nav.topnav .brandgrp .brandmenu a:hover,#u4h header.site-head .head-row nav.topnav .brandgrp .brandmenu a:focus,#u4h header.site-head .head-row nav.topnav .brandgrp .brandmenu a:active,#u4h header.site-head .head-row nav.topnav .brandgrp .brandmenu a.on:hover{background:transparent !important;color:#15803d !important;font-weight:400 !important;text-shadow:none !important}',
      /* ===== 2026-12-09 頁眉改版：作廢 style.css 內 12/02–12/03 那批絕對定位/order/margin 微調補丁
         （它們把「知識平台網」強制拉最左、品牌 div 中間置中、並用 24.5px margin 硬湊座標 → 與新結構打架）
         全部改由 #u4h 前綴的乾淨 flex 流排版接管 */
      '#u4h .site-head{padding:0 !important}',
      '#u4h .site-head>.wrap{max-width:none !important;padding:0 20px !important;box-sizing:border-box !important}',
      '#u4h .site-head .head-row{position:static !important;display:flex !important;flex-wrap:nowrap !important;align-items:center !important;justify-content:flex-start !important;gap:0 !important;min-height:0 !important;height:auto !important;padding:14px 20px 12px !important;margin:0 !important}',
      '#u4h .site-head .head-row::before{display:none !important;content:none !important;height:0 !important}',
      '#u4h .site-head .head-row>div{position:static !important;left:auto !important;right:auto !important;top:auto !important;transform:none !important;margin:0 !important;padding:0 !important;height:auto !important;z-index:auto !important;display:flex !important;align-items:center !important;order:initial !important}',
      '#u4h .site-head .head-row>nav.topnav:not(.navgrp){position:static !important;left:auto !important;right:auto !important;top:auto !important;transform:none !important;margin:0 0 0 18px !important;height:auto !important;z-index:auto !important;order:initial !important;align-self:center !important}',
      '#u4h .site-head .head-row>nav.topnav.navgrp{position:static !important;left:auto !important;right:auto !important;top:auto !important;transform:none !important;margin:0 0 0 auto !important;align-self:center !important}',
      '#u4h .site-head .head-row .site-name{position:static !important;left:auto !important;top:auto !important;transform:none !important;order:initial !important;display:inline-flex !important;align-items:center !important;height:auto !important;line-height:1.3 !important;margin:0 10px 0 0 !important;padding:0 !important;font-size:17px !important;font-weight:800 !important;letter-spacing:.3px !important;color:#0f1720 !important;white-space:nowrap !important;z-index:auto !important}',
      /* 手機版（≤860px）：知識平台網＋圖書館音樂研究所 ▾ 同一行，漢堡留在最右不換行 */
      '@media(max-width:860px){#u4h .site-head .head-row{flex-wrap:nowrap !important;gap:0 !important;padding:12px 0 !important}#u4h .site-head .head-row>div{flex:1 1 auto !important;min-width:0 !important;flex-wrap:nowrap !important}#u4h .site-head .head-row .site-name{font-size:15px !important;margin:0 8px 0 0 !important}#u4h .site-head .head-row>div>a.brand{font-size:13px !important;overflow:hidden !important;text-overflow:ellipsis !important;white-space:nowrap !important;max-width:150px !important}#u4h .site-head .navtoggle{display:inline-block !important;position:static !important;left:auto !important;top:auto !important;width:auto !important;height:auto !important;border:0 !important;border-radius:0 !important;background:transparent !important;box-shadow:none !important;margin-left:8px !important;flex:0 0 auto !important;font-size:20px !important;padding:4px 8px !important}#u4h .site-head .topnav{order:9 !important}}',
      '.sidebtns{display:none !important}',
      '@media(max-width:860px){#u4h .site-head .navtoggle{display:inline-block !important}#u4h .site-head .head-row{flex-wrap:wrap !important}#u4h header.site-head .head-row nav.topnav .brandgrp{display:flex !important;align-items:center !important;justify-content:flex-start !important;width:100% !important;padding:10px 12px !important;border-radius:9px !important}#u4h header.site-head .head-row nav.topnav .brandgrp .brandmenu{position:static !important;width:auto !important;margin-top:6px !important;box-shadow:none !important;border:0 !important;padding:6px 0 !important}#u4h .site-head .topnav{display:none !important;width:100% !important;flex-direction:column !important;align-items:stretch !important;gap:2px !important;padding:8px 0 0 !important}#u4h .site-head.nav-open .topnav{display:flex !important}#u4h .site-head .navgrp{margin-left:0 !important;width:100% !important;flex-direction:row !important;padding-top:6px !important;border-top:1px solid #eef2f6 !important;margin-top:6px !important}#u4h .site-head .navbtn{padding:10px 12px !important}}'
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
        var cur = hdr.querySelector('.topnav a[data-sec="'+sec+'"]')
                || hdr.querySelector('.topnav .brandgrp[data-sec="'+sec+'"]');
        if(cur){ cur.classList.add('on'); cur.setAttribute('aria-current','page'); }
      }

      /* ③-b 圖書館音樂研究所 ▾ 展開選單（2026-12-09 孝瓏：把左側兩顆按鈕收進頁眉） */
      (function(){
        var bm = hdr.querySelector('.brandmore');
        var menu = hdr.querySelector('.brandmenu');
        if(!bm || !menu) return;
        /* 2026-12-09 17:38 孝瓏：不要顯示目前頁 → 不再標 on */
        function open(v){
          menu.hidden = !v;
          bm.setAttribute('aria-expanded', v ? 'true' : 'false');
        }
        bm.addEventListener('click', function(e){
          e.preventDefault(); e.stopPropagation();
          open(menu.hidden);
        });
        document.addEventListener('click', function(e){
          if(!bm.contains(e.target) && !menu.contains(e.target)) open(false);
        });
        document.addEventListener('keydown', function(e){ if(e.key === 'Escape') open(false); });
      })();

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
          document.documentElement.style.setProperty('--u4h', Math.round(h) + 'px');
          __u4setLeft();
          var want = h + 10;
          var cur = parseFloat(getComputedStyle(document.body).paddingTop) || 0;
          /* 2026-12-11 孝瓏：麵包屑要和頁眉「共用同一個留白預算」
             做法：body 留白先歸零 → 量頁眉與麵包屑的「文件座標」bottom（不受 padding 影響）→ 一次設到最底那條的下方
             （先前用視窗座標相加，padding 一加上去就互相追高 → 留白暴增到 270px） */
          var hostEl = document.getElementById('u4h');
          var hdrEl = hostEl ? hostEl.querySelector('.site-head') : null;
          var crEl = hostEl ? hostEl.querySelector('.u4crumb') : document.querySelector('.u4crumb');
          if(crEl){
            document.body.style.setProperty("padding-top", "0px", "important");
            var base = window.pageYOffset || 0;
            var hH = hdrEl ? hdrEl.getBoundingClientRect().height : 84;
            var need0 = Math.max(hH, crEl.getBoundingClientRect().bottom + base) + 10;
            document.body.style.setProperty("padding-top", (need0 + 16) + "px", "important");
            return;
          }
          /* data-u4pad 的單元 body 本身有留白（例：16px）→ 以現值為底再往上加；否則直接設 want */
          document.body.style.setProperty("padding-top", (document.documentElement.hasAttribute('data-u4pad') ? want + 16 : want) + "px", "important");
        };
        pad();
        window.addEventListener('resize', pad);
        if(document.fonts && document.fonts.ready) document.fonts.ready.then(pad);
        setTimeout(pad, 300); setTimeout(pad, 1200);
      }

      /* ⑥-a 外部單元麵包屑已整合進 __u4crumb()（見下方單一入口）
         2026-12-11 修正：原本這裡先插一條、__u4crumb() 又插一條 → 語言學習區出現兩行「首頁 >」
         現在只留 __u4crumb() 一個入口，避免重複 */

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

      /* ⑥-b 共用麵包屑（2026-12-10 孝瓏：不要每頁各自寫，像頁眉一樣共用一條；分隔用「>」）
         2026-12-11 改成函式：外部單元用 <body data-crumb="首頁>語言學習區"> 就能沿用同一條 */
      /* 是否有左側固定欄（本載入器定義：main.wrap 左緣 > 140px） */
      function __u4hasRail(){
        try{
          var m = document.querySelector('main.wrap') || document.querySelector('main');
          return !!(m && m.getBoundingClientRect().left > 140);
        }catch(e){ return false; }
      }
      function __u4setLeft(){
        try{
          if(__u4hasRail()) return;
          var m = document.querySelector('main.wrap') || document.querySelector('main');
          var mL = m ? m.getBoundingClientRect().left : 20;
          document.documentElement.style.setProperty('--u4hleft', Math.max(0, Math.round(mL)) + 'px');
        }catch(e){}
      }

      function __u4crumb(){
        var old = document.querySelector('.crumb');
        var dc = (document.body && document.body.getAttribute('data-crumb')) || (document.documentElement && document.documentElement.getAttribute('data-crumb'));
        if(!old && !dc) return;
        if(!old && dc){
          /* 外部單元（如語言學習區）：data-crumb="首頁>語言學習區" — 「首頁」自動連本站首頁，其餘純文字 */
          var box0 = document.createElement('nav');
          box0.className = 'u4crumb';
          box0.setAttribute('aria-label','麵包屑導航');
          var parts = dc.split('>').map(function(t){ return t.trim(); }).filter(function(t){ return t; });
          var h0 = '';
          parts.forEach(function(t,i){
            if(i) h0 += '<span class="sep">&gt;</span>';
            var lbl = t.replace(/</g,'&lt;');
            if(i === parts.length-1) h0 += '<span class="cur" aria-current="page">'+lbl+'</span>';
            else if(t === '首頁') h0 += '<a href="'+HBASE+'index.html">'+lbl+'</a>';
            else h0 += '<span>'+lbl+'</span>';
          });
          box0.innerHTML = h0;
          if(!document.getElementById('u4crumb-css')){
            var st0 = document.createElement('style');
            st0.id = 'u4crumb-css';
            st0.textContent = [
              '.u4crumb{font-size:13.5px;line-height:1.5;margin:2px 0 12px;color:#1a7f37;display:flex;flex-wrap:wrap;align-items:center;justify-content:flex-start;text-align:left;gap:0 6px;width:100%;white-space:nowrap;box-sizing:border-box;max-width:none}',
              'main.wrap>.u4crumb,main>.u4crumb{position:fixed !important;top:calc(var(--u4h,68px) + 12px) !important;left:20px !important;right:auto !important;width:auto !important;max-width:none !important;min-width:0 !important;white-space:nowrap !important;margin:0 !important;transform:none !important;z-index:9998 !important;margin-left:0 !important;margin-right:0 !important;padding-left:0 !important;box-sizing:border-box}',
              '.u4-noRail>main.wrap>.u4crumb,.u4-noRail>main>.u4crumb{left:var(--u4hleft,20px) !important}',
              '.u4crumb a{color:#1a7f37;text-decoration:none;cursor:pointer}',
              '.u4crumb a:hover{color:#15803d;text-decoration:underline}',
              '.u4crumb .sep{color:#9aa5b1;margin:0 2px}',
              '.u4crumb .cur{color:#5c6675}',
              '[data-crumb] .wrap{padding-top:4px}',
              '[data-u4pad][data-crumb] body,body[data-crumb]{padding-top:0}',
              /* 2026-12-11 孝瓏「位置不同」：外部單元（語言學習區）與音樂圖書館必須同一左距 → 一律對齊頁眉左邊 20px */
              'body>.u4crumb{margin-left:0 !important;margin-right:0 !important;padding-left:var(--u4hleft,16px) !important;box-sizing:border-box}',
              '#u4h{width:100%}'
            ].join('\n');
            document.head.appendChild(st0);
          }
          if(!__u4hasRail()){ try{ document.documentElement.classList.add('u4-noRail'); }catch(e){} }
          __u4setLeft();
          var host0 = document.querySelector('[data-crumb] .wrap') || document.querySelector('.wrap') || document.body;
          var hdr0 = document.getElementById('u4h');
          if(hdr0 && hdr0.parentNode) hdr0.parentNode.insertBefore(box0, hdr0.nextSibling);
          else host0.insertBefore(box0, host0.firstChild);
          return;
        }
        var raw = old.innerHTML;         /* 各頁原本的麵包屑結構（作為資料來源） */
        var ROOT_HREF = HBASE;
        var home = ROOT_HREF + 'index.html';
        var inst = ROOT_HREF + '%E7%BD%90%E9%A0%AD%E9%9F%B3%E6%A8%82%E7%A0%94%E7%A9%B6%E6%89%80/';
        var lib  = inst + '%E5%9C%96%E6%9B%B8%E9%A4%A8%E9%9F%B3%E6%A8%82/';

        /* 解析：把 <a>文字</a> 與純文字都收成項目陣列，內部「/」「›」分隔一律去掉 */
        var tmp = document.createElement('div');
        tmp.innerHTML = raw;
        var items = [];
        Array.prototype.forEach.call(tmp.childNodes, function(n){
          if(n.nodeType===1 && n.tagName==='A'){
            items.push({href:n.getAttribute('href')||'', text:(n.textContent||'').trim()});
          }else if(n.nodeType===3){
            (n.textContent||'').split('/').forEach(function(t){
              t = t.replace(/^[\s>›·／/]+|[\s>›·／/]+$/g,'');
              if(t) items.push({href:'', text:t});
            });
          }
        });
        items = items.filter(function(x){ return x.text; });

        var p = decodeURIComponent(location.pathname);
        var isLib = p.indexOf('/圖書館音樂/') >= 0 || p.indexOf('/使用公司/') >= 0 ||
                    p.indexOf('/罐頭音樂研究所/') >= 0;

        /* 前綴：首頁 > 圖書館音樂研究所 >（音樂圖書館再加一層） */
        var out = [{href:home, text:'首頁'}, {href:inst, text:'圖書館音樂研究所'}];
        if(!/\/罐頭音樂研究所\/?$/.test(p)){
          if(items.length && items[0].text === '音樂圖書館') out.push({href:lib, text:'音樂圖書館'});
          else if(p.indexOf('/圖書館音樂/') >= 0) out.push({href:lib, text:'音樂圖書館'});
        }
        /* 去掉原 crumb 已含的「音樂圖書館」重複項 */
        items.forEach(function(it){
          if(it.text === '音樂圖書館' && out.some(function(o){ return o.text==='音樂圖書館'; })) return;
          if(it.text === '首頁' || it.text === '圖書館音樂研究所') return;
          out.push(it);
        });
        /* 首頁 / 入口頁自己不要多餘層級 */
        if(/\/music-library\/(index\.html)?$/.test(p) || p.indexOf('/首頁/') >= 0){
          out = [{href:home, text:'首頁'}];
        }

        out[out.length-1].cur = true;   /* 最後一項＝目前頁（不給連結） */

        var h = '';
        out.forEach(function(it,i){
          if(i) h += '<span class="sep">&gt;</span>';
          var label = it.text.replace(/</g,'&lt;');
          h += it.cur
            ? '<span class="cur" aria-current="page">'+label+'</span>'
            : (it.href ? '<a href="'+it.href+'">'+label+'</a>' : '<span>'+label+'</span>');
        });
        var box = document.createElement('nav');
        box.className = 'u4crumb';
        box.setAttribute('aria-label','麵包屑導航');
        box.innerHTML = h;

        /* 樣式鎖定（各單元 CSS 不得影響） */
        if(!document.getElementById('u4crumb-css')){
          var st = document.createElement('style');
          st.id = 'u4crumb-css';
          st.textContent = [
            '.u4crumb{font-size:13.5px;line-height:1.5;margin:2px 0 12px;color:#1a7f37;display:flex;flex-wrap:wrap;align-items:center;justify-content:flex-start;text-align:left;gap:0 6px;width:100%;white-space:nowrap;box-sizing:border-box;max-width:none}',
/* 2026-12-10 20:46 孝瓏：麵包屑要貼「整個畫面的左側」（不是內容容器左側）→ main.wrap 的內距靠左邊界用負 margin 抵掉 */
            'main.wrap>.u4crumb,main>.u4crumb{position:fixed !important;top:calc(var(--u4h,68px) + 12px) !important;left:20px !important;right:auto !important;width:auto !important;max-width:none !important;min-width:0 !important;white-space:nowrap !important;margin:0 !important;transform:none !important;z-index:9998 !important;margin-left:0 !important;margin-right:0 !important;padding-left:0 !important;box-sizing:border-box}',
              '.u4-noRail>main.wrap>.u4crumb,.u4-noRail>main>.u4crumb{left:var(--u4hleft,20px) !important}',
            '.u4crumb a{color:#1a7f37;text-decoration:none;cursor:pointer}',
            '.u4crumb a:hover{color:#15803d;text-decoration:underline}',
            '.u4crumb .sep{color:#9aa5b1;margin:0 2px}',
            '.u4crumb .cur{color:#5c6675}',
            'body>.u4crumb{margin-left:0 !important;margin-right:0 !important;padding-left:var(--u4hleft,16px) !important;box-sizing:border-box}',
            '#u4h{width:100%}'
          ].join('\n');
          document.head.appendChild(st);
        }

        if(!__u4hasRail()){ try{ document.documentElement.classList.add('u4-noRail'); }catch(e){} }
        __u4setLeft();
        var fresh = document.createElement('div');
        fresh.className = 'crumb u4crumb-source';
        fresh.style.display = 'none';
        fresh.innerHTML = raw;           /* 保留原結構供其他腳本/建置工具判讀 */

        old.parentNode.replaceChild(box, old);
        old.remove();
        document.body.appendChild(fresh);
        /* 麵包屑進 DOM 後重算 body 留白（頁眉 + 麵包屑一起算，見 ⑤ 的 pad） */
        try{ window.dispatchEvent(new Event('resize')); }catch(e){}
      }
      /* 通用：在頁眉下方插入一條麵包屑（2026-12-11 改成「頁眉載入後才插」，之前提早插會被 header.html 覆蓋掉） */
      function __u4crumbInto(hdrNode, mountHost){
        var dc = (document.body && document.body.getAttribute('data-crumb')) || (document.documentElement && document.documentElement.getAttribute('data-crumb'));
        if(!dc) return null;
        var box0 = document.createElement('nav');
        box0.className = 'u4crumb';
        box0.setAttribute('aria-label','麵包屑導航');
        var parts = dc.split('>').map(function(t){ return t.trim(); }).filter(function(t){ return t; });
        var h0 = '';
        parts.forEach(function(t,i){
          if(i) h0 += '<span class="sep">&gt;</span>';
          var lbl = t.replace(/</g,'&lt;');
          if(i === parts.length-1) h0 += '<span class="cur" aria-current="page">'+lbl+'</span>';
          else if(t === '首頁') h0 += '<a href="'+HBASE+'index.html">'+lbl+'</a>';
          else h0 += '<span>'+lbl+'</span>';
        });
        box0.innerHTML = h0;
        if(!document.getElementById('u4crumb-css')){
          var st0 = document.createElement('style');
          st0.id = 'u4crumb-css';
          st0.textContent = [
            '.u4crumb{font-size:13.5px;line-height:1.5;margin:2px 0 12px;color:#1a7f37;display:flex;flex-wrap:wrap;align-items:center;justify-content:flex-start;text-align:left;gap:0 6px;width:100%;white-space:nowrap;box-sizing:border-box;max-width:none}',
            'main.wrap>.u4crumb,main>.u4crumb{position:fixed !important;top:calc(var(--u4h,68px) + 12px) !important;left:20px !important;right:auto !important;width:auto !important;max-width:none !important;min-width:0 !important;white-space:nowrap !important;margin:0 !important;transform:none !important;z-index:9998 !important;margin-left:0 !important;margin-right:0 !important;padding-left:0 !important;box-sizing:border-box}',
              '.u4-noRail>main.wrap>.u4crumb,.u4-noRail>main>.u4crumb{left:var(--u4hleft,20px) !important}',
            '.u4crumb a{color:#1a7f37;text-decoration:none;cursor:pointer}',
            '.u4crumb a:hover{color:#15803d;text-decoration:underline}',
            '.u4crumb .sep{color:#9aa5b1;margin:0 2px}',
            '.u4crumb .cur{color:#5c6675}',
            '[data-crumb] .wrap{padding-top:4px}',
            '[data-u4pad][data-crumb] body,body[data-crumb]{padding-top:0}'
          ].join('\n');
          document.head.appendChild(st0);
        }
        if(hdrNode && hdrNode.parentNode) hdrNode.parentNode.insertBefore(box0, hdrNode.nextSibling);
        else if(mountHost) mountHost.insertBefore(box0, mountHost.firstChild);
        return box0;
      }

      __u4crumb();

      /* ⑦ 通知 app.js／其他腳本：頁眉已經畫好了 */
      try{ document.dispatchEvent(new CustomEvent('u4h:ready')); }catch(e){}
    })
    .catch(function(){});
})();
