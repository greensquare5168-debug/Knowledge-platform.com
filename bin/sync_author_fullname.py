#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_author_fullname.py — 作者筆名／簡縮寫 → 本全名 全站同步器（孝瓏 2026-12-31）

背景：作者筆名對照表（作者筆名對照.json）把筆名／簡縮寫換成本全名，但 sync_composer_order
只在「曲目頁」內換（albumartist / <title> / 同頁 rnsub）。作品頁的列（wlname 文字）、
search-index.json、tree.json、worklinks.json 仍留舊筆名 → sync_usage_from_works 四項比對
（曲名／作者／專輯／連結）失敗 → 曲目頁「使用作品」整列被刪（2026-12-31 Knife Killer 事故）。

這支同步器做齊：
  1. 讀 作者筆名對照.json（筆名→本全名）＋ 網站自動生成/data/fullname_map.json
  2. 曲目頁 albumartist / <title> / 專輯列 rnsub → 本全名（同 sync_composer_order 的規則）
  3. 作品頁 data-wl 列的 wlname 作者段 → 對齊該曲目頁的 albumartist（本全名）
  4. worklinks.json 重產（gen_worklinks；名稱取自作品頁列）
  5. search-index.json / tree.json 的曲目作者名 → 對齊曲目頁
  6. 列出「疑似筆名／簡寫但對照表沒收錄」的候選（只印、不自動改；確認後加進 作者筆名對照.json）

用法：
  python3 bin/sync_author_fullname.py           # 檢查（不寫檔）
  python3 bin/sync_author_fullname.py --apply   # 寫入
