#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""title_case_names.py — 曲名「每個英文單字首字母大寫」同步器（孝瓏 2026-12-24）

孝瓏原話：「不對，是作品頁的要改成跟曲目頁一樣每個英文首字母大寫，像『Sweetness Between Lovers』」

問題：之前我誤讀，把曲目頁 h1 改成小寫「Sweetness between lovers」，
      但孝瓏要的是反過來 —— **曲目頁 h1 的正確寫法是每個英文單字首字母大寫（Title Case）**，
      作品頁（worklinks）要跟它一致。

適用範圍（三處一起改，維持「曲目頁 h1 = 正本」）：
  A. 曲目頁 <h1>、<title>、麵包屑末段 → Title Case
  B. worklinks.json 的「曲名 - 作者」曲名部分 → 同 A
  C. 專輯頁列 span.rn / 索引 json → 由 sync_track_names / gen_worklinks 重跑帶動

判定（保守）：
  - 只處理「曲名含 2 個以上英文單字」且「有單字首字母小寫（但非全大寫縮寫）」的
  - 單一單字（例 michikusa）不確定原意 → 不動
  - 已有正確 Title Case 單字保留（不動其他大小寫，如 8bit、Eb、all-caps 縮寫）
  - 不做小字詞例外（of / the / and 一律大寫）→ 照孝瓏「每個英文首字母大寫」

用法：
    python3 bin/title_case_names.py --report
    python3 bin/title_case_names.py --apply
"""
import argparse, glob, html, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from safe_html import safe_write
except Exception:
    safe_write = None

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(SITE, 'music')
H1_RE = re.compile(r'<h1>([\s\S]*?)</h1>')
TITLE_RE = re.compile(r'<title>([\s\S]*?)</title>')
CRUMB_TAIL_RE = re.compile(r'(</a>\s*/\s*)([^<]+)(</div>)')


APOS_SUFFIX_RE = re.compile(r"(['\u2019])([A-Za-z]+)$")


def tc(s):
    """每個英文單字首字母大寫；保留原有大寫（縮寫）與非英文字
    修（2026-12-28 孝瓏：「Ain'T It So 請改成 Ain't It So」）：撇號後的詞尾一律小寫
      （Ain'T→Ain't、Don'T→Don't、Can'T→Can't），不再被「首字母大寫」誤抬。
    """
    out = []
    for w in s.split(' '):
        if not w:
            out.append(w)
            continue
        if w[0].islower() and w[0].isalpha():
            w = w[0].upper() + w[1:]
        w = APOS_SUFFIX_RE.sub(lambda m: m.group(1) + m.group(2).lower(), w)
        out.append(w)
    return ' '.join(out)


def eligible(name):
    """只處理：≥2 個英文單字，且至少一個單字首字小寫（單字不夠長者除外）"""
    ws = [w for w in name.split(' ') if w]
    en = [w for w in ws if re.match(r'^[a-z][A-Za-z\']+$', w)]
    return len(ws) >= 2 and len(en) >= 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--report', action='store_true')
    a = ap.parse_args()
    apply_ = a.apply

    n_pages = 0
    n_wl = 0
    examples = []

    # A. 曲目頁 h1/title/crumb
    for dp, ds, fs in os.walk(LIB):
        if 'index.html' not in fs:
            continue
        p = os.path.join(dp, 'index.html')
        h = open(p, encoding='utf-8', errors='ignore').read()
        if 'class="albumhero"' in h or 'class="albumartist"' not in h:
            continue
        m = H1_RE.search(h)
        if not m:
            continue
        old = html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip()
        if not eligible(old):
            continue
        new = tc(old)
        if new == old:
            continue
        n_pages += 1
        examples.append((old, new))
        if apply_:
            nh = h
            nh = H1_RE.sub(lambda mm: '<h1>%s</h1>' % html.escape(new, quote=False), nh, count=1)
            # title: 「曲名 - 作者｜圖書館音樂研究所」
            tm = TITLE_RE.search(nh)
            if tm:
                t = tm.group(1)
                if t.startswith(html.escape(old, quote=False)) or t.startswith(old):
                    rest = t[len(old):]
                    nh = nh[:tm.start(1)] + html.escape(new, quote=False) + rest + nh[tm.end(1):]
            # crumb 末段（純文字）
            nh = CRUMB_TAIL_RE.sub(lambda mm: mm.group(1) + html.escape(new, quote=False) + mm.group(3), nh, count=1)
            if safe_write:
                safe_write(p, nh, min_ratio=0.9)
            else:
                open(p, 'w', encoding='utf-8').write(nh)

    # B. worklinks.json
    wlp = os.path.join(SITE, 'worklinks.json')
    wl = json.load(open(wlp, encoding='utf-8'))
    for k, v in wl.items():
        name = v[1]
        if ' - ' in name:
            head, tail = name.split(' - ', 1)
        else:
            head, tail = name, None
        if not eligible(head):
            continue
        newh = tc(head)
        if newh == head:
            continue
        n_wl += 1
        if apply_:
            v[1] = newh + (' - ' + tail if tail is not None else '')
    if apply_ and n_wl:
        json.dump(wl, open(wlp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

    print('曲目頁需改: %d ｜ worklinks 需改: %d' % (n_pages, n_wl))
    for o, n in examples[:20]:
        print('  ', o, '->', n)


if __name__ == '__main__':
    main()
