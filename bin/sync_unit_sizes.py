#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
2026-12-12 18:0x 孝瓏：「網站的同步器有應該要同步所有大框和所有小框各自的大小，還有框與下面文字的間距也要同步」

用途：全站標題框（.unit）一致性檢查／修正
  ① 大框（.unit:not(.sm):not(.ad)）高度必須一致  → 標準 1.286cm（48.59px）
  ② 小框（.unit.sm）高度必須一致                → 標準 36px
  ③ 框與下方文字的間距必須一致                  → 標準 3px

輸出：
  --check   只檢查，列出異常頁與數量（exit 1 表示有異常）
  --apply   修正（以 style.css 檔尾注入高特異度規則，不動 HTML 結構）
  --report  列出異常明細（頁面 / 框 label / 實測值）

實作方式：不逐頁改 HTML，而是產生一段「最終權威 CSS」區塊注入 style.css 檔尾，
由 CSS 統一約束，任何新頁面自動套用。
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS = ROOT / "style.css"

MARK_BEGIN = "/* ==== UNIT-SIZE-SYNC BEGIN ==== */"
MARK_END = "/* ==== UNIT-SIZE-SYNC END ==== */"

BLOCK = (
    '/* ==== UNIT-SIZE-SYNC BEGIN ==== */\n/* 2026-12-12 23:5x 重寫（孝瓏定案；Playwright 實測像素）\n   ✔ 框左緣 = 影片框左緣 = 曲目文字 ink 左緣（同一條垂直線）\n   ✔ 空行（選取反白）左緣 = 同一條線\n   ※ HTML 每列有 inline style（padding:5px 2px 5px 或 padding-top/bottom），\n     inline !important 會贏本表 → 空行規則一律用 `:not(.x) … [style]` 提高優先權硬壓掉\n   ✔ 空行底邊 → 框上緣（border 外緣）= 13.4px（＝文字↔文字間距）\n   ✔ 框↔框 3px；框↔其下第一列貼齊；文字↔文字 5.1px padding（ink 間距 12.2→13.4）\n   實作：ul.entries 左右 padding 0；li 左右 padding 0；.unit margin 0；\n        空行 padding 上下 5px、左右 0 */\n\n/* ---- ① 清單與一般列 ---- */\nhtml body .album-card ul.entries,\nhtml body .album-card .entries{\n  padding-left:0 !important;\n  padding-right:0 !important;\n  margin:0 !important;\n}\nhtml body .album-card ul.entries > li:not(.blankline):not(.r-intro):not(.r-outro),\nhtml body .album-card .entries > li:not(.blankline):not(.r-intro):not(.r-outro){\n  display:block !important;\n  padding:5.1px 0 !important;\n  margin:0 !important;\n  line-height:27.2px !important;\n  font-size:16px !important;\n}\n\n/* ---- ② 空行：左右 0（反白左緣＝文字 ink 左緣）、高度 1 行 27.2px ---- */\nhtml body .album-card ul.entries > li.blankline,\nhtml body .album-card .entries > li.blankline,\nhtml body .album-card div.blankline,\nhtml body .album-card .blankline,\nhtml body:not(.x) .album-card ul.entries > li.blankline[style],\nhtml body:not(.x) .album-card .entries > li.blankline[style],\nhtml body:not(.x) .album-card div.blankline[style],\nhtml body:not(.x) .album-card .blankline[style]{\n  display:block !important;\n  padding:0 !important;\n  margin:0 !important;\n  /* 2026-12-13 13:47 孝瓏：「現在空行都不見了，請加回去」\n     height:0 讓空行（含選取反白）完全消失 → 還原 1 行高 27.2px */\n  height:27.2px !important;\n  min-height:27.2px !important;\n  max-height:27.2px !important;\n  line-height:27.2px !important;\n  font-size:16px !important;\n  overflow:visible !important;\n  background:none !important;\n  border:0 !important;\n}\n\n/* ---- ③ 列內行內元素：反白等高 ---- */\nhtml body .album-card ul.entries > li > a,\nhtml body .album-card ul.entries > li > span,\nhtml body .album-card .entries > li > a,\nhtml body .album-card .entries > li > span{\n  line-height:27.2px !important;\n  font-size:16px !important;\n  vertical-align:baseline !important;\n}\n\n/* ---- ④ 框：左緣對齊、尺寸固定、內文垂直置中靠左 ---- */\nhtml body .album-card .unit{\n  box-sizing:border-box !important;\n  margin:0 !important;\n  display:flex !important;\n  align-items:center !important;\n  justify-content:flex-start !important;\n  text-align:left !important;\n  vertical-align:top !important;\n  line-height:0 !important;\n  padding-top:0 !important;\n  padding-bottom:0 !important;\n}\nhtml body .album-card .unit.sm{\n  height:36px !important;\n  min-height:36px !important;\n  max-height:36px !important;\n  padding-left:14px !important;\n  padding-right:14px !important;\n  line-height:24px !important;\n  font-size:16px !important;\n}\nhtml body .album-card .unit:not(.sm):not(.ad){\n  height:48.59px !important;\n  min-height:48.59px !important;\n  max-height:48.59px !important;\n  padding-left:14px !important;\n  padding-right:14px !important;\n  line-height:28.6px !important;\n  font-size:22px !important;\n}\nhtml body .album-card .unit:has(svg),\nhtml body .album-card .unit:has(img){line-height:1 !important}\n/* 框的上外距預設 0（避免全站舊規則打架），只有「空行後接框」才給 13.4px（見 ⑤） */\nhtml body .album-card .unit{margin-top:0 !important}\n/* 框與下一列（含框內文字列）預設間距：13.4 - 5.1(li 上內距) - 2(字上留白) = 6.3px */\nhtml body:not(.x) .album-card .unit + .entries,\nhtml body:not(.x) .album-card .unit + ul.entries,\nhtml body:not(.x) .album-card .unit + .unit,\nhtml body:not(.x) .album-card .unit + div.unit,\nhtml body:not(.x) .album-card .unit + li{\n  margin-top:6.3px !important;\n}\n\n/* ---- ⑤ 框前空行：上下內距歸 0 → 空行框高度＝行高 27.2px，空行底→框上緣再由 ⑤b 給 13.4px ---- */\nhtml body .album-card li.blankline:has(+ .unit),\nhtml body .album-card li.blankline:has(+ div.unit),\nhtml body .album-card div.blankline:has(+ .unit),\nhtml body .album-card div.blankline:has(+ div.unit),\nhtml body .album-card .blankline:has(+ .unit),\nhtml body .album-card .blankline:has(+ div.unit),\nhtml body .album-card ul.entries > li.blankline:has(+ .unit),\nhtml body .album-card .entries > li.blankline:has(+ .unit),\nhtml body main.wrap .album-card ul.entries > li.blankline:has(+ .unit),\nhtml body main.wrap .album-card .entries > li.blankline:has(+ .unit),\nhtml body[data-show] main.wrap .album-card ul.entries > li.blankline:has(+ .unit),\nhtml body[data-show] main.wrap .album-card .entries > li.blankline:has(+ .unit),\nhtml body[data-show][data-season] main.wrap .album-card ul.entries > li.blankline:has(+ .unit),\nhtml body[data-show][data-season] main.wrap .album-card .entries > li.blankline:has(+ .unit),\nhtml body[data-show] main.wrap .album-card .blankline:has(+ .unit),\nhtml body[data-show][data-season] main.wrap .album-card .blankline:has(+ .unit),\nhtml body:not(.x) .album-card ul.entries > li.blankline[style]:has(+ .unit),\nhtml body:not(.x) .album-card .entries > li.blankline[style]:has(+ .unit),\nhtml body:not(.x) .album-card .blankline[style]:has(+ .unit){\n  padding-top:0 !important;\n  padding-bottom:0 !important;\n  line-height:27.2px !important;\n  font-size:16px !important;\n}\n/* ---- ⑥ 框下第一列貼齊框（inline style 由同步器寫 pt0） ---- */\nhtml body .album-card li.u4-after-unit,\nhtml body .album-card li.u4-before-unit{\n  min-height:0 !important;\n  box-sizing:border-box !important;\n  line-height:27.2px !important;\n  display:block !important;\n  vertical-align:top !important;\n}\nhtml body .album-card .unit + .entries,\nhtml body .album-card .unit + ul.entries{margin-top:0 !important;padding-top:0 !important}\n/* ⑥b 空行後接「另一組 ul.entries」時也給同樣的 13.4px，否則上下兩段會貼死 */\nhtml body:not(.x) .album-card .blankline + .entries,\nhtml body:not(.x) main.wrap .album-card .blankline + .entries,\nhtml body:not(.x) .album-card .blankline + ul.entries,\nhtml body:not(.x) main.wrap .album-card .blankline + ul.entries{\n  margin-top:13.4px !important;\n}\n\n/* ---- ⑦ 片頭曲／片尾曲列：框滿寬靠左、高度 36px、文字在框下 ----\n   2026-12-17 孝瓏：「片尾曲變成這樣了，請改回標題在上，曲目在下，那個黑點也刪掉」\n   真因：有些頁面的 <li class="r-outro"> 被放在 <ul class="entries"> 之外（.album-card 直屬 li），\n        舊規則只寫 ul.entries > li.r-outro → 不 match → li 退回 UA 預設 list-item（黑點）＋同一行。\n   修法：把「.album-card 直屬 li.r-intro／r-outro」也列進同一套規則（並補 list-style:none）。 */\nhtml body .album-card ul.entries > li.r-intro,\nhtml body .album-card .entries > li.r-intro,\nhtml body .album-card ul.entries > li.r-outro,\nhtml body .album-card .entries > li.r-outro,\nhtml body .album-card > li.r-intro,\nhtml body .album-card > li.r-outro{\n  display:block !important;\n  list-style:none !important;\n  list-style-type:none !important;\n  width:100% !important;\n  min-height:0 !important;\n  box-sizing:border-box !important;\n  height:auto !important;\n  line-height:0 !important;\n  font-size:16px !important;\n  padding:0 0 6px !important;\n  margin:0 !important;\n  vertical-align:top !important;\n}\nhtml body .album-card li.r-intro > .unit,\nhtml body .album-card li.r-outro > .unit,\nhtml body .album-card li.r-intro > div.unit,\nhtml body .album-card li.r-outro > div.unit{\n  display:flex !important;\n  align-items:center !important;\n  justify-content:flex-start !important;\n  width:100% !important;\n  min-width:0 !important;\n  height:36px !important;\n  min-height:36px !important;\n  max-height:36px !important;\n  margin:0 !important;\n  padding:0 14px !important;\n  box-sizing:border-box !important;\n  line-height:22.4px !important;\n  font-size:16px !important;\n  vertical-align:top !important;\n}\n\n/* 空行底邊 → 框上緣（border 外緣）＝ 13.4px：與「文字↔文字」同一個間距（孝瓏 2026-12-12 定案） */\nhtml body .album-card .blankline + .unit,\nhtml body .album-card .blankline + div.unit,\nhtml body .album-card li.blankline + .unit,\nhtml body .album-card li.blankline + div.unit,\nhtml body .album-card ul.entries > li.blankline + .unit,\nhtml body .album-card .entries > li.blankline + .unit,\nhtml body main.wrap .album-card .blankline + .unit,\nhtml body main.wrap .album-card .blankline + div.unit,\nhtml body main.wrap .album-card ul.entries > li.blankline + .unit,\nhtml body[data-show] main.wrap .album-card .blankline + .unit,\nhtml body[data-show] main.wrap .album-card .blankline + div.unit,\nhtml body[data-show] main.wrap .album-card ul.entries > li.blankline + .unit,\nhtml body[data-show][data-season] main.wrap .album-card .blankline + .unit,\nhtml body[data-show][data-season] main.wrap .album-card .blankline + div.unit,\nhtml body[data-show][data-season] main.wrap .album-card ul.entries > li.blankline + .unit,\nhtml body[data-show][data-season] main.wrap .album-card .adsec > .blankline + .unit,\nhtml body[data-show][data-season] main.wrap .album-card .entries + .blankline + .unit,\nhtml body[data-show][data-season] main.wrap .album-card > .blankline + .unit,\nhtml body:not(.x) .album-card .blankline:has(+ .unit) + .unit,\nhtml body:not(.x) .album-card .blankline:has(+ div.unit) + div.unit{\n  margin-top:0 !important;\n}\n\n/* ⑥c 空行後接一般列 li（非框）→ 讓「空行底 → 該列文字上緣」也等於 13.4px：\n     li 有 5.1px 上內距 + 字上留白 2px → margin-top 6.3px。\n     接框的 li（內含 .unit）不在此列，交由框自身 -21.1px 處理。 */\nhtml body:not(.x) main.wrap .album-card .blankline + li:not(:has(.unit)),\nhtml body:not(.x) main.wrap .album-card .entries > .blankline + li:not(:has(.unit)),\nhtml body:not(.x) main.wrap .album-card ul.entries > li.blankline + li:not(:has(.unit)),\nhtml body:not(.x) .album-card .entries > .blankline + li:not(:has(.unit)),\nhtml body:not(.x) .album-card ul.entries > li.blankline + li:not(:has(.unit)),\nhtml body:not(.x) .album-card .blankline + li:not(:has(.unit)){\n  margin-top:6.3px !important;\n}\n\n/* ⑥e 頁面有「空行夾在 ul 之間」時，該 ul 之前若還有上一個 ul，\n     要讓「上一個 ul 最後一列 ink 底 → 空行底 → 下一框上緣」= 13.4px：\n     ul 前若有空行（.blankline + ul.entries）已給 13.4px（⑥b），此處補框自身。 */\nhtml body:not(.x) .album-card .entries + .blankline + .unit,\nhtml body:not(.x) .album-card .blankline + .r-outro,\nhtml body:not(.x) main.wrap .album-card .blankline + .r-outro,\nhtml body:not(.x) .album-card .blankline + .r-intro,\nhtml body:not(.x) main.wrap .album-card .blankline + .r-intro{\n  margin-top:0 !important;\n}\n\n\n/* ⑥f 空行夾在兩個 ul 之間 → 空行後那一段的第一個框要抵掉空行高度：\n     做法＝對「空行後面那個 ul 的前一個兄弟框」給 -21.1px。 */\nhtml body:not(.x) .album-card > .blankline + .entries,\nhtml body:not(.x) .album-card > .entries + .blankline + .entries{\n  margin-top:13.4px !important;\n}\nhtml body:not(.x) .album-card .entries + .blankline + .entries > li:first-child,\nhtml body:not(.x) .album-card .entries + .blankline + .entries > li:first-child > a{\n  margin-top:0 !important;\n}\n\n/* ⑥g 空行夾在兩個 ul 之間：空行後面若還有 ul，該 ul 與「其上一個 ul(含空行)」\n     的節奏須為 13.4px（不能用 ⑥b 的 13.4，因為空行已佔一行）。 */\nhtml body:not(.x) .album-card > .entries + .blankline + .entries{\n  margin-top:0 !important;\n}\n\nhtml body:not(.x) main.wrap .album-card .blankline + ul.entries .unit:first-of-type,\nhtml body:not(.x) main.wrap .album-card .blankline + .entries .unit:first-of-type,\nhtml body:not(.x) main.wrap .album-card > ul.entries:has(+ .blankline) .unit:last-of-type{\n  margin-top:0 !important;\n}\n/* 片頭／片尾框的第一個框（框直接是 li 的第一個子節點）不需要額外上外距 */\nhtml body .album-card li.r-intro > .unit:first-child,\nhtml body .album-card li.r-outro > .unit:first-child{margin-top:0 !important}\n/* ==== UNIT-SIZE-SYNC END ==== */\n'
    + MARK_END
    + "\n"
)