"""
import argparse
import difflib
import html as H
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sync_composer_order as SCO
from safe_html import safe_write

ROOT = SCO.ROOT
LIB = os.path.join(ROOT, 'music')

H1_RE = re.compile(r'<h1>(.*?)</h1>', re.S)
ART_RE = re.compile(r'<div class="albumartist">(.*?)</div>', re.S)
TITLE_RE = re.compile(r'(<title>)(.*?)(</title>)', re.S)
RNSUB_RE = re.compile(r'(<span class="rnsub">)(.*?)(</span>)', re.S)
ROW_RE = re.compile(
    r'(<li[^>]*>\s*<a [^>]*data-wl="(music/library/[^"]+)"[^>]*class="wlname">)(.*?)(</a>)', re.S)


def strip_tags(s):
    return H.unescape(re.sub(r'<[^>]+>', '', s)).strip()


def rel_of(dp):
    return os.path.relpath(dp, ROOT).replace(os.sep, '/')


def load_more_aliases():
    """fullname_map.json（gen_fullname_map 產物）補強：alias→full_name。"""
    out = {}
    p = os.path.join(ROOT, '網站自動生成', 'data', 'fullname_map.json')
    try:
        d = json.load(open(p, encoding='utf-8'))
    except Exception:
        return out
    for k, v in d.items():
        if isinstance(v, str) and v.strip():
            out[k.strip().lower()] = v.strip()
    return out


def collect_tracks(aliases, apply):
    """掃曲目頁：回傳 {rel: (h1, albumartist)}；apply 時修正 albumartist/title/rnsub。"""
    info = {}
    changed = 0
    for dp, ds, fs in os.walk(LIB):
        if 'index.html' not in fs:
            continue
        p = os.path.join(dp, 'index.html')
        s = open(p, encoding='utf-8').read()
        m = ART_RE.search(s)
        if not m:
            continue
        rel = rel_of(dp)
        h1m = H1_RE.search(s)
        h1 = strip_tags(h1m.group(1)) if h1m else ''
        old = strip_tags(m.group(1))
        new, ch = SCO.normalize(old, aliases)
        if ch:
            changed += 1
            if apply:
                esc = H.escape(new, quote=False)
                s = s[:m.start(1)] + esc + s[m.end(1):]
                tm = TITLE_RE.search(s)
                if tm:
                    t = H.unescape(tm.group(2))
                    if ' - ' in t:
                        head, tail = t.split(' - ', 1)
                        suffix = ''
                        if '｜' in tail:
                            tail, suffix = tail.split('｜', 1)
                            suffix = '｜' + suffix
                        tail2, ch2 = SCO.normalize(tail, aliases)
                        if ch2:
                            s = (s[:tm.start(2)] + H.escape(head, quote=False) + ' - '
                                 + H.escape(tail2, quote=False) + H.escape(suffix, quote=False)
                                 + s[tm.end(2):])

                def rn(m2):
                    v = strip_tags(m2.group(2))
                    v2, ch3 = SCO.normalize(v, aliases)
                    return (m2.group(1) + H.escape(v2, quote=False) + m2.group(3)) if ch3 else m2.group(0)
                s = RNSUB_RE.sub(rn, s)
                safe_write(p, s)
        info[rel] = (h1, new)
    return info, changed


def _names(t):
    return set(x.strip() for x in re.split(r'\s*(?:&|,|、|／|/)\s*', t) if x.strip())


def _subset(a, b):
    """a 的每位作者都在 b 裡（作品頁只寫部分作者）"""
    sa, sb = _names(a), _names(b)
    return bool(sa) and sa <= sb


def fix_work_rows(aliases, info, apply):
    """作品頁列 wlname 的作者段 → 曲目頁 albumartist。回傳 (修改列數, 樣本)。"""
    fixed = 0
    samples = []
    for dp, ds, fs in os.walk(LIB):
        if 'index.html' not in fs:
            continue
        p = os.path.join(dp, 'index.html')
        if '/library/' in p:
            continue  # 只掃作品頁（music/company 或其它節目頁）
        s = open(p, encoding='utf-8').read()
        if 'data-wl="' not in s or 'class="wlname"' not in s:
            continue

        def rep(m):
            nonlocal fixed
            path = m.group(2)
            rec = info.get(path)
            if not rec:
                return m.group(0)
            h1, artist = rec
            text = strip_tags(m.group(3))
            if ' - ' not in text:
                return m.group(0)
            head, tail = text.rsplit(' - ', 1)
            nt, _ = SCO.normalize(tail, aliases)
            if nt == tail and tail == artist:
                return m.group(0)
            if nt != tail:
                newtext = head + ' - ' + nt
            elif nt == artist:
                newtext = head + ' - ' + artist
            elif _subset(nt, artist):
                # 2027-01-01 23:04 孝瓏：「作品頁的作者也要寫一樣」
                #   → 作品頁只寫其中一位（Dancing Dianne - Joey Johnson）
                #     曲目頁 albumartist 是整張作曲群 → 作品頁列改成跟曲目頁一樣
                newtext = head + ' - ' + artist
            else:
                return m.group(0)
            fixed += 1
            if len(samples) < 8:
                samples.append((os.path.relpath(p, ROOT), text, newtext))
            return m.group(1) + H.escape(newtext, quote=False) + m.group(4)

        ns = ROW_RE.sub(rep, s)
        if ns != s and apply:
            safe_write(p, ns)
    return fixed, samples


def fix_indexes(info, aliases, apply):
    """search-index.json / tree.json 的曲目作者名 → 對齊曲目頁。"""
    changed_si = 0
    p = os.path.join(ROOT, 'search-index.json')
    si = json.load(open(p, encoding='utf-8'))
    for e in si:
        pp = e.get('p', '')
        if not pp.startswith('../music/library/') or not pp.endswith('/'):
            continue
        rel = pp[3:-1]  # music/library/...
        rec = info.get(rel)
        if not rec:
            continue
        h1, artist = rec
        cur = e.get('t', '')
        if cur == f'{h1} - {artist}' or ' - ' not in cur:
            continue
        head, tail = cur.rsplit(' - ', 1)
        nt, _ = SCO.normalize(tail, aliases)
        if nt != tail:
            e['t'] = f'{head} - {nt}'
            changed_si += 1
    if apply and changed_si:
        json.dump(si, open(p, 'w', encoding='utf-8'), ensure_ascii=False)

    changed_tr = 0
    p2 = os.path.join(ROOT, 'tree.json')
    tr = json.load(open(p2, encoding='utf-8'))

    def walk(nodes):
        nonlocal changed_tr
        for n in nodes:
            h = n.get('h', '')
            if h in info:
                h1, artist = info[h]
                want = h1 + artist
                cur = n.get('n', '')
                if cur != want and cur.startswith(h1):
                    tail = cur[len(h1):]
                    nt, _ = SCO.normalize(tail, aliases)
                    if nt != tail:
                        n['n'] = cur[:len(cur) - len(tail)] + nt
                        changed_tr += 1
            if 'c' in n:
                walk(n['c'])
    walk(tr)
    if apply and changed_tr:
        json.dump(tr, open(p2, 'w', encoding='utf-8'), ensure_ascii=False)
    return changed_si, changed_tr


def suggest_aliases(aliases):
    """找疑似同人不同寫法（對照表沒收錄）：同姓氏 token 的名稱兩兩比對。"""
    names = set()
    gap = os.path.join(ROOT, 'music', 'library')
    for dp, ds, fs in os.walk(gap):
        if 'index.html' not in fs:
            continue
        s = open(os.path.join(dp, 'index.html'), encoding='utf-8').read()
        m = ART_RE.search(s)
        if m:
            for nm in SCO.split_names(strip_tags(m.group(1))):
                if nm.lower() not in SCO.NON_PERSON:
                    names.add(nm)
    by_last = {}
    for n in names:
        toks = n.split()
        if toks:
            by_last.setdefault(toks[-1].lower(), []).append(n)
    out = []
    for k, group in by_last.items():
        if len(group) < 2:
            continue
        for i in range(len(group)):
            for j in range(i + 1, len(group)):
                a, b = group[i], group[j]
                ta, tb = set(a.lower().split()), set(b.lower().split())
                if ta == tb:
                    continue
                r = difflib.SequenceMatcher(None, ' '.join(sorted(ta)), ' '.join(sorted(tb))).ratio()
                if ta < tb or tb < ta or r >= 0.8:
                    out.append((a, b, round(r, 2)))
    return sorted(set(out))[:40]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()

    aliases = SCO.load_aliases()
    more = load_more_aliases()
    for k, v in more.items():
        aliases.setdefault(k, v)
    print('aliases:', len(aliases))

    info, n_track = collect_tracks(aliases, args.apply)
    print('曲目頁作者改本全名:', n_track)

    n_rows, samples = fix_work_rows(aliases, info, args.apply)
    print('作品頁列作者對齊:', n_rows)
    for r, o, nw in samples:
        print('  -', r, ':', o, '→', nw)

    c_si, c_tr = fix_indexes(info, aliases, args.apply)
    print('search-index 改:', c_si, '| tree.json 改:', c_tr)

    if args.apply:
        try:
            import gen_worklinks
            gen_worklinks.main()
        except Exception as e:  # noqa: BLE001
            print('gen_worklinks 失敗:', e)

    cand = suggest_aliases(aliases)
    if cand:
        print('疑似同人不同寫法（未自動改，請確認後加入 作者筆名對照.json）:')
        for a, b, r in cand[:15]:
            print(f'  ? {a} ↔ {b} (相似 {r})')
    if not args.apply:
        print('(dry run — 加 --apply 才寫)')


if __name__ == '__main__':
    main()
