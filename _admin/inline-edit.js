/* ===== 站上就地編輯 v3｜2026-12-01（Word 風格工具列版） =====
   孝瓏：「右邊不要有網址、刪這行的按鈕，上面應該要有個工作列有各種工具，像 word」
   → v3 改法：
     ① 頁面上只剩「文字本身」可編輯；不再有每行的「🔗 網址」「刪這行」按鈕
     ② 上方一條 Word 風格工具列：連結 / 取消連結 / 刪除這行 / 新增一行 /
        用這行找曲目 / 復原 / 重做 / 說明 | 取消 / ✅ 完成（存檔＋推上線一次做完）
        工具列會依游標所在位置（曲名、作者、某一行使用作品）自動啟用對應按鈕
     ③ 連結改用「選取文字 → 工具列『🔗 連結』→ 小視窗貼網址」
   存檔：只把「改動的元素」送回自己電腦上的編輯器（127.0.0.1:8899），其他 HTML 一個字都不動。
   安全：後端 safe_page() 限定在music底下的 index.html；只有本機才有寫入權。
*/
(function () {
  /* ===== 2026-12-06 v56 孝瓏：「完成發生錯誤」（畫面顯示 405 Not Allowed）=====
     ⛔ 舊版 LOCAL_BASE = 目前網址 → 在 greensquare5168-debug.github.io 按「完成」時，
        把存檔 POST 到 GitHub Pages（靜態站不支援 POST）→ 405 Not Allowed，改的東西存不進去。
     ✅ 存檔一律送到「使用者自己電腦上的本機編輯器 127.0.0.1:8899」，
        由它寫回本機檔案再 push（只有那台機器有寫入權；線上網站永遠不負責寫入）。 */
  /* v61：空行的填充內容＝零寬字 + 一整排 NBSP（純文字，拖曳時整行都可選）
     v66（2026-12-06 孝瓏：「空行處只有一小塊」）：預設填充縮到只有一小塊；
     需要「拖曳整行都能選到」時，才由 JS 把「游標停靠的空行」換成整排填充（caretBlank）。 */
  var BLANKFILL = '\u200b\u00a0';
  var BLANKFILL_FULL = BLANKFILL;   /* v66 第二版：不再需要整排填充（改用 padding 撐選取範圍） */

  var LOCAL_PORT = 8899;
  var LOCAL_BASE = (function () {
    var h = location.hostname;
    /* 已經在本機編輯器上開頁 → 就用目前 origin */
    if (location.port === String(LOCAL_PORT) || h === '127.0.0.1' || h === 'localhost') {
      return location.protocol + '//' + location.host;
    }
    /* 線上（github.io）或 file:// → 一律指回本機編輯器 */
    return 'http://127.0.0.1:' + LOCAL_PORT;
  })();
  var V = '20261209bb';   /* v85：去掉最左鉛筆圖示＋編輯中鎖捲動（工具列不再亂跑） */

  function LOCAL() {
    try {
      var q = new URLSearchParams(location.search);
      if (q.get('local') === '1') { try { sessionStorage.setItem('u4ie_local', '1'); } catch (e) {} return true; }
      if (q.get('local') === '0') { try { sessionStorage.removeItem('u4ie_local'); } catch (e) {} return false; }
      return (function () { try { return sessionStorage.getItem('u4ie_local') === '1'; } catch (e) { return false; } })();
    } catch (e) { return false; }
  }
  var IS_LOCAL = LOCAL();
  var PATH = (function () { try { return decodeURIComponent(location.pathname); } catch (e) { return location.pathname; } })();

  function relPath() {
    var i = PATH.lastIndexOf('/Knowledge-platform.com/');
    if (i < 0) return '';
    var r = PATH.slice(i + 1);
    if (r === '' || r.slice(-1) === '/') r += 'index.html';
    return r;
  }
  if (!relPath()) return;                      /* 不在站內 → 不啟用 */


  /* ---------- 小工具 ---------- */
  function el(t, cls, txt) { var e = document.createElement(t); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function ce(e) { e.setAttribute('contenteditable', 'true'); e.setAttribute('spellcheck', 'false'); e.setAttribute('data-u4ie', '1'); return e; }
  /* ===== 2026-12-06 v52：空行（.blankline）一律確保可編輯、且裡面有實體字元可放游標 ===== */
  function markBlanks() {
    [].slice.call(document.querySelectorAll('.blankline')).forEach(function (d) {
      if (d.querySelector('iframe, video, .ytframe')) return;      /* 影片空行跳過 */
      if (!d.isContentEditable) { ce(d); d._u4blank = 1; }
      /* 沒有可見字元 → 補一個 nbsp，否則點下去雖然有游標卻沒有可寫入的位置 */
      var hasContent = d.textContent.replace(/[\u00a0\s]/g, '').length > 0 ||
                       d.querySelector('br,img,svg,iframe,video');
      if (!hasContent) { d.innerHTML = BLANKFILL; d._u4blankFilled = 1; }
    });
  }
  /* ===== 2026-12-06 v66 孝瓏：「無法同時選取文字和空行」＋「空行處只有一小塊」（第二次修正）=====
     ⛔ 舊版空行一律填「一整排 NBSP」→ 選取時整排反白，像一大塊（預覽只有一小塊）。
     ⛔ 第一版改成「游標所在的空行才補寬」，但用 innerHTML 換內容會讓瀏覽器的選取終點指到
        **已失效的舊文字節點**，下一次 selectionchange 就把選取退回空行外層 → 選取永遠進不了空行
        （實測：起點在上一行 ↗、終點卡在空行前，拖到哪裡都一樣）。
     ✅ 本版：① 空行文字節點**永不重建**，長度只在「短→長」時 append（appendData，選取 offset 不受影響）
              ② 只有「選取尾端或游標真的停在某個空行（含其外層容器）」才補寬，其餘一律一小塊
              ③ 絕不主動重寫 window 的 selection（讓使用者的拖曳自己做主） */
  function pointInside(blank, node, offset) {
    if (!blank || !node) return false;
    var e = (node.nodeType === 1) ? node : node.parentElement;
    if (!e) return false;
    if (!blank.contains(e) && e !== blank) return false;
    if (node === blank && offset >= blank.childNodes.length) return false;   /* 停在子節點之後＝還沒進來 */
    return true;
  }

  function fillBlank(d, full) {
    var want = full ? BLANKFILL_FULL : BLANKFILL;
    if (!d) return;
    var t = d.firstChild;
    if (t && t.nodeType === 3 && d.childNodes.length === 1) {
      var cur = t.nodeValue || '\u200b\u00a0';
      if (want.length > cur.length) t.appendData(want.slice(cur.length));
      return;                       /* 不重建節點：長度只增不減，選取 offset 永遠有效 */
    }
    d.textContent = want;           /* 非純文字結構（有 <br> 等）才重建 */
    d._u4blankFilled = 1;
  }

  /* ===== 2026-12-06 v66（第三版）：空行「一小塊」但整行都能拖曳選取 =====
     ⛔ 用「塞 40 個 NBSP」把空行撐寬的做法有兩個副作用：
        ① 選取時反白整排 → 看起來像一大塊（使用者要的是「跟預覽一樣一小塊」）
        ② 內容一被改寫，瀏覽器的選取終點就指到失效節點 → 拖曳選取永遠進不了空行
     ✅ 改成：空行內容保持 `\u200b\u00a0`（選取只有一小塊），
        但給「游標／選取所在的那一行」padding-left/right + 細底線，讓整行都是可拖曳、可選取的區域。 */
  function pointInside(blank, node, offset) {
    if (!blank || !node) return false;
    var e = (node.nodeType === 1) ? node : node.parentElement;
    if (!e) return false;
    if (!blank.contains(e) && e !== blank) return false;
    if (node === blank && offset >= blank.childNodes.length) return false;
    return true;
  }

  function fillBlank(d, full) { /* 保留舊介面：v66 第三版不再改內容 */
    if (!d) return;
    var want = full ? BLANKFILL_FULL : BLANKFILL;
    if (d.childNodes.length === 1 && d.firstChild.nodeType === 3) return;
    d.textContent = want;
    d._u4blankFilled = 1;
  }

  function expandTails(actRow) {
    try {
      var scope = document.querySelector('.u4ie-mode') || document;
      var lis = [].slice.call(scope.querySelectorAll('li'));
      var lastRow = lis.length ? lis[lis.length - 1] : null;
      [].slice.call(scope.querySelectorAll('span.u4ie-tail')).forEach(function (tt) {
        var row = tt.closest('li');
        var want = (row && (row === actRow || row === lastRow)) ? '\u200b\u00a0' : '\u200b';
        if ((tt.textContent || '') !== want) tt.textContent = want;
      });
    } catch (e) {}
  }

  function caretBlank() {
    var sel = window.getSelection();
    if (!sel || !sel.rangeCount) { expandTails(null); return; }
    var rng = sel.getRangeAt(0);
    var scope = document.querySelector('.u4ie-mode') || document;
    var all = [].slice.call(scope.querySelectorAll('.blankline'));
    function blankHost(n) {
      var e = n && (n.nodeType === 1 ? n : n.parentElement);
      if (!e || !e.closest) return null;
      var bl = e.closest('.blankline');
      if (bl) return bl;
      if (n === e && e.children && e.children.length === 1 && e.firstElementChild &&
          e.firstElementChild.classList && e.firstElementChild.classList.contains('blankline')) {
        return e.firstElementChild;
      }
      return null;
    }
    var keep = [];
    if (rng.collapsed) {
      var a = blankHost(rng.startContainer); if (a) keep.push(a);
    } else {
      var s2 = null;
      /* 終點停在「空行前面的位置」（.album-card / ul.entries 上，offset 指向空行索引）→ 取後面那個兄弟 */
      var en0 = (rng.endContainer.nodeType === 1) ? rng.endContainer : rng.endContainer.parentElement;
      if (en0 && rng.endContainer.nodeType === 1 && en0.children && rng.endOffset < en0.children.length) {
        var nxt = en0.children[rng.endOffset];
        if (nxt && nxt.classList && nxt.classList.contains('blankline')) s2 = nxt;
        else if (nxt && nxt.children && nxt.children.length === 1 && nxt.firstElementChild &&
                 nxt.firstElementChild.classList && nxt.firstElementChild.classList.contains('blankline')) s2 = nxt.firstElementChild;
      }
      if (!s2) s2 = blankHost(rng.endContainer);
      if (s2) keep.push(s2);
      var s1 = blankHost(rng.startContainer);
      if (s1 && keep.indexOf(s1) < 0) keep.push(s1);
    }
    all.forEach(function (d) {
      if (keep.indexOf(d) >= 0) return;
      if (d.classList.contains('u4ie-bcaret')) d.classList.remove('u4ie-bcaret');
    });
    keep.forEach(function (d) {
      if (!d || d.querySelector('iframe, video, .ytframe')) return;
      if (!d.classList.contains('u4ie-bcaret')) d.classList.add('u4ie-bcaret');
    });
    /* 行尾墊片：游標所在的「那一行」、以及「最後一行」（往下/往右拖曳的出入口）補一個 NBSP，
       其餘只留零寬字（一直放 NBSP 會讓每行行尾多一個空白） */
    var sn = rng.startContainer;
    var se = sn && (sn.nodeType === 1 ? sn : sn.parentElement);
    expandTails(se && se.closest ? se.closest('li') : null);
  }
  function ubtn(label, title, fn) {
    var b = el('button', 'u4ie-tb', label);
    b.type = 'button'; b.title = title || label;
    b.onclick = function (ev) { ev.preventDefault(); if (b.classList.contains('u4ie-off')) return; fn(b); };
    return b;
  }
  /* v59：清掉編輯用的墊片（行尾 .u4ie-tail、空行裡的零寬字 \u200b），不寫進網站內容 */
  function stripEditArtifacts(root) {
    try {
      [].slice.call(root.querySelectorAll('.u4ie-tail')).forEach(function (x) { x.remove(); });
      [].slice.call(root.querySelectorAll('.u4ie-blankfill')).forEach(function (x) { x.remove(); });
      var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null);
      var n;
      while ((n = walker.nextNode())) {
        if (n.nodeValue.indexOf('\u200b') >= 0) n.nodeValue = n.nodeValue.replace(/\u200b/g, '');
      }
      /* v61：空行整排 NBSP 填充也不寫進網站（存檔時把「全空白」的 blankline 還原成乾淨的 &nbsp;） */
      [].slice.call(root.querySelectorAll('.blankline')).forEach(function (d) {
        if (!(d.textContent || '').replace(/[\u200b\u00a0\s]/g, '')) d.innerHTML = '&nbsp;';
      });
    } catch (e) {}
    return root;
  }

  function htmlOf(e) {
    var c = stripEditArtifacts(e.cloneNode(true));
    c.querySelectorAll('.u4ie-urlpill').forEach(function (x) { x.remove(); });
    c.querySelectorAll('[contenteditable]').forEach(function (x) {
      x.removeAttribute('contenteditable'); x.removeAttribute('spellcheck'); x.removeAttribute('data-u4ie');
    });
    return c.innerHTML;
  }

  var CSS = ''
    + '/* 右下角 ✏️ */'
    + '.u4ie-btn{position:fixed;right:20px;bottom:88px;z-index:9999;display:flex;align-items:center;justify-content:center;'
    + 'width:56px;height:56px;border-radius:50%;border:0;cursor:pointer;background:linear-gradient(135deg,#7bd6a6,#37a86e);'
    + 'color:#06371f;font-size:22px;box-shadow:0 8px 24px rgba(20,60,40,.3)}'
    + '/* ===== 工具列（Word 風格） ===== */'
    + '.u4ie-bar{position:fixed;left:0;right:0;top:0;z-index:10002;background:#f6f7f9;color:#1f2733;'
    + 'border-bottom:1px solid #d8dee6;box-shadow:0 2px 10px rgba(20,40,30,.10);'
    + 'font:13px/1.35 system-ui,-apple-system,"Segoe UI","Microsoft JhengHei","Noto Sans TC",sans-serif}'
    + '.u4ie-bar .u4ie-row{display:flex;align-items:center;gap:6px;padding:7px 12px;flex-wrap:wrap}'
    + '.u4ie-bar .u4ie-row+.u4ie-row{border-top:1px solid #e4e8ee;padding-top:6px;padding-bottom:6px}'
    + '.u4ie-bar .u4ie-title{font-weight:800;font-size:13.5px;color:#0f7a4a;margin-right:4px;white-space:nowrap}'
    + '.u4ie-bar .u4ie-tip{font-size:12px;color:#5c6675;white-space:nowrap}'
    + '.u4ie-bar .u4ie-sep{width:1px;height:22px;background:#d8dee6;margin:0 4px}'
    + '.u4ie-bar .u4ie-sp{margin-left:auto;display:flex;gap:6px;align-items:center}'
    + '.u4ie-tb{font:inherit;font-size:12.5px;font-weight:600;color:#26303c;background:#fff;border:1px solid #d8dee6;'
    + 'border-radius:7px;padding:6px 10px;cursor:pointer;white-space:nowrap;line-height:1.2}'
    + '.u4ie-tb:hover{background:#eef6f1;border-color:#9ed3b6;color:#0f7a4a}'
    + '.u4ie-tb.u4ie-off{opacity:.38;cursor:not-allowed;background:#f3f4f6}'
    + '/* v62：復原／重做只顯示圖示 → 停用時淡化更明顯，避免看不出「現在不能按」 */'
    + '.u4ie-tb.u4ie-iconbtn.u4ie-off{opacity:.28;color:#9aa4b2;border-color:#e6e9ee;background:#fafbfc}'
    + '.u4ie-tb.u4ie-iconbtn:not(.u4ie-off){background:#eef6f1;border-color:#9ed3b6;color:#0f7a4a}'
    + '/* 2026-12-06 孝瓏：復原／重做只留圖示 → 做成正方形小按鈕，圖示置中 */'
    + '.u4ie-tb.u4ie-iconbtn{padding:6px 8px;min-width:32px;text-align:center;font-size:14px;line-height:1}'
    + '.u4ie-tb.u4ie-on{background:#e7f6ee;border-color:#59b98a;color:#0f7a4a}'
    + '.u4ie-bar .u4ie-save{background:#0f7a4a;color:#fff;border-color:#0f7a4a;font-size:13px;padding:7px 14px}'
    + '.u4ie-bar .u4ie-save:hover{background:#0c6b41;color:#fff}'
    + '.u4ie-bar .u4ie-push{background:#fff3c4;color:#6b4e00;border-color:#e8d47a;font-size:13px;padding:7px 14px}'
    + '.u4ie-bar .u4ie-cancel{background:#fff;color:#5c6675}'
    + '.u4ie-toast{position:fixed;left:50%;bottom:28px;transform:translate(-50%,12px);z-index:10050;'
    + 'background:#0f7a4a;color:#fff;font:600 13.5px/1.4 system-ui,-apple-system,"Microsoft JhengHei",sans-serif;'
    + 'padding:10px 16px;border-radius:10px;box-shadow:0 8px 24px rgba(20,60,40,.28);opacity:0;pointer-events:none;'
    + 'transition:opacity .2s,transform .2s}'
    + '.u4ie-toast.u4ie-toast-on{opacity:1;transform:translate(-50%,0)}'
    + '.u4ie-toast.u4ie-toast-bad{background:#b42318}'
    + '.u4ie-bar .u4ie-done{background:#eef1f5;color:#2b3a49;border-color:#cfd6e0;font-size:13px;padding:7px 14px}'
    + '.u4ie-msg{font-size:12px;padding:3px 8px;border-radius:6px;display:none;white-space:nowrap}'
    + '.u4ie-msg.ok{display:inline-block;background:#eafff4;color:#0b5f39}'
    + '.u4ie-msg.err{display:inline-block;background:#fdecea;color:#a4262c}'
    + '.u4ie-top{position:fixed;right:20px;bottom:24px;z-index:9999;width:48px;height:48px;border-radius:50%;border:0;'
    + 'background:#fff;color:#2b8a58;font-size:20px;cursor:pointer;box-shadow:0 6px 18px rgba(20,60,40,.25)}'
    + '/* 編輯區樣式 */'
    + '.u4ie-mode [contenteditable="true"]{outline:0;border-radius:4px;min-height:1.3em;cursor:text}'
    + '/* ===== 2026-12-06 v51 孝瓏：「游標靠近每行時不要出現陰影或虛線框」===== → 編輯狀態外觀要跟平常一模一樣：hover／focus／選取 一律不上底色、不畫框 */'
    + '.u4ie-mode [contenteditable="true"]:hover{background:transparent}'
    + '.u4ie-mode [contenteditable="true"]:focus{background:transparent}'
    + '.u4ie-mode [contenteditable="true"][data-u4ie-cur="1"]{background:transparent}'
    + '/* 2026-12-01 孝瓏：「編輯模式的每個文字和文字、文字和框的間距要跟平常看到的一樣」 → 完整複刻 .entries li 的 line-height:1.7 / padding:8px 2px 0，框線用負 margin 外推不擠壓內容 */'
    + '.u4ie-mode .u4ie-ubox{border:0;border-radius:0;margin:-8px -16px;background:transparent;box-sizing:border-box}'
    + '/* 2026-12-06 孝瓏：「橫線標題在編輯模式開啟後變長了，應該前後都保持不變」 ⛔ live 模式（框直接包住原始 <ul.entries>）時，-16px 左右的負外距會讓整條 ul／li 寬度 從 914px 變成 946px（多 32px）→ 片頭曲那類橫線標題的線也跟著變長。 ✅ live 框不吃負外距，寬度與預覽完全一致。 */'
    + '.u4ie-mode .u4ie-ubox:has(> ul.u4ie-live-ul){margin-left:0!important;margin-right:0!important}'
    + '.u4ie-mode .u4ie-ubox.u4ie-livebox{margin-left:0!important;margin-right:0!important}'
    + '.u4ie-mode .u4ie-live-ul{width:100%;box-sizing:border-box}'
    + '.u4ie-mode .u4ie-live-ul > li.u4ie-li-edit{margin-left:0!important;margin-right:0!important}'
    + '.u4ie-mode .u4ie-urow{padding:0}'
    + '.u4ie-mode .u4ie-ubox .u4ie-rows .u4ie-main{padding:0 2px;line-height:27.2px;margin:0}'
    + '.u4ie-mode .u4ie-ubox .u4ie-rows .u4ie-urow+.u4ie-urow{padding-top:8px}'
    + '/* v46：live 模式（框內是原始 ul.entries）→ 完全沿用原站樣式，不要加任何額外間距 */'
    + '.u4ie-mode .u4ie-live-ul .u4ie-li-edit{position:relative}'
    + '/* 框內第一行緊接在標題下；標題外框的線不要壓到文字（原本 .unit 的樣式在框內會被放寬） */'
    + '/* v35 孝瓏：「編輯模式時，標題框要跟預覽模式一樣顯示顏色」 → 只有「純文字標題（.unit 沒有任何 inline 樣式）」在編輯時去掉底線； 有顏色的標題框（inline background/border）整體保留原樣，不覆蓋背景與邊框 */'
    + '.u4ie-mode .u4ie-ubox > .unit{display:block;margin:0!important}'
    + '.u4ie-mode .u4ie-ubox .u4ie-rows > .u4ie-main+.u4ie-main{padding-top:8px}'
    + '/* 2026-12-06 v45：只有「一點樣式都沒有」的純文字標題才拿掉框；有 background 的一律保留原色塊 */'
    + '.u4ie-ubox > .unit:not([style*="background"]){border:none!important;box-shadow:none!important}'
    + '/* 2026-12-06 v46 孝瓏：「空行的地方不見了，所有元素要保持不動又整整齊齊」 ⛔ 舊版把 .blankline 壓成高度 0 → 段落間距全消失、整頁擠成一團 ✅ 改成保留原高度（量到的 40px 留白照留），只清掉內部佔位內容 */'
    + '/* ===== 2026-12-06 v49 孝瓏：「空行處無法出現插入點」===== ⛔ 舊版 .blankline 給 line-height:0／font-size:0 → 裡面的 &nbsp; 高度變 0，滑鼠點不到、生不出游標 ✅ 改成「空行本身就當一個可編輯行」：保留正常字級與行高（高度仍維持原本 40px 留白）， 點下去就能出現插入點、直接打字；不影響其他元素位置。 */'
    + '/* ===== 2026-12-06 v53 孝瓏：「按 enter 沒有出現新空行，按 backspace 也沒刪掉空行」===== ⛔ 舊版 line-height:40px + min-height:40px → 每行固定 40px 高， 按 Enter 產生的新行被擠在 40px 內（看不到）；Backspace 也刪不掉那個固定高度 ✅ 行高改回正常（1.9，與站上 .entries li 一致）；min-height 只當「最低留白」， 內容變多時自然變高 → Enter 真的多一行、Backspace 真的能刪。 */'
    + '.u4ie-mode .blankline{margin:0!important;min-height:40px!important;height:auto!important;'
    + 'line-height:1.9!important;font-size:16px!important;padding:0!important;caret-color:#0f7a4a!important;'
    + 'white-space:normal!important;word-break:break-word!important;'
    + '/* ===== 2026-12-06 v59 孝瓏：「空行無法被選取」===== ⛔ 空行內容只有一個 &nbsp;，瀏覽器把「只有空白」的節點視為不可選 → 三擊／拖曳都選不到 ✅ user-select:text（可被選取）＋ 選取時給淡綠底（看得到「我選到空行了」） */'
    + 'user-select:text!important;-webkit-user-select:text!important}'
    + '/* ===== 2026-12-06 v61 孝瓏：「空行無法被選取」===== ⛔ 空行只有 `\\u200b&nbsp;` 兩個字元，文字節點實際寬度只有 4px → 三擊選得到（點得到那 4px），但**拖曳**幾乎一定落空（選取範圍拉不出來） ✅ 空行內容改填「一整排 NBSP」（純文字節點、可自動換行撐滿整行） → 拖曳任何位置都在同一段文字裡，選取範圍拉得出來。打字時會自動清掉。 */'
    + '.u4ie-mode .blankline{min-width:100%!important}'
    + '.u4ie-mode .blankline::selection,.u4ie-mode .blankline *::selection{background:#b7e6cd!important;color:inherit!important}'
    + '/* v51：空行也不要 hover 底色／focus 虛線框（只要游標能出現就好） */'
    + '/* v53：不要再隱藏空行內的子元素 —— 舊版把 Enter 產生的 <div><br></div> 也藏掉了， 所以「按 Enter 沒反應」。只隱藏站上原本用來佔位的 empty <p>/<br> 以外的一律保留。 */'
    + '.u4ie-mode .blankline > img,.u4ie-mode .blankline > svg{display:none!important}'
    + '.u4ie-mode .blankline > div,.u4ie-mode .blankline > p{display:block!important}'
    + '.u4ie-mode .blankline > br{display:revert!important}'
    + '/* 2026-12-04 v42 孝瓏：「編輯時 yt 窗口不見了」→ .blankline 內若有影片/播放器，一律不准隱藏 */'
    + '.u4ie-mode .blankline:has(iframe) > *,.u4ie-mode .blankline:has(video) > *,.u4ie-mode .blankline:has(.ytframe) > *,'
    + '.u4ie-mode .ytframe,.u4ie-mode .ytframe *{display:revert!important}'
    + '.u4ie-mode li:has(> .ytframe),.u4ie-mode li:has(> iframe){display:list-item!important}'
    + '.u4ie-mode .u4ie-ubox .unit.ad{border-top:0!important}'
    + '.u4ie-mode .u4ie-ubox [contenteditable="true"]:not(.unit):not(.unit *){background:transparent!important;outline:0!important;box-shadow:none!important}'
    + '/* v51：打字中的文字不畫實線框 */'
    + '.u4ie-mode .u4ie-ubox [contenteditable="true"]:focus{outline:0!important}'
    + '/* 2026-12-06 v45：可編輯的彩色標題框（.unit 有 inline background）→ 背景色絕不能被覆蓋掉 */'
    + '.u4ie-mode .u4ie-ubox .unit[style*="background"],.u4ie-mode .u4ie-ubox .unit[style*="background"]:focus'
    + '{background-color:inherit!important}'
    + '.u4ie-mode .u4ie-ubox .unit[style*="background"]:focus{outline:0!important}'
    + '/* ===== 2026-12-04 v43 孝瓏：「打開編輯器時，標題還是跑到底部了，所有元素都要在原位」===== ⛔ 舊 bug 根因（兩個疊在一起）：① 框內插了「標題隱形占位」→ 多出一行、整頁往下推； ② 編輯框吃 auto 上下外距 → 卡片只剩框可見時變成「垂直置中」，標題被頂到卡片底部。 ✅ 三層保險：① 編輯框固定 0 上外距（緊接前一元素，永不置中） ② 卡片直屬元素（h1／作者／來源說明／截圖框／標題框）版面一律還原站上樣式 ③ 真的被搬進框內的標題也一律貼框頂 */'
    + '.u4ie-mode .album-card > .u4ie-ubox{margin-top:0!important;margin-bottom:0!important}'
    + 'body.u4ie-mode .album-card > h1,'
    + 'body.u4ie-mode .album-card > .albumartist,'
    + 'body.u4ie-mode .album-card > .srccap,'
    + 'body.u4ie-mode .album-card > .unit{'
    + 'margin-top:revert!important;margin-right:revert!important;margin-bottom:revert!important;margin-left:revert!important;'
    + 'position:static!important;float:none!important;display:revert!important;visibility:visible!important;'
    + 'transform:none!important;flex:none!important;align-self:auto!important}'
    + 'body.u4ie-mode .album-card > .srcframe{position:relative!important;height:revert!important;margin-top:revert!important;margin-bottom:revert!important}'
    + 'body.u4ie-mode .album-card > .srcframe[data-nofit="1"]{height:420px!important;min-height:0!important}'
    + 'body.u4ie-mode .u4ie-ubox > .u4ie-rows > :first-child{margin-top:0!important}'
    + '.u4ie-mode .u4ie-h1slot{display:none!important}'
    + '.u4ie-edit-h1{outline:0!important}'
    + '.u4ie-edit-h1[data-u4ie-cur="1"]{background:#eafaf1!important;border-radius:6px!important}'
    + '.u4ie-mode a[contenteditable="true"]{cursor:text}'
    + '/* 2026-12-06 v45：工具列固定在最上方 → 頁面內容整體下移工具列高度，元素位置不被遮住 */'
    + 'body.u4ie-hasbar{padding-top:var(--u4bar-h,92px)!important}'
    + 'body.u4ie-hasbar .site-head{top:0!important}'
    + '/* ===== 2026-12-07 v85 孝瓏：「滑動時編輯器不要亂跑」===== ⛔ 舊版：body 加 padding-top + JS 每次 scroll 重算左緣（bar.offsetWidth 被內容撐大）→ 一捲動就左右跳、頁面竄位 ✅ 改成：① 編輯中鎖住 body 捲動（不捲 → 不會亂跑）② 工具列固定整條貼視窗頂，不再隨框移動 */'
    + '.u4ie-bar.u4ie-wbar{position:fixed!important;left:0!important;right:0!important;top:0!important;width:100%!important;max-width:100%!important;margin:0!important;border-radius:0!important}'
    + '.u4ie-bar.u4ie-wbar .u4ie-row{flex-wrap:nowrap!important;overflow-x:auto!important;overflow-y:hidden!important;white-space:nowrap!important;padding:6px 10px!important;gap:5px!important}'
    + '.u4ie-bar.u4ie-wbar .u4ie-row+.u4ie-row{border-top:1px solid #e4e8ee!important;padding-top:4px!important;padding-bottom:4px!important}'
    + 'body.u4ie-lock{overflow:hidden!important;height:100vh!important}'
    + 'body.u4ie-lock .wrap{max-height:calc(100vh - var(--u4bar-h,92px));overflow-y:auto!important;overflow-x:hidden!important;box-sizing:border-box}'
    + '/* v45：就地編輯的 <li> 保持原樣，只加淡底提示，不改字重與框線 */'
    + '.u4ie-mode li.u4ie-li-edit{background:transparent!important}'
    + '/* v51：滑鼠移過整行不上底色（孝瓏：不要陰影） */'
    + '.u4ie-urlpill{display:none}'
    + '/* v60：連結小視窗的「文字 / 連結」兩列（照孝瓏提供的參考圖） */'
    + '.u4ie-pop{min-width:340px}'
    + '.u4ie-pop.u4ie-pop-mini{padding:6px 8px!important;border-radius:8px!important;min-width:0!important}'
    + '.u4ie-mini{display:flex;align-items:center;gap:6px;max-width:520px}'
    + '.u4ie-mini-url{flex:1 1 auto;min-width:0;max-width:420px;overflow:hidden;text-overflow:ellipsis;'
    + 'white-space:nowrap;font-size:12.5px;color:#1a63c7;text-decoration:underline;cursor:pointer}'
    + '.u4ie-mini-btn{flex:0 0 auto;width:24px;height:24px;line-height:1;padding:0;border:1px solid #dfe5ec;'
    + 'background:#fff;border-radius:6px;cursor:pointer;font-size:13px;color:#5b6776}'
    + '.u4ie-mini-btn:hover{background:#f2f6fa;border-color:#c3d0dd}'
    + '.u4ie-mini-del:hover{background:#fff4f2;border-color:#f3c0bb;color:#b42318}'
    + '.u4ie-pttl{font-size:11.5px;font-weight:700;color:#5b6776;margin:0 0 6px 0}'
    + '.u4ie-prow{display:flex;align-items:center;gap:8px;margin:0 0 6px 0}'
    + '.u4ie-plbl{flex:0 0 32px;font-size:11.5px;color:#7a8798;text-align:right}'
    + '.u4ie-pval{flex:1;font-size:12.5px;color:#26303c;background:#f2f4f7;border:1px solid #e3e7ec;'
    + 'border-radius:6px;padding:4px 8px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}'
    + '.u4ie-prow .u4ie-line{flex:1;margin:0}'
    + '/* ===== 2026-12-01 v31：工具列改成「貼在文字框正上方的小白卡」（孝瓏：工具列應該在文字框上，不要蓋住影片） ===== */'
    + '.u4ie-bar.u4ie-float{position:fixed;left:0;right:0;top:0}'
    + '.u4ie-bar.u4ie-inbox{position:absolute!important;left:0!important;right:auto!important;'
    + 'width:-moz-max-content!important;width:max-content!important;max-width:100%!important;margin-bottom:0!important;margin-left:0!important;margin-right:0!important;'
    + 'background:#fff!important;border:1px solid #d8dee6!important;border-radius:10px!important;'
    + 'box-shadow:0 4px 14px rgba(20,40,30,.14)!important;overflow:hidden}'
    + '.u4ie-bar.u4ie-inbox .u4ie-row{width:auto!important;flex-wrap:nowrap!important;padding:5px 8px!important;gap:5px!important}'
    + '.u4ie-bar.u4ie-inbox .u4ie-row+.u4ie-row{border-top:1px solid #eef1f5!important;padding-top:4px!important;padding-bottom:4px!important}'
    + '.u4ie-bar.u4ie-inbox .u4ie-tip,.u4ie-bar.u4ie-inbox .u4ie-sep.u4ie-sep-mid{display:none!important}'
    + '.u4ie-bar.u4ie-inbox .u4ie-tb{font-size:11.5px;padding:4px 7px}'
    + '.u4ie-bar.u4ie-inbox .u4ie-fsx{width:52px;padding:4px 5px;font-size:12px}'
    + '.u4ie-bar.u4ie-inbox .u4ie-title{font-size:12.5px}'
    + '.u4ie-bar.u4ie-inbox .u4ie-selwrap{position:relative}'
    + '.u4ie-bar.u4ie-inbox .u4ie-menu{top:auto!important;bottom:calc(100% + 4px)!important}'
    + '.u4ie-anchorbox{position:relative}'
    + '.u4ie-bar.u4ie-overlay{position:fixed!important;max-width:calc(100vw - 16px)!important}'
    + '/* 連結小視窗 */'
    + '.u4ie-pop{position:fixed;z-index:10005;background:#fff;border:1px solid #cfd8e3;border-radius:10px;'
    + 'box-shadow:0 10px 30px rgba(20,40,30,.18);padding:8px 8px 6px;width:460px;min-width:340px;max-width:94vw;box-sizing:border-box;'
    + 'font:13px/1.4 system-ui,-apple-system,"Noto Sans TC",sans-serif}'
    + '.u4ie-pop .u4ie-ph{font-weight:700;font-size:12px;margin:0 2px 6px;color:#5c6675}'
    + '.u4ie-pop .u4ie-line{display:flex;align-items:center;gap:6px}'
    + '.u4ie-pop .u4ie-line input{flex:1 1 auto;min-width:0;box-sizing:border-box;font:inherit;font-size:13px;'
    + 'border:1px solid #cfd8e3;border-radius:8px;padding:8px 10px}'
    + '.u4ie-pop .u4ie-line input:focus{outline:2px solid #37a86e;border-color:#37a86e}'
    + '.u4ie-pop .u4ie-line button{flex:0 0 auto;font:inherit;font-size:12.5px;font-weight:600;border-radius:8px;'
    + 'padding:8px 12px;cursor:pointer;border:1px solid #d8dee6;background:#fff;color:#26303c;white-space:nowrap}'
    + '.u4ie-pop .u4ie-line .u4ie-pok{background:#0f7a4a;border-color:#0f7a4a;color:#fff;padding:5px 9px;line-height:1.1}'
    + '.u4ie-pop .u4ie-line .u4ie-pdel{background:#fff;border-color:#f3c0bb;color:#b42318;padding:5px 9px;line-height:1.1}'
    + '.u4ie-pop .u4ie-line .u4ie-pdel.u4ie-off{opacity:.4;cursor:default}'
    + '.u4ie-pop .u4ie-hint{font-size:11.5px;color:#6b7280;margin:5px 2px 0}'
    + '.u4ie-pop .u4ie-sug{margin:6px 0 0;padding:0;list-style:none;max-height:190px;overflow:auto;border-top:1px solid #eef1f5}'
    + '.u4ie-pop .u4ie-sug li{padding:7px 9px;border-radius:7px;cursor:pointer;font-size:12.5px;color:#26303c;'
    + 'white-space:nowrap;overflow:hidden;text-overflow:ellipsis}'
    + '.u4ie-pop .u4ie-sug li.on{background:#eafaf1}'
    + '.u4ie-pop .u4ie-sug li .u4ie-su{color:#7b8794;font-size:11.5px;margin-left:6px}'
    + '/* 字級調節器 */'
    + '.u4ie-bar .u4ie-fs{display:flex;align-items:center;gap:5px}'
    + '.u4ie-bar .u4ie-fsl{font-size:12px;color:#5c6675;margin-right:2px;font-weight:700}'
    + '.u4ie-tb.u4ie-fsb{font-weight:800}'
    + '.u4ie-tb.u4ie-fsb.fs1{font-size:15px}'
    + '.u4ie-tb.u4ie-fsb.fs2{font-size:16.5px}'
    + '.u4ie-tb.u4ie-fsb.fs3{font-size:13.5px}'
    + '.u4ie-fsx{width:64px;font:inherit;font-size:12.5px;border:1px solid #d8dee6;border-radius:7px;padding:5px 6px;text-align:center;color:#26303c}'
    + '.u4ie-bar .u4ie-lsp{font-size:12px;color:#5c6675;white-space:nowrap}'
    + '.u4ie-bar .u4ie-lhm,.u4ie-bar .u4ie-lsm{color:#0f7a4a;font-weight:800;font-variant-numeric:tabular-nums}'
    + '.u4ie-bar .u4ie-rsl{width:96px;accent-color:#0f7a4a}'
    + '.u4ie-bar .u4ie-rslv{color:#0f7a4a;font-weight:800;min-width:34px;font-variant-numeric:tabular-nums}'
    + '.u4ie-bar.u4ie-inbox .u4ie-rsl{width:70px}'
    + '.u4ie-bar.u4ie-inbox .u4ie-lsp{font-size:11.5px}'
    + '.u4ie-fsx:focus{outline:2px solid #59b98a;border-color:#59b98a}'
    + '.u4ie-bar .u4ie-sl{display:flex;align-items:center;gap:5px;font-size:12px;color:#5c6675;white-space:nowrap}'
    + '.u4ie-bar .u4ie-sl input[type=range]{width:110px;accent-color:#0f7a4a}'
    + '.u4ie-bar .u4ie-sl b{color:#0f7a4a;font-weight:800;min-width:38px;text-align:right;font-variant-numeric:tabular-nums}'
    + '.u4ie-bar .u4ie-sl.u4ie-off{opacity:.38}'
    + '/* ===== 2026-12-06 v66 孝瓏：「大小框改成箭頭展開」===== ▭ 按鈕 → 箭頭 ▾，按下展開選單（一般文字／橫線標題／大框／小框），選了才套用 */'
    + '.u4ie-bar .u4ie-drop{position:relative;display:inline-flex}'
    + '/* 2026-12-07 v74 孝瓏：「要有一個框，展開箭頭在框右邊」 → 左邊是一個「框」顯示目前樣式名稱，右邊是 ▾ 箭頭；整個當一個按鈕按下去展開 */'
    + '.u4ie-bar.u4ie-bar .u4ie-select{display:inline-flex!important;align-items:stretch!important;'
    + 'border:1.5px solid #b9c6d4!important;border-radius:8px!important;background:#fff!important;'
    + 'overflow:hidden!important;cursor:pointer;height:26px}'
    + '.u4ie-bar.u4ie-bar .u4ie-select:hover{border-color:#5fae84!important}'
    + '.u4ie-bar.u4ie-bar .u4ie-select .u4ie-selv{padding:0 10px!important;font-size:12.5px;color:#26303c;'
    + 'line-height:23px!important;min-width:78px;white-space:nowrap;display:inline-block}'
    + '.u4ie-bar.u4ie-bar .u4ie-select .u4ie-caret{padding:0 8px!important;border-left:1px solid #dbe3ec!important;'
    + 'color:#5c6675;font-size:11px;display:inline-flex;align-items:center;line-height:23px!important}'
    + '.u4ie-bar.u4ie-bar .u4ie-select.u4ie-on{border-color:#0f7a4a!important}'
    + '.u4ie-bar.u4ie-bar .u4ie-select.u4ie-on .u4ie-caret{background:#eef6f1!important;color:#0f7a4a!important}'
    + '/* v81（2026-12-07 孝瓏「沒動」）：選單被工具列／iframe／藍框蓋住、或掉到頁面下緣外 → 提到最高層（2147483000）、不透明、強制蓋在最上面；並用 !important 防被其他規則改回 none */'
    + '.u4ie-bar .u4ie-menu,.u4ie-menu{position:fixed!important;z-index:2147483000!important;background:#fff!important;'
    + 'border:1px solid #cfd8e3!important;border-radius:10px!important;'
    + 'box-shadow:0 14px 34px rgba(20,40,30,.28)!important;padding:5px!important;min-width:200px!important;display:none}'
    + '.u4ie-bar .u4ie-menu.u4ie-on,.u4ie-menu.u4ie-on{display:block!important}'
    + '.u4ie-bar .u4ie-mi{display:flex;align-items:center;gap:8px;padding:8px 10px;border-radius:7px;cursor:pointer;'
    + 'font-size:12.5px;color:#26303c;white-space:nowrap}'
    + '.u4ie-bar .u4ie-mi:hover{background:#eef6f1;color:#0f7a4a}'
    + '.u4ie-bar .u4ie-mi b{font-weight:800;color:#0f7a4a;min-width:56px}'
    + '.u4ie-bar .u4ie-mi .u4ie-mis{color:#7b8794;font-size:11.5px}'
    + '/* ===== 2026-12-07 v93 孝瓏：「空行應該要當一般文字，不要出現底線」====='
    + '⛔ 舊版 v66 給空行加 ::after 細底線（提示可點）→ 孝瓏認為空行就是一般文字，不該有線。'
    + '✅ 拿掉底線；空行游標停靠時只保留 caret-color（綠色插入點），外觀與一般文字行完全一致。 */'
    + '.u4ie-mode .blankline.u4ie-bcaret{padding:0!important;position:relative;'
    + 'box-sizing:border-box!important;min-height:40px!important}'
    + '.u4ie-mode .blankline::after{content:none!important;display:none!important}'
    + '.u4ie-mode .blankline.u4ie-bcaret{white-space:pre-wrap!important}'
    + '/* ===== 2026-12-06 v48 孝瓏：「不管是大框還是小框，包括直線標題，文字沒有辦法改，點了只會顯示橘框」===== 橘框是「選取標記」，套在正在打字的元素上（!important＋底線）→ 看起來像不能改。 ✅ 可編輯元素不吃橘框，改用綠色底色；橘框只留給非可編輯目標。 */'
    + '[data-u4ie-sel="1"]{outline:2px solid #f0a020 !important;outline-offset:3px}'
    + '[data-u4ie-sel="1"]:not([contenteditable="true"]){background:#fffbf0 !important}'
    + '/* v51 孝瓏：選取時也不要虛線框／陰影（外觀與平常一致） */'
    + '.u4ie-mode [contenteditable="true"][data-u4ie-sel="1"]{outline:0 !important;background:transparent !important}'
    + '.u4ie-mode [contenteditable="true"][data-u4ie-sel="1"]:focus{outline:0 !important;background:transparent !important}';

  function injectCSS() {
    try {
      var host = document.head || document.documentElement;
      if (!host) return false;
      if (document.getElementById('u4ie-css')) return true;
      var st = document.createElement('style');
      st.id = 'u4ie-css';
      /* 2026-12-21：這支腳本有時跟站頁同源（127.0.0.1:8899）→ 瀏覽器／舊快取若把它當純文字，
         整個 CSS 會直接印在畫面上（孝瓏截圖）。
         改走 CSSOM 分區塊插入（多行註解先剃掉，遇到 @media 走 CSSGroupingRule）→
         不依賴 HTML 解析器、也不會因為單行規則寫法失敗就整份樣式落空。 */
      try {
        st.appendChild(document.createTextNode(''));
        host.appendChild(st);
        var sh = st.sheet;
        if (sh && sh.insertRule) {
          var src = String(CSS);
          var i = 0, n = src.length, buf = '', depth = 0;
          var blocks = [];
          while (i < n) {
            if (src.substr(i, 2) === '/*') {
              var e = src.indexOf('*/', i + 2); i = (e < 0) ? n : e + 2; continue;
            }
            var ch = src[i++];
            if (ch === '{') { depth++; buf += ch; continue; }
            if (ch === '}') { depth--; buf += ch;
              if (depth <= 0) { blocks.push(buf.trim()); buf = ''; depth = 0; } continue; }
            buf += ch;
          }
          function pushRules(ruleList, text) {
            /* text 內可能含多條同層規則：以「}」切（深度 0） */
            var re = /([^{}]+)\{((?:[^{}]|\{[^{}]*\})*)\}/g, m;
            while ((m = re.exec(text))) {
              var sel = m[1].replace(/\/\*[\s\S]*?\*\//g, '').trim();
              if (!sel) continue;
              if (/^@(media|supports|layer|container)/i.test(sel)) {
                try {
                  var idx = ruleList.insertRule(sel + '{}', ruleList.cssRules.length);
                  var grp = ruleList.cssRules[idx];
                  if (grp && grp.cssRules) pushRules(grp, m[2]);
                } catch (e4) {
                  try { ruleList.insertRule(sel + '{' + m[2] + '}', ruleList.cssRules.length); } catch (e5) {}
                }
              } else {
                try {
                  ruleList.insertRule(sel + '{' + m[2] + '}', ruleList.cssRules.length);
                } catch (e6) {
                  /* 個別規則解析失敗 → 略過，其餘照寫 */
                }
              }
            }
          }
          blocks.forEach(function (b) { pushRules(sh, b); });
          if (!sh.cssRules.length) st.textContent = CSS;   /* 保險：整份都失敗才回到原寫法 */
        } else { st.textContent = CSS; }
      } catch (e3) { st.textContent = CSS; }
      return true;
    } catch (e) { return false; }
  }

  /* ===== 2026-12-09 v110：版本／後端徽章 =====
     孝瓏：「為什麼都沒用」→ 之前我無法確認她瀏覽器實際跑哪一版、連哪個 port。
     這裡直接在工具列印出「版本 ｜ 後端位址」，一眼就知道新舊。 */
  var IE_VER = 'v112-20261209';
  function backendOf() {
    try { return String(LOCAL_BASE || '').replace(/^https?:\/\//, ''); } catch (e) { return '?'; }
  }
  window.__U4IE_VER = IE_VER;

  /* ---------- API ---------- */
  function post(kind, payload) {
    return fetch(LOCAL_BASE + '/save', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ kind: kind, rel: relPath(), payload: payload })
    }).then(function (r) {
      return r.text().then(function (t) {
        var d = {}; try { d = t ? JSON.parse(t) : {}; } catch (e) { d = { message: t }; }
        if (!r.ok || d.ok === false) throw new Error(d.error || d.message || ('HTTP ' + r.status));
        return d;
      });
    }, function () {
      throw new Error('連不到你電腦上的編輯器（127.0.0.1:8899）—— 請確認黑色視窗還開著；'
        + '若剛開機請先執行「一鍵安裝.bat」啟動編輯器，然後再按一次完成');
    });
  }

  /* ---------- 編輯狀態 ---------- */
  var EDIT = null, dirty = false, HIST = [], FUT = [];

  /* v57：live 模式（框內直接包原始 <ul>）→ 內容在 b.ul，不在 b.rows（rows 只是存檔暫存、hidden），
     原本讀 rows.innerHTML 會抓到空殼 → 歷史每筆都一樣 → 復原看起來沒反應。 */
  function blockHost(b) { return (b && b.live && b.ul) ? b.ul : (b && b.rows); }

  /* 復原/重做把 innerHTML 換掉後，重新把「可編輯 + live 模式 class」補回來 */
  function reapplyEditable() {
    if (!EDIT || !EDIT.blocks) return;
    EDIT.blocks.forEach(function (b) {
      var h = blockHost(b); if (!h) return;
      if (b.live && h.tagName === 'UL') {
        h.classList.add('u4ie-live-ul');
        [].slice.call(h.children).forEach(function (ch) {
          if (ch.tagName !== 'LI') return;
          if (!ch.querySelector('a[href]') && !(ch.textContent || '').trim()) return;
          ch.classList.add('u4ie-li-edit');
          makeLiEditable(ch);
        });
      }
    });
    /* 空行一律恢復可編輯 */
    [].slice.call(document.querySelectorAll('.blankline')).forEach(function (d) {
      if (!d.closest('.u4ie-mode')) return;
      if (d.querySelector('iframe, video, .ytframe')) return;
      if (!d.isContentEditable) ce(d);
      if (!d.textContent.trim() && !d.querySelector('br,img,iframe,video')) { d.innerHTML = BLANKFILL; d._u4blankFilled = 1; }
    });
  }

  function snapshot() {
    if (!EDIT) return;
    var s = JSON.stringify(EDIT.blocks.map(function (b) {
      var h = blockHost(b);
      if (!h) return '';
      var c = h.cloneNode(true);
      /* 編輯痕跡（行尾墊片、編輯 class）不進歷史，避免每筆都不同 */
      c.querySelectorAll('.u4ie-tail').forEach(function (x) { x.remove(); });
      c.querySelectorAll('.u4ie-li-edit').forEach(function (x) { x.classList.remove('u4ie-li-edit'); });
      c.querySelectorAll('[contenteditable]').forEach(function (x) { x.removeAttribute('contenteditable'); x.removeAttribute('spellcheck'); x.removeAttribute('data-u4ie'); });
      return c.innerHTML;
    }).concat(
      EDIT.h1 ? [EDIT.h1.innerHTML] : [],
      EDIT.artist ? [EDIT.artist.textContent] : [],
      EDIT.trackBox ? [blockHost(EDIT.trackBox).innerHTML] : []));
    if (HIST.length && HIST[HIST.length - 1] === s) return;
    HIST.push(s);
    if (HIST.length > 60) HIST.shift();
    FUT = [];
    refreshTools();
  }

  function applyState(s) {
    var arr = JSON.parse(s), i = 0;
    EDIT.blocks.forEach(function (b) { var h = blockHost(b); if (h) h.innerHTML = arr[i]; i++; });
    if (EDIT.h1) EDIT.h1.innerHTML = arr[i++];
    if (EDIT.artist) EDIT.artist.textContent = arr[i++];
    if (EDIT.trackBox) EDIT.trackBox.rows.innerHTML = arr[i++];
    bindRows();
    markDirty();
    /* innerHTML 換掉後，編輯用的 class/可編輯狀態會消失 → 重新補回 */
    try { reapplyEditable(); } catch (e) {}
  }

  function undo() {
    if (HIST.length < 2) return;
    FUT.push(HIST.pop());
    applyState(HIST[HIST.length - 1]);
  }
  function redo() {
    if (!FUT.length) return;
    var s = FUT.pop(); HIST.push(s); applyState(s);
  }

  /* ===== 2026-12-06 v57 孝瓏：「復原和重做的按鈕裡只要圖示，不要文字」→ 順手修好復原真的可用 ====
     ⛔ 原本只有「按工具列按鈕」才會 snapshot()，純打字完全不記歷史 → 按復原沒反應。
     ✅ 監聽 input，停手 500ms 記一次（打字中不狂存），並在離開焦點時補記。 */
  var _snapTimer = null;
  function queueSnapshot() {
    try { clearTimeout(_snapTimer); } catch (e) {}
    _snapTimer = setTimeout(function () {
      _snapTimer = null;
      try { markDirty(); snapshot(); } catch (e) {}
    }, 500);
  }
  function flushSnapshot() {
    if (_snapTimer) { try { clearTimeout(_snapTimer); } catch (e) {} _snapTimer = null; }
    try { snapshot(); } catch (e) {}
  }

  function markDirty() {
    dirty = true;
    if (EDIT && EDIT.msg) { EDIT.msg.className = 'u4ie-msg'; EDIT.msg.textContent = ''; }
  }

  function setMsg(t, ok) {
    /* v110：錯誤訊息一律附上「版本／後端」，方便一眼判斷她跑的是哪一版 */
    if (!EDIT || !EDIT.msg) return;
    /* v110：錯誤訊息後面自動附上「版本／後端」→ 她截圖我立刻知道跑的是哪一版 */
    var tag = ok ? '' : '  〔' + IE_VER + ' @ ' + backendOf() + '〕';
    EDIT.msg.textContent = t + tag;
    EDIT.msg.className = 'u4ie-msg ' + (ok ? 'ok' : 'err');
  }

  /* ---------- 節點身分判定 ---------- */
  function curEditable() {
    var a = document.activeElement;
    if (a && a.isContentEditable && a !== EDIT.bar && !EDIT.bar.contains(a)) return a;
    /* 2026-12-01：非 contenteditable 的區塊（h1、.crumb、.unit 標題）用 mouse-down 記住的元素 */
    if (EDIT && EDIT.lastPick && document.body.contains(EDIT.lastPick)) return EDIT.lastPick;
    var sel = window.getSelection();
    if (sel && sel.rangeCount) {
      var n = sel.getRangeAt(0).startContainer;
      var e = (n.nodeType === 1) ? n : n.parentNode;
      while (e && e !== document.body) { if (e.getAttribute && e.getAttribute('data-u4ie') === '1') return e; e = e.parentNode; }
    }
    return null;
  }
  function rowOf(node) {
    while (node && node !== document.body) {
      if (node.classList && node.classList.contains('u4ie-urow')) return node;
      node = node.parentNode;
    }
    return null;
  }
  function blockOf(node) {
    while (node && node !== document.body) {
      if (node.classList && node.classList.contains('u4ie-ubox')) return node;
      node = node.parentNode;
    }
    return null;
  }

  /* ---------- 工具列動作 ---------- */
  function toolLink() {
    var cur = curEditable();
    /* ===== 2026-12-07 v95 孝瓏：「插入點在任何字，連結按鈕都要亮」=====
       ⛔ 舊版 cur 抓不到（游標在標題 h1／空行／圖說）就擋成「先點一下要加連結的文字」，
          按鈕亮著卻按不動 → 她會覺得壞了。
       ✅ 用「目前插入點所在的可編輯段落」當備援，真的連插入點都沒有，才把游標放到第一段可編輯文字。 */
    if (!cur) {
      var sel0 = window.getSelection();
      var n0 = sel0 && sel0.rangeCount ? sel0.getRangeAt(0).startContainer : null;
      var e0 = n0 && (n0.nodeType === 1 ? n0 : n0.parentElement);
      var host0 = e0 && e0.closest ? e0.closest('[contenteditable="true"], [contenteditable=""], .blankline, .unit, .album-card') : null;
      if (host0) { ce(host0); host0.focus(); cur = host0; }
    }
    if (!cur) {
      /* 最後保險：放到第一段可編輯文字 */
      var first = null;
      try { first = document.querySelector('.unit[contenteditable], .blankline[contenteditable], .entries li[contenteditable]'); } catch (e) {}
      if (first) { ce(first); first.focus(); try {
        var rg0 = document.createRange(); rg0.selectNodeContents(first); rg0.collapse(false);
        var s1 = window.getSelection(); s1.removeAllRanges(); s1.addRange(rg0);
      } catch (e) {} cur = first; }
    }
    if (!cur) { setMsg('請先點一下頁面上的文字，再按「連結」', false); return; }
    var sel = window.getSelection();
    var rng = sel && sel.rangeCount ? sel.getRangeAt(0) : null;
    var selText = rng && !rng.collapsed ? rng.toString() : '';
    /* ===== 2026-12-06 v60 孝瓏：「如果文字已經有連結，打字框應該變成網址」=====
       ⛔ 舊版只看 `cur`（＝可編輯的 <li>）是不是 <a>，但現在整行 <li> 才是編輯容器，
          <a> 在裡面 → 永遠抓不到既有網址（輸入框空白、垃圾桶還變灰）。
       ✅ 從選取範圍／游標位置往上找最近的 <a href>，有就帶出它的網址。 */
    var node = rng ? rng.startContainer : (cur || null);
    var nodeEl = node && node.nodeType === 1 ? node : (node ? node.parentNode : null);
    var anc = nodeEl && nodeEl.closest ? nodeEl.closest('a[href]') : null;
    if (!anc && cur && cur.closest) anc = cur.closest('a[href]');
    /* ===== 2026-12-06 v65 孝瓏：「插入點在有連結的文字上，應該也要出現連結編輯框」=====
       ⛔ 舊版只看「插入點／選取起點」→ 瀏覽器把 caret 放在外層文字節點（span/li），
          往上 closest('a[href]') 找不到 → 沒選字時按 Ctrl+K 會被擋成「先點一下要加連結的文字」。
       ✅ 補一層：插入點所在「文字節點」的父層，若它就是一或多個 <a href> 的容器
          （例：整段都在同一個連結裡），也算「這是有連結的文字」。 */
    if (!anc && nodeEl && nodeEl.querySelector) {
      var inner = nodeEl.querySelectorAll('a[href]');
      if (inner.length === 1 && (nodeEl.textContent || '').replace(/\s/g, '') === (inner[0].textContent || '').replace(/\s/g, '')) {
        anc = inner[0];
      }
    }
    var existing = '';
    if (anc && anc.getAttribute) existing = anc.getAttribute('href') || '';
    if (!existing && cur && cur.tagName === 'A') existing = cur.getAttribute('href') || '';
    /* 沒選到字但有既有連結 → 用連結文字 */
    if (!selText && anc) selText = (anc.textContent || '').trim();
    /* v94：從工具列 🔗 叫出來的 → 一律開「完整設定」（有反白就是改/加連結，不是只看網址） */
    openLinkPop(anc || cur, selText, existing, true);
  }

  function toolUnlink() {
    var cur = curEditable();
    if (!cur) return;
    var a = cur.tagName === 'A' ? cur : cur.closest('a');
    if (!a) { setMsg('這行沒有連結', false); return; }
    var t = a.textContent;
    var span = el('span', null, t);
    a.parentNode.replaceChild(span, a);
    ce(span);
    bindRows(); markDirty(); refreshTools();
    setMsg('已取消連結（文字保留）', true);
  }

  function toolDelRow() {
    var cur = curEditable();
    var row = rowOf(cur);
    if (!row) { setMsg('先點一下要刪的那一行', false); return; }
    if (!confirm('刪掉這一行？')) return;
    row.remove(); markDirty(); snapshot(); refreshTools();
  }

  function toolAddRow(where) {
    var cur = curEditable();
    var row = rowOf(cur);
    var blockBox = row ? blockOf(row) : EDIT.blocks[0] && EDIT.blocks[0].box;
    if (!blockBox) { setMsg('先點一下任何一行，再按「新增一行」', false); return; }
    var rows = blockBox.querySelector('.u4ie-rows');
    var r = el('div', 'u4ie-urow');
    var m = ce(el('div', 'u4ie-main'));
    m.appendChild(document.createElement('br'));
    r.appendChild(m);
    if (row && where === 'after') rows.insertBefore(r, row.nextSibling);
    else if (row && where === 'before') rows.insertBefore(r, row);
    else rows.appendChild(r);
    bindRows(); markDirty(); snapshot();
    m.focus();
  }

  function toolFindTrack() {
    var cur = curEditable();
    var row = rowOf(cur);
    if (!row) { setMsg('先點一下某一行使用作品', false); return; }
    var txt = (row.querySelector('.u4ie-main') || {}).textContent || '';
    var name = txt.replace(/（[^（）]*）\s*$/, '').trim();
    if (!name) { setMsg('這行沒有曲名', false); return; }
    var url = LOCAL_BASE + '/?q=' + encodeURIComponent(name);
    window.open(url, '_blank', 'noopener');
  }

  function toolHelp() {
    setMsg('點文字直接改；選取文字按「連結」；工具列第二排可改字級（大標題／小標題／一般文字）', true);
  }

  /* ---------- 字級調節器（2026-12-01 孝瓏：大標題／小標題／一般文字） ---------- */
  /* 2026-12-01 孝瓏：她說的「大小標題」＝框的大小（大框／小框），不是字級 */
  var BOX_PRESETS = {
    /* 2026-12-13 21:25 孝瓏 v22：大框／小框 → 粗體文字、不加框，字級不變 */
    lg: { name: '大框', styles: { border: '0', 'border-radius': '0', background: 'none', 'background-color': 'transparent', 'box-shadow': 'none', padding: '0', 'font-weight': '700', 'margin-top': '3px', 'margin-bottom': '3px' } },
    sm: { name: '小框', styles: { border: '0', 'border-radius': '0', background: 'none', 'background-color': 'transparent', 'box-shadow': 'none', padding: '0', 'font-weight': '700', 'margin-top': '0', 'margin-bottom': '0' } }
  };

  function pickSel(elx) {
    if (!elx) { setMsg('先用滑鼠點一下要改的那個標題框', false); return null; }
    if (elx.tagName === 'H1') return { sel: 'h1', name: '大標題', el: elx };
    var u = elx.closest('.unit');
    if (u) {
      var lb = u.getAttribute('data-label') || '';
      if (lb) {
        /* 2026-12-01 修正：同名框（例：4 個「哥哥姐姐」）要用「第 n 個」定位，否則永遠改到第一個 */
        var same = [].slice.call(document.querySelectorAll('.unit[data-label="' + lb + '"]'));
        var k = same.indexOf(u) + 1;
        return { sel: '.unit[data-label="' + lb + '"]@@' + k, name: '標題框「' + lb + '」' + (same.length > 1 ? ' #' + k : ''), el: u };
      }
    }
    var cr = elx.closest('.crumb');
    if (cr) return { sel: '.crumb', name: '一般文字（分類列）', el: cr };
    var main = elx.closest('.u4ie-main');
    if (main) return { sel: '.proglist li', name: '使用作品清單文字（全部）', note: '套用到整份清單', el: null };
    var hx = elx.closest('h2,h3,h4');
    if (hx) return { sel: hx.tagName.toLowerCase(), name: '小標題', el: hx };
    return { sel: 'body', name: '一般文字（整頁）', note: '沒抓到特定區塊，會套用到整頁文字', el: document.body };
  }

  function markSelEl(elx) {
    if (!EDIT) return;
    [].slice.call(document.querySelectorAll('[data-u4ie-sel="1"]')).forEach(function (x) { x.removeAttribute('data-u4ie-sel'); });
    var t = elx || (EDIT.fsTarget && EDIT.fsTarget.el);
    if (t && t.setAttribute) t.setAttribute('data-u4ie-sel', '1');
  }

  function resolveEl(sel) {
    if (!sel) return null;
    var m = sel.split('@@');
    var base = m[0], n = m[1] ? parseInt(m[1], 10) : 0;
    if (!n) return document.querySelector(base);
    var list = [].slice.call(document.querySelectorAll(base));
    return list[n - 1] || list[0] || null;
  }

  function ensureTarget() {
    /* ===== 2026-12-07 v77 修 =====
       ⛔ 她按字距/字級輸入框的 Enter 時，焦點已經在「工具列的 input」上 →
          curEditable() 回空、pickSel() 回空 → 只剩 EDIT.fsTarget 這條後路；
          若 fsTarget 為空就整個 return null（訊息「先用滑鼠點一下要改的那個標題框」）
          → 看起來像「按了沒反應」。
       ✅ 後路補強：fsTarget 沒有時，改用「選取範圍起點所在的元素」當對象。 */
    var cur = curEditable();
    var p = pickSel(cur) || EDIT.fsTarget;
    if (!p) {
      var n = caretTextNode();
      var el2 = n && n.node ? ((n.node.nodeType === 3) ? n.node.parentElement : n.node) : null;
      if (el2) {
        var p2 = pickSel(el2);
        if (p2) { p = p2; }
        else { p = { sel: '', el: el2, name: '這段文字' }; }
      }
    }
    if (!p) return null;
    var t = p.el || resolveEl(p.sel);
    EDIT.fsTarget = { sel: p.sel, el: t, name: p.name, note: p.note };
    markSelEl(t);
    /* ===== 2026-12-06 v58 修 stack overflow =====
       ⛔ 原本這裡直接呼叫 measureSpacing()，但 measureSpacing() 開頭又呼叫 ensureTarget()
          → 無限遞迴（Maximum call stack size exceeded）→ setFontSize 整個爆掉、字級根本沒套上去。
       ✅ 用旗標擋住：量間距時不可再回頭呼叫 ensureTarget。 */
    if (typeof measureSpacing === 'function' && !_inMeasure) measureSpacing();
    return EDIT.fsTarget;
  }
  var _inMeasure = false;

  function applyStyles(sel, styles, label) {
    var st = {}; try { st = JSON.parse(EDIT.state) || {}; } catch (e) { st = {}; }
    var cur = st[sel] || {};
    Object.keys(styles).forEach(function (k) { cur[k] = styles[k]; });
    st[sel] = cur;
    EDIT.state = JSON.stringify(st);
    var t = (EDIT.fsTarget && EDIT.fsTarget.sel === sel && EDIT.fsTarget.el && document.body.contains(EDIT.fsTarget.el))
      ? EDIT.fsTarget.el : resolveEl(sel);
    if (t && t.style) {
      /* 用 important → 才壓得過全域 CSS（body[data-show="…"] .unit.sm{font-size:16px}） */
      Object.keys(styles).forEach(function (k) {
        t.style.setProperty(k, styles[k], 'important');
      });
    }
    syncSliders(t);
    if (label) setMsg(label, true);
    markDirty();
  }

  /* v66：一般文字用的文字色＝原本框上的字色；橫線色＝相鄰曲目列的細線色 */
  function cssColorOf(elm) {
    var c = '';
    try { c = getComputedStyle(elm).color || ''; } catch (e) { c = ''; }
    if (!c || /rgba\(0, 0, 0, 0\)/.test(c)) return '#26303c';
    return c;
  }
  function hrColorOf(elm) {
    var sib = elm && elm.parentNode ? elm.parentNode.querySelector('li.r-intro div[style*="border-top"], li div[style*="border-top"]') : null;
    if (sib) {
      var bc = '';
      try { bc = getComputedStyle(sib).borderTopColor || ''; } catch (e) { bc = ''; }
      if (bc && !/rgba\(0, 0, 0, 0\)/.test(bc)) return bc;
    }
    return '#26303c';
  }

  /* ===== 2026-12-06 v66：大小／樣式箭頭選單 ===== */
  function hideBoxMenu() {
    var m = EDIT && EDIT.tools && EDIT.tools.boxMenu;
    if (!m) return;
    m.classList.remove('u4ie-on');
    m.removeAttribute('data-u4ie-open');
    m.style.display = 'none';
    var sel0 = EDIT && EDIT.tools && EDIT.tools.boxDrop;
    if (sel0 && sel0.classList) { sel0.classList.remove('u4ie-on'); if (sel0.style) sel0.style.borderColor = '#b9c6d4'; }
    if (EDIT.boxMenuOut) {
      try { document.removeEventListener('mousedown', EDIT.boxMenuOut, true); } catch (e) {}
      EDIT.boxMenuOut = null;
    }
  }
  function toggleBoxMenu() {
    var m = EDIT && EDIT.tools && EDIT.tools.boxMenu;
    var b = EDIT && EDIT.tools && EDIT.tools.boxDrop;
    if (!m || !b) return;
    if (m.classList.contains('u4ie-on')) { hideBoxMenu(); return; }
    /* ===== 2026-12-07 v91 孝瓏：「按了標題樣式的展開箭頭，沒有展開」=====
       ⛔ 舊版先把選單擺到 left/top:-9999px 再量高度 → 量到的高度和真實位置不一致，
          算出來的 top 可能是負值（實測 top=-148）→ 選單跑到畫面外，看起來就是「沒展開」。
       ✅ 改成：先把選單放到「框下面」估計位置再量尺寸，量完直接重算貼齊位置；
          並保證 top ≥ 工具列高度 + 6、選單完整落在視窗內。 */
    m.classList.add('u4ie-on');
    m.style.display = 'block';
    m.style.visibility = 'hidden';
    b.classList.add('u4ie-on');
    if (b.style) b.style.borderColor = '#0f7a4a';
    /* 先放在「框下方」的估計位置，讓寬高量得準 */
    var r = b.getBoundingClientRect();
    m.style.left = Math.max(8, Math.round(r.left)) + 'px';
    m.style.top = Math.round(r.bottom + 6) + 'px';
    var mw = m.offsetWidth || 220, mh = m.offsetHeight || 180;
    /* 水平：與框左緣對齊，出界就往左推 */
    var left = r.left;
    if (left + mw > window.innerWidth - 10) left = window.innerWidth - mw - 10;
    if (left < 10) left = 10;
    /* 垂直：優先在框下面；下面放不下就放上面；都放不下就夾在視窗內 */
    var vh = window.innerHeight;
    var barH = (EDIT.bar && EDIT.bar.getBoundingClientRect().height) || 0;
    var minTop = barH + 6;
    var top = r.bottom + 6;
    if (top + mh > vh - 10) {
      var up = r.top - mh - 6;
      top = (up >= minTop) ? up : Math.max(minTop, Math.min(vh - mh - 10, top));
    }
    if (top < minTop) top = minTop;
    if (top + mh > vh - 6) top = Math.max(minTop, vh - mh - 6);
    /* ===== 2026-12-07 孝瓏：「按了標題樣式的展開箭頭，沒有展開」=====
       根因：CSS 那條 `.u4ie-menu{position:fixed!important;...}` 沒寫 top/bottom，
             而祖先元素（工具列列／卡片框）若帶 position:relative → 選單被當成「相對祖先定位」，
             量到 top=-148 → 跑到畫面外（等於沒展開）。
       ✅ 定位一律用「inline style + !important」直接寫死，不依賴任何祖先的定位；並夾在工具列下方與視窗內。 */
    m.style.setProperty('position', 'fixed', 'important');
    m.style.setProperty('left', Math.round(left) + 'px', 'important');
    m.style.setProperty('top', Math.round(top) + 'px', 'important');
    m.style.setProperty('right', 'auto', 'important');
    m.style.setProperty('bottom', 'auto', 'important');
    m.style.setProperty('margin', '0', 'important');
    m.style.setProperty('z-index', '2147483000', 'important');
    m.style.visibility = 'visible';
    m.setAttribute('data-u4ie-open', '1');
    EDIT.boxMenuOut = function (ev) {
      if (m.contains(ev.target) || b.contains(ev.target)) return;
      hideBoxMenu();
    };
    setTimeout(function () { if (EDIT) document.addEventListener('mousedown', EDIT.boxMenuOut, true); }, 0);
  }

  function useBoxPreset(kind) {
    hideBoxMenu();
    var t0 = ensureTarget();
    if (!t0) return;
    /* v66：一般文字 / 橫線標題 */
    if (EDIT.tools && EDIT.tools.boxSelValue) {
      EDIT.tools.boxSelValue.textContent = ({ text: '一般文字', hr: '橫線標題', sm: '小標題框', lg: '大標題框' })[kind] || '標題樣式';
    }
    if (kind === 'text' || kind === 'hr') {
      if (!t0.el || !t0.el.classList || !t0.el.classList.contains('unit')) {
        setMsg('這個選項只用在彩色標題框上（例如「哥哥姐姐」）', false);
        return;
      }
      var st0 = {}; try { st0 = JSON.parse(EDIT.state) || {}; } catch (e) { st0 = {}; }
      var clr = {};
      if (kind === 'text') {
        /* 一般文字：拿掉色塊與框線，只留文字（字級延用目前大小） */
        clr = { background: '', 'background-color': '', 'border-radius': '', padding: '', color: cssColorOf(t0.el) };
        if (st0[t0.sel]) { delete st0[t0.sel]['background']; delete st0[t0.sel]['background-color']; delete st0[t0.sel]['border-radius']; }
      } else {
        /* 橫線標題：上方一條細線，其餘像一般文字 */
        clr = { background: '', 'background-color': '', 'border-radius': '', padding: '0', 'border-top': '1px solid ' + (hrColorOf(t0.el)) };
        if (st0[t0.sel]) { delete st0[t0.sel]['background']; delete st0[t0.sel]['background-color']; delete st0[t0.sel]['border-radius']; delete st0[t0.sel].padding; st0[t0.sel]['border-top'] = '1px solid ' + (hrColorOf(t0.el)); }
      }
      EDIT.state = JSON.stringify(st0);
      /* 直接改元素本身（背景色寫在 inline style 上，要真的清掉） */
      t0.el.style.removeProperty('background');
      t0.el.style.removeProperty('background-color');
      t0.el.style.removeProperty('border-radius');
      if (kind === 'text') { t0.el.style.removeProperty('padding'); t0.el.style.removeProperty('border-top'); }
      else { t0.el.style.padding = '0'; t0.el.style.borderTop = '1px solid ' + (hrColorOf(t0.el)); }
      markDirty();
      setMsg('已改成「' + (kind === 'text' ? '一般文字' : '橫線標題') + '」→ ' + t0.name + '（記得按儲存）', true);
      measureSpacing();
      return;
    }
    if (!t0.el || !t0.el.classList || !t0.el.classList.contains('unit')) {
      setMsg('「大框／小框」只用在彩色標題框上（例如「哥哥姐姐」）', false);
      return;
    }
    var pr = BOX_PRESETS[kind];
    /* 大框 / 小框：換 class，但同時把 CSS 寫成 inline，避免被全域樣式蓋掉 */
    var cl = t0.el.className.replace(/\bsm\b/g, '').replace(/\s+/g, ' ').trim();
    if (kind === 'sm') cl = cl + ' sm';
    t0.el.className = cl;
    applyStyles(t0.sel, pr.styles, null);
    setMsg('已套用「' + pr.name + '」→ ' + t0.name + '（記得按儲存）', true);
  }

  function setSizeProp(prop, val, unit) {
    var t0 = ensureTarget();
    if (!t0) return;
    val = String(val).trim();
    if (val === '') {
      var st0 = {}; try { st0 = JSON.parse(EDIT.state) || {}; } catch (e) { st0 = {}; }
      if (st0[t0.sel]) delete st0[t0.sel][prop];
      EDIT.state = JSON.stringify(st0);
      if (t0.el && t0.el.style) t0.el.style.removeProperty(prop);
      setMsg('已清除 ' + prop, true);
      markDirty();
      return;
    }
    var px = parseInt(val, 10);
    if (!px || px < 4 || px > 1200) { setMsg('請填 4～1200 的數字', false); return; }
    var o = {}; o[prop] = px + (unit || 'px');
    applyStyles(t0.sel, o, null);
    setMsg(t0.name + '：' + (prop === 'width' ? '寬' : prop === 'height' ? '高' : prop) + ' = ' + px + 'px', true);
  }

  function stepFont(d) {
    var t0 = ensureTarget();
    if (!t0) return;
    var cur = t0.el ? parseFloat(getComputedStyle(t0.el).fontSize) : 16;
    var nx = Math.max(8, Math.min(96, Math.round(cur) + d));
    setFontSize(nx);
  }

  function setFontSize(px) {
    var t0 = ensureTarget();
    if (!t0) return;
    px = parseInt(px, 10);
    if (!px || px < 8 || px > 96) { setMsg('字級請填 8～96 之間', false); return; }
    applyStyles(t0.sel, { 'font-size': px + 'px' }, '字級 → ' + px + 'px（' + t0.name + '）');
    if (EDIT.tools && EDIT.tools.fsx) EDIT.tools.fsx.value = px;
  }

  /* ===== 2026-12-02 孝瓏：「可查看文字間距」=====
     ① 先量給人看：→ 這一行量「行距」（相鄰兩行的實際距離）＋「字距」
     ② 再能調：行距 = 字級的倍數（1.0~3.0），字距 = 額外 px（可負到 -3，讓字更緊）；填空白 = 還原 */
  function _isMe(x) { return x && x.closest && x.closest('.u4ie-bar'); }

  function measureSpacing() {
    /* v58：不要在量間距時再呼叫 ensureTarget（會無限遞迴） */
    var t0 = EDIT && EDIT.fsTarget ? EDIT.fsTarget : null;
    if (!t0 || !t0.el) return;
    if (_inMeasure) return;
    _inMeasure = true;
    try { _measureSpacingBody(t0); } finally { _inMeasure = false; }
  }

  function _measureSpacingBody(t0) {
    var el0 = t0.el;
    var cs = getComputedStyle(el0);
    var fs = parseFloat(cs.fontSize) || 16;
    var lhRaw = cs.lineHeight;
    var lhPx = (lhRaw === 'normal') ? fs * 1.2 : parseFloat(lhRaw);
    if (!lhPx || isNaN(lhPx)) lhPx = fs * 1.2;
    var ls = parseFloat(cs.letterSpacing);
    if (isNaN(ls)) ls = 0;
    /* 行距：優先量「真的兩行之間的距離」；只有一行就用 computed line-height */
    var measured = 0, nLines = 1;
    try {
      var rng = document.createRange();
      rng.selectNodeContents(el0);
      var rects = rng.getClientRects();
      var tops = [];
      for (var i = 0; i < rects.length; i++) {
        if (rects[i].height < 1) continue;
        var tp = Math.round(rects[i].top * 2) / 2;
        if (!tops.length || Math.abs(tops[tops.length - 1] - tp) > 1) tops.push(tp);
      }
      nLines = Math.max(1, tops.length);
      if (tops.length >= 2) measured = Math.round((tops[tops.length - 1] - tops[0]) / (tops.length - 1));
    } catch (e) { nLines = 1; }
    var lhShow = measured || Math.round(lhPx);
    if (EDIT.tools && EDIT.tools.lhm) {
      EDIT.tools.lhm.textContent = lhShow + 'px';
      EDIT.tools.lhm.title = '字級 ' + Math.round(fs) + 'px × ' + (Math.round(lhShow / fs * 100) / 100) +
        '（' + nLines + ' 行實際測量）';
    }
    if (EDIT.tools && EDIT.tools.lsx && document.activeElement !== EDIT.tools.lsx) {
      EDIT.tools.lsx.value = (Math.round(ls * 10) / 10) || '';
    }
    if (EDIT.tools && EDIT.tools.lsm) {
      EDIT.tools.lsm.textContent = (Math.round(ls * 10) / 10) + 'px';
    }
    if (EDIT.tools && EDIT.tools.rsl) {
      EDIT.tools.rsl.value = Math.min(300, Math.max(100, Math.round(lhShow / fs * 100)));
      EDIT.tools.rslv.textContent = (Math.round(lhShow / fs * 100) / 100) + '×';
    }
  }

  function setLineHeight(mult) {
    var t0 = ensureTarget();
    if (!t0) return;
    mult = parseFloat(mult);
    if (!mult || mult < 1 || mult > 3) { setMsg('行距請填 1～3 之間（1.7 就是網站預設）', false); return; }
    mult = Math.round(mult * 100) / 100;
    applyStyles(t0.sel, { 'line-height': String(mult) }, '行距 → ' + mult + ' 倍（' + t0.name + '）');
    if (EDIT.tools && EDIT.tools.rsl) EDIT.tools.rsl.value = Math.round(mult * 100);
    measureSpacing();
  }

  function setLetterSpacing(v) {
    var t0 = ensureTarget();
    if (!t0) return;
    v = String(v || '').trim();
    if (v === '') {
      var st = {}; try { st = JSON.parse(EDIT.state) || {}; } catch (e) { st = {}; }
      if (st[t0.sel]) delete st[t0.sel]['letter-spacing'];
      EDIT.state = JSON.stringify(st);
      var t = (t0.el && t0.el.style) ? t0.el : resolveEl(t0.sel);
      if (t && t.style) t.style.removeProperty('letter-spacing');
      setMsg('已清除字距（記得按儲存）', true);
      markDirty();
      measureSpacing();
      return;
    }
    var px = parseFloat(v);
    if (isNaN(px) || px < -3 || px > 20) { setMsg('字距請填 -3 ～ 20 之間', false); return; }
    px = Math.round(px * 10) / 10;
    applyStyles(t0.sel, { 'letter-spacing': px + 'px' }, '字距 → ' + px + 'px（' + t0.name + '）');
    measureSpacing();
  }

  /* ===== 2026-12-06 v58 孝瓏：「字級的部分應該要顯示插入點所在文字的字級數字，沒有插入點時不顯示數字」=====
     - 有插入點（或剛點選的文字區塊）→ 顯示該元素的實際字級（computed font-size，四捨五入）
     - 沒有插入點 → 清空（只留 placeholder「字級」），不要留上一次的殘值 */
  function liveCaretEl() {
    var bar = EDIT && EDIT.bar;
    /* ① 焦點真的落在可編輯元素上 ＝ 有插入點（最可靠的判斷） */
    var a = document.activeElement;
    if (a && a.isContentEditable && bar && !bar.contains(a)) return a;
    /* ② 有「反白選取」也算有對象（使用者正在選一段字，準備改它） */
    var sel = window.getSelection();
    if (sel && sel.rangeCount && !sel.isCollapsed && String(sel).trim()) {
      var n = sel.getRangeAt(0).startContainer;
      var e = (n && n.nodeType === 1) ? n : (n ? n.parentNode : null);
      while (e && e !== document.body && e !== document.documentElement) {
        if (e.nodeType === 1 && (e.isContentEditable || e.getAttribute('data-u4ie') === '1')) return e;
        e = e.parentNode;
      }
    }
    /* ③ 只是「游標殘留」在別處（焦點已跑到 body／工具列，沒有實際插入點）→ 回空值
          2026-12-06 v58：焦點離開後 Selection 仍會停在原文字上，不能拿它當「有插入點」。 */
    return null;
  }

  /* ===== 2026-12-06 v63 孝瓏：「字級要顯示插入點所在文字的字級數字，沒有插入點時不顯示」
     ⛔ 舊版：拿 liveCaretEl() 的「容器」（常常是整行 <li> 或 .unit）去量字級，
        再加一條「LI 就往內找第一個 a/span」的猜測規則
        → 點到行內 15px 的 ↗ 連結，顯示的卻是整行的 16px（不是插入點所在文字）
     ✅ 新版：直接量「插入點所在的那個文字節點」的字級（Range 定位 + 逐層往上找最精確的）
        1) 有反白選取 → 取選取起點的文字節點
        2) 有插入點 → 用 caretRangeFromPoint / 目前的 Range.startContainer
        3) 都沒有 → 清空（不顯示數字） */
  function caretTextNode() {
    var sel = window.getSelection();
    if (!sel || !sel.rangeCount) return null;
    var rng = sel.getRangeAt(0);
    var n = rng.startContainer;
    if (!n) return null;
    if (n.nodeType === 3) return { node: n, offset: rng.startOffset };
    /* 元素節點（空的 li / 空行）→ 沒有文字節點，回傳元素本身 */
    return { node: n, offset: 0, isEl: true };
  }

  function fontSizeAtCaret() {
    var info = caretTextNode();
    if (!info || !info.node) return 0;
    var el = null;
    /* ① 先用「滑鼠點到的元素」的實際字級（最貼近使用者眼睛看到的字）
       2026-12-06 v63：點行內的 ↗（15px）時，瀏覽器把 caret 放到外層 span（16px）
       → 用 lastHitEl 補正，顯示的才是插入點那附近實際的字級 */
    if (EDIT && EDIT.lastHitEl && EDIT.lastHitEl.isConnected) {
      var hf = 0;
      try { hf = parseFloat(getComputedStyle(EDIT.lastHitEl).fontSize) || 0; } catch (e) { hf = 0; }
      if (hf) return hf;
    }
    if (info.node.nodeType === 3) {
      /* 文字節點 → 直接量它的 parentElement（這就是「插入點所在文字」最精確的容器） */
      el = info.node.parentElement;
      /* 若父層是「包整行」的容器（li/.unit）而實際字級寫在行內 span/a 上，
         量到的仍是父層 → 但文字節點自己的 computed font-size 就是父層算出來的實際值，
         所以這裡已經是正確的「這段文字實際顯示的字級」 */
    } else {
      el = info.node;
    }
    if (!el) return 0;
    var fs = 0;
    try { fs = parseFloat(getComputedStyle(el).fontSize) || 0; } catch (e) { fs = 0; }
    return fs;
  }

  function syncFontSizeBox() {
    if (!EDIT || !EDIT.tools || !EDIT.tools.fsx) return;
    var box = EDIT.tools.fsx;
    /* 使用者正在輸入 → 不要蓋掉他打的字 */
    if (document.activeElement === box) return;
    var elx = liveCaretEl();
    if (!elx) { box.value = ''; return; }         /* 沒有插入點 → 不顯示數字 */
    var fs = fontSizeAtCaret();
    if (!fs) {
      try { fs = parseFloat(getComputedStyle(elx).fontSize) || 0; } catch (e) { fs = 0; }
    }
    box.value = fs ? String(Math.round(fs)) : '';
  }

  /* ===== 2026-12-07 v77 孝瓏：「字距也要顯示目前字距，插入點在文字的時候」=====
     跟字級同一個規格：
       - 有插入點（或反白選取）→ 顯示「插入點那段文字」實際的 letter-spacing
       - 沒有插入點 → 清空（只留 placeholder「字距」），不留上一次的殘值
     實測常見情況：網站沒有特別寫 letter-spacing → computed 是 "normal" → 顯示 0（＝目前沒有加字距） */
  function letterSpacingAtCaret(elx) {
    var el = null;
    var info = caretTextNode();
    if (info && info.node) {
      el = (info.node.nodeType === 3) ? info.node.parentElement : info.node;
    }
    /* 跟字級一樣：優先用「滑鼠點到的那個元素」，最貼近眼睛看到的字 */
    if (EDIT && EDIT.lastHitEl && EDIT.lastHitEl.isConnected) el = EDIT.lastHitEl;
    if (!el) el = elx;
    if (!el) return null;
    var v = '';
    try { v = getComputedStyle(el).letterSpacing || ''; } catch (e) { v = ''; }
    if (!v || v === 'normal') return 0;
    var px = parseFloat(v);
    return isNaN(px) ? 0 : Math.round(px * 10) / 10;
  }

  function syncLetterSpacingBox() {
    if (!EDIT || !EDIT.tools || !EDIT.tools.lsx) return;
    var box = EDIT.tools.lsx;
    if (document.activeElement === box) return;      /* 她正在打字 → 不要蓋掉 */
    var elx = liveCaretEl();
    if (!elx) { box.value = ''; return; }            /* 沒有插入點 → 不顯示 */
    var px = letterSpacingAtCaret(elx);
    box.value = (px === null) ? '' : String(px);
  }

  /* ===== 2026-12-07 v97 孝瓏：「標題樣式也要顯示插入點位置文字的格式」=====
     跟字級／字距同一個規格：插入點在哪種文字上 → 下拉就顯示那個格式的名稱；
     沒有插入點就回到「標題樣式」。
     判斷順序（跟 pickSel 一致，但更精確）：
       H1                → 大標題框（h1）
       .unit[data-label] → 小標題框（彩色標題框）
       .unit（無 label） → 橫線標題
       .crumb / 其他     → 一般文字 */
  /* ===== 2026-12-07 v98c 孝瓏抓到的兩個誤判 =====
     ⛔ 舊版規則錯兩處：
        ① 「片頭曲」是 `li > span.role`（橫線標題寫法：上面一條線）→ 被當成「一般文字」
        ② 「不一樣的禮物」是 `.unit`（大標題框）→ 舊版「有 data-label 就叫小標題框」，
           但真正的小標題框是 `.unit.sm`（哥哥姐姐）；`.unit` 是**大標題框**
     ✅ 改成依實際 HTML/CSS 判斷：
        h1                      → 大標題框
        .unit.sm                → 小標題框
        .unit.ad（含 .role 橫線）→ 橫線標題
        .unit（其餘）           → 大標題框
        span.role / .r-intro .role → 橫線標題
        其他                    → 一般文字 */
  function styleAtCaret() {
    var el = null;
    var info = caretTextNode();
    if (info && info.node) el = (info.node.nodeType === 3) ? info.node.parentElement : info.node;
    if (EDIT && EDIT.lastHitEl && EDIT.lastHitEl.isConnected) el = EDIT.lastHitEl;
    if (!el) el = liveCaretEl();
    if (!el || !el.closest) return '';
    try {
      if (el.closest('.u4ie-bar')) return '';
      if (el.tagName === 'H1' || el.closest('h1')) return 'lg';
      /* 橫線標題：片頭曲／片尾曲（li > span.role），或 .unit.ad */
      /* ===== 2026-12-07 v98d 孝瓏：「橫線上的文字才算橫線標題，橫線下的曲目算一般文字」=====
         ⛔ 舊版：只要落在 .r-intro / .r-outro / .role 裡面就回「橫線標題」
            → 但「片頭曲」下面是同一行的曲目連結（Children Clownery…），也被算成橫線標題。
         ✅ 只有「片頭曲／片尾曲」那三個字本身（.role 元素內）才是橫線標題；
            同一行下面的曲目／作者／括號標記 → 一般文字。 */
      /* 孝瓏 2026-12-07 定案：片頭曲、片尾曲都是橫線標題（只要游標在那幾個字上）；
         同一行下面的曲目（Coconut Island…）＝一般文字。 */
      if (el.closest('.role')) return 'hr';
      /* 反白選取時，取選取起點所在的 .role（只有在 .role 內才算） */
      var rg0 = null;
      try { rg0 = window.getSelection().getRangeAt(0); } catch (e) { rg0 = null; }
      if (rg0 && !rg0.collapsed) {
        var sn = rg0.startContainer;
        var se = (sn && sn.nodeType === 3) ? sn.parentElement : sn;
        if (se && se.closest && se.closest('.role')) return 'hr';
      }
      var u = el.closest('.unit');
      if (u) {
        if (u.classList.contains('ad')) return 'hr';   /* 廣告後片段＝橫線標題 */
        if (u.classList.contains('sm')) return 'sm';   /* 小標題框：哥哥姐姐 */
        return 'lg';                                    /* 大標題框：不一樣的禮物／三隻麻雀 */
      }
      /* 點在空行上 → 它自己就是編輯容器，用「下一個/上一個有意義的兄弟」判斷不保險，回一般文字 */
      return 'text';
    } catch (e) { return ''; }
  }

  function syncStyleBox() {
    if (!EDIT || !EDIT.tools || !EDIT.tools.boxSelValue) return;
    var lbl = { text: '一般文字', hr: '橫線標題', sm: '小標題框', lg: '大標題框' };
    var k = styleAtCaret();
    EDIT.tools.boxSelValue.textContent = lbl[k] || '標題樣式';
    if (EDIT.tools.boxKind) EDIT.tools.boxKind = k || '';
  }

  function syncSliders(t) {
    if (!EDIT || !EDIT.tools || !t || !t.style) return;
    var w = parseInt(t.style.width || '0', 10) || Math.round(t.getBoundingClientRect().width);
    var h = parseInt(t.style.height || '0', 10) || Math.round(t.getBoundingClientRect().height);
    var rw = EDIT.tools.rw, rh = EDIT.tools.rh;
    if (rw) { rw.value = Math.min(1200, Math.max(60, w)); EDIT.tools.rwv.textContent = rw.value + 'px'; }
    if (rh) { rh.value = Math.min(200, Math.max(16, h)); EDIT.tools.rhv.textContent = rh.value + 'px'; }
    var fsz = Math.round(parseFloat(getComputedStyle(t).fontSize) || 16);
    if (EDIT.tools.rf) { EDIT.tools.rf.value = Math.min(60, Math.max(10, fsz)); EDIT.tools.rfv.textContent = fsz + 'px'; }
    syncFontSizeBox();      /* v58：只顯示插入點所在文字的字級；沒有插入點就清空 */
    syncStyleBox();         /* v97：標題樣式也顯示插入點所在文字的格式 */
    syncLetterSpacingBox(); /* v77：字距也顯示插入點那段文字的實際字距 */
    measureSpacing();
  }

  function resetFontSize() {
    var t0 = ensureTarget();
    if (!t0) return;
    var st = {}; try { st = JSON.parse(EDIT.state) || {}; } catch (e) { st = {}; }
    delete st[t0.sel];
    EDIT.state = JSON.stringify(st);
    var t = (t0.el && t0.el.style) ? t0.el : resolveEl(t0.sel);
    if (t && t.style) {
      ['font-size', 'width', 'height', 'padding', 'line-height', 'letter-spacing', 'border-radius'].forEach(function (k) {
        t.style.removeProperty(k);
      });
      t.removeAttribute('style');
    }
    EDIT.fsTarget = null;
    markSelEl(null);
    setMsg('已還原這個區塊的大小（記得按儲存）', true);
    markDirty();
  }

  /* ---------- 連結小視窗（2026-12-01 孝瓏：一條橫線；站內可打字搜尋，右邊才有取消連結） ---------- */
  function normalizeUrl(u) {
    u = (u || '').trim();
    if (!u) return '';
    if (/^(https?:|mailto:|\/|#|\.\.?\/)/i.test(u)) return u;
    return 'https://' + u;
  }
  function openLinkPop(target, selText, href0, forceFull) {
    closePop();
    EDIT.popLinkA = target || null;   /* v65：記住這個框是為哪個連結開的 */
    var pop = el('div', 'u4ie-pop');
    /* ===== v94 修正：面板一建立就登記成 EDIT.pop =====
       ⛔ 舊版在函式最後才 `EDIT.pop = pop`，但 mini 模式會走 buildMini 分支並提前 return，
          導致 EDIT.pop 永遠沒被設定 → 全域外點關閉判斷 `EDIT.pop !== pop` 直接 return，面板關不掉。 */
    EDIT.pop = pop;
    /* ===== 2026-12-06 v60 孝瓏：「點鉛筆時要出現像這樣」→ 參考圖是「文字 / 連結」兩欄位 =====
       文字：目前被選取的文字（唯讀顯示）；連結：網址輸入框（已有連結就先把網址填好） */
    /* ===== 2026-12-07 v94 孝瓏（附圖）：「插入點在連結文字時應該出現第一張的彈窗（網址＋✏️＋🗑）；
       按了鉛筆才出現第二張（文字／連結兩欄＋套用）」=====
       ① 游標停在連結上（autoLinkPop）→ 小卡：網址（截斷顯示）＋ ✏️（開啟完整設定）＋ 🗑（取消連結）
       ② 按 ✏️ → 切換成完整設定（文字 / 連結 / 套用）
       ③ 在別處選取文字按工具列 🔗 → 直接開完整設定（維持原行為） */
    if (forceFull) href0 = href0 || '';
    pop.classList.add((href0 && !forceFull) ? 'u4ie-pop-mini' : 'u4ie-pop-full');
    var inp = null;                    /* 完整設定的網址輸入框（mini 模式沒有） */

    /* ===== 2026-12-07 v94 孝瓏（附圖）=====
       「插入點在連結文字時應該要出現第一張的彈窗（網址＋✏️＋🗑），按了鉛筆才出現第二張（文字／連結＋套用）」 */
    function buildMini() {
      pop.innerHTML = '';
      pop.classList.add('u4ie-pop-mini');
      pop.classList.remove('u4ie-pop-full');
      var mrow = el('div', 'u4ie-mini');
      var mlink = el('a', 'u4ie-mini-url', href0);
      mlink.href = href0; mlink.target = '_blank'; mlink.rel = 'noopener';
      mlink.title = href0;
      mlink.addEventListener('mousedown', function (ev) { ev.stopPropagation(); });
      mlink.onclick = function (ev) {
        ev.preventDefault(); ev.stopPropagation();
        try { window.open(href0, '_blank', 'noopener'); } catch (e) {}
      };
      mrow.appendChild(mlink);

      var mpen = el('button', 'u4ie-mini-btn', '✏️');
      mpen.type = 'button'; mpen.title = '編輯這個連結';
      mpen.setAttribute('aria-label', '編輯連結');
      mpen.onmousedown = function (ev) { ev.preventDefault(); ev.stopPropagation(); };
      mpen.onclick = function (ev) {
        ev.preventDefault(); ev.stopPropagation();
        buildFull();
        try { placePop(); } catch (e) {}
        try { if (inp) { inp.focus(); inp.select && inp.select(); } } catch (e) {}
      };
      mrow.appendChild(mpen);

      var mdel = el('button', 'u4ie-mini-btn u4ie-mini-del', '🗑');
      mdel.type = 'button'; mdel.title = '取消這段文字的連結（文字保留）';
      mdel.setAttribute('aria-label', '取消連結');
      mdel.onmousedown = function (ev) { ev.preventDefault(); ev.stopPropagation(); };
      mdel.onclick = function (ev) {
        ev.preventDefault(); ev.stopPropagation();
        closePop(); toolUnlink();
      };
      mrow.appendChild(mdel);
      pop.appendChild(mrow);
    }

    /* ---- 完整設定：文字 / 連結 / 套用 ---- */
    function buildFull() {
      pop.innerHTML = '';
      pop.classList.remove('u4ie-pop-mini');
      pop.classList.add('u4ie-pop-full');
      var ttl = el('div', 'u4ie-pttl', '連結設定');
      pop.appendChild(ttl);
      if (selText && selText.trim()) {
        var rowT = el('div', 'u4ie-prow');
        rowT.appendChild(el('span', 'u4ie-plbl', '文字'));
        rowT.appendChild(el('span', 'u4ie-pval', selText.length > 42 ? selText.slice(0, 42) + '…' : selText));
        pop.appendChild(rowT);
      }
      var rowL = el('div', 'u4ie-prow');
      rowL.appendChild(el('span', 'u4ie-plbl', '連結'));
      pop.appendChild(rowL);

      var line = el('div', 'u4ie-line');
      rowL.appendChild(line);
      var box = document.createElement('input');
      box.type = 'text'; box.value = href0 || '';
      box.placeholder = '打字搜尋站內頁面，或貼外部網址 https://…';
      if (href0) { box.title = '這段文字目前的連結'; }
      line.appendChild(box);
      inp = box;

      var ok = el('button', 'u4ie-pok', '✏️');
      ok.type = 'button';
      ok.title = '套用這個連結';
      ok.setAttribute('aria-label', '套用');
      line.appendChild(ok);

      var hasLink = !!(target && (target.tagName === 'A' || (target.closest && target.closest('a')) || href0));
      var del = el('button', 'u4ie-pdel', '🗑');
      del.type = 'button';
      del.title = '取消這段文字的連結（文字保留）';
      del.setAttribute('aria-label', '取消連結');
      if (!hasLink) { del.classList.add('u4ie-off'); del.disabled = true; }
      else del.onclick = function () { closePop(); toolUnlink(); };
      line.appendChild(del);
      pop.appendChild(line);

      var sul = el('ul', 'u4ie-sug');
      pop.appendChild(sul);

      ok.onclick = function () {
        var v = box.value.trim();
        if (!v) { closePop(); return; }
        closePop();
        applyLink(target, selText, normalizeUrl(v));
      };
      box.addEventListener('input', function () {
        var t = box.value.trim();
        sul.innerHTML = '';
        if (/^(https?:|mailto:|\/|#|\.\.?\/)/i.test(t) || (!t)) return;
        elAssureIndex(function (list) {
          var tl = t.toLowerCase();
          list.filter(function (it) {
            return (it.label || '').toLowerCase().indexOf(tl) >= 0 ||
                   (it.url || '').toLowerCase().indexOf(tl) >= 0 ||
                   (it.sub || '').toLowerCase().indexOf(tl) >= 0;
          }).slice(0, 8).forEach(function (it) {
            var li = el('li', 'u4ie-si');
            li.appendChild(el('div', 'u4ie-sit', it.label || it.url || ''));
            li.appendChild(el('div', 'u4ie-sis', it.sub || it.url || ''));
            li.onmousedown = function (ev) {
              ev.preventDefault();
              closePop();
              applyLink(target, selText, normalizeUrl(it.url || ''));
            };
            sul.appendChild(li);
          });
        });
      });
      box.addEventListener('keydown', function (e) {
        if (e.key === 'Enter') { e.preventDefault(); ok.click(); return; }
        if (e.key === 'Escape') closePop();
      });
    }
    function elAssureIndex(cb) {
      if (EDIT.siteIndex) return cb(EDIT.siteIndex);
      if (EDIT._siteLoading) return;
      EDIT._siteLoading = 1;
      fetch('/search-index.json', { cache: 'force-cache' })
        .then(function (r) { return r.json(); })
        .then(function (d) {
          var arr = (d && (d.items || d.pages || d)) || [];
          if (!Array.isArray(arr)) arr = [];
          EDIT.siteIndex = arr.filter(function (x) { return x && (x.url || x.href); }).map(function (x) {
            return { url: x.url || x.href, label: x.label || x.title || '', sub: x.sub || '' };
          });
          EDIT._siteLoading = 0;
          cb(EDIT.siteIndex);
        }, function () { EDIT._siteLoading = 0; cb([]); });
    }

    document.body.appendChild(pop);
    if (href0 && !forceFull) { buildMini(); } else { buildFull(); }

    document.body.appendChild(pop);
    /* ===== 2026-12-07 v86 孝瓏（第 2 次）：「連結設定的框應該那行文字下面，而不是畫面的左下」=====
       ⛔ 舊 bug：openLinkPop 是從 Ctrl+K／工具列叫出來的，此時 browser 不一定有「選取範圍」；
          placePop() 先看 window.getSelection()（空、rect 全 0）→ 再退回 target.getBoundingClientRect()，
          但 target 是「可編輯的整行容器」＝整個螢幕寬、x=0 → 面板跑到 x=0（畫面左下邊）。
          她截圖裡「文字」那行顯示的是行內連結文字，就是這個原因。
       ✅ 修法：① target 若含 <a>，改用「那個連結自己的文字范围」量位置（不用整行）
                ② 面板寬度固定 460px（overflow-x auto），不靠 offsetWidth 量到 0
                ③ 一律以「這段文字的左線」對齊，並夾在視窗內 */
    function targetTextRect(tg) {
      if (!tg) return null;
      var a = null;
      try { a = (tg.tagName === 'A') ? tg : (tg.querySelector ? tg.querySelector('a[href]') : null); } catch (e) {}
      var n = a || tg;
      if (n && n.getClientRects) {
        var rs = n.getClientRects();
        if (rs && rs.length) return { left: rs[0].left, right: rs[0].right, top: rs[0].top, bottom: rs[rs.length - 1].bottom, width: rs[0].width, height: rs[0].height };
      }
      var b = n.getBoundingClientRect ? n.getBoundingClientRect() : null;
      if (!b) return null;
      /* 元素太寬（整行容器）→ 收到它第一個行內子元素為止 */
      if (b.width > window.innerWidth * 0.6) {
        var kids = n.childNodes;
        for (var i = 0; i < (kids ? kids.length : 0); i++) {
          var k = kids[i];
          if (k.nodeType === 1 && k.getClientRects) {
            var kr = k.getClientRects();
            if (kr && kr.length) return { left: kr[0].left, right: kr[0].right, top: kr[0].top, bottom: kr[kr.length - 1].bottom, width: kr[0].width, height: kr[0].height };
          }
        }
      }
      return b;
    }
    /* 2026-12-01 孝瓏：加連結的框要出現在「被選取的文字」下面（不是工具列下面） */
    function placePop() {
      var pw = pop.offsetWidth || 460, ph = pop.offsetHeight || 0;
      var vw = window.innerWidth, vh = window.innerHeight;
      var barH = (EDIT.bar && EDIT.bar.getBoundingClientRect().height) || 0;
      var r = null;
      try {
        var s = window.getSelection();
        if (s && s.rangeCount && !s.getRangeAt(0).collapsed) r = s.getRangeAt(0).getBoundingClientRect();
      } catch (e) { r = null; }
      if (!r || (!r.width && !r.height)) {
        r = targetTextRect(target);
      }
      /* v86：選取範圍若橫跨整行（很寬）→ 也用文字範圍修正 */
      if (r && r.width > vw * 0.6) {
        var tr2 = targetTextRect(target);
        if (tr2 && tr2.width && tr2.width < r.width) r = tr2;
      }
      var left, top;
      if (r && (r.width || r.height)) {
        /* ===== 2026-12-07 v79 孝瓏：「連結設定應該在該文字下面，而不是角落」=====
           舊 bug：文字框選取區 rect 寬度可能連到整個容器的右緣（＜螢幕寬）→
                   left = r.left、但 pop 寬 460 放不下時被 Math.max 推成 12 → 跑到畫面左邊角落。
           ✅ 改成：以「實際文字範圍」為主（Range 逐字 rect ＋ 目標元素文字 rect 取交集），
                   並用「不越界」的方式夾在文字下方。 */
        var aL = r.left, aR = r.right;
        try {
          var rg = window.getSelection && window.getSelection().rangeCount ? window.getSelection().getRangeAt(0) : null;
          if (rg && !rg.collapsed) {
            var rects = rg.getClientRects();
            if (rects && rects.length) {
              var t0r = rects[0], t1r = rects[rects.length - 1];
              aL = Math.min(aL, t0r.left); aR = Math.min(aR, t0r.right);
              r = { left: t0r.left, right: t0r.right, top: t1r.top, bottom: t1r.bottom, width: t0r.width, height: t1r.height };
            }
          }
        } catch (e2) {}
        /* 夾在「這行文字」的左右之間，但不超出視窗；放不下才往左擴 */
        /* v86：以這段文字的左線對齊；放不下才往左推，最後才貼左邊 */
        var want = r.left;
        if (want + pw > vw - 12) want = vw - pw - 12;
        if (want < 12) want = 12;
        left = want;
        top = r.bottom + 6;                       /* 選取文字的下面 */
        /* 下面空間不夠 → 才翻到上面 */
        if (top + ph > vh - 12) {
          var up = r.top - ph - 6;
          top = (up >= barH + 6) ? up : Math.max(barH + 6, vh - ph - 12);
        }
        if (top < barH + 6) top = barH + 6;
      } else {
        /* 真的量不到位置（選取已消失）→ 至少靠文字框中心，不要跑到角落 */
        var bx = (EDIT.trackBox && EDIT.trackBox.box && EDIT.trackBox.box.getBoundingClientRect)
          ? EDIT.trackBox.box.getBoundingClientRect() : null;
        if (!bx) { bx = targetTextRect(target); }
        left = bx ? Math.max(12, Math.min(vw - pw - 12, bx.left)) : Math.max(12, (vw - pw) / 2);
        top = bx ? Math.min(vh - ph - 12, bx.top + 48) : barH + 8;
      }
      pop.style.left = left + 'px';
      pop.style.top = top + 'px';
    }
    placePop();
    /* 捲動／視窗縮放時跟著選取文字跑 */
    function rePlace() { if (EDIT && EDIT.pop === pop) placePop(); }
    window.addEventListener('scroll', rePlace, true);
    window.addEventListener('resize', rePlace);
    EDIT.popUn = rePlace;
    pop.addEventListener('mousedown', function (ev) { ev.stopPropagation(); });
    /* ===== 2026-12-06 v60 孝瓏：「我點其他地方它都不會消失，應該要點其它處就會消失」=====
       ✅ 全域 mousedown 判斷：點到視窗外面（也不在工具列上）→ 立刻關閉。
          工具列上的按鈕不關（按「連結」是切換用，交給 toolLink 自己處理）。 */
    try { if (EDIT && EDIT.popOut) document.removeEventListener('mousedown', EDIT.popOut, true); } catch (e) {}
    /* ⚠️ 只有一個出口：用 reason 記錄「為什麼不關」，避免多個 return 造成面板關不掉的隱形 bug */
    EDIT.popOut = function (ev) {
      /* 單一出口設計：用 reason 記錄「不關」的原因，函式最後只有一個 closePop() */
      var reason = '';
      if (!EDIT) reason = 'noEdit';
      else if (EDIT.pop !== pop) reason = 'notYours';
      else if (pop.contains(ev.target)) reason = 'inPop';
      else if (EDIT.bar && EDIT.bar.contains(ev.target)) reason = 'inBar';
      if (!reason) {
        try {
          if (pop.classList.contains('u4ie-pop-mini')) {
            var a0 = (ev.target && ev.target.closest) ? ev.target.closest('a[href]') : null;
            var ta = EDIT.popLinkA;
            if (a0 && ta && (a0 === ta || (ta.contains && ta.contains(a0)))) reason = 'sameLink';
          }
        } catch (e) {}
      }
      if (reason) return;
      closePop();
      /* v94d：記住「使用者主動關閉」→ 之後即使游標被移到別處，也不要自動彈回來，
         直到使用者自己再點連結文字。 */
      if (EDIT) {
        var _ta2 = EDIT.popLinkA;
        EDIT._respectA = _ta2 || null;
        EDIT._respectClose = 1;
        EDIT._selAt = 0;
        EDIT._noAutoPop = 0;
      }
    };
    /* v94：紀錄「開啟時」的時間與路徑，debug 用（mini 模式點別處若沒關，能一眼看出是哪條路徑） */
    document.addEventListener('mousedown', EDIT.popOut, true);
    /* v94b：小卡模式不搶焦點（搶焦點會把游標移出連結、面板立刻關掉，看起來「按了連結反而消失」） */
    if (inp) {
      inp.addEventListener('focus', function () { setTimeout(rePlace, 0); });
      inp.focus();
    }

    /* ---- 站內頁面索引（打字搜尋） ---- */
    var site = EDIT.siteIndex || null;   /* [{url,label,sub}] */
    var loading = false;
    function ensureIndex(cb) {
      if (site) return cb(site);
      if (loading) return;
      loading = true;
      setHint('正在讀取站內頁面清單…');
      fetch(LOCAL_BASE + '/siteindex', { cache: 'no-store' })
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (j) {
          loading = false;
          if (j && j.items) { site = EDIT.siteIndex = j.items; baseHint(); cb(site); }
          else setHint('站內清單讀不到（仍可直接貼網址）');
        })
        .catch(function () { loading = false; setHint('站內清單讀不到（仍可直接貼網址）'); });
    }

    var items = [], active = -1;
    function renderSug(list) {
      sug.innerHTML = '';
      items = list || []; active = -1;
      items.slice(0, 30).forEach(function (it, i) {
        var li = el('li', null, it.label || it.url);
        if (it.sub) li.appendChild(el('span', 'u4ie-su', it.sub));
        li.dataset.i = String(i);
        li.onmousedown = function (ev) { ev.preventDefault(); choose(i); };
        sug.appendChild(li);
      });
    }
    function moveActive(d) {
      if (!items.length) return;
      active = (active + d + items.length) % items.length;
      [].slice.call(sug.children).forEach(function (li, i) { li.classList.toggle('on', i === active); });
      var on = sug.children[active];
      if (on && on.scrollIntoView) on.scrollIntoView({ block: 'nearest' });
    }
    function choose(i) {
      var it = items[i]; if (!it) return;
      var u = it.url;
      EDIT._applying = 1;      /* v66：套用網址期間不要被 autoLinkPop 重彈 */
      closePop();
      applyLink(target, selText, u);
      setTimeout(function () { if (EDIT) EDIT._applying = 0; }, 450);
    }

    function q() {
      var t = inp.value.trim();
      /* 看起來是網址 → 不用搜尋 */
      if (/^(https?:|mailto:|\/|#|\.\.?\/)/i.test(t) || (!t)) { renderSug([]); return; }
      ensureIndex(function (list) {
        var tl = t.toLowerCase();
        var hits = list.filter(function (it) {
          return (it.label || '').toLowerCase().indexOf(tl) >= 0 ||
                 (it.url || '').toLowerCase().indexOf(tl) >= 0 ||
                 (it.sub || '').toLowerCase().indexOf(tl) >= 0;
        });
        renderSug(hits);
      });
    }

    ok.onclick = function () {
      var v = inp.value.trim();
      /* 有選到建議項 → 用它 */
      if (active >= 0 && items[active]) { choose(active); return; }
      if (!v) { closePop(); return; }
      var url = normalizeUrl(v);
      closePop();
      applyLink(target, selText, url);
    };

    inp.addEventListener('input', q);
    inp.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowDown') { e.preventDefault(); moveActive(1); return; }
      if (e.key === 'ArrowUp') { e.preventDefault(); moveActive(-1); return; }
      if (e.key === 'Enter') { e.preventDefault(); ok.click(); return; }
      if (e.key === 'Escape') closePop();
    });

    /* 開窗就預載清單（打字才有得選） */
    ensureIndex(function () { if (inp.value.trim()) q(); });

    EDIT.pop = pop;
  }
  /* ===== 2026-12-06 v65：自動打開連結設定框 =====
     插入點（游標）停在「已有連結的文字」上 → 立刻顯示連結編輯框，並帶出該網址。
     - 只在「游標收合（沒反白）」時自動開；正在反白選字不干擾
     - 使用者剛關掉（✕／點別處）→ 記住那一個 <a>，游標還在同一個連結上就不重開（避免一直彈） */
  function breakLink() {
    EDIT.linkPopOff = null;
  }

  function autoLinkPop() {
    if (!EDIT || !EDIT.bar) return;
    /* ===== 2026-12-07 v93 孝瓏：「選取時應該要相通，碰到空行就選取不下去」=====
       ⛔ 舊版：只要游標落進連結就自動開連結面板；面板的輸入框會搶焦點，
          按著滑鼠拖曳／Shift 延伸選取經過連結時，選取整段被清掉 → 看起來「碰到就選不下去」。
       ✅ 攔截條件（任一成立就不自動開面板，改為「點一下連結」才開）：
          ① 有反白選取（不是收合的插入點）
          ② 滑鼠仍按著（錄影中 dragSelecting）
          ③ Shift 鍵被按住（Shift 延伸選取）
          ④ 剛剛（700ms 內）發生過 shift 點擊
          ⑤ 3 秒內發生過選取（使用者正在挑文字） */
    if (EDIT._noAutoPop) return;
    if (EDIT._dragSel || EDIT._keepSel) return;
    if (EDIT._shiftDown) return;
    if (EDIT._shiftAt && Date.now() - EDIT._shiftAt < 700) return;
    if (EDIT._selAt && Date.now() - EDIT._selAt < 3000) return;
    if (EDIT._applying) return;                                          /* v66：正在套用網址 */
    /* ===== v94f 定案（孝瓏：「點其他地方才消失」）=====
       使用者主動關掉面板後，進入「尊重關閉」狀態：
         - 只有「真的點到連結文字」(mousedown 落在 a[href]) 才解除並重新開啟
         - 單純 selectionchange（游標被瀏覽器移動）一律不自動彈
       這樣關掉就不會自己回來；但點連結照樣會出現（含同一段連結）。 */
    if (EDIT._respectClose) {
      if (EDIT._clickOnLink) { EDIT._respectClose = 0; EDIT._respectA = null; EDIT._clickOnLink = null; }
      else return;
    }
    /* v92：冷卻只看「剛關掉的是不是同一段連結」——同一段且還在冷卻期 → 不重彈；
       游標離開過（或換到別的連結）→ 立刻可以再開 */
    var _sel0 = window.getSelection();
    var _a0 = null;
    try {
      if (_sel0 && _sel0.rangeCount) {
        var _n0 = _sel0.getRangeAt(0).startContainer;
        var _e0 = (_n0 && _n0.nodeType === 1) ? _n0 : (_n0 ? _n0.parentElement : null);
        _a0 = (_e0 && _e0.closest) ? _e0.closest('a[href]') : null;
      }
    } catch (e) {}
    if (EDIT.lastPopA && _a0 !== EDIT.lastPopA) {
      /* 游標已離開「剛關掉的那段連結」→ 解除冷卻與記憶 */
      EDIT.lastPopA = null; EDIT.popCloseAt = 0;
    }
    /* ===== 2026-12-07 v94c 孝瓏：「點其他地方才消失」=====
       ⛔ 舊版（v92）為了解決「再放回連結不出現」，把冷卻整個拿掉 →
          使用者點別處關掉後，游標其實還停在連結上（點空白處不會移走游標），
          下一個 selectionchange 就又把面板開回來 → 看起來「關不掉」。
       ✅ 改成：尊重使用者的關閉動作 —— 關掉後「同一段連結 + 游標沒離開過」就不再自動重開；
          游標離開那段連結（或移到別的連結）→ 立刻恢復（滿足「再放回連結文字就出現」）。 */
    /* ⚠️ 順序很重要：原本先判斷 _a0===_respectA → return，才做「游標離開就解除」，
       所以永遠解除不了（游標一直在同一段連結），面板關掉後又被開回來。
       ✅ 改成先解除（游標離開）再判斷是否尊重。 */
    if (EDIT._respectA && _a0 !== EDIT._respectA) { EDIT._respectA = null; EDIT._respectClose = 0; }
    if (EDIT._respectClose && EDIT._respectA && _a0 && _a0 === EDIT._respectA) return;
    /* 尊重關閉也涵蓋「游標被移到別處（例如標題）」→ 不要再自動彈面板；使用者點連結才會開 */
    if (EDIT._respectClose && EDIT._respectA) return;
    EDIT.popCloseAt = 0;
    if (document.querySelector('.u4ie-pop')) return;                     /* 已經開著 */
    var bn = EDIT.barNode;
    if (bn && bn.contains(document.activeElement)) return;               /* 焦點在工具列 */
    var sel = window.getSelection();
    if (!sel || !sel.rangeCount) { EDIT.linkPopOff = null; EDIT._lastLinkedA = null; return; }
    var rng = sel.getRangeAt(0);
    if (!rng.collapsed) return;                                          /* 有反白 → 交給使用者按 🔗 */
    var n = rng.startContainer;
    if (!n) return;
    var e = (n.nodeType === 1) ? n : n.parentElement;
    if (!e) return;
    if (e.closest && e.closest('.u4ie-pop')) return;
    if (!rng.collapsed) return;
    var a = e.closest ? e.closest('a[href]') : null;
    if (!a || !(a.textContent || '').trim()) {
      /* 游標離開連結了 → 忘掉「已關掉這段的框」，下次再放回來要能重新出現 */
      EDIT.linkPopOff = null; EDIT._lastLinkedA = null;
      return;
    }
    /* ===== 2026-12-07 v94e 孝瓏：「點其他地方才消失」=====
       ⛔ 最後一個漏洞：尊重關閉的檢查在上方，但「游標被移到別處（a 為 null）」時
          會在上一個 if 就 return，沒有把 _respectClose 清掉；而下一輪 selectionchange
          游標又回到某段連結（瀏覽器把 caret 留在連結裡）就會再彈一次。
       ✅ 只要這次判斷「不是在連結上」，就一律解除尊重狀態（尊重只在游標還停在同段連結時有效）。
       也就是：關掉後只要使用者再動游標／再點連結，就會正常重新出現。 */
    EDIT._lastLinkedA = a;
    EDIT.linkPopOff = null;
    /* 已確定游標停在連結 a 上 → 尊重狀態解除（游標離開過又回來，代表使用者想再看） */
    if (EDIT._respectClose && EDIT._respectA && a === EDIT._respectA) {
      /* 同一段連結、且剛才是使用者關掉的 → 也要重新開（v94 定案：點連結就該出現） */
      EDIT._respectClose = 0; EDIT._respectA = null;
    }
    openLinkPop(a, (a.textContent || '').trim(), a.getAttribute('href') || '');
    EDIT.popCloseAt = 0;
  }

  function closePop() {
    if (EDIT && EDIT.popOut) {
      try { document.removeEventListener('mousedown', EDIT.popOut, true); } catch (e) {}
      EDIT.popOut = null;
    }
    if (EDIT && EDIT.popUn) {
      window.removeEventListener('scroll', EDIT.popUn, true);
      window.removeEventListener('resize', EDIT.popUn);
      EDIT.popUn = null;
    }
    /* ===== 2026-12-07 v92 孝瓏：「插入點再放回連結文字應該要再出現，點其他地方才消失」=====
       ⛔ 舊版：關掉時把「這個連結」記進 EDIT.linkPopOff → 之後游標再回到同一段連結永遠不開。
       ✅ 改成：只記「最後開過的連結 + 關閉時間」。冷卻期內若游標還在那段連結上 → 不重彈；
          游標一旦離開（或移到別的連結）→ 立刻可以重新開啟。 */
    /* ===== v94：移除面板不再以「EDIT.pop 有值」為前提 =====
       ⛔ 舊版 mini 模式 EDIT.pop 為 null → 這段整個跳過 → 面板留在畫面上關不掉。
       ✅ 改成直接掃畫面上的 .u4ie-pop（含殘留），並且一定清掉 EDIT.pop。 */
    try {
      var ta = EDIT ? EDIT.popLinkA : null;
      var allPops = [].slice.call(document.querySelectorAll('.u4ie-pop'));
      if (allPops.length || (EDIT && EDIT.pop)) {
        allPops.forEach(function (x) { try { x.remove(); } catch (e) {} });
        if (EDIT) {
          EDIT.pop = null;
          EDIT.popCloseAt = Date.now();
          EDIT.lastPopA = ta || null;
          EDIT.linkPopOff = null;
          /* 記住「使用者剛關掉的是哪段連結」→ 游標沒離開就不再自動重開 */
          if (ta) { EDIT._respectA = ta; EDIT._respectClose = 1; }
          else { EDIT._respectA = null; EDIT._respectClose = 0; }
        }
      }
    } catch (e) {
      if (EDIT) { try { EDIT.pop = null; } catch (e2) {} }
    }
  }

  function applyLink(target, selText, url) {
    var sel = window.getSelection();
    if (target.tagName === 'A') {
      /* 既有連結 → 只改 href */
      if (url) target.setAttribute('href', url);
      else toolUnlink();
      markDirty(); snapshot(); return;
    }
    if (selText && sel && sel.rangeCount) {
      try {
        if (url) {
          var r = sel.getRangeAt(0);
          var a = document.createElement('a');
          a.setAttribute('href', url);
          if (/^https?:/i.test(url)) { a.target = '_blank'; a.rel = 'noopener'; }
          a.appendChild(r.extractContents());
          r.insertNode(a);
        }
      } catch (e) {}
    } else {
      setMsg('請先用滑鼠選取要變成連結的文字，再按「連結」', false);
    }
    markDirty(); snapshot();
  }

  /* ---------- 建立每一行（無右側按鈕） ---------- */
  function liToRow(li) {
    var row = el('div', 'u4ie-urow');
    var main = el('div', 'u4ie-main');
    /* 2026-12-06 修 BUG：`a:not(.same)` 在 querySelector 屬「複合選擇器」，
       Chromium 對「缺少 .same 的 <a href>」會判定不匹配 → 回 null
       → 每行都走 else 分支建立「空行」，兩行使用作品內容整個消失、只剩一個空框
       （孝瓏 12/06 反映「編輯器無法改」就是這個）。改成兩段式取法。 */
    var a = li.querySelector('a[href]:not(.same)') || li.querySelector('a');
    var lbl = li.querySelector('.lbl');
    var same = li.querySelector('a.same');
    /* ===== 2026-12-06 v48 孝瓏：「每行文字開啟後都往左移動」=====
       站上 `<li><span class="role">標題</span><a>…</a></li>` 這種前置角色標籤，
       舊版只搬 <a> 進編輯框 → role 被丟掉，該行少 40px 縮排。
       片尾曲那條 `<div style="border-top…;margin:2px -2px">` 也一樣（右移 56px）。
       ✅ 兩者都原樣保留在 <a> 前面，版面才能跟非編輯狀態一致。 */
    var roleEl = null, ruleEl = null;
    [].slice.call(li.children).forEach(function (c) {
      if (c === a || c === lbl || c === same) return;
      if (a && a.contains(c)) return;
      if (c.classList && (c.classList.contains('role') || c.classList.contains('tag'))) { if (!roleEl) roleEl = c; return; }
      if (c.tagName === 'DIV' && !ruleEl) ruleEl = c;
    });
    if (a) {
      if (lbl && a.contains(lbl)) {
        var aclone = a.cloneNode(true);
        var l2 = aclone.querySelector('.lbl');
        if (l2) l2.remove();
        var nameTxt = (aclone.textContent || '').replace(/\s+/g, ' ').trim();
        /* 保留 <a> 本身（可直接在連結文字上改） */
        var a2 = document.createElement('a');
        var h = a.getAttribute('href') || '';
        if (h) a2.setAttribute('href', h);
        if (a.getAttribute('target')) a2.setAttribute('target', a.getAttribute('target'));
        if (a.getAttribute('rel')) a2.setAttribute('rel', a.getAttribute('rel'));
        a2.textContent = nameTxt;
        if (roleEl) main.appendChild(ce(roleEl.cloneNode(true)));
        if (ruleEl) main.appendChild(ruleEl.cloneNode(true));
        main.appendChild(ce(a2));
        main.appendChild(el('span', 'lbl', (lbl.textContent || '').trim()));
      } else {
        if (roleEl) main.appendChild(ce(roleEl.cloneNode(true)));
        if (ruleEl) main.appendChild(ruleEl.cloneNode(true));
        main.appendChild(ce(a.cloneNode(true)));
        if (lbl) main.appendChild(el('span', 'lbl', (lbl.textContent || '').trim()));
      }
    } else {
      if (roleEl) main.appendChild(ce(roleEl.cloneNode(true)));
      if (ruleEl) main.appendChild(ruleEl.cloneNode(true));
      main.appendChild(ce(el('span', null, (li.textContent || '').trim())));
    }
    ce(main);
    row.appendChild(main);
    row._same = same ? same.getAttribute('href') : '';
    return row;
  }

  function bindRows() {
    [].slice.call(document.querySelectorAll('.u4ie-main')).forEach(function (m) {
      if (m._u4bound) return;
      m._u4bound = 1;
      ce(m);
      [].slice.call(m.querySelectorAll('a')).forEach(function (x) { ce(x); });
    });
    refreshTools();
  }

  function buildUsageBlock(ul) {
    var box = el('div', 'u4ie-ubox');
    var rows = el('div', 'u4ie-rows');
    /* v46.1：記住每個 <li> 原本的 padding（編輯用的 .u4ie-mode 規則會動到它） */
    [].slice.call(ul.querySelectorAll(':scope > li')).forEach(function (li) {
      if (li._u4pad !== undefined) return;
      var cs = getComputedStyle(li);
      li._u4pad = cs.paddingTop + ' ' + cs.paddingRight + ' ' + cs.paddingBottom + ' ' + cs.paddingLeft;
      li.style.setProperty('padding', li._u4pad, 'important');
      li.style.setProperty('margin', '0', 'important');
    });
    /* v46：先量每個 .blankline 的原高度，記在元素上（CSS 的 min-height 只是保險） */
    [].slice.call(ul.querySelectorAll('.blankline')).forEach(function (bl) {
      if (bl._u4h == null) bl._u4h = Math.round(bl.getBoundingClientRect().height) || 40;
      bl.style.setProperty('min-height', bl._u4h + 'px', 'important');
    });
    /* ===== 2026-12-06 v45 孝瓏：「編輯的時候所有元素不動，曲目頁的 yt 窗口和標題都要在」
       ⛔ 舊做法：把 <li> 複製進新框，然後把整個 <ul> display:none。
          但曲目頁的 <ul class="entries"> 裡面「同時裝了 ytframe 影片」→ 隱藏 ul ＝ 影片跟著消失（高度 0）。
       ✅ 新做法：框「包住」原本的 ul，不複製、不隱藏任何東西：
          box.innerHTML 直接接管 ul 的內容 → 每個 <li> 就地變成 contenteditable，
          .ytframe 原封不動留在原位（iframe 不重載、不中斷）。
          要存檔時再從「同一個 ul」讀回內容，所以位置與畫面完全一致。 */
    var hasFrame = !!(ul.querySelector('iframe, video, .ytframe'));
    var hasA = !!ul.querySelector('li a[href]');
    if (hasFrame && !hasA) return { box: null, ul: ul, rows: rows };   /* 純影片清單：不包框 */
    ul.classList.add('u4ie-live-ul');
    /* 只把 <li> 變成可編輯行，其餘節點（ytframe 等）留在原位不動 */
    [].slice.call(ul.children).forEach(function (ch) {
      if (ch.tagName !== 'LI') return;
      if (!ch.querySelector('a[href]') && !(ch.textContent || '').trim()) return;
      ch.classList.add('u4ie-li-edit');
      makeLiEditable(ch);
    });
    if (!ul.querySelector('li')) {
      var li0 = el('li', 'u4ie-li-edit');
      makeLiEditable(li0);
      ul.appendChild(li0);
    }
    box.classList.add('u4ie-livebox');    /* live 模式：不吃負外距，寬度與預覽一致（2026-12-06 橫線標題變長修正） */
    /* 直接寫 inline style，避免舊瀏覽器不支援 :has() 造成寬度又被 -16px 撐開 */
    box.style.setProperty('margin-left', '0', 'important');
    box.style.setProperty('margin-right', '0', 'important');
    box.appendChild(rows);                /* rows 只當「保存時」的暫存容器，畫面上不顯示 */
    rows.style.display = 'none';
    ul.parentNode.insertBefore(box, ul);
    box.appendChild(ul);                  /* ★ 把整個 ul 搬進框裡（連影片一起） */
    return { box: box, ul: ul, rows: rows, live: true };
  }

  /* 把一個 <li> 做成可編輯：<a> 與 .lbl 都變成 contenteditable，其他結構不動 */
  function makeLiEditable(li) {
    /* ===== 2026-12-06 v55 孝瓏：「每行曲目要麼只能選取曲名-作者，要麼只能選後面的括號和箭頭，兩者不相通」=====
       ⛔ 舊版把 <a>、<span.lbl> 各自設成 contenteditable → 每個是「獨立編輯區」，
          選取範圍跨不過邊界（從箭頭往左拖只選到『↗』自己）
       ✅ 改成「整行只有一個編輯區」：只有 <li> 是 contenteditable，
          裡面的曲名／括號／箭頭全部維持不可編輯（純內容），整行就能一次全選、自由跨段選取。 */
    var a = li.querySelector('a[href]:not(.same)') || li.querySelector('a[href]');
    if (a && !a._u4nClick) {
      /* 編輯模式下不要讓 <a> 被點一下就跳頁 */
      a._u4nClick = 1;
      a.addEventListener('click', function (ev) { ev.preventDefault(); });
    }
    /* ===== 2026-12-06 v54 孝瓏：「我刪掉空行後，曲目的箭頭後面無法弄上插入點」=====
       ⛔ 舊版整行 <li> 沒有 contenteditable，行尾「↗」後面是 <a class="same">，其後已無文字節點
          → 游標放不進去，按 Enter 也接不出新行。
       ✅ 讓整行 <li> 本身也當可編輯容器（箭頭本身維持不可編輯，避免改壞連結），
          這樣點箭頭右方空白就能放游標、接出新內容。 */
    if (!li.isContentEditable) ce(li);
    /* v55：整行只留「一個」編輯區 → 內層（曲名 a／括號 .lbl）全部退出可編輯，
       否則選取範圍會被切斷（曲名與括號不相通）。 */
    [].slice.call(li.querySelectorAll('[contenteditable]')).forEach(function (x) {
      if (x !== li) { x.removeAttribute('contenteditable'); x.removeAttribute('spellcheck'); }
    });
    /* 箭頭（a.same）記錄用，不可編輯、點了不跳頁 */
    [].slice.call(li.querySelectorAll('a.same')).forEach(function (x) {
      x.setAttribute('data-u4same', '1');
      if (!x._u4nClick) {
        x._u4nClick = 1;
        x.addEventListener('click', function (ev) { ev.preventDefault(); });
      }
    });
    /* 行尾若沒有任何可放游標的空白，補一個（存檔時會被清掉） */
    if (!li._u4tail) {
      li._u4tail = 1;
      var last = li.lastElementChild;
      if (last && last.tagName === 'A' && last.classList.contains('same')) {
        var tail = document.createElement('span');
        tail.className = 'u4ie-tail';
        /* v66：尾部墊片預設只有零寬字；當游標／選取停在這一行時，才補一個 NBSP 讓選取能往外拉
           （一直放 NBSP 會讓行尾多出一個空白，行距看起來變鬆） */
        tail.appendChild(document.createTextNode('\u200b'));
        li.appendChild(tail);
      }
    }
    /* 編輯輔助線（只加在編輯時，存檔會濾掉 class） */
    li.setAttribute('data-u4ie', '1');
  }

  function blockToHtml(b) {
    var out = [];
    /* ===== 2026-12-06 v45：live 模式（框內直接包住原始 <ul>）→ 原樣序列化，
       影片 ytframe、順序、結構全部保留（只清掉編輯用的 class / 屬性） */
    if (b && b.live && b.ul) {
      /* ===== 2026-12-06 v69 孝瓏：「我本來加了個空行，可是刷新後又不見了」＝真正根因 =====
         存檔 payload 一看就知道：她新增的空行（跟 Tiny Tots 同一框）完全沒被送出。
         原因：live 模式直接 clone 原始 <ul>，但編輯中的行是「被搬到 .u4ie-ubox 的 rows 裡」，
         原始 <ul> 一直維持存檔前的舊狀態 → 存檔等於把舊內容寫回去。
         修：live 序列化時用「顯示中的行（rows 內）」為準。
           ① 未被隱藏的原始 <ul> → 照舊 clone
           ② 被隱藏（搬家）的 <ul> → 略過，改成在它的位置放一份 rows 的逐行快照
           ③ 手機/舊路徑（有 .u4ie-main）→ 仍走原邏輯，不受影響 */
      /* ===== 2026-12-07 v71（最終版）孝瓏：「加了空行，刷新後又不見了」=====
         ⛔ 根因（實測 payload 抓到）：live 模式（框內就是原始 ul）時，舊程式 clone 的是
            「進編輯前的原始 ul 快照」→ 使用者新增/刪除的列都不在裡面，存檔等於把舊內容寫回。
         ✅ 本版：live 模式直接 serialize「畫面上那份 ul（b.ul）」——
            ① clone b.ul（此時它就是被就地編輯的 DOM）
            ② 清掉編輯殘留（.u4ie-tail 墊片、contenteditable、data-u4ie、u4ie-li-edit）
            ③ 該列只剩「空白段落」（<div></div> / <div><br></div>）→ 轉成真正的 <li class="blankline">
            ④ 空行一律乾淨的 &nbsp;（不留零寬字）
         v73（12/07 03:0x）：確認 live 模式一定會走 b.ul（b.ul 在，就是畫面那份 ul） */
      if (b.ul) {
        var ulOut = b.ul.cloneNode(true);
        ulOut.querySelectorAll('.u4ie-tail').forEach(function (x) { x.remove(); });
        ulOut.removeAttribute('data-u4ie');
        ulOut.querySelectorAll('[contenteditable],[spellcheck],[data-u4ie],[data-u4same]').forEach(function (x) {
          x.removeAttribute('contenteditable'); x.removeAttribute('spellcheck');
          x.removeAttribute('data-u4ie'); x.removeAttribute('data-u4same');
        });
        ulOut.querySelectorAll('li.u4ie-li-edit').forEach(function (x) { x.classList.remove('u4ie-li-edit'); });
        var changed = 0;
        [].slice.call(ulOut.querySelectorAll(':scope > li')).forEach(function (li) {
          /* 只剩空白 div/br → 這個 li 就是一條空行 */
          var hasLinkOrText = !!li.querySelector('a[href]') || !!(li.textContent || '').replace(/[\u200b\u00a0\s]/g, '');
          var onlyBlank = /^((<div>)?(<br\/?>)?(<\/div>)?)+$/i.test(
            li.innerHTML.replace(/[\u200b\u00a0\s]/g, '')
          );
          /* v72：<div></div> 在字串化後會變成 <div><\/div>（有反斜線），比對前先清掉 */
          var _probe = li.innerHTML.replace(/[\u200b\u00a0\s]/g, '').replace(/<\\\//g, '</');
          var onlyBlank2 = /^((<div>)?(<br\/?>)?(<\/div>)?)+$/i.test(_probe);
          if (!hasLinkOrText && onlyBlank2) {
            li.className = 'blankline';
            li.innerHTML = '&nbsp;';
            changed++;
            return;
          }
          if (li.classList.contains('blankline')) {
            if (!(li.textContent || '').replace(/[\u200b\u00a0\s]/g, '')) { li.innerHTML = '&nbsp;'; }
          }
        });
        ulOut.setAttribute('class', 'entries');
        return ulOut.outerHTML;
      }
      var ulClone = b.ul.cloneNode(true);
      ulClone.querySelectorAll('.u4ie-li-edit').forEach(function (x) { x.classList.remove('u4ie-li-edit'); });
      stripEditArtifacts(ulClone);   /* v54/v59：行尾墊片 + 空行零寬字都不寫進內容 */
      ulClone.querySelectorAll('a[data-u4same]').forEach(function (x) { x.removeAttribute('contenteditable'); x.removeAttribute('data-u4same'); });
      ulClone.querySelectorAll('[contenteditable]').forEach(function (x) {
        x.removeAttribute('contenteditable'); x.removeAttribute('spellcheck'); x.removeAttribute('data-u4ie');
      });
      try { ulClone.removeAttribute('class'); ulClone.setAttribute('class', 'entries'); } catch (e) {}
      if (!ulClone.getAttribute('class')) ulClone.setAttribute('class', 'entries');
      return ulClone.outerHTML;
    }
    var rowOfMain = function (main) {
      var n = main;
      while (n && n !== b.box && !(n.classList && n.classList.contains('u4ie-urow'))) n = n.parentNode;
      return (n && n.classList && n.classList.contains('u4ie-urow')) ? n : null;
    };
    /* 2026-12-01 孝瓏：一個外框可以有多行 → 逐行取 `.u4ie-main`（或整行可編輯節點）再拆成 <li> */
    var mains = [].slice.call(b.box.querySelectorAll('.u4ie-main'));
    /* 大標題行（h1）也當一筆，但保留它的 HTML 格式 */
    var h1El = b.box.querySelector('.u4ie-h1wrap h1');
    if (h1El) {
      var h1html = (h1El.innerHTML || '').trim();
      if (h1html) {
        var wrap = h1El.cloneNode(true);          /* <h1 class=…> 整包帶格式 */
        out.push('<li class="u4ie-li-h1">' + wrap.outerHTML + '</li>');
      }
    }
    if (!mains.length) {
      [].slice.call(b.box.querySelectorAll('[contenteditable="true"]')).forEach(function (n) {
        if (n.classList.contains('u4ie-main')) return;
        n._u4main = 1;
      });
      mains = [].slice.call(b.box.querySelectorAll('[data-u4main="1"], [contenteditable="true"]'));
    }
    mains.forEach(function (main) {
      var row = rowOfMain(main);
      var inner = htmlOf(main).replace(/^(<br\s*\/?>)+|(<br\s*\/?>)+$/gi, '').trim();
      if (!inner) return;
      /* 多行內容（按 Enter 產生）→ 拆成多筆 */
      var parts = inner.split(/<br\s*\/?>/i).map(function (x) { return x.trim(); }).filter(Boolean);
      if (parts.length > 1 && inner.indexOf('<ul') < 0) {
        parts.forEach(function (p1) { pushLi(p1, row, main); });
        return;
      }
      pushLi(inner, row, main);
    });
    function pushLi(inner, row, main) {
      var label = '';
      var lblEl = main.querySelector ? main.querySelector('.lbl') : null;
      if (lblEl) {
        label = (lblEl.textContent || '').replace(/^（|）$/g, '').trim();
        if (inner.indexOf(lblEl.outerHTML) >= 0) inner = inner.replace(lblEl.outerHTML, '');
      } else {
        var m2 = inner.match(/（([^（）]*)）\s*$/);
        if (m2) { label = m2[1]; inner = inner.slice(0, m2.index).trim(); }
      }
      inner = inner.replace(/<span class="lbl">.*?<\/span>/g, '');
      var html = '<li>' + inner + (label ? '<span class="lbl">（' + label + '）</span>' : '');
      if (row && row._same) {
        html += '<a class="same" href="' + row._same + '" title="查看同曲" ' +
                'style="margin-left:6px;font-size:15px;line-height:1;color:#8a97a8;text-decoration:none">↗</a>';
      }
      html += '</li>';
      out.push(html);
    }
    var _o = out.length ? '<ul class="entries">' + out.join('') + '</ul>' : '';
    return _o.replace(/\u200b/g, '');   /* v59：零寬墊片不寫進內容 */
  }

  /* ---------- 曲目頁：使用作品段落 ---------- */
  function buildTrackUsage() {
    var card = document.querySelector('.album-card');
    if (!card) return null;
    /* 2026-12-06 v44 孝瓏「編輯器無法改」根因三：
       曲目頁其實沒有 <p.use>，使用作品是「ul.entries 裡的 li（a + span.lbl）」；
       舊 buildTrackUsage 只找 p.use → 找不到就建一個空行，把整份使用作品留在下面的 ul 裡
       （而且 ul 沒被隱藏）→ 使用者看到「空框 + 下面還是連結」，點了就跳頁。
       → 先做：沒有 p.use 但有 ul.entries li(a) 時，直接把每個 li 轉成一行放進框，並隱藏原 ul。 */
    var ulsCand = [].slice.call(card.querySelectorAll('ul.entries'));
    var liLists = ulsCand.filter(function (u) {
      return [].slice.call(u.querySelectorAll(':scope > li')).some(function (li) { return !!li.querySelector('a'); });
    });
    if (!card.querySelector('p.use') && liLists.length) {
      var box0 = el('div', 'u4ie-ubox');
      var rows0 = el('div', 'u4ie-rows');
      liLists.forEach(function (u) {
        [].slice.call(u.querySelectorAll(':scope > li')).forEach(function (li) {
          if (li.querySelector('a[href]') || (li.textContent || '').trim()) rows0.appendChild(liToRow(li));
        });
      });
      if (!rows0.children.length) rows0.appendChild(liToRow(el('li', null, '')));
      box0.appendChild(rows0);
      var host0 = liLists[0].parentNode;
      host0.insertBefore(box0, liLists[0]);
      liLists.forEach(function (u) { u.style.display = 'none'; });
      return { box: box0, rows: rows0, ps: [] };
    }
    var ps = [].slice.call(card.querySelectorAll('p.use, p.has-no-use'));
    var box = el('div', 'u4ie-ubox');
    var rows = el('div', 'u4ie-rows');
    ps.forEach(function (p) {
      if (p.classList.contains('has-no-use')) return;
      /* 2026-12-01 孝瓏：一本作品一行、不要每行一個框 → 同一個 .u4ie-main 內用 <div> 分行 */
      rows.appendChild(ce(el('div', 'u4ie-main')));
      var main = rows.lastChild;
      main.innerHTML = (p.innerHTML || '').replace(/^\s+|\s+$/g, '');
      [].slice.call(main.children).forEach(function (ch) {
        if (/^(DIV|P)$/.test(ch.tagName)) ch.style.margin = '0';
      });
    });
    if (!rows.children.length) rows.appendChild(ce(el('div', 'u4ie-main')));
    /* ===== 2026-12-04 v43 孝瓏：「打開編輯器時，標題還是跑到底部了，所有元素都要在原位」=====
       設定檔（她電腦上的 inline-edit.js 262,207 字元）原本還帶著 v39 的「隱形占位」寫法：
       在框內插一個 .u4ie-h1slot（高度＝標題行高）→ h1 還在原位、框內又多一行 →
       所有元素被往下推；再加上編輯框用 auto 上下外距（卡片只剩框可見時＝垂直置中）
       → 標題整個被頂到卡片底部。這裡兩個都拿掉：
       ① 編框內不再放任何「標題占位」
       ② h1 一律留在 .album-card 原位（仍可編輯），離開時不需搬回 */
    box.appendChild(rows);
    var host = (ps[0] && ps[0].parentNode) || card;
    host.appendChild(box);
    ps.forEach(function (p) { p.style.display = 'none'; });
    return { box: box, rows: rows, ps: ps };
  }

  /* ---------- 工具列啟用狀態 ---------- */
  function setOff(btn, off) { if (!btn) return; btn.classList.toggle('u4ie-off', !!off); }
  function refreshTools() {
    if (!EDIT || !EDIT.tools) return;
    /* v77：每次游標移動／打字重整工具列時，字距框也同步成「插入點那段文字的實際字距」
       （不依賴 measureSpacing，因為它需要 fsTarget 才有值） */
    try { if (typeof syncLetterSpacingBox === 'function') syncLetterSpacingBox(); } catch (e) {}
    /* v97：標題樣式下拉跟著插入點更新（她要求：插入點在哪種文字就顯示那個格式） */
    try { if (typeof syncStyleBox === 'function') syncStyleBox(); } catch (e) {}
    var cur = curEditable();
    var row = rowOf(cur);
    var inProg = !!(cur && blockOf(cur));
    /* ===== 2026-12-07 v95 孝瓏：「插入點在任何字，連結按鈕都要亮；只有停在有連結的文字上才出現彈窗」=====
       ⛔ 舊版：link 按鈕的啟用條件是 `!cur`（沒有可編輯焦點才暗）→ 游標停在標題、空白、一般文字上都亮，
          但有時 cur 抓不到（點到標題 h1、圖說等）就整個暗掉，她會覺得「按鈕沒亮不能加連結」。
       ✅ 改成：只要編輯模式中、插入點落在任何可編輯文字（或空行）就亮；真的沒有插入點才暗。 */
    /* 只要在編輯模式、而且畫面上是有內容的（不是剛進來的空狀態）就一律可亮；
       真正沒插入點時按下去會自動把游標放到「第一段可編輯文字」，不會按了沒反應。 */
    setOff(EDIT.tools.link, false);
    setOff(EDIT.tools.del, !row);
    setOff(EDIT.tools.above, !(inProg || (EDIT.blocks && EDIT.blocks.length)));
    setOff(EDIT.tools.below, !(inProg || (EDIT.blocks && EDIT.blocks.length)));
    setOff(EDIT.tools.find, !row);
    setOff(EDIT.tools.undo, HIST.length < 2);
    setOff(EDIT.tools.redo, !FUT.length);
    /* v62：暗掉時用 title 說明原因（她反映「沒亮」，要讓她知道是按不了而不是壞了） */
    if (EDIT.tools.undo) {
      EDIT.tools.undo.title = (HIST.length < 2)
        ? '目前還沒有可復原的動作（先打字或改東西，這個鈕就會亮）'
        : '復原上一步 (Ctrl+Z)';
    }
    if (EDIT.tools.redo) {
      EDIT.tools.redo.title = (!FUT.length)
        ? '目前沒有可重做的動作（按過復原後，這個鈕才會亮）'
        : '重做 (Ctrl+Y)';
    }
  }

  /* ---------- 進入／離開 ---------- */
  function enterEditor() {
    if (EDIT) return;
    /* ===== v43 硬保險：進入編輯前，先把「任何殘留的 .u4ie-h1wrap」拆開、h1 送回 .album-card 原位 =====
       2026-12-04 孝瓏回報「標題還是跑到底部」：頁面上殘留舊版包裝（h1 被包在 .u4ie-h1wrap 裡），
       一旦進入編輯模式，那個包裝會被當成「框內第一行」搬到編輯框最上面 → 看起來標題從頂端掉到圖片框下面。
       這裡一律先拆乾淨，確保 h1 永遠是 .album-card 的直接子元素。 */
    try {
      var staleWraps = document.querySelectorAll('.u4ie-h1wrap');
      for (var sw = 0; sw < staleWraps.length; sw++) {
        var w = staleWraps[sw], hh = w.querySelector('h1');
        var cc = document.querySelector('.album-card');
        if (cc && hh) cc.insertBefore(hh, cc.firstChild);
        if (w.parentNode) w.parentNode.removeChild(w);
      }
    } catch (e) {}
    EDIT = { msg: null, blocks: [], trackBox: null, h1: null, artist: null, bar: null, pop: null, tools: {} };
    document.body.classList.add('u4ie-mode');
    /* ===== 2026-12-06 v48 孝瓏：「包括直線標題，文字沒有辦法改」=====
       ⛔ 橫線標題（.unit）沒有 contenteditable → 點下去 activeElement 變 BODY，完全打不了字
       ✅ 進編輯模式最前面就把所有 .unit 設成可編輯（後面 enterEditor 有提早 return，放後面會被跳過） */
    try {
      [].slice.call(document.querySelectorAll('.unit')).forEach(function (u) {
        if (!u.isContentEditable) { ce(u); u._u4unit = 1; }
      });
      /* 2026-12-06 v52 孝瓏：「空行雖然可以放插入點，但是無法打字」=====
         → 原本只在進編輯模式時設一次，若該節點之後被重建（換框／切換／存檔後重繪）就會掉回不可編輯。
         改成 markBlanks() 常駐，並且在點擊／focus 進來時再保險設一次。 */
      markBlanks();
      /* ===== v93：追蹤「正在拖曳選取」與 Shift 狀態（給 autoLinkPop 判斷用）===== */
      if (!EDIT._selHooks) {
        EDIT._selHooks = 1;
        /* ===== v93 關鍵：選取中的 mousedown 一律不讓瀏覽器改焦點 =====
           瀏覽器原因：Shift+點擊會把焦點換到被點的元素（觸發 focusout → 可編輯區被重建）→ 選取整段消失。
           解法：按下時若「已有反白」或「按著 Shift」→ preventDefault，選取完全不受影響；
           使用者要新增連結照樣可以（工具列 🔗 按鈕），要收合選取就點一下空白處。 */
        document.addEventListener('mousedown', function (ev) {
          if (!EDIT) return;
          if (ev.target && ev.target.closest && ev.target.closest('.u4ie-bar, .u4ie-pop')) return;
          /* v94f：記錄這次是不是「點在連結文字上」→ autoLinkPop 判斷是否解除尊重關閉 */
          try {
            var _a = (ev.target && ev.target.closest) ? ev.target.closest('a[href]') : null;
            if (_a) EDIT._clickOnLink = _a;
            else EDIT._clickOnLink = null;
          } catch (e) {}
          var s0 = window.getSelection();
          var hasSel = !!(s0 && s0.rangeCount && !s0.isCollapsed);
          /* ① 有反白或按著 Shift → 完全不讓瀏覽器改焦點（選取維持原樣）
             ② 在可編輯區內按下滑鼠 → 也不改焦點（可編輯區本來就能收放游標）；
                這樣「按住拖曳」不會被 focusout 打斷，選取可以跨空行連續拉。 */
          var inEditable = false;
          try {
            var t = ev.target;
            while (t && t !== document.body) {
              if (t.getAttribute && t.getAttribute('contenteditable') === 'true') { inEditable = true; break; }
              t = t.parentElement;
            }
          } catch (e) {}
          /* ===== 2026-12-07 v96 孝瓏：「我選取後動不了了」=====
             ⛔ 舊版只要「已有反白」就把所有 mousedown 都 preventDefault →
                使用者選完字想換位置、想收合選取、想點別行，全部沒反應；
                接著一打字就直接覆蓋掉整段選取（把字打進反白區）→ 像「卡住」。
             ✅ 只在「選取中、且按下位置在選取範圍內或緊鄰範圍」時才保護（那是拖曳延伸選取）；
                按下別的地方 → 正常放行，瀏覽器自己會把選取收合、游標移過去。 */
          var inSel = false;
          try {
            if (hasSel) {
              var rg = s0.getRangeAt(0);
              var rects = rg.getClientRects();
              for (var qi = 0; qi < rects.length; qi++) {
                var R = rects[qi];
                /* 選取範圍「下方幾行」也要算在內：跨行的反白其 client rect 常是細長條，
                   按在它下面一行（或選取框內空白）不該被當成外面而收合 */
                if (ev.clientX >= R.left - 6 && ev.clientX <= R.right + 6 &&
                    ev.clientY >= R.top - 8 && ev.clientY <= R.bottom + 26) { inSel = true; break; }
              }
              /* Shift 延伸：只要按在「選取終點那一行」附近也放行，交給瀏覽器延伸 */
            }
          } catch (e) {}
          /* ===== v96b：Shift 延伸選取一定要「放行」給瀏覽器 =====
             ⛔ 舊版把 Shift 也 preventDefault → 瀏覽器收不到那個點擊，Shift+點完全沒反應（選取展不開）。
             ✅ Shift 放行；只有在「選取範圍內」按下滑鼠（拖曳延伸）才 preventDefault 保護選取。 */
          if (hasSel && inSel && !ev.shiftKey) {
            EDIT._keepSel = 1;
            ev.preventDefault();
          } else {
            /* 點在選取範圍外 → 主動收合選取（不要留著反白，否則一打字就把整段蓋掉） */
            try {
              if (hasSel && !ev.shiftKey) { window.getSelection().removeAllRanges(); }
            } catch (e) {}
          }
        }, true);
        document.addEventListener('mouseup', function () {
          if (!EDIT) return;
          EDIT._dragSel = 0;
          /* 放開滑鼠後，若有選取 → 再延長 700ms 不要自動彈連結面板 */
          try {
            var s0 = window.getSelection();
            if (s0 && s0.rangeCount && !s0.isCollapsed) EDIT._selAt = Date.now();
          } catch (e) {}
        }, true);
        document.addEventListener('keydown', function (ev) {
          if (EDIT && ev.key === 'Shift') EDIT._shiftDown = 1;
        }, true);
        document.addEventListener('keyup', function (ev) {
          if (EDIT && ev.key === 'Shift') { EDIT._shiftDown = 0; EDIT._shiftAt = Date.now(); }
        }, true);
      }
      document.addEventListener('mousedown', function (ev) {
        /* ===== 2026-12-07 v93 孝瓏：「選取時應該要相通，碰到空行就選取不下去」=====
           按住 Shift 點擊＝延伸選取範圍。若在 mousedown 就改 DOM（補空白/換焦點），
           瀏覽器原生的 Shift 延伸選取會被取消 → 看起來「碰到空行就斷」。→ Shift 一律不介入。 */
        if (ev.shiftKey) return;
        var d = ev.target && ev.target.closest ? ev.target.closest('.blankline') : null;
        if (d && !d.querySelector('iframe, video, .ytframe')) {
          if (!d.isContentEditable) { ce(d); d._u4blank = 1; }
          if (!d.textContent.trim() && !d.querySelector('br,img,iframe,video')) { d.innerHTML = BLANKFILL; d._u4blankFilled = 1; }
        }
      }, true);
      document.addEventListener('focusin', function (ev) {
        var d = ev.target && ev.target.closest ? ev.target.closest('.blankline') : null;
        if (d && !d.querySelector('iframe, video, .ytframe') && !d.isContentEditable) { ce(d); d._u4blank = 1; }
      }, true);
      /* 每 1.2 秒巡一次（成本極低，只是比對屬性），任何被重建的空行都會被補回可編輯 */
      clearInterval(EDIT._blankTimer);
      /* v93：拖曳選取／已有反白期間不改空行內容（改 innerHTML 會讓選取失效 → 看起來「碰到空行就斷」） */
      EDIT._blankTimer = setInterval(function () {
        try {
          if (!EDIT) return;
          if (EDIT._dragSel || EDIT._keepSel) return;
          var s0 = window.getSelection();
          if (s0 && s0.rangeCount && !s0.isCollapsed) return;
        } catch (e) {}
        markBlanks();
      }, 1200);
    /* v66：往下拖曳選取時「最後一行」要能往外拉 → 滾動/滑鼠移動時先補好行尾墊片 */
    if (!EDIT._tailHooks) {
      EDIT._tailHooks = 1;
      document.addEventListener('wheel', function () { try { caretBlank(); } catch (e) {} }, { passive: true, capture: true });
      document.addEventListener('mousemove', function () { if (EDIT && !EDIT._mvT) { EDIT._mvT = setTimeout(function () { EDIT._mvT = 0; try { caretBlank(); } catch (e) {} }, 120); } }, { passive: true, capture: true });
    }
    } catch (e) {}

    var h1x = document.querySelector('.album-card h1') || document.querySelector('h1');
    if (h1x) { ce(h1x); EDIT.h1 = h1x; h1x.classList.add('u4ie-edit-h1'); }
    var a = document.querySelector('.album-card .albumartist, .album-card .artist, .album-card .creator, .album-card .composer');
    if (a) { ce(a); EDIT.artist = a; }

    /* v41：先記下每個清單/容器的原始位置（用來保證編輯後位置不變） */
    var origTops = [];
    function rememberTop(nodeType, node) { origTops.push({ t: nodeType, n: node, top: node.getBoundingClientRect().top }); }
    EDIT._origTops = [];
    var ulsAll = [].slice.call(document.querySelectorAll('.album-card ul.entries'));
    var ulsPre = ulsAll.filter(function (u) { return !u.querySelector('iframe, video, .ytframe'); });
    ulsPre.forEach(function (u) { rememberTop('ul', u); });
    var usePre = document.querySelector('.album-card p.use, .album-card p.has-no-use');
    if (usePre) rememberTop('use', usePre);
    var cardPre = document.querySelector('.album-card');

    function uTopMap(ul) {
      for (var k = 0; k < origTops.length; k++) if (origTops[k].n === ul) return origTops[k].top;
      return null;
    }
    var uls = ulsPre;
    /* 2026-12-06 v44：`ul.entries` 常含 ytframe，且外層「沒有 <li> 的 a」時也要走清單分支 */
    var isProgram = ulsAll.some(function (u) { return u.querySelector('li a[href]'); });
    if (!isProgram && uls.length > 1) isProgram = true;   /* 多份清單 → 依段落（標題框）分組 */
    if (isProgram) {
      /* 2026-12-06 v44：含影片的清單原本被 ulsPre 濾掉 → 這類頁面 isProgram=true 但 uls=[] 
         → 一個框都不建（孝瓏看到的「沒有框/空框」）。改成：isProgram 時改用 ulsAll。 */
      uls = ulsAll;
      uls.forEach(function (ul) {
        var b = buildUsageBlock(ul);
        /* 2026-12-01 孝瓏：「大標題框也要在文字框裡」→ 把緊鄰的清單所屬 .unit 標題搬進同一個藍框 */
        var prev = ul.previousElementSibling;
        while (prev && (prev.classList.contains('u4ie-ubox') || (prev.tagName === 'UL' && prev.style.display === 'none'))) prev = prev.previousElementSibling;
        if (prev && prev.classList.contains('unit')) {
          b.box._unit = prev;
          b.box._unitOrigin = prev.nextSibling && prev.nextSibling !== ul ? prev.nextSibling : null;
          b.box._unitParent = prev.parentNode;
          prev.parentNode.insertBefore(b.box, prev);
          b.box.insertBefore(prev, b.box.firstChild);
          prev.style.display = '';
        }
        if (!b || !b.box) return;          /* v42：影片清單沒有可編輯框 → 略過 */
        b.box._origTop = uTopMap(ul);
        EDIT.blocks.push(b);
      });
    } else {
      try {
        EDIT.trackBox = buildTrackUsage();
      } catch (e) { EDIT.trackBox = null;  }
      if (EDIT.trackBox && EDIT.trackBox.box) EDIT.trackBox.box._origTop = (origTops.filter(function (o) { return o.t === 'use'; })[0] || {}).top;
    }
    /* 把「原始位置」整理成錨點清單（給編輯完成後的保險修正用） */
    EDIT._origTops = [];
    (EDIT.blocks || []).forEach(function (b) { if (b.box && typeof b.box._origTop === 'number') EDIT._origTops.push({ box: b.box, top: b.box._origTop }); });
    if (EDIT.trackBox && EDIT.trackBox.box && typeof EDIT.trackBox.box._origTop === 'number') EDIT._origTops.push({ box: EDIT.trackBox.box, top: EDIT.trackBox.box._origTop });

    /* 2026-12-01 孝瓏：「頁面的標題要在原來的地方」→ h1 不搬進藍框，留在 album-card 原位（仍可編輯） */
    var cardEl = document.querySelector('.album-card');
    if (cardEl) {
      var h1m = cardEl.querySelector('h1');
      if (h1m) { ce(h1m); EDIT.h1 = h1m; }
    }

    bindRows();

    /* ===== 工具列 ===== */
    var bar = el('div', 'u4ie-bar');

    /* v31：r1 只留標題圖示；「連結／復原／重做」在下面併進 rfs（小卡片只留有用的按鈕） */
    var r1 = el('div', 'u4ie-row');
    /* v85：最左邊不留鉛筆圖示（r1 最後會 remove，這裡也不再放） */
    var t = EDIT.tools;
    EDIT.state = '{}';
    /* v64 孝瓏：「連結按鈕也要改成只有圖示」→ 只留 🔗，說明放在 title */
    t.link = ubtn('🔗', '連結：為選取的文字加連結 (Ctrl+K)；站內可打字搜尋', toolLink);
    if (t.link) t.link.classList.add('u4ie-iconbtn');
    r1.appendChild(t.link);
    r1.appendChild(el('span', 'u4ie-sep'));
    t.above = ubtn('＋ 上方新增一行', '在游標那一行前面新增一行', function () { toolAddRow('before'); });
    t.below = ubtn('＋ 下方新增一行', '在游標那一行後面新增一行', function () { toolAddRow('after'); });
    t.del = ubtn('🗑 刪除這行', '刪掉游標所在的那一行', toolDelRow);
    r1.appendChild(t.above); r1.appendChild(t.below); r1.appendChild(t.del);
    r1.appendChild(el('span', 'u4ie-sep'));
    t.find = ubtn('🔍 用這行找曲目', '拿這行曲名開啟站內搜尋', toolFindTrack);
    r1.appendChild(t.find);
    r1.appendChild(el('span', 'u4ie-sep'));
    /* 2026-12-06 孝瓏：「復原和重做的按鈕裡只要圖示，不要文字」→ 只留箭頭圖示 */
    t.undo = ubtn('↩', '復原上一步 (Ctrl+Z)', undo);
    t.redo = ubtn('↪', '重做 (Ctrl+Y)', redo);
    t.undo.setAttribute('aria-label', '復原');
    t.redo.setAttribute('aria-label', '重做');
    t.undo.classList.add('u4ie-iconbtn');
    t.redo.classList.add('u4ie-iconbtn');
    r1.appendChild(t.undo); r1.appendChild(t.redo);
    bar.appendChild(r1);

    /* ===== 第二排：框／字級調節器 ===== */
    /* ===== 2026-12-01 v31 孝瓏：工具列要「小卡片、貼在文字框上方」=====
       原本寬高滑桿、A−/A＋、套用 px、說明、第二排提示字太佔空間（三排 → 卡片高 123px，蓋住影片）
       → 只留：大框／小框、字級數字、連結、復原、重做；取消／✅ 完成。 */
    var rfs = el('div', 'u4ie-row u4ie-fs');
    /* 2026-12-07 v83 孝瓏：「完成和取消按鈕應該在重做按鈕的右邊」
       → 取消／✅ 完成 搬到同一排、緊接在 ↩ 復原 / ↪ 重做 之後（仍在重做右邊）
         訊息（已存檔…／錯誤）也留在同一排最右邊，不另外佔一排 */
    /* v84：取消／完成 一定接在「↪ 重做」後面 → 直接插在它們之後（不能 append 到最尾端，
       否則標題樣式／字級那幾個元素還沒建立，就會被排到最前面） */
    var barMsg = el('span', 'u4ie-msg');
    var barCancel = el('button', 'u4ie-cancel', '取消');
    var barSave = el('button', 'u4ie-save', '✅ 完成');
    /* ===== 2026-12-06 v66 孝瓏：「框大小：不要了，大小框改成箭頭展開，還要有一般文字、橫線標題」=====
       ▭ → 變成箭頭 ▾；按下展開選單：一般文字／橫線標題／大框／小框 */
    t.boxLg = ubtn('▭', '大框（彩色標題框放大字、大內距）', function () { useBoxPreset('lg'); });
    t.boxSm = ubtn('▬', '小框（彩色標題框縮小字、小內距）', function () { useBoxPreset('sm'); });
    t.boxLg.style.display = 'none'; t.boxSm.style.display = 'none';   /* 由選單呼叫，實體按鈕隱藏 */
    var drop = el('span', 'u4ie-drop');
    /* v74：一個框（顯示目前樣式）＋右邊展開箭頭；整塊可點 */
    var sel = el('span', 'u4ie-select');
    sel.title = '標題樣式：一般文字／橫線標題／小標題框／大標題框';
    sel.setAttribute('aria-label', '標題樣式');
    var selv = el('span', 'u4ie-selv', '標題樣式');
    var caret = el('span', 'u4ie-caret', '▾');
    sel.appendChild(selv); sel.appendChild(caret);
    /* v75：孝瓏「要有一個框，展開箭頭在框右邊」→ 外觀用 inline style（CSS 規則在 style.css 之後
       被同名權重蓋掉過，inline 最保險，且不依賴 !important 順序） */
    sel.style.cssText = 'display:inline-flex;align-items:stretch;border:1.5px solid #b9c6d4;border-radius:8px;' +
      'background:#fff;overflow:hidden;cursor:pointer;height:26px;box-sizing:border-box';
    selv.style.cssText = 'padding:0 10px;font-size:12.5px;color:#26303c;line-height:23px;min-width:78px;white-space:nowrap;display:inline-block';
    caret.style.cssText = 'padding:0 8px;border-left:1px solid #dbe3ec;color:#5c6675;font-size:11px;display:inline-flex;align-items:center;line-height:23px';
    sel.onmouseenter = function () { sel.style.borderColor = '#5fae84'; };
    sel.onmouseleave = function () { sel.style.borderColor = sel.classList.contains('u4ie-on') ? '#0f7a4a' : '#b9c6d4'; };
    sel.onclick = function (ev) { ev.preventDefault(); ev.stopPropagation(); toggleBoxMenu(); };
    t.boxDrop = sel;            /* 選單定位基準＝這整塊 */
    t.boxSelValue = selv;
    drop.appendChild(sel);
    var menu = el('div', 'u4ie-menu');
    /* ===== 2026-12-06 v76 孝瓏：「接近了，但是那四個要在展開後的清單裡」
       → 選單改成「乾淨的清單」：每一列只有名稱（不再有小字說明、不再有綠色粗體前綴），
         淺色底＋分隔線，像一般下拉選單那樣由上往下排四個選項 */
    /* ===== 2026-12-06 v78 孝瓏：「這是目前的樣子，應該要在展開的清單裡，而不是寫在框下」=====
       → 四項說明改成選單內每一列「名稱＋下面一行小字」，選單關著時下方不再有清單
       ⛔ 禁止再加「選單外的說明區塊」：說明只活在展開清單裡面 */
    function mi(kind, main, note) {
      var it = el('div', 'u4ie-mi');
      it.style.cssText = 'padding:8px 14px;cursor:pointer;white-space:nowrap;'
        + 'border-bottom:1px solid #eef1f5;line-height:1.25';
      var nm = el('span', '', main);
      nm.style.cssText = 'display:block;font-size:13px;color:#26303c;font-weight:600';
      it.appendChild(nm);
      /* ===== 2026-12-07 孝瓏：「每格的灰色文字不要了」→ 選單只留名稱，說明小字整條移除 ===== */
      // if (note) { ... 說明小字已移除 ... }
      it.onmouseenter = function () { it.style.background = '#eef6f1'; nm.style.color = '#0f7a4a'; };
      it.onmouseleave = function () { it.style.background = '#fff'; nm.style.color = '#26303c'; };
      it.onclick = function (ev) { ev.preventDefault(); ev.stopPropagation(); hideBoxMenu(); useBoxPreset(kind); };
      return it;
    }
    /* ===== 2026-12-06 v68 孝瓏：「標題樣式應該要：一般文字／橫線標題／小標題框／大標題框」
       → 名稱改成她的說法，順序也照她寫的（小標題框在前、大標題框在後） */
    /* 2026-12-07 孝瓏：「每格的灰色文字不要了」→ 只給名稱，第三個參數（說明小字）不再傳 */
    menu.appendChild(mi('text', '一般文字'));
    menu.appendChild(mi('hr', '橫線標題'));
    menu.appendChild(mi('sm', '小標題框'));
    menu.appendChild(mi('lg', '大標題框'));
    drop.appendChild(menu);
    menu.style.cssText = 'position:fixed;z-index:10060;background:#fff;border:1px solid #cfd8e3;'
      + 'border-radius:8px;box-shadow:0 10px 28px rgba(20,40,30,.18);padding:0;overflow:hidden;'
      + 'min-width:190px;display:none';
    menu.lastChild.style.borderBottom = '0';   /* 最後一列不要分隔線 */
    t.boxMenu = menu;
    rfs.appendChild(drop);
    if (t.boxLg.parentNode) rfs.appendChild(t.boxLg);
    if (t.boxSm.parentNode) rfs.appendChild(t.boxSm);

    rfs.appendChild(el('span', 'u4ie-sep'));
    /* 字級：只留數字框（改數字就套用） */
    var fsx = document.createElement('input');
    fsx.type = 'text'; fsx.className = 'u4ie-fsx'; fsx.placeholder = '字級'; fsx.title = '字級（例：18，改了就套用）'; fsx.value = '';
    fsx.addEventListener('keydown', function (e) {
      if (e.key === 'Enter') { e.preventDefault(); setFontSize(fsx.value); }
    });
    fsx.addEventListener('change', function () { setFontSize(fsx.value); });
    rfs.appendChild(fsx);
    t.fsx = fsx;
    /* ===== 2026-12-06 v50 孝瓏：「↺ 還原大小的按鈕不用了」→ 移除按鈕（函式 resetFontSize 保留備用） */

    /* ===== 2026-12-06 v67 孝瓏：「字距的部分，保留字距框，拉軸不要了」=====
       ⛔ 舊版：「間距 —／字距 0px」顯示＋行距滑桿(120–260)＋1.7× 倍率＋字距框
       ✅ 新版：只留「字距」數字輸入框（直接打 px）；行距顯示、滑桿、1.7× 全部移除
       （setLineHeight / resetFontSize 保留在程式裡備用，不再掛 UI） */
    rfs.appendChild(el('span', 'u4ie-sep'));
    /* 隱藏節點：維持 t.lhm / t.lsm / t.rsl / t.rslv 的存在，避免其他地方讀到 undefined */
    t.lhm = el('b', 'u4ie-lhm', '—');
    t.lsm = el('b', 'u4ie-lsm', '0px');
    t.rsl = document.createElement('input');
    t.rslv = el('b', 'u4ie-rslv', '1.7×');
    [t.lhm, t.lsm, t.rsl, t.rslv].forEach(function (n) { n.style.display = 'none'; });

    var lsx = document.createElement('input');
    lsx.type = 'text'; lsx.className = 'u4ie-fsx'; lsx.placeholder = '字距';
    lsx.title = '字距（px，正數變寬、負數變緊；清空 = 還原）';
    lsx.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); setLetterSpacing(lsx.value); } });
    lsx.addEventListener('change', function () { setLetterSpacing(lsx.value); });
    rfs.appendChild(lsx);
    t.lsx = lsx;
    t.rw = null; t.rh = null; t.rf = null;
    /* ===== 2026-12-07 v85 孝瓏：「最左邊不要有鉛筆圖示」=====
       ⛔ 舊版把 '✏️' 標題插在工具列最前面 → 最左邊多一顆鉛筆
       ✅ 直接不插（連同後面的分隔線一起省掉） */
    rfs.appendChild(el('span', 'u4ie-sep'));
    rfs.appendChild(t.link);
    rfs.appendChild(t.undo);
    rfs.appendChild(t.redo);
    /* ===== v85（2026-12-07 孝瓏第 3 次：「完成和取消按鈕應該在重做按鈕的右邊」）=====
       v83/v84 只把節點接在重做後面，但少了 ① .u4ie-tb 的按鈕底樣式（看起來像純文字）
       ② gap 只有 5px、取消的 margin-left:8px 被吃掉 → 視覺上像「擠在重做旁邊的一串字」。
       這次：補上按鈕樣式＋明確間距＋nowrap，實測位置後才算完成。 */
    [barCancel, barSave].forEach(function (b) {
      b.classList.add('u4ie-tb');
      b.style.cssText = 'flex:0 0 auto;white-space:nowrap';
    });
    var sep2 = el('span', 'u4ie-sep');
    sep2.id = 'u4ie-sep2';
    sep2.style.cssText = 'flex:0 0 auto;margin:0 4px 0 8px';
    rfs.appendChild(sep2);
    rfs.appendChild(barCancel);
    rfs.appendChild(barSave);
    rfs.appendChild(barMsg);
    /* v85：這排不准換行，避免按鈕被擠到下一排（空間不夠就讓整條工具列自己捲） */
    rfs.style.flexWrap = 'nowrap';
    r1.remove();
    bar.classList.add('u4ie-compact');

    bar.appendChild(rfs);

    /* 2026-12-03 v40 孝瓏：「不要分保存和完成，就直接『完成』按鈕」
       → 只留兩顆：取消（丟棄）/ 完成（存檔 + 推上線一次做完，成功後自動離開編輯）
       v83：這兩顆已搬到上一排（重做右邊），這裡只接線，不再新增第二排 */
    var msg = barMsg, cancel = barCancel, save = barSave;
    cancel.type = 'button'; cancel.title = '放棄這次的修改，離開編輯';
    cancel.onclick = function () { exitEditor(true); };
    save.type = 'button'; save.title = '直接推上線（自動存檔），完成後自動回到預覽畫面';
    save.onclick = function () { doSave(save); };
    /* 取消→完成 8px；完成→訊息 10px（前面與重做的間隔由 sep2 給） */
    barCancel.style.marginLeft = '0';
    barSave.style.marginLeft = '8px';
    barMsg.style.marginLeft = '10px';
    barMsg.style.flex = '0 0 auto';

    bar.classList.add('u4ie-float');
    document.body.appendChild(bar);
    EDIT.msg = msg; EDIT.bar = bar; EDIT.barNode = bar;

    /* ===== 2026-12-01 v31 孝瓏：「工具列應該在文字框上」=====
       → 把「正在編輯的第一個文字框」外包一層 .u4ie-anchorbox，
         工具列用 absolute 定位貼在框的正上方（同左緣、間距 8px），框不會被蓋到；
         框捲出視窗頂端時，工具列才改成 fixed 夾在視窗內。 */
    EDIT.getAnchor = function () {
      var blocks = EDIT.blocks || [];
      for (var i = 0; i < blocks.length; i++) {
        var b = blocks[i];
        if (b && b.box && document.body.contains(b.box) && b.box.offsetParent !== null) return b.box;
      }
      if (EDIT.trackBox && EDIT.trackBox.box && document.body.contains(EDIT.trackBox.box)) return EDIT.trackBox.box;
      return null;
    };
    /* ===== v32 孝瓏：「工具列要緊貼文字框，而且文字框要相連（不要遇到標題框就分開）」=====
       → 不再把單一藍框包一層（那會讓每段各自獨立、中間被 .blankline 撐開），改成：
         ① 工具列 absolute 貼在「整組文字框」的頂端：藍框往外張 12px、第一排文字往上收 12px → margin-bottom:0 + bottom:100% → 零間隙
         ② 整組文字框合成一條：幫每個藍框標記 .u4ie-bxstart / .u4ie-bxend（含中間的 .unit 標題與 .blankline 間隔），
            由 JS 量「框與框之間」的實際空隙，把上一段往下延伸、下一段往上延伸，中間完全密合
         ③ 離開編輯 → 標記與 padding 全清掉，版面還原 */
    EDIT.groupEnds = [];
    EDIT.markEnds = function () {
      var blocks = EDIT.blocks || [];
      (EDIT.groupEnds || []).forEach(function (b) { b.classList.remove('u4ie-bxstart', 'u4ie-bxend'); });
      EDIT.groupEnds = [];
      EDIT.groupBoxes = [];
      blocks.forEach(function (b) {
        var bx = b && b.box; if (!bx) return;
        bx.classList.add('u4ie-bxstart', 'u4ie-bxend');
        EDIT.groupEnds.push(bx);
        EDIT.groupBoxes.push(bx);
      });
      (EDIT.groupEnds || []).forEach(function (bx) {
        var ub = bx.parentNode;
        while (ub && ub !== document.body && ub.children.length === 1 && !ub.classList.contains('u4ie-anchorbox')) {
          ub.classList.add('u4ie-bxend');
          EDIT.groupEnds.push(ub);
          ub = ub.parentNode;
        }
      });
      if (!EDIT.groupEnds.length) return;
      if (!EDIT.chainStyle) {
        var stEl = document.createElement('style');
        stEl.id = 'u4ie-chain';
        stEl.textContent = '';
        (document.head || document.documentElement).appendChild(stEl);
        EDIT.chainStyle = stEl;
      }
      /* ===== 2026-12-02 v38 孝瓏：「還是有雙橫線，請修正」=====
         根因：.u4ie-bxstart/.u4ie-bxend 的 padding+負 margin 讓上一個框的底線、下一個框的頂線
               分別往外張，兩條線之間只剩 0~2px → 肉眼看起來就是「雙橫線」。
         修法：不要再讓框線外張 —— padding/margin 一律歸零，
               改成只畫「一條連續框」(見 placeBar 的 overlay)，各段 .u4ie-ubox 自己不再有框線。 */
      EDIT.chainStyle.textContent = '.u4ie-bxstart{padding-top:0!important;margin-top:0!important}'
        + '.u4ie-bxend{padding-bottom:0!important;margin-bottom:0!important}'
        + '.u4ie-gap:not(.unit){background:transparent!important}';   /* v45：不要把彩色標題框也清成透明 */
    };
    EDIT.attachBar = function () {
      var barEl = EDIT.bar;
      var first = EDIT.groupEnds && EDIT.groupEnds[0];
      if (!barEl || !first || !first.parentNode) return;
      if (barEl._first !== first || barEl.parentNode !== document.body) {
        document.body.appendChild(barEl);
        barEl._first = first;
      }
      barEl.classList.add('u4ie-inbox');
      EDIT.placeBar();
    };
    EDIT.placeBar = function () {
      var barEl = EDIT.bar; if (!barEl) return;
      var first = barEl._first; if (!first) return;
      /* ===== 2026-12-07 v85：「滑動時編輯器不要亂跑」=====
         ⛔ 舊版每捲動一次就重算 barEl.style.left（用 offsetWidth 判斷，但工具列寬度會被內容撐大）
            → 工具列左右跳、整頁跟著亂。
         ✅ 工具列改成整條貼在視窗上緣（left:0/right:0），不再計算位置、不再隨框移動。 */
      if (barEl.classList.contains('u4ie-wbar')) {
        /* v85：整條貼視窗上方，位置固定不再計算（捲動時不會左右跳） */
        barEl.classList.add('u4ie-overlay');
        barEl.style.setProperty('position', 'fixed', 'important');
        barEl.style.setProperty('left', '0', 'important');
        barEl.style.setProperty('right', '0', 'important');
        barEl.style.setProperty('top', '0', 'important');
        barEl.style.removeProperty('bottom');
      }
      var h = barEl.offsetHeight || 60;
      var sx = window.pageXOffset || document.documentElement.scrollLeft || 0;
      var sy = window.pageYOffset || document.documentElement.scrollTop || 0;
      var group = (EDIT.groupBoxes && EDIT.groupBoxes.length) ? EDIT.groupBoxes
                : ((EDIT.groupEnds && EDIT.groupEnds.length) ? EDIT.groupEnds : [first]);
      var i, r, rects = [];
      for (i = 0; i < group.length; i++) { rects.push(group[i].getBoundingClientRect()); }
      var ovL = document.getElementById('u4ie-ovl');
      if (!ovL) {
        ovL = document.createElement('div'); ovL.id = 'u4ie-ovl';
        ovL.style.cssText = 'position:absolute;left:0;top:0;width:0;height:0;pointer-events:none;z-index:10001';
        (document.body || document.documentElement).appendChild(ovL);
      }
      EDIT.overlay = ovL;
      /* ===== v34 孝瓏：「要連在一起，但空行的地方不要雙橫線」=====
         ① 框線：整組只畫「一條連續框」——左/右從最上到最下，上/下只有最外兩條 → 中間永遠不會出現橫線
         ② 空行：把「框與框之間 >= GAP(18px) 的空白」標成 .u4ie-gap 並給固定高度 → 空行在框內看得見，但不是一條線 */
      rects.sort(function (a, b) { return (a.top - b.top) || (a.left - b.left); });
      var GAP = 18, valid = [];
      for (i = 0; i < rects.length; i++) { if (rects[i].height > 0) valid.push(rects[i]); }
      if (!valid.length) { ovL.innerHTML = ''; return; }
      /* 標記空行（框內留白，不是線；稍後微調高度讓整組高度 = 原本頁面高度） */
      var boxesSorted = valid.slice(0).sort(function (a, b) { return a.top - b.top; });
      for (i = 1; i < boxesSorted.length; i++) {
        var gp = boxesSorted[i].top - boxesSorted[i - 1].bottom;
        if (gp >= GAP) {
          var hostEl = group[i - 1] || null;
          if (hostEl && !hostEl.nextElementSibling) continue;
          var markEl = hostEl ? hostEl.nextElementSibling : null;
          while (markEl && !markEl.getBoundingClientRect().height) markEl = markEl.nextElementSibling;
          if (markEl && !(EDIT.gapEls || []).some(function (x) { return x.el === markEl; })) {
            EDIT.gapEls = EDIT.gapEls || [];
            EDIT.gapEls.push({ el: markEl, h: markEl.style.height, m: markEl.style.marginTop });
            markEl.classList.add('u4ie-gap');
            /* ===== 2026-12-06 v53 孝瓏：「按 enter 沒有出現新空行」=====
               ⛔ 舊版在這裡把量到的高度「寫死成 inline height:40px !important」
                  → 空行永遠 40px，按 Enter 產生的新行被壓在同一高度裡（看起來沒反應）、Backspace 也刪不掉
               ✅ 改成只設 min-height（最低留白），內容變多時高度自然往上長。 */
            markEl.style.setProperty('min-height', Math.max(8, Math.round(markEl.getBoundingClientRect().height)) + 'px', 'important');
            markEl.style.removeProperty('height');
          }
        }
      }
      var L = Infinity, R = -Infinity, T = Infinity, B = -Infinity;
      for (i = 0; i < valid.length; i++) {
        L = Math.min(L, valid[i].left); R = Math.max(R, valid[i].right);
        T = Math.min(T, valid[i].top); B = Math.max(B, valid[i].bottom);
      }
      /* 一整條連續框：中間不畫任何橫線 */
      var html = '<div style="position:absolute;left:' + (L - 6 + sx) + 'px;top:' + (T + sy) + 'px;width:' + (R - L + 12) + 'px;height:' + (B - T) + 'px;border:2px solid #3b8ef0;border-radius:3px;pointer-events:none"></div>';
      ovL.innerHTML = html;
      /* ===== 2026-12-06 v45 孝瓏：「編輯的時候所有元素不動」
         ⛔ 舊版把工具列 absolute 貼在框上方 → 直接蓋住頁面原本的標題／作者（Hickory Dickory Dock / David Snell）
         ✅ 改成一律 fixed 貼在視窗頂端（不佔版面、不蓋內容），框往上捲時仍看得到工具列 */
      if (barEl.classList.contains('u4ie-wbar')) {
        /* v85：整條貼上方，位置固定不再計算 */
        barEl.classList.add('u4ie-overlay');
        barEl.style.setProperty('position', 'fixed', 'important');
        barEl.style.setProperty('left', '0', 'important');
        barEl.style.setProperty('right', '0', 'important');
        barEl.style.setProperty('top', '0', 'important');
      } else {
        barEl.classList.add('u4ie-overlay');
        barEl.style.setProperty('position', 'fixed', 'important');
        barEl.style.setProperty('left', Math.max(8, Math.min(L, Math.max(8, window.innerWidth - (barEl.offsetWidth || 360) - 8))) + 'px', 'important');
        barEl.style.setProperty('top', '6px', 'important');
      }
      if (false) {
        /* 不會走到（保留以防回退） */
        barEl.classList.remove('u4ie-overlay');
        barEl.style.setProperty('position', 'fixed', 'important');
        barEl.style.setProperty('left', '8px', 'important');
        barEl.style.setProperty('top', '6px', 'important');
      }
      barEl.style.setProperty('bottom', 'auto', 'important');
    };
    /* v85：編輯中鎖住 body 捲動（版面不捲就不會亂跑），內容區 .wrap 自己捲 */
    bar.classList.add('u4ie-wbar');
    document.body.classList.add('u4ie-lock');
    window.addEventListener('scroll', EDIT.placeBar, true);
    window.addEventListener('resize', EDIT.placeBar);
    /* v85：工具列是 fixed 整條貼頂、body 已鎖捲動 → 不再給 body padding-top（避免版面被推、顯示位置亂跳） */
    /* 量工具列實際高度 → 只讓出那麼多（不亂抓 92px） */
    try {
      var bh = bar.getBoundingClientRect().height || 0;
      if (bh > 20) document.body.style.setProperty('--u4bar-h', Math.round(bh + 8) + 'px');
    } catch (e) {}
    EDIT.markEnds();
    EDIT.placeBar();

    var top = el('button', 'u4ie-top', '↑');
    top.type = 'button'; top.title = '回到頁首';
    top.onclick = function () { window.scrollTo({ top: 0, behavior: 'smooth' }); };
    document.body.appendChild(top);
    EDIT.topBtn = top;

    /* 讓內容不被工具列蓋住：把工具列掛到文字框上方 */
    function fitPad() { document.body.style.paddingTop = '0px'; EDIT.markEnds(); EDIT.attachBar(); }
    fitPad();
    window.addEventListener('resize', fitPad);
    EDIT.fitPad = fitPad;

    /* 游標追蹤 + 快捷鍵 */
    EDIT.pickHandler = function (ev) {
      var x = ev.target;
      if (!x || !x.nodeType || EDIT.bar.contains(x)) return;
      var cand = null;
      if (x.tagName === 'H1' || (x.closest && (x.closest('.unit') || x.closest('.crumb') || x.closest('h2,h3,h4')))) {
        cand = x.nodeType === 1 ? x : x.parentElement;
      }
      if (!cand && x.closest && !x.closest('.u4ie-ubox')) {
        var t = x.closest('.album-card *');
        if (t && !x.isContentEditable) cand = t;
      }
      EDIT.lastPick = cand || null;
      var allH1 = document.querySelectorAll('.u4ie-edit-h1');
      for (var _i = 0; _i < allH1.length; _i++) allH1[_i].removeAttribute('data-u4ie-cur');
      if (cand && cand.classList && cand.classList.contains('u4ie-edit-h1')) cand.setAttribute('data-u4ie-cur', '1');
      markSelEl(cand || (EDIT.fsTarget && EDIT.fsTarget.el));
      refreshTools();
      if (EDIT.placeBar) EDIT.placeBar(true);
    };
    document.addEventListener('mousedown', EDIT.pickHandler, true);
    /* v63：記錄「使用者實際點到的元素」→ 用來顯示插入點所在文字的字級
       （瀏覽器會把 caret 放到外層容器，但使用者眼睛看的是那個小字） */
    document.addEventListener('pointerdown', function (ev) {
      if (!EDIT) return;
      if (EDIT.bar && EDIT.bar.contains(ev.target)) return;
      var t = ev.target;
      EDIT.lastHitEl = (t && t.nodeType === 1) ? t : (t ? t.parentElement : null);
    }, true);

    document.addEventListener('selectionchange', refreshTools);
    document.addEventListener('focusin', refreshTools);
    EDIT.keyHandler = function (ev) {
      var meta = ev.ctrlKey || ev.metaKey;
      if (meta && ev.key.toLowerCase() === 'k') { ev.preventDefault(); toolLink(); }
      else if (meta && ev.key.toLowerCase() === 'z' && !ev.shiftKey) { ev.preventDefault(); undo(); }
      else if (meta && (ev.key.toLowerCase() === 'y' || (ev.key.toLowerCase() === 'z' && ev.shiftKey))) { ev.preventDefault(); redo(); }
      /* ===== 2026-12-06 v59 孝瓏：「空行無法被選取」======
         在 contenteditable 的空行內按 Ctrl+A，瀏覽器只會選「那一條空行」（2 個字元），不是整頁。
         規則：編輯模式下 Ctrl+A = 全選整頁內容（跟一般網頁一致），讓後續「字級／連結／刪除」可以整批套用。 */
      else if (meta && ev.key.toLowerCase() === 'a') {
        var ae = document.activeElement;
        var host = document.querySelector('.content') || document.querySelector('.album-card') || document.body;
        if (EDIT && ae && ae.isContentEditable && host && !EDIT.bar.contains(ae)) {
          ev.preventDefault();
          var rg = document.createRange();
          rg.selectNodeContents(host);
          var s2 = window.getSelection(); s2.removeAllRanges(); s2.addRange(rg);
          syncFontSizeBox();
        }
      }
      /* ===== 2026-12-06 v53 孝瓏：「按 backspace 也沒刪掉空行」=====
         空行本身是一個固定留白，游標在開頭按 Backspace 時瀏覽器不會動它。
         規則：游標在空行最前面按 Backspace → 若內容是空的，直接把這個空行移除；
              若還有字，先正常刪字。刪到沒有空行時不允許（至少留一個，避免版面塌掉）。 */
      else if (ev.key === 'Backspace') {
        var t = ev.target;
        var bl = (t && t.closest) ? t.closest('.blankline') : null;
        if (!bl) return;
        var sel = window.getSelection();
        if (!sel || !sel.rangeCount || !sel.isCollapsed) return;   /* 有選取就交給瀏覽器 */
        var rng = sel.getRangeAt(0);
        /* 判斷游標是否在最前面 */
        var before = rng.cloneRange();
        before.selectNodeContents(bl);
        before.setEnd(rng.startContainer, rng.startOffset);
        var isEmptyBefore = before.toString().replace(/[\u200b\u00a0\s]/g, '') === '';
        if (!isEmptyBefore) return;                                  /* 前面還有字 → 正常刪字 */
        var txt = bl.textContent.replace(/[\u200b\u00a0\s]/g, '');
        if (txt !== '') return;                                      /* 還有字 → 正常刪字 */
        /* v61：空行只是「整排 NBSP 填充」→ 視同空行，可以刪掉 */
        var all = document.querySelectorAll('.blankline');
        if (all.length <= 1) return;                                 /* 至少留一個 */
        ev.preventDefault();
        var prev = bl.previousElementSibling;
        bl.parentNode.removeChild(bl);
        markDirty();
        if (prev) {
          var pr = document.createRange();
          pr.selectNodeContents(prev);
          pr.collapse(false);
          var s2 = window.getSelection(); s2.removeAllRanges(); s2.addRange(pr);
        }
      }
    };
    document.addEventListener('keydown', EDIT.keyHandler);
    /* v57：打字也記歷史（停手 500ms 記一次；離焦點再補記一次） */
    /* v61：空行在「使用者開始打字前」先把整排 NBSP 填充清空（beforeinput 最可靠） */
    document.addEventListener('beforeinput', function (ev) {
      if (!EDIT) return;
      var t = ev.target;
      if (!t || !t.isContentEditable || !t.classList || !t.classList.contains('blankline')) return;
      if (!t._u4blankFilled) return;
      var ins = ev.inputType || '';
      if (!/^(insertText|insertCompositionText|insertFromPaste)$/.test(ins)) return;
      t.textContent = '\u200b\u00a0';
      t._u4blankFilled = 0;
      /* 游標移到結尾（填充之後對應位置） */
      try {
        var rng = document.createRange();
        rng.selectNodeContents(t);
        rng.collapse(false);
        var sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(rng);
      } catch (e) {}
    }, true);

    document.addEventListener('input', function (ev) {
      if (!EDIT) return;
      var t = ev.target;
      if (!t || !t.isContentEditable) return;
      if (EDIT.bar && EDIT.bar.contains(t)) return;
      /* v61：空行一開始都是一整排 NBSP 填充 → 使用者一打字就整段換掉，不留空白噪音 */
      if (t.classList && t.classList.contains('blankline') && t._u4blank){
        var txt = (t.textContent || '').replace(/[\u200b\u00a0]/g, '');
        if (txt && t._u4blankFilled) {
          var caretAt = undefined;
          try {
            var sel = window.getSelection();
            if (sel && sel.rangeCount) caretAt = sel.getRangeAt(0).startOffset;
          } catch (e) {}
          if (caretAt !== undefined) {
            /* 只把「填充的 nbsp」去掉：保留使用者打進來的字 */
            var walker = document.createTreeWalker(t, NodeFilter.SHOW_TEXT, null), n;
            while ((n = walker.nextNode())) {
              if (n.nodeValue && /^[\u200b\u00a0]+$/.test(n.nodeValue)) {
                /* 整段都是填充 → 只留一個 nbsp 當起點，其餘清掉 */
                n.nodeValue = '\u00a0';
              }
            }
            t._u4blankFilled = 0;
          }
        }
      }
      queueSnapshot();
    }, true);
    document.addEventListener('focusout', function () {
      if (!EDIT) return;
      if (_snapTimer) flushSnapshot();
      /* 焦點離開文字（例如點到空白處）→ 稍後重算字級顯示（真的沒插入點就清空） */
      setTimeout(function () { if (EDIT) syncFontSizeBox(); }, 60);
    }, true);
    document.addEventListener('focusin', function () {
      if (!EDIT) return;
      setTimeout(function () { if (EDIT) syncFontSizeBox(); }, 0);
    }, true);
    document.addEventListener('selectionchange', function () {
      if (!EDIT) return;
      /* v93：記錄「選取正在發生」的狀態，供 autoLinkPop 判斷是否該閉嘴（不要搶焦點） */
      try {
        var s0 = window.getSelection();
        if (s0 && s0.rangeCount && !s0.isCollapsed) {
          EDIT._selAt = Date.now();
          EDIT._noAutoPop = 1;
        } else {
          EDIT._noAutoPop = 0;
        }
      } catch (e) {}
      syncFontSizeBox();
      /* 2026-12-06 v66：空行只在「游標所在那一行」補成整排，其餘恢復一小塊 */
      try { caretBlank(); } catch (e) {}
      /* 2026-12-06 v65 孝瓏：「插入點在有連結的文字上，應該也要出現連結編輯框」 */
      if (typeof autoLinkPop === 'function') autoLinkPop();
    });

    /* ===== 2026-12-03 v41 孝瓏：「開啟後所有元素都要在原位才對」=====
       保險機制：進入編輯模式時，只准「文字框取代原本的曲目清單」，其餘元素（標題、作者、影片）位置一律不變。
       做法：記下編輯前每個要被替換的清單位置 → 進入後逐一比對，
             若該文字框的上緣偏離原位超過 3px，才把它挪回去（其他元素完全不動）。 */
    try {
      var anchors = EDIT._origTops || [];
      anchors.forEach(function (a) {
        var bx = a.box;
        if (!bx || !bx.parentNode) return;
        var want = a.top + (window.pageYOffset || 0);
        var now = bx.getBoundingClientRect().top + (window.pageYOffset || 0);
        var d = now - want;
        if (Math.abs(d) > 3) {
          var cur = parseFloat(bx.style.marginTop) || 0;
          bx.style.marginTop = (cur - d) + 'px';
        }
      });
    } catch (e) {}

    snapshot();
    refreshTools();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  function exitEditor(ask) {
    if (!EDIT) return;
    try { clearInterval(EDIT._blankTimer); EDIT._blankTimer = null; } catch (e) {}
    (EDIT.gapEls || []).forEach(function (g) {
      if (!g || !g.el) return;
      g.el.classList.remove('u4ie-gap');
      g.el.style.removeProperty('height');
      g.el.style.removeProperty('min-height');   /* v53：改設 min-height 後也要清掉 */
    });
    EDIT.gapEls = [];
    if (ask && dirty && !confirm('有還沒存的修改，確定離開？')) return;
    closePop();
    if (EDIT.h1) { EDIT.h1.removeAttribute('contenteditable'); EDIT.h1.removeAttribute('data-u4ie'); EDIT.h1.classList.remove('u4ie-edit-h1'); EDIT.h1.removeAttribute('data-u4ie-cur'); }
    if (EDIT.artist) { EDIT.artist.removeAttribute('contenteditable'); EDIT.artist.removeAttribute('data-u4ie'); }
    EDIT.blocks.forEach(function (b) {
      var bx = b.box;
      /* 標題框（.unit）搬回框外原位 */
      if (bx && bx._unit && bx._unit.parentNode === bx) {
        var uEl = bx._unit, uHost = bx._unitParent, before = bx._unitOrigin;
        bx.removeChild(uEl);
        if (uHost) {
          try { uHost.insertBefore(uEl, (before && before.parentNode === uHost) ? before : bx); }
          catch (e) { uHost.insertBefore(uEl, bx); }
        }
      }
      /* 大標題（h1）搬回原本位置（框內第一行） */
      if (bx && bx._h1 && bx._h1wrap && bx._h1wrap.parentNode) {
        var hEl = bx._h1, hWrap = bx._h1wrap, hHost = bx._h1parent, hBefore = bx._h1before;
        hWrap.parentNode.removeChild(hWrap);
        if (hHost) {
          try { hHost.insertBefore(hEl, (hBefore && hBefore.parentNode === hHost) ? hBefore : hHost.firstChild); }
          catch (e) { hHost.insertBefore(hEl, hHost.firstChild); }
        }
      }
      var inUl = bx && bx.parentNode === b.ul;
      if (bx && bx.parentNode) bx.parentNode.removeChild(bx);
      b.ul.style.display = inUl ? 'none' : '';
    });
    if (EDIT.trackBox) {
      /* 大標題搬回原本位置（不在藍框裡了） */
      var tb = EDIT.trackBox, bb = tb.box;
      /* v39：h1 從未搬走，只需移除占位 */
      if (bb._h1slot && bb._h1slot.parentNode) bb._h1slot.parentNode.removeChild(bb._h1slot);
      if (bb.parentNode) bb.parentNode.removeChild(bb);
      tb.ps.forEach(function (p) { p.style.display = ''; });
    }
    if (EDIT.topBtn) EDIT.topBtn.remove();
    if (EDIT.bar) EDIT.bar.remove();
    if (EDIT.placeBar) {
      window.removeEventListener('scroll', EDIT.placeBar, true);
      window.removeEventListener('resize', EDIT.placeBar);
    }
    /* 把相連框的標記與延伸樣式全部清掉（版面還原） */
    if (EDIT.chainStyle) { EDIT.chainStyle.textContent = ''; }
    if (EDIT.overlay && EDIT.overlay.parentNode) EDIT.overlay.parentNode.removeChild(EDIT.overlay);
    document.querySelectorAll('.u4ie-bxstart,.u4ie-bxend').forEach(function (e) {
      e.classList.remove('u4ie-bxstart', 'u4ie-bxend');
    });
    if (EDIT.keyHandler) document.removeEventListener('keydown', EDIT.keyHandler);
    if (EDIT.fitPad) window.removeEventListener('resize', EDIT.fitPad);
    if (EDIT.pickHandler) document.removeEventListener('mousedown', EDIT.pickHandler, true);
    document.removeEventListener('selectionchange', refreshTools);
    if (EDIT) EDIT.lastHitEl = null;
    document.removeEventListener('focusin', refreshTools);
    document.body.classList.remove('u4ie-mode');
    document.body.classList.remove('u4ie-lock');
    try { document.body.style.removeProperty('--u4bar-h'); } catch (e) {}
    EDIT = null; dirty = false; HIST = []; FUT = [];
    var btn = document.querySelector('.u4ie-btn');
    if (btn) { btn.textContent = '✏️'; }
  }

  /* 2026-12-07 v82：推上線請求帶逾時，避免按鈕永遠停在「完成中…」 */
  function fetchTimeout(url, opt, ms) {
    var ac = null;
    try { ac = new AbortController(); } catch (e) {}
    var o = {};
    for (var k in (opt || {})) o[k] = opt[k];
    if (ac) o.signal = ac.signal;
    var tm = setTimeout(function () { try { if (ac) ac.abort(); } catch (e) {} }, ms || 60000);
    return fetch(url, o).then(function (r) { clearTimeout(tm); return r; },
      function (e) { clearTimeout(tm); throw new Error('連不到你電腦上的編輯器（請確認編輯器有開）'); });
  }

  function doSave(btn) {
    if (!EDIT) return;
    var editRef = EDIT;
    btn.disabled = true;
    var old = btn.textContent;
    btn.textContent = '完成中…';
    function restore() { if (btn && btn.parentNode) { btn.disabled = false; btn.textContent = old; } }
    function alive() { return !!EDIT && EDIT === editRef; }
    var jobs = [];
    if (EDIT.state && EDIT.state !== '{}') {
      try {
        var _st = JSON.parse(EDIT.state);
        var _items = Object.keys(_st).map(function (k) { return { sel: k, styles: _st[k] }; });
        if (_items.length) jobs.push(post('save_sizes', { items: _items }));
      } catch (e) {}
    }
    if (EDIT.h1) jobs.push(post('save_h1', { html: htmlOf(EDIT.h1) }));
    if (EDIT.artist) jobs.push(post('save_artist_full', { text: EDIT.artist.textContent.trim() }));
    if (EDIT.blocks.length) {
      jobs.push(post('save_usage_all', {
        blocks: EDIT.blocks.map(function (b, i) {
          return { 'data-u4key': 'k' + (i + 1), html: blockToHtml(b) };
        })
      }));
    }
    if (EDIT.trackBox) {
      /* 外框裡除了段落文字，還可能有搬進来的 h1 → 逐個 .u4ie-main 輸出（維持原本 paras 介面） */
      var mains2 = [].slice.call(EDIT.trackBox.rows.querySelectorAll('.u4ie-main'));
      jobs.push(post('save_use_paras', {
        paras: mains2.map(function (m) {
          return htmlOf(m).replace(/^(<br\s*\/?>)+|(<br\s*\/?>)+$/gi, '').trim();
        }).filter(Boolean)
      }));
    }
    /* 沒有要存的東西 → 直接離開編輯即可（新增的段落會帶在 payload 裡，故空 jobs 視為沒改動） */
    var chain = jobs.length
      ? Promise.all(jobs.map(function (p) {
          /* 2026-12-07 v82：每個存檔請求最多等 45 秒，逾時視為失敗（不再一直卡「完成中…」） */
          return Promise.race([
            p.then(function (d) { return d; }, function (e) { return { error: e.message }; }),
            new Promise(function (res) { setTimeout(function () { res({ error: '存檔／上線等太久（2 分鐘）——請把 .editor-backups\\push.log 貼給 U4' }); }, 120000); })
          ]);
        }))
      : Promise.resolve([]);
    chain
      .then(function (rs) {
        var errs = rs.filter(function (r) { return r && r.error; }).map(function (r) { return r.error; });
        if (errs.length) throw new Error(errs[0]);
        dirty = false;
        if (alive()) setMsg('🚀 上線中…', true);
        var _rel = location.pathname.replace(/^\/+/, '');
        return fetchTimeout(LOCAL_BASE + '/push', { method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ rel: _rel }) }, 120000)
          .then(function (r) { return r.json(); })
          .then(function (d) {
            if (d && d.ok) return d;
            throw new Error((d && (d.error || d.message)) || '上線沒成功');
          }, function () {
            /* 2026-12-07 孝瓏：「幹嘛要存檔，就直接推上線就好啦！」
               → /push 連線失敗先自動重試一次（多半是那一瞬間通道忙），再失敗才回報 */
            return fetchTimeout(LOCAL_BASE + '/push', { method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ rel: _rel }) }, 120000)
              .then(function (r) { return r.json(); })
              .then(function (d2) {
                if (d2 && d2.ok) return d2;
                throw new Error('已存檔，但上線沒成功（' + ((d2 && (d2.message || d2.error)) || '連不到編輯器') + '）→ 再按一次「完成」即可');
              }, function () {
                /* 2026-12-09 v105：連線真的失敗時，去問本機的 /pushlog 把「為什麼」帶回來，
                   不要再用「連不到編輯器」這種查不出病因的字眼 */
                return fetchTimeout(LOCAL_BASE + '/pushlog', { method: 'POST' }, 8000)
                  .then(function (r) { return r.json(); })
                  .then(function (lg) {
                    var tail = lg && lg.log ? String(lg.log).trim().split('\n').slice(-6).join(' ／ ') : '';
                    throw new Error('❌ 已存檔，但推上線失敗：' + (tail || (lg && lg.remote ? 'GitHub 連線異常' : '本機 repo 沒設定遠端')) + '。詳情看 .editor-backups\push.log');
                  }, function () {
                    throw new Error('❌ 已存檔，但推上線失敗（本機編輯器沒回應）。請把 .editor-backups\push.log 貼給我。');
                  });
              });
          });
      })
      .then(function (d0) {
        var d = d0;
        /* ===== 2026-12-07 孝瓏：「我覺得應該要完全推上線才顯示完成」=====
           不再無條件顯示「已上線」：先向本機服務查 /state（dirty／unpushed 都要是 0），
           確認真的進了 git 且已推上去，才說「已上線」；否則明確說「已存檔但沒推上去」。
           ／state 查不到（舊版服務）→ 沿用 /push 的回應（它 ok 才算成功）。 */
        return fetch(LOCAL_BASE + '/state', { method: 'POST' })
          .then(function (r) { return r.json(); })
          .then(function (st) { return { st: st || {}, d: d }; },
                function () { return { st: null, d: d }; });
      })
      .then(function (pack) {
        var st = pack.st, d = pack.d;
        var really = true, why = '';
        if (st && st.ok) {
          if (!st.saved) {
            really = false;
            why = '（還有 ' + (st.dirty || 0) + ' 個檔案沒進 git、' + (st.unpushed || 0) + ' 個 commit 沒推上去）';
          }
        }
        if (!really) {
          /* 檔案已存、但沒推上去 → 直接再打一次 /push（使用者不必再按一次），
             第二次才失敗就明確告訴她「已存檔、未上線」並保留按鈕可重試。 */
          return fetch(LOCAL_BASE + '/push', { method: 'POST' })
            .then(function (r) { return r.json(); })
            .then(function (d2) {
              if (d2 && d2.ok) { really = true; if (d2.reload) d0 = d2; return; }
              throw new Error('已存檔，但推不上線' + why + '（' + ((d2 && (d2.message || d2.error)) || '沒回應') + '）');
            });
        }
        var txt = '🚀 已上線（1–3 分鐘後官網生效）';
        try { window.__u4ieToast = txt; } catch (e) {}
        if (alive()) setMsg(txt, true);
        /* ===== 2026-12-07 孝瓏：「上線完成應該變回預覽畫面，而不是停留在編輯」=====
           伺服器回 reload 網址 → 整頁重新載入（等同重新開網頁），一定回到純預覽；
           舊版服務沒回 reload → 退回原本「離開編輯」的行為。 */
        var target = (typeof d0 !== 'undefined' && d0 && d0.reload) || (pack && pack.d && pack.d.reload) || '';
        if (target) { try { sessionStorage.setItem('u4ie_toast', txt); } catch (e) {} }
        setTimeout(function () {
          if (target) { location.replace(target); return; }
          if (alive()) exitEditor(false);
          toast(txt, true);
        }, 700);
      }, function (err) {
        if (alive()) setMsg('❌ ' + (err && err.message ? err.message : '完成失敗'), false);
        restore();
      });
  }

  /* 輕量提示條（離開編輯後仍看得到結果） */
  function toast(text, ok) {
    var t = document.querySelector('.u4ie-toast');
    if (!t) {
      t = el('div', 'u4ie-toast');
      document.body.appendChild(t);
    }
    t.textContent = text;
    t.classList.toggle('u4ie-toast-bad', !ok);
    t.classList.add('u4ie-toast-on');
    clearTimeout(toast._tm);
    toast._tm = setTimeout(function () { t.classList.remove('u4ie-toast-on'); }, 4200);
  }

  /* ===== 2026-12-07 v90 孝瓏：「按了編輯器，所有字都不見了」=====
     三道保險，讓「按下編輯器」永遠不會變成一片空白：
     ① 進編輯前先把整個 .album-card 的原始 HTML 存一份，並記下進入前的捲動位置
     ② 進編輯後 1.2 秒自我檢查：卡片可見文字量若比原本少 40% 以上 → 自動還原並提示
     ③ 全程 try/catch：enterEditor 丟錯也不留下半壞狀態 */
  function cardTextLen() {
    var c = document.querySelector('.album-card');
    return c ? (c.innerText || '').replace(/\s/g, '').length : -1;
  }
  function enterEditorSafe() {
    var before = cardTextLen();
    if (before <= 0) { enterEditor(); return; }
    try {
      var card = document.querySelector('.album-card');
      EDIT_PRISTINE = { html: card.innerHTML, len: before, scrollY: window.scrollY || 0 };
    } catch (e) { EDIT_PRISTINE = null; }
    try {
      enterEditor();
    } catch (err) {
      restorePristine('編輯器開啟失敗，已還原原樣（' + ((err && err.message) || err) + '）');
      return;
    }
    setTimeout(function () {
      if (!EDIT) return;
      var after = cardTextLen();
      if (before > 40 && after >= 0 && after < before * 0.6) {
        restorePristine('內容好像沒正常顯示，已自動還原原狀並關閉編輯（再點一次 ✏️ 試試；若一直這樣請跟 U4 說）');
      }
    }, 1200);
  }
  var EDIT_PRISTINE = null;
  function restorePristine(msg) {
    try {
      var card = document.querySelector('.album-card');
      if (EDIT_PRISTINE && card && EDIT_PRISTINE.html) {
        /* 直接重載原頁最保險（不動 DOM 殘骸） */
        document.body.classList.remove('u4ie-mode', 'u4ie-lock', 'u4ie-hasbar');
        var bars = document.querySelectorAll('.u4ie-bar'); for (var i = 0; i < bars.length; i++) bars[i].remove();
      }
    } catch (e) {}
    try { EDIT = null; } catch (e) {}
    if (msg) toast(msg, false);
    /* 還原後重新載一次原始頁（最保險） */
    try { setTimeout(function () { location.reload(); }, 1600); } catch (e) {}
  }

  /* ---------- ✏️ 按鈕 ---------- */
  function addButton() {
    if (document.querySelector('.u4ie-btn')) return;
    var b = el('button', 'u4ie-btn', '✏️');
    b.type = 'button';
    b.title = '直接改這一頁的文字（本機編輯器）｜版本 ' + V;
    b.onclick = function () { if (EDIT) { exitEditor(true); } else { enterEditorSafe(); } };
    document.body.appendChild(b);
  }

  function boot() {
    if (!document.querySelector('.album-card')) { document.addEventListener('DOMContentLoaded', function () { boot(); }); return; }
    if (!window.__u4ieV2) { window.__u4ieV2 = V; }
    /* 上線後整頁重新載入 → 用 sessionStorage 帶一句結果提示回來 */
    try {
      var _t = sessionStorage.getItem('u4ie_toast');
      if (_t) { sessionStorage.removeItem('u4ie_toast'); setTimeout(function () { toast(_t, true); }, 400); }
    } catch (e) {}
    if (!injectCSS()) { document.addEventListener('DOMContentLoaded', function () { injectCSS(); boot(); }); return; }
    addButton();
  }

  try { window.__U4IE_V2_LOADED = V; } catch (e) {}
  /* v41：把「實際生效的版本」標在 ✏️ 按鈕上，方便確認是否更新到新版（滑鼠移上去看提示） */
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
  [400, 1500].forEach(function (t) { setTimeout(boot, t); });
})();