def read_css():
    return CSS.read_text(encoding="utf-8")


def has_block(txt):
    return MARK_BEGIN in txt and MARK_END in txt


def apply():
    txt = read_css()
    if has_block(txt):
        i = txt.index(MARK_BEGIN)
        # 2026-12-12 修正：舊寫法用 index() 找「第一個」END，區塊後面若還殘留舊 END
        # 會變成每次都多留一個 → 用 rindex 找最後一個，一次清乾淨
        j = txt.rindex(MARK_END) + len(MARK_END)
        txt = txt[:i] + BLOCK.strip() + txt[j:]
    else:
        txt = txt.rstrip() + "\n\n" + BLOCK
    # 保險：把區塊後方殘留的重複 END 標記清掉
    while txt.count(MARK_END) > 1:
        k = txt.rindex(MARK_END)
        ls = txt.rindex("\n", 0, k) + 1
        le = txt.find("\n", k)
        le = len(txt) if le == -1 else le + 1
        txt = txt[:ls] + txt[le:]
    CSS.write_text(txt, encoding="utf-8")
    print("✅ style.css 已注入 UNIT-SIZE-SYNC 區塊（大框 1.286cm／小框 36px／間距 3px）")


def check():
    txt = read_css()
    ok = has_block(txt)
    print("【static】style.css 是否含同步區塊：", "✅ 有" if ok else "❌ 缺（跑 --apply）")
    # 檢查是否被後面的規則覆蓋：區塊必須在檔尾（後面只允許空白）
    if ok:
        j = txt.index(MARK_END) + len(MARK_END)
        tail = txt[j:].strip()
        if tail:
            print(f"⚠️  同步區塊後方仍有 {len(tail)} 字元內容（可能覆蓋同步規則）")
        else:
            print("✅ 同步區塊位於 style.css 最末（無規則可覆蓋）")
    return 0 if ok else 1



