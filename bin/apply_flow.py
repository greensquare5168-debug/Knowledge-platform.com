#!/usr/bin/env python3
"""重寫 style.css 的 U4-FLOW-FIX 區塊（2026-12-13 v2）

孝瓏 2026-12-13 定案：
  1. 空行底 → 框「上緣（border 外緣）」= 13.4px（不是框內文字）
  2. 全站所有「文字↔文字」= 13.4px（不准有 19.5 / 55 / 92.4 那種）
  3. 空行 ↔ 上下文字 = 13.4px

做法：把整個 U4-FLOW-FIX 區塊換成一份乾淨規則，並用 @layer 提高優先權，
      蓋掉本檔前面那堆 -21.1px 負邊距與零散 padding 補償。
"""
import sys, os

P = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'style.css')
BEGIN = '/* ==== U4-FLOW-FIX 2026-12-13 BEGIN ===='
END = '/* ==== U4-FLOW-FIX 2026-12-13 END ==== */'

BLOCK = r'''/* ==== U4-FLOW-FIX 2026-12-13 BEGIN ====
   孝瓏 2026-12-13 定案（三個都要 13.4px，＝一般文字↔文字間距）：
     ① 文字 ↔ 文字
     ② 文字 ↔ 空行、空行 ↔ 文字
     ③ 空行 ↔ 框＝量到「框上緣 border 外緣」，不是框內文字

   為什麼要 @layer：本檔前面有一批 -21.1px 負邊距規則，在 Chrome 的優先度計算下
   會蓋掉後面的正常規則（實測框被往上壓 21px、文字間距變 55/92.4）。
   @layer 內的 !important 一律優先於未分層規則 → 結果可控。

   節奏模型（實測像素）：
     li 一般列      padding 5.1 / 5.1、line-height 27.2 → 文字 ink 高 24，列高 37.4
     li 框前那一列  inline style 把 padding 歸零 → 這裡補回 5.1/5.1（與一般列同高）
     空行           高度 27.2、無 padding
     框 .unit       高 36~48，border-top 2px + padding-top 4px
   因此空行 ↔ 文字、空行 ↔ 框都靠 margin 對齊到 13.4。 */
@layer u4flow{
  /* ---- ⓪ 框前那一列：與一般列同高（補回 inline style 吃掉的上下內距） ---- */
  html body .album-card li.u4-before-unit{
    padding-top:5.1px !important;
    padding-bottom:5.1px !important;
    margin-top:0 !important;
  }

  /* ---- ① 文字 ↔ 文字：一律 13.4（靠 li 自身 5.1 padding，不加多餘外距） ---- */
  html body .album-card ul.entries > li,
  html body .album-card .entries > li{
    margin-top:0 !important;
    margin-bottom:0 !important;
  }

  /* ---- ② 空行本體：高度固定、無內距 ---- */
  html body .album-card .blankline,
  html body .album-card li.blankline,
  html body:not(.x) .album-card .blankline[style],
  html body:not(.x) .album-card li.blankline[style]{
    padding-top:0 !important;
    padding-bottom:0 !important;
    padding-left:0 !important;
    padding-right:0 !important;
    margin-bottom:0 !important;
    border:0 !important;
    list-style:none !important;
  }

  /* ---- ③ 空行「上方」= 13.4 ----
     分母三種情況（實測）：
       a) 上一段是 <ul.entries>、其最後一列 pb=5.1 → 缺口 7.3 → 空行 mt 6.1
       b) 上一段是 <ul.entries>、其最後一列 pb=0（框前那種）→ 缺口 2.2 → 空行 mt 11.2
       c) 空行在 <ul> 內（框前空行），上一列 pb=5.1 → 缺口 7.3 → mt 6.1 */
  html body .album-card .blankline,
  html body .album-card li.blankline,
  html body .album-card div.blankline{
    margin-top:6.1px !important;
  }
  html body .album-card ul.entries > li.blankline,
  html body .album-card ul.entries > li.u4-before-unit{
    margin-top:6.1px !important;
  }
  /* 上一列 pb=0（u4-before-unit 是唯一這種）→ 需 11.2 */
  html body .album-card ul.entries > li.u4-before-unit + li.blankline,
  html body .album-card ul.entries:has(> li:last-child.u4-before-unit) + .blankline{
    margin-top:11.2px !important;
  }

  /* ---- ④ 空行「下方」→ 文字列：13.4（li 自帶 pt 5.1 → ul mt 8.3） ---- */
  html body .album-card .blankline + ul.entries,
  html body .album-card .blankline + .entries{
    margin-top:8.3px !important;
  }

  /* ---- ⑤ 空行「下方」→ 框：13.4（量到框上緣 border 外緣） ---- */
  html body .album-card .blankline + .unit,
  html body .album-card .blankline + div.unit,
  html body .album-card .blankline + li.r-outro,
  html body .album-card .blankline + li.r-intro{
    margin-top:13.4px !important;
  }
  /* 框如果在 ul 的第一列裡（li > .unit），li 的 pt 5.1 會先往下推 → ul mt 8.3 */
  html body .album-card .blankline + ul.entries > li:first-child > .unit,
  html body .album-card .blankline + .entries > li:first-child > .unit{
    margin-top:0 !important;
  }


  /* ---- ⑨ 大框（一般文字）→ 小框：13.4px（2026-12-13 孝瓏：上方是一般文字就要有間距，不准貼死） ----
     原本這裡給 -0.2px，導致「聰明的狐狸」與「哥哥姐姐」兩行貼死。 */
  html body main.wrap .album-card > .unit:not(.sm) + .unit.sm,
  html body main.wrap .album-card > div.unit:not(.sm) + div.unit.sm,
  html body .album-card > .unit:not(.sm) + .unit.sm,
  html body .album-card > div.unit:not(.sm) + div.unit.sm,
  html body[data-show] main.wrap .album-card > .unit:not(.sm) + .unit.sm,
  html body[data-show] main.wrap .album-card > div.unit:not(.sm) + div.unit.sm{
    margin-top:13.4px !important;
  }
  /* ---- ⑥ 清掉舊的負邊距殘留 ---- */
  html body .album-card .blankline + .unit,
  html body .album-card .blankline + div.unit,
  html body .album-card > .entries + .blankline + .entries,
  html body .album-card > ul.entries + .blankline + ul.entries{
    margin-bottom:0 !important;
  }
  html body .album-card li.u4-after-unit,
  html body .album-card li.u4-before-unit{
    margin-top:0 !important;
  }
}
'''
END_MARK = '/* ==== U4-FLOW-FIX 2026-12-13 END ==== */\n'

def main():
    s = open(P, encoding='utf-8').read()
    i = s.find(BEGIN)
    if i < 0:
        print('找不到 BEGIN 標記', file=sys.stderr)
        return 1
    j = s.find(END, i)
    if j < 0:
        # 沒有 END 標記（檔案尾端）→ 截到檔尾
        s = s[:i] + BLOCK + END_MARK
        open(P, 'w', encoding='utf-8').write(s)
        print('已重寫 U4-FLOW-FIX 區塊（原檔無 END，截到檔尾）')
        return 0
    j = s.find('\n', j) + 1
    s = s[:i] + BLOCK + END_MARK + s[j:]
    open(P, 'w', encoding='utf-8').write(s)
    print('已重寫 U4-FLOW-FIX 區塊')
    return 0

if __name__ == '__main__':
    sys.exit(main())
