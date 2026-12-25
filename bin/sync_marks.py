#!/usr/bin/env python3
"""勾叉自動同步（孝瓏 2026-12-10 規則 + 2026-12-12 名詞釐清）

唯一標準：一律由「曲目頁有沒有使用作品」實際推導，不人工填

術語（孝瓏 2026-12-12 定調）：
  - 「專輯」＝音樂庫的專輯（albumhero 頁）
  - 「品牌」＝library/atmosphere 這類廠牌頁
  - 「一張／一張專輯」＝曲目頁（track page）                     ← 決定勾叉的最小單位
  - 「作品目錄頁」＝在「使用公司」裡的節目頁（YOYOTV、巧連智…）

規則：
  1. 專輯頁（含曲目清單）：每一列（曲目頁）自己算
        曲目頁「使用作品」≥1 筆 → ✓
        沒有使用作品            → ✕
  2. 品牌頁（廠牌頁，列的是專輯）：只要旗下**任一張專輯**有被使用 → ✓；
        全部專輯都沒使用 → ✕
  3. 作品目錄頁（使用公司 → 品牌 → 節目…）：只要旗下**任一曲目頁**有被使用 → ✓；
        完全沒有 → ✕
  （舊的 ↻ mark-dup 廢除，改成 ✓ 或 ✕）

用法：
  python3 bin/sync_marks.py --check    # 只檢查（有不一致 exit 1）
  python3 bin/sync_marks.py --apply    # 修正並寫回（走 safe_html）
  python3 bin/sync_marks.py --apply --show 巧連智   # 只看／只修某子路徑
"""
import argparse
import glob
import os
import re
import sys
from collections import Counter
from urllib.parse import unquote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from safe_html import safe_write
except Exception:  # pragma: no cover
    safe_write = None

ROOT = 'music'
MARK_OK = ('<span class="mark" title="有" style="display:inline-flex;align-items:center;'
           'justify-content:center;width:18px;height:18px;padding:0;line-height:1;font-size:11px;'
           'background:#eaf7ef;color:#12894a;border:1px solid #bfe6cd">✓</span>')
MARK_X = ('<span class="mark mark-x" title="無" style="display:inline-flex;align-items:center;'
          'justify-content:center;width:18px;height:18px;padding:0;line-height:1;font-size:11px">✕</span>')
ROW_A = re.compile(r'<a class="row" href="([^"]+)"[^>]*>')
MARK_RE = re.compile(r'<span class="mark(?: mark-\w+)?"[^>]*>(?:[^<]*)</span>')
MUTED_RE = re.compile(r'<span class="muted"(?:\s[^>]*)?></span>')


def norm_track(u):
    u = unquote(u).split('#')[0].split('?')[0]
    if u.startswith('/Knowledge-platform.com/'):
        u = u[len('/Knowledge-platform.com/'):]
    u = u.rstrip('/')
    if not u.endswith('.html'):
        u += '/index.html'
    return os.path.normpath(u)


def is_work_page(h):
    """作品頁（使用公司的集數頁）：有 ytframe 或 unit 區塊、沒有曲目清單"""
    if 'albumlist' in h or 'albumhero' in h:
        return False
    return 'class="ytframe"' in h or '<div class="unit' in h


def track_has_usage(h):
    r"""曲目頁有沒有「使用作品」列。

    2026-12-15 修（USO-800 等 13 頁誤打 ✕ 的原因）：
      舊寫法只認 `<li><a href="/Knowledge-platform.com/...">` → 漏掉兩種實際存在的格式：
      ① <li><span class="u4line"><a …>  （dl-music jpx-pro-vol4/vol5）
      ② href 是相對路徑（../../../../yoyotv/…），沒有 /Knowledge-platform.com/
      ③ <ul class="entries"> 裡夾了 <div class="srccap"> 等雜內容，用 <ul>…</ul> 抓不到
    改法：h1 之後逐個 <li> 看，只要有 <a href>（排除 http/mailto 外連）就算有使用作品。
    """
    body = h.split('<h1>', 1)[-1]
    # ① 先看所有 <ul class="entries"> 內容合起來（有人一頁放兩個 ul：ytframe 一個、作品一個 → 不能只抓第一個）
    scopes = re.findall(r'<ul class="entries">(.*?)(?:</ul>|</script>)', body, re.S)
    scope = ''.join(scopes)
    if not scope:
        # 2026-12-15：有些舊頁沒有 <ul class="entries">，作品 <li> 直接裸放在 <p class="has-no-use"> 之後
        # （例 arcadia cos-14 的 birthday-party-oswald-rom）→ 退回「h1 之後找 <li><a href=…」的寬鬆寫法
        scope = body
    for lm in re.finditer(r'<li[^>]*>', scope):
        seg = scope[lm.end():]
        nxt = re.search(r'<li[^>]*>', seg)
        if nxt:
            seg = seg[:nxt.start()]
        for href in re.findall(r'<a href="([^"]+)"', seg):
            if href.startswith('http') or href.startswith('mailto:'):
                continue
            return True
    return False