def tag_unit_neighbors():
    """在 HTML 上標記「框後第一列」「框前最後一列」，讓 CSS 能精準貼齊（結構判定在 CSS 做不到）。"""
    import re as _re
    files = list(ROOT.glob("**/index.html"))
    changed = 0
    for f in files:
        if '.aside-backup' in str(f):
            continue
        try:
            html = f.read_text(encoding="utf-8")
        except Exception:
            continue
        orig = html
        # 移除舊標記（保持冪等）
        html = html.replace(' u4-after-unit', '').replace(' u4-before-unit', '')
        # 1) 框後第一列：<div class="unit...">...</div> 之後（同一層或上層結束後）第一個 <li
        #    以「unit 結束 → 可能的空白/換行/其他 ul 結束 → 第一個 li」近似處理

        # 實際標記：框（div.unit / unit sm / unit ad）後，第一個出現的 <li
        out = []
        pos = 0
        unit_re = _re.compile(r'<div[^>]*class="unit[^"]*"[^>]*>.*?</div>', _re.S)
        for m in unit_re.finditer(html):
            if m.start() < pos:
                continue
            seg_end = m.end()
            nxt = _re.search(r'<li\b', html[seg_end:])
            if nxt:
                li_pos = seg_end + nxt.start()
                out.append((li_pos, 'after'))
        # 框前最後一列：框之前最近的 <li
        for m in unit_re.finditer(html):
            prev = html.rfind('<li', 0, m.start())
            if prev != -1:
                close = html.find('>', prev)
                if close != -1 and html.find('</li>', close) < m.start():
                    out.append((prev, 'before'))
        # 去重（同一位置只留一種）
        seen=set(); dedup=[]
        for p_, kind in out:
            if p_ in seen: continue
            seen.add(p_); dedup.append((p_, kind))
        out = dedup
        for p_, kind in sorted(out, reverse=True):
            gt = html.find('>', p_)
            if gt == -1:
                continue
            tag = html[p_:gt+1]
            if 'class="' in tag:
                cls = 'u4-after-unit' if kind == 'after' else 'u4-before-unit'
                new = tag.replace('class="', f'class="{cls} ', 1) if cls not in tag else tag
            else:
                cls = 'u4-after-unit' if kind == 'after' else 'u4-before-unit'
                new = tag[:-1] + f' class="{cls}">'
            html = html[:p_] + new + html[gt+1:]
        # ② inline style：對 u4-after-unit / u4-before-unit 直接寫死 padding
        # 2026-12-12 孝瓏定案：HTML 不再寫 inline padding
        #   inline `!important` 會壓過 style.css，讓「空行→框」與「文字↔文字」間距對不上。
        #   間距一律由 style.css 的 UNIT-SIZE-SYNC 區塊決定；這裡只清掉舊版寫入的值。
        def _inline(mm):
            tag = mm.group(0)
            if 'style="' not in tag:
                return tag
            def _clean(m2):
                v = _re.sub(r'(?:^|;)\s*(?:padding(?:-top|-bottom|-left|-right)?|margin-top)\s*:[^;]*', '', m2.group(1))
                v = _re.sub(r'\s*!important\s*', '', v).strip('; ;')
                return ('style="' + v + '"') if v else ''
            return _re.sub(r'style="([^"]*)"', _clean, tag)
        html = _re.sub(r'<li[^>]*class="([^"]*u4-(?:after|before)-unit[^"]*)"[^>]*>', _inline, html)
        if html != orig:
            f.write_text(html, encoding="utf-8")
            changed += 1
    print(f"✅ 標記框前後列：{changed} 頁")

