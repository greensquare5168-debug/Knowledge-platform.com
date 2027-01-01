/* ═══════════════════════════════════════════════════════════════
   全站共用頁眉載入器 v2（2026-12-07）
   用途：所有單元（music-library / multi-language / first-origins /
        animal-knowledge）都只放 <div id="u4h"></div>，
        由本檔去抓「唯一一份」header.html 注入。
   → 改 music/header.html 一次 = 全站同步。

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
  var HV = '20261226a';   /* 改 header.html 後把這個版本號 +1，強迫瀏覽器重抓 */
  var CV = '20270101a';   /* 改 crumbs.json（麵包屑共用表）後把這個版本號 +1 */

  /* ① 樣式：頁面自己已經載入 style.css（本地／同 repo）→ 不再重複注入 HBASE（GitHub Pages）版本。
     2026-12-12 修正：原本注入線上 style.css?v=196 會「後蓋前」把本地新版框/空行樣式整個壓掉，
     導致反白左緣、空行↔框 15px 怎麼改都無效。改為：只有頁面完全沒有 style.css 時才注入。 */
  (function(){
    var hasLocal=!!document.querySelector('link[rel=stylesheet][href*="style.css"]');
    if(!hasLocal && !document.getElementById('u4h-style')){
      var l = document.createElement('link');
      l.id = 'u4h-style'; l.rel = 'stylesheet';
      l.href = HBASE + 'style.css?v=196';
      document.head.appendChild(l);
    }
  })();
  /* ①-b 頁眉保險樣式（2026-12-07）：各單元自己的 CSS 會蓋掉 style.css 的頁眉樣式
        （例：first-origins 的 .navbtn 設成透明）→ 這裡用 ID 選擇器＋!important 鎖住，全站一律同一套外觀 */
  if(!document.getElementById('u4h-css')){
    var css=document.createElement('style');
    css.id='u4h-css';
    /* 2026-12-21：同 inline-edit.js → 改走 CSSOM 插入（不依賴 HTML 解析器）。
       孝瓏 19:52 截圖：整份 u4h-css 變成頁面內文（<style> 內容被文字化）。用 insertRule 後
       <style> 的 textContent 是空的、規則在 CSSOM 裡 → 即使瀏覽器把 style 內容當文字也看不到。 */
    var __U4H_RULES=[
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
      '@media(max-width:860px){#u4h .site-head .head-row{flex-wrap:nowrap !important;gap:0 !important;padding:12px 0 !important}#u4h .site-head .head-row>div{flex:1 1 auto !important;min-width:0 !important;flex-wrap:nowrap !important;flex-direction:row !important;justify-content:flex-start !important}#u4h .site-head .head-row .site-name{font-size:15px !important;margin:0 8px 0 0 !important}#u4h .site-head .head-row>div>a.brand{font-size:13px !important;overflow:hidden !important;text-overflow:ellipsis !important;white-space:nowrap !important;max-width:150px !important}#u4h .site-head .navtoggle{display:inline-block !important;position:static !important;left:auto !important;top:auto !important;width:auto !important;height:auto !important;border:0 !important;border-radius:0 !important;background:transparent !important;box-shadow:none !important;margin-left:0 !important;flex:0 0 auto !important;order:2 !important;margin-left:auto !important;font-size:20px !important;padding:4px 8px !important}#u4h .site-head .topnav{order:9 !important}}',
      '.sidebtns{display:none !important}',
      '@media(max-width:860px){#u4h .site-head .navtoggle{display:inline-block !important;order:2 !important}#u4h .site-head .head-row{flex-wrap:wrap !important}#u4h header.site-head .head-row nav.topnav .brandgrp{display:flex !important;align-items:center !important;justify-content:flex-start !important;width:100% !important;padding:10px 12px !important;border-radius:9px !important}#u4h header.site-head .head-row nav.topnav .brandgrp .brandmenu{position:static !important;width:auto !important;margin-top:6px !important;box-shadow:none !important;border:0 !important;padding:6px 0 !important}#u4h .site-head .topnav{display:none !important;width:100% !important;flex-direction:column !important;align-items:stretch !important;gap:2px !important;padding:8px 0 0 !important}#u4h .site-head.nav-open:not(#u4hx) .topnav{display:flex !important}#u4h .site-head .navgrp{margin-left:0 !important;width:100% !important;flex-direction:row !important;padding-top:6px !important;border-top:1px solid #eef2f6 !important;margin-top:6px !important}#u4h .site-head .navbtn{padding:10px 12px !important}}'
    ]; 
    try{
      css.appendChild(document.createTextNode(''));
      document.head.appendChild(css);
      var __sh=css.sheet;
      if(__sh && __sh.insertRule){
        /* 逐條插入（@media 內含子規則 → 先建立群組規則再塞子規則） */
        (function push(rootList){
          var re=/([^{}]+)\{((?:[^{}]|\{[^{}]*\})*)\}/g, m;
          var src=__U4H_RULES.join('\n');
          /* 先去掉 JS 註解不會在字串內；直接掃 */
          while((m=re.exec(src))){
            var sel=m[1].trim(); if(!sel) continue;
            if(/^@(media|supports|layer|container)/i.test(sel)){
              try{
                var idx=rootList.insertRule(sel+'{}', rootList.cssRules.length);
                var grp=rootList.cssRules[idx];
                if(grp && grp.cssRules){
                  var re2=/[^{}]+\{([^{}]*)\}/g, m2, inner=m[2];
                  while((m2=inner.match(/([^{}]+)\{([^{}]*)\}/))){
                    try{ grp.insertRule(m2[1].trim()+'{'+m2[2]+'}', grp.cssRules.length); }catch(e){}
                    inner=inner.slice(m2.index+m2[0].length);
                  }
                }
              }catch(e){}
            } else {
              try{ rootList.insertRule(sel+'{'+m[2]+'}', rootList.cssRules.length); }catch(e){}
            }
          }
        })(__sh);
      }
    }catch(e){ document.head.appendChild(css); }
  }

  /* ② 麵包屑共用表： crumbs.json（一筆 = 一個共用區塊；2026-12-19 孝瓏）
     先抓（不阻塞頁眉）→ 抓到就觸發 u4crumbs:ready，讓 ⑧ 換成共用名稱 */
  (function(){
    var CK = 'u4crumbs_v4';
    try{
      var c = sessionStorage.getItem(CK);
      if(c){ window.__u4crumbs = JSON.parse(c);
        try{ window.dispatchEvent(new Event('u4crumbs:ready')); }catch(e){}
        return; }
    }catch(e){}
    fetch(HBASE + 'crumbs.json?v=' + CV, {cache:'no-cache'})
      .then(function(r){ return r.ok ? r.json() : null; })
      .then(function(j){
        if(!j) return;
        window.__u4crumbs = j;
        try{ sessionStorage.setItem(CK, JSON.stringify(j)); }catch(e){}
        try{ window.dispatchEvent(new Event('u4crumbs:ready')); }catch(e){}
      }).catch(function(){});
  })();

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
          document.documentElement.style.overflow = hdr.classList.contains('nav-open') ? 'hidden' : '';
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


      /* ⑧ 共用麵包屑（2026-12-11 孝瓏：圖書館音樂研究所與語言學習區都用同一條）
         來源：① body/html 的 data-crumb="首頁>語言學習區"（語言學習區等外部單元）
               ② 頁面原本的 .crumb（各音樂圖書館內頁，當資料來源）
         輸出：全站只有一個 .u4crumb，插在 #u4h 之後、對齊頁面左緣（不吃左欄判斷） */
      (function(){
        var dc = (document.body && document.body.getAttribute('data-crumb')) ||
                 (document.documentElement && document.documentElement.getAttribute('data-crumb'));
        var old = document.querySelector('.crumb');
        if(!dc && !old) return;
        var HOME = HBASE;
        var INST = HBASE + 'music/';
        var LIB  = INST + 'library/';
        var out = [];
        function splitTxt(t){
          (t||'').split(/[>›／]/).forEach(function(x){
            x = x.replace(/^[\s>›·／/]+|[\s>›·／/]+$/g,'');
            if(x) out.push({text:x});
          });
        }
        if(dc){
          splitTxt(dc);
        }else{
          var tmp = document.createElement('div');
          tmp.innerHTML = old.innerHTML;
          Array.prototype.forEach.call(tmp.childNodes, function(n){
            if(n.nodeType===1 && n.tagName==='A') out.push({href:n.getAttribute('href')||'', text:(n.textContent||'').trim()});
            else if(n.nodeType===1 && n.tagName==='SPAN') out.push({text:(n.textContent||'').trim()});
            else if(n.nodeType===3) splitTxt(n.textContent);
          });
        }
        out = out.filter(function(x){ return x.text; });
        if(!out.length) return;

        /* 2026-12-19 孝瓏：麵包屑「同樣的區塊共用」
           → 上方的文字先用頁面自己的 .crumb，但等一下會用 crumbs.json（共用表，一筆 = 一個區塊）
             把每一段的文字換成共用名稱（改一處全站一起變）。 */

        /* 補前綴：音樂圖書館單元一律 首頁 > 圖書館音樂研究所 [> 音樂圖書館] */
        var pp = decodeURIComponent(location.pathname);
        var isLib = pp.indexOf('/library/') >= 0 || pp.indexOf('/使用公司/') >= 0 || pp.indexOf('/music/company') >= 0 || pp.indexOf('/Knowledge-platform.com/') >= 0;
        if(isLib){
          /* 2026-12-19 深夜孝瓏：「麵包屑共用的話應該在同個位置」
             公司頁多數從「使用公司」起頭，少數頁面（YOYOMAN-Theater 集數頁等）crumb 少了這段
             → 以後端目錄鏈為準：凡鏈上有 music/company → 一律補上「使用公司」這段 */
          var _comp = (pp.indexOf('/music/company') >= 0) ? {href: HBASE + 'music/company/', text:'使用公司'} : null;
          var body = out.filter(function(x){ return x.text!=='首頁' && x.text!=='圖書館音樂研究所' && x.text!=='音樂圖書館' && x.text!=='使用公司'; });
          if(_comp) body.unshift(_comp);
          if(pp.indexOf('/library/') >= 0 && !/\/music\/?$/.test(pp)){
            body = body.filter(function(x){ return x.text!=='音樂圖書館'; });
            body.unshift({href:LIB, text:'音樂圖書館'});
          }
          out = [{href:HOME, text:'首頁'}, {href:INST, text:'圖書館音樂研究所'}].concat(body);
        }else if(!/\/首頁\//.test(pp) && !/\/(music-library|multi-language)\/?(index\.html)?$/.test(pp)){
          var out2 = out.filter(function(x){ return x.text!=='首頁'; });
          if(out2.length) out = [{href:HOME, text:'首頁'}].concat(out2);
        }
        if(!out.length) return;
        out[out.length-1].cur = true;

        /* 2026-12-19 孝瓏：麵包屑共用表（crumbs.json）
           每一段如果對到某個站目錄 → 名稱改用共用表那一份；連結也改成該目錄的絕對路徑。
           （重整／改名稱：只改 crumbs.json → 全站同區塊一起變） */
        var _absDir = function(href){
          try{
            var u = new URL(href, location.href);
            var p = decodeURIComponent(u.pathname).replace(/^\/+|\/+$/g,'');
            if(p.indexOf('Knowledge-platform.com/')===0) p = p.slice('Knowledge-platform.com/'.length);
            return p;
          }catch(e){ return ''; }
        };
        var _hereDir = decodeURIComponent(location.pathname).replace(/\/index\.html$/,'').replace(/\/+$/,'').replace(/^\/+/,'');
        if(_hereDir.indexOf('Knowledge-platform.com/')===0) _hereDir = _hereDir.slice('Knowledge-platform.com/'.length);
        /* 目錄對位（2026-12-19）：用「頁面目錄鏈的尾端」對位，不用 href
           （有些頁面 crumb 的相對 href 層數寫錯 → 依 href 會對到錯區塊） */
        var _chain = _hereDir ? _hereDir.split('/') : [];
        var _dirMap = {};
        /* 前綴（首頁 / 圖書館音樂研究所 / 音樂圖書館）不是目錄 → 先算 body 的起點 */
        var _body0 = 0;
        for(var _bi=0; _bi<out.length; _bi++){
          var _t = out[_bi].text;
          if(_t==='首頁' || _t==='圖書館音樂研究所' || _t==='音樂圖書館' || _t==='使用公司') { _body0 = _bi+1; continue; }
          break;
        }
        var _bn = out.length - _body0;
        for(var _pi=0; _pi<_body0 && _pi<out.length; _pi++){
          var _pd = out[_pi].href ? _absDir(out[_pi].href) : '';
          if(_pd) _dirMap[_pi] = _pd;      /* 前綴段（首頁/圖書館音樂研究所/音樂圖書館）用它的連結對目錄 */
        }
        /* 2026-12-19 22:5x 孝瓏：「YOYOMAN小劇場作品頁麵包屑跟別頁不同」
           集數頁（S1/EP01…）頁面 crumb 少了「使用公司」那段 → 尾端對位會整串左移一格、名稱套錯。
           修法：把補段留到「套 crumbs.json」時一起做（那時目錄名都有了），補完再重算對位。 */
        function relayout(){
          /* ⚠️ 2026-12-19 深夜（孝瓏：麵包屑變 首頁 > 圖書館音樂研究所 > 使用公司 > 圖書館音樂研究所 > 使用公司 > …）
             前三版「補段湊目錄鏈 + 尾端對齊」一直踩坑（重複前綴／YOYOTV 重複／偏移一格）。
             這版改「以目錄鏈為骨架」：① 頁面每段先用 href 找它在目錄鏈的位置（對不到才用名字）
             ② 目錄鏈上有名字、頁面缺的格 → 補在該位置（沒名字不補）③ 每段的目錄 = 它對到那一格
             → 直接換 crumbs 名（不再尾端對齊，避免偏移） */
          var cmap = window.__u4crumbs || null;
          for(var k0 in _dirMap) delete _dirMap[k0];
          if(!_chain.length || out.length <= _body0){
            for(var i0=_body0; i0<out.length; i0++){
              var kk0 = _chain.length - (out.length - i0);
              if(kk0 >= 0 && kk0 < _chain.length) _dirMap[i0] = _chain.slice(0, kk0+1).join('/');
            }
            return;
          }
          /* 0) 前綴段（首頁 / 圖書館音樂研究所 / 使用公司）已畫 → 目錄鏈對應格視為已佔用 */
          var used = {};
          for(var p0=1; p0<_body0; p0++){
            var pd = out[p0].href ? _absDir(out[p0].href) : '';
            for(var pc=0; pc<_chain.length; pc++){
              if(pd && _chain.slice(0,pc+1).join('/') === pd){ used[pc] = true; break; }
            }
          }
          /* 1) 頁面 body 每段找它在目錄鏈的位置 */
          var posOf = {};
          for(var i=_body0; i<out.length; i++){
            var it = out[i], idx = -1;
            var d = it.href ? _absDir(it.href) : '';
            if(d){
              for(var c=0; c<_chain.length; c++){
                if(_chain.slice(0,c+1).join('/') === d){ idx = c; break; }
              }
            }
            if(idx < 0 && cmap){
              for(var c2=0; c2<_chain.length; c2++){
                if(used[c2]) continue;
                if(cmap[_chain.slice(0,c2+1).join('/')] === it.text){ idx = c2; break; }
              }
            }
            posOf[i] = (idx >= 0) ? idx : null;
            if(idx >= 0) used[idx] = true;
          }
          /* 2) 補段＋建 body 新陣列（附帶每段目錄） */
          var body = [], dirs = [];
          var nextC = 0;
          for(var bi=_body0; bi<out.length; bi++){
            var tgt = posOf[bi];
            if(tgt !== null && tgt !== undefined){
              for(var c3=nextC; c3<tgt; c3++){
                if(used[c3]) continue;
                var cd3 = _chain.slice(0,c3+1).join('/');
                var nm3 = cmap ? (cmap[cd3]||'') : '';
                if(!nm3) continue;
                body.push({href: HBASE + cd3 + '/', text: nm3});
                dirs.push(cd3);
                used[c3] = true;
              }
              nextC = Math.max(nextC, tgt+1);
              body.push(out[bi]);
              dirs.push(_chain.slice(0,tgt+1).join('/'));
            }else{
              body.push(out[bi]);
              dirs.push('');            /* 對不到目錄（如 EP07 無 crumbs 名）→ 留空 */
            }
          }
          if(body.length) out = out.slice(0, _body0).concat(body);
          /* 3) 目錄對位（依 dirs；空的話就 null） */
          for(var q=_body0; q<out.length; q++){
            var dd = dirs[q-_body0];
            if(dd) _dirMap[q] = dd;
          }
        }
        relayout();
        var shareMap = null;
        try{
          if(window.__u4crumbs) shareMap = window.__u4crumbs;
        }catch(e){}
        var nav = document.createElement('nav');
        nav.className = 'u4crumb';
        nav.setAttribute('aria-label','麵包屑導航');
        function paint(){
          var h = '';
          out.forEach(function(it,i){
            if(i) h += '<span class="sep">&gt;</span>';
            var lbl = it.text.replace(/</g,'&lt;');
            if(it.cur) h += '<span class="cur" aria-current="page">'+lbl+'</span>';
            else if(it.href) h += '<a href="'+it.href+'">'+lbl+'</a>';
            else h += '<span>'+lbl+'</span>';
          });
          nav.innerHTML = h;
        }

        function applyCrumbs(map){
          if(!map) return false;
          var ch = false;
          /* 2026-12-19 22:5x 修 race：relayout 補段（out 變長）也要重畫，
             否則 crumbs 晚到（sessionStorage 快取／網路慢）時補的那段（例 YOYOMAN小劇場 第1季）不會出現；
             applyCrumbs 只比對文字有變才 paint → ch 恆 false → 少一段。 */
          var _olen = out.length;
          if(out.length - _body0 !== _chain.length) relayout();
          if(out.length !== _olen) ch = true;
          out.forEach(function(it,i){
            var d = _dirMap[i];
            if(!d || !Object.prototype.hasOwnProperty.call(map, d)) return;
            if(it.text !== map[d]){ it.text = map[d]; ch = true; }
            if(!it.cur) it.href = HBASE + d + '/';
          });
          /* 2026-12-19 23:2x 孝瓏「首頁>圖書館音樂研究所>使用公司>YOYOTV>YOYOMAN小劇場>第2季>第01集，網址才用簡寫」
             → 目錄簡寫（S2／EP01）只放 href；顯示文字一律換成全名（第N季／第NN集）。
             頁面 crumb 的 EP 段常是「EP01 標題」或只剩標題 → 這裡補回「第NN集」+ 標題。 */
          var _epTxt = function(txt){
            var m1 = /^EP\s*0*(\d+)\s*(.*)$/i.exec(txt);
            if(m1) return '第' + ('0' + m1[1]).slice(-2) + '集' + (m1[2] ? ' ' + m1[2] : '');
            var m2 = /^第\s*0*(\d+)\s*集\s*(.*)$/.exec(txt);
            if(m2) return '第' + ('0' + m2[1]).slice(-2) + '集' + (m2[2] ? ' ' + m2[2] : '');
            return txt;
          };
          out.forEach(function(it,i){
            if(i < _body0) return;
            var d = _dirMap[i] || '';
            if(!d && i === out.length - 1){
              /* 頁面 crumb 少了季層／EP 段對不到目錄（最後一段是頁名）→ 用頁面目錄鏈補正 */
              for(var lc = _chain.length - 1; lc >= 0; lc--){
                if(/\/EP\d+$/.test(_chain[lc])){ d = _chain[lc]; break; }
              }
            }
            if(/\/EP\d+$/.test(d)){
              var nt = _epTxt(it.text);
              if(nt !== it.text){ it.text = nt; ch = true; }
              if(!it.cur && !it.href) it.href = HBASE + d + '/';
            }
          });
          return ch;
        }
        if(shareMap){ applyCrumbs(shareMap); }
        else{
          window.addEventListener('u4crumbs:ready', function(){
            try{ if(applyCrumbs(window.__u4crumbs)) paint(); }catch(e){}
          });
        }

        /* ⚠️ 2026-12-19 21:5x 修 race：
           這一段在拿到 header 後才跑，但 crumbs.json（shareMap）有可能還沒回來 → 上面 applyCrumbs→paint
           會用到尚未建立的 nav → TypeError 被 .catch() 吞掉 → 整塊 ⑧ 沒跑、麵包屑留在頁面原位
           （也就是孝瓏看到的「YOYOMAN 小劇場作品頁麵包屑位置跟別頁不同」）。
           修法：paint 前先確保 nav 已建立（把建立 nav 的工作拉到此處之前），並把事件綁在建立之後。 */

        if(!document.getElementById('u4crumb-css')){
          var st = document.createElement('style');
          st.id = 'u4crumb-css';
          st.textContent = [
            '.u4crumb{font-size:13.5px;line-height:1.5;color:#1a7f37;display:flex;flex-wrap:wrap;align-items:center;justify-content:flex-start;text-align:left;gap:0 6px;white-space:nowrap;box-sizing:border-box;max-width:100%}',
            '.u4crumb a{color:#1a7f37;text-decoration:none;cursor:pointer}',
            '.u4crumb a:hover{color:#15803d;text-decoration:underline}',
            '.u4crumb .sep{color:#9aa5b1;margin:0 2px}',
            '.u4crumb .cur{color:#5c6675}',
            /* 2026-12-11 15:19 孝瓏：「麵包屑也不要加白條了」→ 白底與陰影全部取消，麵包屑融進頁面背景 */
            '.u4crumbbar{width:auto !important;max-width:none !important;margin:0 !important;padding:9px 20px 9px !important;box-sizing:border-box;display:block;float:none !important;position:relative !important;top:auto !important;left:0 !important;right:0 !important;transform:none !important;z-index:59 !important;background:transparent !important;background-color:transparent !important;box-shadow:none !important}',
            '.u4crumbbar .u4crumb{background:transparent !important;margin:0 !important}',
            '[data-u4bar]+*{scroll-margin-top:0}',
            '@media(max-width:860px){.u4crumbbar{padding:8px 16px !important;max-width:none !important;width:auto !important;margin:0 !important}.u4crumb{white-space:normal}}'
          ].join('\n');
          document.head.appendChild(st);
        }

        paint();
        var bar = document.createElement('div');
        bar.className = 'u4crumbbar';
        bar.setAttribute('data-u4bar','1');
        bar.appendChild(nav);

        /* 移除各頁原本的 .crumb（含舊版留下的） */
        Array.prototype.forEach.call(document.querySelectorAll('.crumb, .u4crumb'), function(n){ if(n!==nav) n.parentNode && n.parentNode.removeChild(n); });

        var hdr = document.getElementById('u4h');
        if(hdr && hdr.parentNode) hdr.parentNode.insertBefore(bar, hdr.nextSibling);
        else document.body.insertBefore(bar, document.body.firstChild);
        /* 每個子單元都獨立寫死頁眉＋麵包屑留白（120px），但字體/載入時序不同會浮動
           → 用實測結果校正：以「文件座標」算出頁眉底緣＋麵包屑高度，強制 main 第一行元素從那裡開始
           這樣圖書館音樂研究所與音樂圖書館的麵包屑 y 座標必定一致 */
        function syncPad(){
          try{
            var hb = document.getElementById('u4h');
            /* 外部單元（語言學習區／最早的起源…）沒有 <main>，內容直接在 .wrap → 以 .wrap 為對象 */
            var m = document.querySelector('main.wrap') || document.querySelector('main');
            if(!m){
              /* 外部單元（語言學習區…）：頁眉裡面也有一組 .wrap（head-row）→ 必須排除 #u4h 內的
                 真正的內容容器 = body 底下、且不在 #u4h 內的那個 .wrap */
              var cands = document.querySelectorAll('body > .wrap, body > div.wrap');
              for(var ci=0; ci<cands.length; ci++){
                var c0 = cands[ci];
                if(c0 === bar) continue;
                if(hb && hb.contains(c0)) continue;
                m = c0; break;
              }
              /* .wrap 在麵包屑上方（頁面開頭）→ 改成對「麵包屑後面那個元素」補留白 */
              if(m && m.getBoundingClientRect().top < bar.getBoundingClientRect().bottom - 40){
                var nx = bar.nextElementSibling;
                while(nx && nx.nodeType!==1) nx = nx.nextElementSibling;
                if(nx) m = nx;
              }
            }
            if(!hb || !m) return;
            /* 2026-12-11 14:38 孝瓏：「麵包屑還是不要凍結好了」→ 麵包屑取消 fixed，跟著內容捲
               留白改成：麵包屑底緣＋10（頁眉仍 fixed，body padding-top 已由 ⑤ 處理） */
            var needTop = bar.getBoundingClientRect().bottom + 10;
            var mr = m.getBoundingClientRect();
            var cur = parseFloat(window.getComputedStyle(m).paddingTop) || 0;
            var diff = needTop - (mr.top + cur);
            if(diff > 0.5){
              m.style.setProperty('padding-top', (cur + Math.ceil(diff)) + 'px', 'important');
              /* 直接掛在 body 的 .wrap 往下推時，body 留白會一起疊上去 → 扣掉等量，避免被推太遠 */
              if(m.parentNode === document.body){
                var bp = parseFloat(window.getComputedStyle(document.body).paddingTop) || 0;
                document.body.style.setProperty('padding-top', Math.max(0, bp - Math.ceil(diff)) + 'px', 'important');
              }
            }
          }catch(e){}
        }
        syncPad();
        [120,500,1200].forEach(function(t){ setTimeout(syncPad, t); });
        if(document.fonts && document.fonts.ready) document.fonts.ready.then(syncPad);
      })();

      /* ⑦ 通知 app.js／其他腳本：頁眉已經畫好了 */
      try{ document.dispatchEvent(new CustomEvent('u4h:ready')); }catch(e){}
    })
    .catch(function(){});
})();

