#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_brand_filter.py — 品牌頁「篩選器」同步器（孝瓏 2026-12-30 交辦）

孝瓏原話：「另外篩選器沒同步，加入同步器，品牌頁結構都是頂端品牌名稱，下面篩選器，然後才是個專輯」

問題：NSP（Non-Stop Premiere）品牌頁少了樣式 (.afstat) 與完整的篩選器腳本
      （只有 6 行的簡版 → 選「已使用」完全沒反應），其它 120 個品牌頁都是完整版。

本同步器統一品牌頁（music/library/<BRAND>/index.html，共 121 頁）為同一結構：
    1. <h1>品牌名稱</h1>  ← 最頂端
    2. <div class="albumfilter">…</div>  ← 篩選器（使用狀況：全部/已使用）
    3. <ul class="albumlist cards">…</ul>  ← 專輯列表
    ＋ <style> 內的 .albumfilter / .afempty / .afstat 規則（缺就補）
    ＋ 頁尾完整的篩選器 <script>（跟 120 頁相同的正本）

用法：
    python3 bin/sync_brand_filter.py            # 預覽（列出要修的頁）
    python3 bin/sync_brand_filter.py --apply    # 寫入（走 safe_html 驗證）
    python3 bin/sync_brand_filter.py --check    # 有要修 → exit 1