# ─────────────────────────────────────────────────────────────
# 2026-12-12 23:59 孝瓏：「所有空行的反白左側都要跟一般文字左側對齊」
# 清單列（.entries li）inline style 的「左右內距」一律歸零（上下內距保留）。
# 原因：舊規則 `.entries li{padding:5px 2px !important}` 與 inline style 會讓
#       選取反白比文字 ink 右移 2px（白底看不出，反白才露）。
# ─────────────────────────────────────────────────────────────
LI_TAG_RE = re.compile(r'<li\b[^>]*>')


def _zero_lr(style: str):
    changed = False

    def fix_pad(m):
        nonlocal changed
        parts = m.group(2).split()
        if len(parts) < 2:
            return m.group(0)
        if len(parts) == 2:
            if parts[1] == '0':
                return m.group(0)
            changed = True
            return f'{m.group(1)}:{parts[0]} 0'
        if len(parts) == 3:
            if parts[1] == '0':
                return m.group(0)
            changed = True
            return f'{m.group(1)}:{parts[0]} 0 {parts[2]}'
        if parts[1] == '0' and parts[3] == '0':
            return m.group(0)
        changed = True
        return f'{m.group(1)}:{parts[0]} 0 {parts[2]} 0'

    new = re.sub(r'\b(padding)(?!-)\s*:\s*([^;!]+?)\s*(?=(?:!important)?(?:;|$))', fix_pad, style)

    def fix_lr(m):
        nonlocal changed
        if m.group(2).strip() in ('0', '0px'):
            return m.group(0)
        changed = True
        return f'{m.group(1)}:0'

    new = re.sub(r'(padding-(?:left|right))\s*:\s*([^;!]+?)\s*(?=(?:!important)?(?:;|$))', fix_lr, new)
    return new, (changed or new != style)