/* ================= 2026-12-26 v20261226c 手機版漢堡選單改版（孝瓏：參考 LIS 全螢幕選單）
   全白滿版；頂部列（站名在左、✕ 關閉鈕在右）；選單項目大字＋底線分隔；已登入時底部顯示 姓名/Email/個人資料/登出 */
(function(){
  var HV2 = '20261226c';
  function css2(){
    var s2=document.createElement('style'); s2.id='u4h-menu2';
    s2.textContent = ''
    + '@media(max-width:860px){'
    + '#u4h .site-head .navtoggle{font-size:0 !important;width:38px !important;height:38px !important;position:relative !important;padding:0 !important;margin-left:auto !important;order:2 !important}'
    + '#u4h .site-head .navtoggle::before{content:"";position:absolute;left:9px;top:9px;width:20px;height:20px;background:'
    +   'linear-gradient(#111,#111) 0 3px/20px 2px no-repeat,'
    +   'linear-gradient(#111,#111) 0 9px/20px 2px no-repeat,'
    +   'linear-gradient(#111,#111) 0 15px/20px 2px no-repeat}'
    + '#u4h .site-head.nav-open:not(#u4hx) .navtoggle::before{left:8px;top:18px;width:24px;height:2px;background:#0f766e !important;transform:rotate(45deg)}'
    + '#u4h .site-head.nav-open:not(#u4hx) .navtoggle::after{content:"";position:absolute;left:8px;top:18px;width:24px;height:2px;background:#0f766e;transform:rotate(-45deg)}'
    + '#u4h .site-head.nav-open:not(#u4hx){position:fixed !important;top:0 !important;left:0 !important;right:0 !important;bottom:0 !important;height:100vh !important;overflow-y:auto !important;background:#fff !important;z-index:99999 !important;padding:0 !important}'
    + '#u4h .site-head.nav-open:not(#u4hx)>.wrap{width:100% !important;max-width:none !important;padding:18px 20px 40px !important;margin:0 !important;box-sizing:border-box !important}'
    + '#u4h .site-head.nav-open:not(#u4hx) .head-row{flex-wrap:wrap !important;flex-direction:column !important;align-items:stretch !important;gap:0 !important}'
    + '#u4h .site-head.nav-open:not(#u4hx) .head-row>div{display:flex !important;flex-direction:row !important;width:100% !important;max-width:100% !important;flex:0 0 auto !important;justify-content:space-between !important;align-items:center !important}'
    + '#u4h .site-head.nav-open:not(#u4hx) .site-name{font-size:20px !important;font-weight:800 !important;line-height:1.35 !important;margin:0 !important;white-space:normal !important}'
    + '#u4h .site-head.nav-open:not(#u4hx) .topnav{display:flex !important;order:9 !important;flex-wrap:wrap !important;flex-direction:column !important;align-items:stretch !important;width:100% !important;max-width:100% !important;flex:0 0 auto !important;margin:20px 0 0 !important;padding:0 !important;gap:0 !important;border:0 !important;background:transparent !important}'
    + '#u4h .site-head.nav-open:not(#u4hx) .topnav .navbtn,#u4h .site-head.nav-open:not(#u4hx) .topnav .brandgrp{display:flex !important;align-items:center !important;justify-content:flex-start !important;width:100% !important;box-sizing:border-box !important;padding:20px 2px !important;margin:0 !important;font-size:18px !important;font-weight:500 !important;color:#111 !important;background:transparent !important;border:0 !important;border-bottom:1px solid #eaeaea !important;border-radius:0 !important;text-align:left !important;box-shadow:none !important;line-height:1.3 !important}'
    /* 2026-12-26 21:1x【孝瓏手機選單】「圖書館音樂研究所」整列高的跟別的不同（42px vs 64px 其餘列）
       → 真因 .brandgrp 是 flex，內含 brandmenu（display:none 但 flex 項目沒有高度 0 → 撐壞高度計算）
       及 .brand 舊規則 display:inline !important（flex 子項的 inline；盒高跟其它列不一致）。
       修：.brandgrp 改 flex-wrap:nowrap（去掉 v20261226c 的 wrap）；.brand 用 display:block（flex 子項）；
       .brandmenu 也放 flex 0 0 auto（開時才佔位）→ 對照其它 navbtn 同一 padding/border 高度。 */
    + '#u4h .site-head.nav-open:not(#u4hx) .topnav .brandgrp .brand{display:block !important;font-size:18px !important;font-weight:500 !important;color:#111 !important;padding:0 !important;margin:0 !important;line-height:1.3 !important;height:auto !important;min-height:0 !important;max-height:none !important}'
    + '#u4h .site-head.nav-open:not(#u4hx) .topnav .brandgrp .brandmore{color:#111 !important;font-size:16px !important;margin:0 0 0 10px !important;background:transparent !important;border:0 !important;padding:0 !important;line-height:1.3 !important;display:inline-flex !important;align-items:center !important;flex:0 0 auto !important}'
    + '#u4h .site-head.nav-open:not(#u4hx) .topnav .brandgrp{flex-wrap:nowrap !important;align-items:center !important;justify-content:flex-start !important;height:auto !important;min-height:0 !important}'
        /* 2026-12-26 21:3x【孝瓏手機選單展開】子選單（音樂圖書館／使用公司）跑到右半邊、跟父項不同行
       → brandgrp 改 nowrap 後 flex 0 0 100% 的 brandmenu 被擠在同一行右側
       修：展開時 brandgrp 允許換行（wrap），brandmenu 換行到下面獨占一行、左對齊不縮排 */
    + '#u4h .site-head.nav-open:not(#u4hx) .topnav .brandgrp:has(.brandmenu:not([hidden])){flex-wrap:wrap !important}'
    + '#u4h .site-head.nav-open:not(#u4hx) .topnav .brandgrp .brandmenu{position:static !important;display:none !important;width:100% !important;flex:0 0 100% !important;margin:0 !important;padding:0 !important;border:0 !important;box-shadow:none !important;background:transparent !important;text-align:left !important}'
    + '#u4h .site-head.nav-open:not(#u4hx) .topnav .brandgrp .brandmenu:not([hidden]){display:block !important}'
    + '#u4h .site-head.nav-open:not(#u4hx) .topnav .brandgrp .brandmenu a{padding:16px 14px !important;font-size:16px !important;color:#333 !important;border-bottom:1px solid #f1f1f1 !important}'
    + '#u4h .site-head.nav-open:not(#u4hx) .topnav.navgrp{width:100% !important;max-width:100% !important;flex:0 0 auto !important;margin:0 !important;padding-top:0 !important;flex-direction:column !important;align-items:stretch !important;border-top:0 !important}'
    + '#u4h .site-head.nav-open:not(#u4hx) .navsep{display:none !important}'
    /* 2026-12-26 21:2x【孝瓏手機選單】語言學習區/最早的起源/自然大探索 三列只有 42px，圖書館列與登入/註冊 64px
       → 舊規則 .site-head .head-row > nav.topnav:not(.navgrp) .navbtn{height:42px !important} 壓過 nav-open 的 padding
       修：nav-open 時全部 navbtn 一律 height:auto（由 padding 20px+文字決定＝與登入/註冊一致 64px） */
    + '#u4h .site-head.nav-open:not(#u4hx) .topnav .navbtn,#u4h .site-head.nav-open:not(#u4hx) .topnav .brandgrp{height:auto !important;min-height:0 !important;max-height:none !important}'
    + '#u4h .site-head.nav-open:not(#u4hx) .topnav .navbtn:hover,#u4h .site-head.nav-open:not(#u4hx) .topnav .navbtn:active{color:#0f766e !important;font-weight:500 !important}'
    /* 底部帳號區：已登入才顯示（用 .nav-open .authchip） */
    + '#u4h .site-head.nav-open:not(#u4hx) .authchip{width:100% !important;display:block !important;margin:0 !important;padding:0 !important;border-top:1px solid #e5e5e5 !important;border-bottom:0 !important}'
    + '#u4h .site-head.nav-open:not(#u4hx) .authchip .userbtn{display:none !important}'
    + '#u4h .site-head.nav-open:not(#u4hx) .authchip .usermenu{display:block !important;position:static !important;width:100% !important;border:0 !important;border-radius:0 !important;box-shadow:none !important;background:transparent !important;padding:0 !important;margin:0 !important}'
    + '#u4h .site-head.nav-open:not(#u4hx) .authchip .usermenu .u4m-name{display:block !important;font-size:17px !important;font-weight:700 !important;color:#111 !important;padding:20px 2px 4px !important}'
    + '#u4h .site-head.nav-open:not(#u4hx) .authchip .usermenu .u4m-mail{display:block !important;font-size:15px !important;color:#757575 !important;padding:0 2px 6px !important}'
    + '#u4h .site-head.nav-open:not(#u4hx) .authchip .usermenu a{padding:18px 2px !important;font-size:17px !important;font-weight:400 !important;color:#111 !important;border-bottom:1px solid #f1f1f1 !important}'
    + '}';
    document.head.appendChild(s2);
  }
  try{ css2(); }catch(e){}
  /* 已登入 → 底部使用者區補 姓名 / Email 兩行（Usermenu 由 header-loader 原邏輯產生） */
  function fillUser(){
    var hdr=document.getElementById('u4h') && document.getElementById('u4h').querySelector('header');
    if(!hdr) return;
    var chip=hdr.querySelector('.authchip.user'); if(!chip) return;
    var menu=chip.querySelector('.usermenu'); if(!menu) return;
    if(menu.querySelector('.u4m-name')) return;
    var nm=(chip.querySelector('.uname')||{textContent:''}).textContent||'';
    var mail='';
    try{ for(var i=0;i<localStorage.length;i++){ var k=localStorage.key(i)||''; if(k.indexOf('sb-')===0){ var o=JSON.parse(localStorage.getItem(k)||'null'); var u=o&&(o.user||(o.currentSession&&o.currentSession.user)); if(u&&u.email){ mail=u.email; break; } } } }catch(e){}
    var d1=document.createElement('span'); d1.className='u4m-name'; d1.textContent=nm;
    var d2=document.createElement('span'); d2.className='u4m-mail'; d2.textContent=mail;
    menu.insertBefore(d2, menu.firstChild);
    menu.insertBefore(d1, menu.firstChild);
  }
  [400,1500,3000].forEach(function(t){ setTimeout(fillUser,t); });

  /* ── 2027-01-01 22:07 孝瓏：品牌／專輯卡片標題一行，過長時游標移上去走馬燈 ──
     把 .albumlist.cards .rn 的內容包成一層 <span class="rnm">，配合 style.css 的
     container query 動畫（translateX(min(0px, 100cqw - 100%))）左右移動看完整。
     JS 只負責包一層，距離交給 CSS → 沒有量測時機問題。 */
  function initCardMarquee(){
    try{
      var list=document.querySelectorAll('.albumlist.cards .rn');
      for(var i=0;i<list.length;i++){
        var rn=list[i];
        if(!rn.getAttribute('data-mq') && !rn.querySelector('.rnm')){
          var sp=document.createElement('span'); sp.className='rnm';
          while(rn.firstChild) sp.appendChild(rn.firstChild);
          rn.appendChild(sp);
          rn.setAttribute('data-mq','1');
        }
      }
      cardMarqueeSpeed();
    }catch(e){}
  }
  /* 2027-01-01 22:20 孝瓏：「文字左右移動的速度太慢了」→ 依超出量給時間（約 60px/秒，
     最少 0.6 秒），寫進 --mqdur 讓 CSS 動畫用 */
  function cardMarqueeSpeed(){
    try{
      var list=document.querySelectorAll('.albumlist.cards .rn');
      for(var i=0;i<list.length;i++){
        var rn=list[i], sp=rn.querySelector('.rnm');
        if(!sp) continue;
        var over=sp.scrollWidth - rn.clientWidth;
        if(over>2){
          var sec=Math.max(0.03, over/70);
          rn.style.setProperty('--mqdur', sec.toFixed(2)+'s');
        } else {
          rn.style.removeProperty('--mqdur');
        }
      }
    }catch(e){}
  }
  window.addEventListener('resize', function(){ try{ cardMarqueeSpeed(); }catch(e){} });

  /* 2027-01-01 22:41 孝瓏：「應該要走到尾停頓一下，再繼續，走到頭停頓一下，再繼續，這樣循環」
     → 游標停在卡片上時：走到尾 → 停 0.7s → 走回頭 → 停 0.7s → 再走（無限循環）
     用 Web Animations API 才能依「超出量」算早停頓比例（純 CSS keyframes 沒辦法） */
  var MQ = (function(){
    var anims = (typeof WeakMap === 'function') ? new WeakMap() : null;
    function stop(row){
      try{ var a = anims && anims.get(row); if(a){ a.cancel(); anims.delete(row); } }catch(e){}
    }
    function start(row){
      try{
        var rn = row.querySelector('.albumlist.cards .rn') || row.querySelector('.rn');
        var sp = rn && rn.querySelector('.rnm');
        if(!sp) return;
        var over = sp.scrollWidth - rn.clientWidth;
        if(over <= 2) return;
        stop(row);
        var travel = Math.max(0.03, over / 70);  /* 固定 70px/秒：距離越長就走越久（2027-01-01 22:53 孝瓏：速度要一樣，不要固定時間） */
        var hold = 0.7;                          /* 兩端各停 0.7 秒 */
        var total = travel * 2 + hold * 2;
        var p1 = hold / total;
        var p2 = (hold + travel) / total;
        var p3 = (hold + travel + hold) / total;
        var frames = [
          {transform: 'translateX(0)', offset: 0},
          {transform: 'translateX(0)', offset: p1},
          {transform: 'translateX(-' + over + 'px)', offset: p2},
          {transform: 'translateX(-' + over + 'px)', offset: p3},
          {transform: 'translateX(0)', offset: 1}
        ];
        var a = sp.animate(frames, {duration: total * 1000, iterations: Infinity, easing: 'linear'});
        if(anims) anims.set(row, a);
      }catch(e){}
    }
    document.addEventListener('mouseover', function(ev){
      var t = ev.target;
      var row = t && t.closest ? t.closest('.albumlist.cards a.row') : null;
      if(row) start(row);
    });
    document.addEventListener('mouseout', function(ev){
      var t = ev.target;
      var row = t && t.closest ? t.closest('.albumlist.cards a.row') : null;
      if(!row) return;
      var to = ev.relatedTarget;
      if(to && row.contains(to)) return;
      stop(row);
    });
    return {stop: stop, start: start};
  })();
  if(document.readyState==='loading'){ document.addEventListener('DOMContentLoaded', initCardMarquee); }
  else { initCardMarquee(); }
})();