"""
import argparse
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from safe_html import safe_write

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
LIB = os.path.join(ROOT, 'music', 'library')

# ── 品牌頁正本樣式（來自既有 120 頁，含 .afstat）────────────────────────────
FILTER_CSS_TAIL = """
.albumfilter .afstat{margin-left:auto;font-size:13px;color:#6b7280}
"""

FILTER_CSS_FULL = """.albumfilter{display:flex;gap:8px;align-items:center;margin:6px 0 12px;flex-wrap:wrap}
.albumfilter .afbtn{font:inherit;font-size:14px;padding:5px 12px;border-radius:999px;border:1px solid #cfd8e3;background:#fff;color:#334;cursor:pointer}
.albumfilter .afbtn.active{background:#2f6feb;border-color:#2f6feb;color:#fff}
.albumfilter{position:relative}
.albumfilter .aftoggle{font:inherit;font-size:13px;line-height:1;padding:7px 11px;border-radius:8px;border:1px solid #cfd8e3;background:#fff;color:#334;cursor:pointer;display:inline-flex;align-items:center;gap:6px}
.albumfilter .aftoggle:hover{background:#eef3fb}
.albumfilter .aftoggle .afcur{color:#2f6feb;font-weight:600}
.albumfilter .aftoggle .arw{display:inline-block;transition:transform .15s;font-size:10px;color:#8a97a8}
.albumfilter.open .aftoggle .arw{transform:rotate(180deg)}
.albumfilter .afpanel{display:none;flex-direction:column;gap:2px;margin-top:8px;padding:6px;border:1px solid #e3e8ee;border-radius:10px;background:#fff;box-shadow:0 6px 18px rgba(20,40,70,.08);width:120px;max-height:260px;overflow:auto;position:absolute;z-index:30}
.albumfilter.open .afpanel{display:flex}
.albumfilter .afpanel .afbtn{font:inherit;font-size:13px;line-height:1.2;display:block;width:100%;text-align:left;padding:6px 10px;border-radius:6px;border:0;background:transparent;color:#334;cursor:pointer}
.albumfilter .afpanel .afbtn:hover{background:#eef3fb}
.albumfilter .afpanel .afbtn.active{background:#2f6feb;border-color:#2f6feb;color:#fff}
.afempty{list-style:none;padding:10px 2px;color:#6b7280;font-size:14px}

.albumfilter .afstat{margin-left:auto;font-size:13px;color:#6b7280}
"""

# ── 品牌頁篩選器腳本正本（120 頁相同那支）──────────────────────────────────
FILTER_JS_FULL = """<script>
(function(){
 var bar=document.querySelector('.albumfilter'); if(!bar) return;
 var ul=document.querySelector('ul.albumlist'); if(!ul) return;
 var rows=[].slice.call(ul.querySelectorAll('li'));
 function used(r){return !r.querySelector('.mark-x');}
 var n=rows.filter(used).length, stat=bar.querySelector('.afstat');
 if(stat){stat.textContent='已使用 '+n+' / '+rows.length+' 張';}
 var tgl=bar.querySelector('.aftoggle'), cur=bar.querySelector('.afcur');
 function setOpen(o){bar.classList.toggle('open',o);if(tgl)tgl.setAttribute('aria-expanded',o?'true':'false');}
 if(tgl)tgl.addEventListener('click',function(e){e.preventDefault();e.stopPropagation();setOpen(!bar.classList.contains('open'));});
 var empty=document.createElement('li'); empty.className='afempty'; empty.style.display='none'; empty.textContent='（目前沒有已使用的專輯）'; ul.appendChild(empty);
 function apply(f){
  rows.forEach(function(r){r.style.display=(f==='used'&&!used(r))?'none':'';});
  empty.style.display=(f==='used'&&n===0)?'':'none';
  [].forEach.call(bar.querySelectorAll('.afbtn'),function(b){b.classList.toggle('active',b.getAttribute('data-f')===f);});
  if(cur)cur.textContent=(f==='used')?'已使用':'全部';
 }
 bar.addEventListener('click',function(e){
   var b=e.target.closest?e.target.closest('.afbtn'):null; if(!b)return;
   apply(b.getAttribute('data-f')); setOpen(false);
 });
 document.addEventListener('click',function(e){ if(!bar.contains(e.target)) setOpen(false); });
 var f='all'; /* 2026-12-19 孝瓏：刷新後一律回全部，不再記住上次篩選 */
 apply(f); setOpen(false);
})();
</script>"""

# 篩選器 HTML（有 .aftoggle 下拉的新版；舊版兩顆按鈕也一併統一成新版）
FILTER_HTML_FULL = ('<div class="albumfilter"><button class="aftoggle" type="button" aria-expanded="false">'
                    '使用狀況 <span class="afcur">全部</span> <span class="arw">▼</span></button>'
                    '<div class="afpanel"><button class="afbtn active" data-f="all">全部</button>'
                    '<button class="afbtn" data-f="used">已使用</button></div></div>')

H1_RE = re.compile(r'<h1>(.*?)</h1>', re.S)
FILTER_DIV_RE = re.compile(r'<div class="albumfilter">.*?</div>\s*</div>', re.S)


def fix_page(src):
    """回傳 (new_src, state, notes)"""
    notes = []
    if 'class="albumfilter"' not in src:
        return src, 'no_filter', notes

    new = src

    # 1) <style> 補篩選器樣式（2027-01-01 孝瓏：NSP 頁完全沒有 <style> → 篩選器沒樣式）
    m = re.search(r'<style>(.*?)</style>', new, re.S)
    if m:
        css = m.group(1)
        if '.albumfilter .aftoggle' not in css:
            new = new[:m.end() - len('</style>')] + FILTER_CSS_FULL + new[m.end() - len('</style>'):]
            notes.append('css_full')
        elif '.afstat' not in css:
            new = new[:m.end() - len('</style>')] + FILTER_CSS_TAIL + new[m.end() - len('</style>'):]
            notes.append('css')
    elif '</head>' in new:
        new = new.replace('</head>', '<style>' + FILTER_CSS_FULL + '</style>\n</head>', 1)
        notes.append('css_block')
    else:
        return src, 'no_head', notes

    # 2) 篩選器 HTML 統一成新版（.aftoggle 下拉）
    if 'aftoggle' not in new:
        fm = FILTER_DIV_RE.search(new)
        if fm:
            new = new[:fm.start()] + FILTER_HTML_FULL + new[fm.end():]
            notes.append('html')
        else:
            return src, 'filter_html_unknown', notes

    # 3) 頁尾篩選器腳本統一成正本（比對是否已有正本）
    if FILTER_JS_FULL not in new:
        # 舊版腳本：有 querySelector('.albumfilter') 但內容不同 → 換掉
        for mm in re.finditer(r'<script>\s*\(function\(\)\{.*?querySelector\(\'\.albumfilter\'\).*?</script>', new, re.S):
            if (mm.end() - mm.start()) >= 1200:   # 已是完整版（只是內容略異）→ 換成正本
                new = new[:mm.start()] + FILTER_JS_FULL + new[mm.end():]
                notes.append('js')
                break
            else:
                new = new[:mm.start()] + FILTER_JS_FULL + new[mm.end():]
                notes.append('js_simple')
                break
        else:
            # 完全沒有篩選器腳本 → 插在 </body> 前
            if '</body>' in new:
                new = new.replace('</body>', FILTER_JS_FULL + '</body>', 1)
                notes.append('js_added')
            else:
                return src, 'no_body', notes

    # 4) 結構順序檢查：h1 < albumfilter < ul.albumlist
    i_h1 = new.find('<h1>')
    i_af = new.find('class="albumfilter"')
    i_al = new.find('ul class="albumlist')
    if not (0 <= i_h1 < i_af < i_al):
        return src, 'order_wrong', notes

    if new == src:
        return src, 'ok', notes
    return new, 'fixed', notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()

    files = sorted(glob.glob(os.path.join(LIB, '*', 'index.html')))
    todo = []
    stats = {}
    for f in files:
        src = open(f, encoding='utf-8').read()
        new, st, notes = fix_page(src)
        stats[st] = stats.get(st, 0) + 1
        if st == 'fixed':
            todo.append((f, notes))
            if args.apply:
                safe_write(f, new)

    print('品牌頁 %d｜已正確 %d｜待修 %d｜其它 %s'
          % (len(files), stats.get('ok', 0), len(todo),
             {k: v for k, v in stats.items() if k not in ('ok', 'fixed')}))
    for f, notes in todo[:50]:
        print('  -', os.path.relpath(f, ROOT), '+'.join(notes))
    if len(todo) > 50:
        print('  … 另有 %d 頁' % (len(todo) - 50))
    if args.apply and todo:
        print('✅ 已寫入 %d 頁' % len(todo))
    if args.check and todo:
        sys.exit(1)


if __name__ == '__main__':
    main()