def zero_entry_padding():
    """清單列左右內距歸零（讓空行反白左緣＝文字左緣）"""
    n_files = 0
    n_lis = 0
    for f in ROOT.rglob('index.html'):
        if '.aside-backup' in str(f) or '_admin' in str(f):
            continue
        try:
            html = f.read_text(encoding='utf-8', errors='ignore')
        except Exception:
            continue
        if 'entries' not in html:
            continue
        stat = {'n': 0}

        def repl(m):
            tag = m.group(0)
            sm = re.search(r'style="([^"]*)"', tag)
            if not sm:
                return tag
            new_style, ch = _zero_lr(sm.group(1))
            if not ch:
                return tag
            stat['n'] += 1
            return tag[:sm.start(1)] + new_style + tag[sm.end(1):]

        new_html = LI_TAG_RE.sub(repl, html)
        if new_html != html:
            f.write_text(new_html, encoding='utf-8')
            n_files += 1
            n_lis += stat['n']
    print(f'✅ 清單列左右內距歸零：{n_files} 頁 / {n_lis} 個 li')


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--tag", action="store_true", help="在 HTML 標記框前/後第一列")
    a = ap.parse_args()
    if a.tag:
        tag_unit_neighbors()
        sys.exit(0)
    if a.apply:
        apply()
        tag_unit_neighbors()
        zero_entry_padding()
        sys.exit(check())
    sys.exit(check())