def cur_mark(seg):
    # 2026-12-16：品牌頁的列 mark 在 srcb「之後」（專輯頁在之前）。
    # 舊寫法切到 class="srcb" 之前 → 品牌頁每列都讀不到 mark（回 none）→ 勾叉檢查漏掉 127 個品牌頁。
    # 改成整段找（每列只會有一個 mark，已實測）。
    m = MARK_RE.search(seg)
    if not m:
        return 'none'
    s = m.group(0)
    if 'mark-dup' in s:
        return 'dup'
    if 'mark-x' in s:
        return 'x'
    inner = re.sub(r'<[^>]+>', '', s)          # 只留標記的內容文字
    return 'ok' if inner.strip() else 'empty'  # 空殼（只有 ✓ 沒有樣式）＝未設定


def is_brand_page(h):
    """品牌頁＝列的是專輯（廠牌頁）；作品目錄頁列的是曲目頁／節目頁"""
    return 'albumlist cards' in h or 'cover logo' in h


def write(p, html):
    if safe_write:
        safe_write(p, html)
    else:
        open(p, 'w', encoding='utf-8').write(html)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--show')
    a = ap.parse_args()
    if not (a.check or a.apply):
        a.check = True

    # ---- 1. 掃全部頁面 ----
    pages = {}
    for p in glob.glob(os.path.join(ROOT, '**', 'index.html'), recursive=True):
        p = os.path.normpath(p)
        try:
            pages[p] = open(p, encoding='utf-8').read()
        except Exception:
            continue

    # 2026-12-13：使用公司分支（品牌/節目/集數頁）不加勾叉 → 這裡就不收進 lists
    # 2026-12-19：整個 music/company/ 分支都算（含未來新公司）
    def _is_brand_branch(path):
        rel = path.replace(os.sep, '/')
        return rel.startswith('music/company/')

    tracks, albums, lists = {}, [], []
    for p, h in pages.items():
        # 2026-12-16：專輯頁（albumhero）「也有」class="albumartist"（heroinfo 的藝人名）→
        #   舊寫法先認 albumartist 把這 84 頁當曲目頁 → 品牌頁列到它們時 used False → 勾→✕ 誤判 86 列。
        #   正解：先認 albumhero＝專輯頁；沒有 albumhero 才看 albumartist＝曲目頁。
        if 'class="albumhero"' in h:
            albums.append(p)
        elif 'class="albumartist"' in h:
            tracks[p] = track_has_usage(h)
        elif 'class="album-card"' in h and ('class="ytframe"' in h or 'class="srcframe"' in h):
            # 2026-12-25 孝瓏：NSPS-CP01 這類曲目頁沒有 <div class="albumartist">（作者只寫在專輯頁 rnsub）
            #   → 舊分類判成 other → 有使用作品也被打 ✕（Olympic Victory 被孝瓏抓到）
            #   改補一條：album-card + ytframe/srcframe（沒有 albumhero）＝曲目頁
            tracks[p] = track_has_usage(h)
        if 'albumlist' in h and not _is_brand_branch(p):
            lists.append(p)

    # ---- 2. 專輯是否「有使用」＝任一曲目頁有使用 ----
    album_rows = {}
    album_any = {}
    for p in albums:
        rows = [norm_track(os.path.join(os.path.dirname(p), x)) for x in ROW_A.findall(pages[p])]
        album_rows[p] = rows
        album_any[p] = any(tracks.get(r, False) for r in rows)

    # ---- 2b. 遞迴「有使用」：list 頁（品牌頁 → 專輯頁 → 曲目頁）只要子項任一個有使用就算有
    #   2026-12-16 孝瓏：「JPX Pro 品牌頁的 Happy Step 應該打勾…專輯中只要有一個被使用，品牌頁中就要顯示勾」
    #   舊版只用 tracks/album_any 兩層，品牌頁列專輯時被當成「整頁一個勾」（寫進第一列）→ 錯。
    #   改成 used(p) 遞迴：cur 的每一列 mark = used(該列連到的頁)。
    def _kind(path, h):
        if 'class="albumhero"' in h:
            return 'album'
        if 'class="albumartist"' in h:
            return 'track'
        if 'class="album-card"' in h and ('class="ytframe"' in h or 'class="srcframe"' in h):
            return 'track'   # 2026-12-25：無 albumartist 的曲目頁（NSPS-CP01 等）
        if 'albumlist' in h:
            return 'list'
        return 'other'

    _used_memo = {}

    def used(path, depth=0):
        if path in _used_memo:
            return _used_memo[path]
        h = pages.get(path)
        if h is None:
            return False
        k = _kind(path, h)
        if k == 'track':
            v = tracks.get(path, False)
        elif k in ('album', 'list'):
            rows = [norm_track(os.path.join(os.path.dirname(path), x)) for x in ROW_A.findall(h)]
            v = any(used(r, depth + 1) for r in rows if r in pages) if (rows and depth < 8) else False
        else:
            v = False
        _used_memo[path] = v
        return v

    # ---- 3. 逐頁算期望值 ----
    plans = []          # (page, want, note)
    # 2026-12-13 孝瓏定案：勾叉只在「音樂圖書館」（有專輯曲目的部分）。
    # 「使用公司」分支（品牌／節目／集數頁）一律不加標記 → 同步器不得補回。
    # 2026-12-18：公司頁搬家 → /music/company/<品牌>/（舊 music/<品牌>/ 也要認）
    # 2026-12-19 品牌目錄改英文：巧連智→Benesse、公視→PTS、momo親子台→Momokids、古古食→Good-Good-Food
    BRANDS = ('YOYOTV', 'Benesse', 'PTS', 'Momokids', 'Good-Good-Food',
              'company/YOYOTV', 'company/Benesse', 'company/PTS', 'company/Momokids', 'company/Good-Good-Food',
              # 舊名保留（保險）
              '巧連智', '公視', 'momo親子台', '古古食')
    BRANDS_LEGACY = ('yoyotv', 'company/yoyotv')  # 舊小寫（目錄已改 YOYOTV）
    for p in lists:
        rel = p.replace(os.sep, '/')
        # 入口頁本來就沒有勾叉
        if rel.endswith('music/company/index.html') or rel.endswith('music/index.html'):
            continue
        # 使用公司分支（品牌/節目/集數頁）→ 跳過，不加任何標記
        if rel.startswith('music/company/') or any(('music/%s/' % b) in rel for b in BRANDS):
            continue
        h = pages[p]
        rows = [norm_track(os.path.join(os.path.dirname(p), x)) for x in ROW_A.findall(h)]
        if not rows:
            continue
        plans.append((p, 'rows', 'leaf'))

    # ---- 4. 比對現況 ----
    fixes, broken, skipped = [], [], []      # fixes: (page, want, cur, abs_start)
    head_bad = []               # (page, want, cur)  頁首單一勾叉
    for p, want, kind in plans:
        h = pages[p]
        base = os.path.dirname(p)
        if want == 'rows':
            for m in ROW_A.finditer(h):
                t = norm_track(os.path.join(base, m.group(1)))
                k = m.start()
                end = h.find('</li>', k)
                if end < 0:
                    continue
                c = cur_mark(h[k:end])
                w = 'ok' if used(t) else 'x'
                if not os.path.exists(t):
                    broken.append(t)
                if c == 'empty':       # 空殼標記：不管內容是什麼，一律重寫成有樣式的 ✓/✕
                    fixes.append((p, w, c, k))
                    continue
                if c != w:
                    fixes.append((p, w, c, k))
        else:
            marks = ['ok' if 'mark-x' not in x else 'x' for x in MARK_RE.findall(h)]
            cur = marks[0] if marks else 'none'
            if cur != want:
                head_bad.append((p, want, cur))

    if a.show:
        key = a.show
        fixes = [f for f in fixes if key in f[0]]
        head_bad = [f for f in head_bad if key in f[0]]

    n_leaf = sum(1 for _, w, k in plans if w == 'rows')
    n_brand = sum(1 for _, w, k in plans if w != 'rows')
    print(f'曲目頁 {len(tracks)}｜有使用作品 {sum(tracks.values())}｜專輯 {len(albums)}'
          f'（有使用 {sum(album_any.values())}）｜清單頁 {n_leaf + n_brand}'
          f'（逐列 {n_leaf}／品牌單叉 {n_brand}）')
    print(f'① 逐列勾叉不一致：{len(fixes)}  '
          f'{dict(Counter(f"{c}→{w}" for _, w, c, _ in fixes))}')
    for f in fixes[:8]:
        print(f'   {f[2]:4}→{f[1]:2}  {f[0].split(os.sep)[-2][:56]}')
    if len(fixes) > 8:
        print(f'   …另有 {len(fixes) - 8} 筆')
    print(f'② 頁首／品牌勾叉不一致：{len(head_bad)}  '
          f'{dict(Counter(f"{c}→{w}" for _, w, c in head_bad))}')
    for f in head_bad[:8]:
        print(f'   {f[2]:4}→{f[1]:2}  {f[0]}')
    print(f'③ 連到不存在的曲目頁（只列出前 5 筆，供修連結參考）：{len(broken)}')
    for b in list(dict.fromkeys(broken))[:5]:
        print(f'   {b}')
    if skipped:
        print(f'④ 找不到可插入位置（已跳過）的頁面：{len(set(skipped))}')

    if a.apply and (fixes or head_bad):
        # 逐列：從後往前改
        per = {}
        for f in fixes:
            per.setdefault(f[0], []).append(f)
        fixed = 0
        for p, items in per.items():
            out = pages[p]
            for _, want, _, k in sorted(items, key=lambda x: -x[3]):
                end = out.find('</li>', k)
                if end < 0:
                    continue
                seg = out[k:end]
                # 2026-12-16：品牌頁的列 mark 在 class="srcb" 之後（專輯頁在之前）→ 不可切。
                mk = MARK_RE.search(seg)
                new = MARK_OK if want == 'ok' else MARK_X
                # 舊版直接找 class="muted"；'class="muted"></span>' 這種寫法（換行後有空白）
                # 會搜不到 → 勾叉被跳過。改用「本列唯一那個 muted 空槽」定位。
                if mk:
                    s, e = k + mk.start(), k + mk.end()
                    out = out[:s] + new + out[e:]
                    fixed += 1
                    continue
                mt = MUTED_RE.search(seg)
                if mt:
                    s = k + mt.end()
                else:
                    # 沒有勾叉也沒有 muted 空槽（例：Parry 舊格式）→ 放在 › 之前
                    go = re.search(r'<span class="go"[^>]*>', seg)
                    if not go:
                        skipped.append(p)
                        continue
                    s = k + go.start()
                out = out[:s] + new + out[s:]
                fixed += 1
            write(p, out)
        # 頁首／品牌：只換第一個勾叉
        head_fixed = 0
        for p, want, _ in head_bad:
            h = open(p, encoding='utf-8').read()
            m = MARK_RE.search(h)
            new = MARK_OK if want == 'ok' else MARK_X
            if m:
                h = h[:m.start()] + new + h[m.end():]
                write(p, h)
                head_fixed += 1
        print(f'✅ 已修正：逐列 {fixed} 個、品牌頁 {head_fixed} 個')

    # ---- 5. 連帶跑「（尚未發現使用作品）」同步（孝瓏 2026-12-19：有作品就不要有那行）----
    # 只在 --apply 時跑；standalone 也可單獨跑 bin/sync_has_no_use.py
    if a.apply:
        try:
            import subprocess
            r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                            'sync_has_no_use.py'), '--apply'],
                               capture_output=True, text=True)
            tail = [x for x in (r.stdout or '').strip().splitlines() if x.startswith('✅')]
            print('   ↳ has-no-use 同步：' + (tail[0] if tail else 'ok'))
        except Exception as e:  # pragma: no cover
            print('   ↳ has-no-use 同步失敗：', e)

    sys.exit(1 if (fixes or head_bad or broken) else 0)


if __name__ == '__main__':
    main()
