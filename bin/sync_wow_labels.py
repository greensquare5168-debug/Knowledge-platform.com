#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WOW信箱 曲目頁「使用作品」段落標記同步器（照 sync_tonghua_labels.py 精神）
規則（孝瓏 2026-12-26 09:23）：
  1. 標題曲（作品頁 <span class="role">標題</span> 那首）→ 標（標題）
  2. div.unit[data-label=人物] 框之後的「第一首」曲目 → 標（人物）
  3. 之後（含空行後）的曲目 → 只顯示作品，不加標記
用法：python3 /tmp/wow_fix_labels.py [--apply]
"""
import re, html, glob, os, sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
EP='music/company/YOYOTV/YOYO-Roll-Call/unit/WOW-Mailbox/{s}/{n}/index.html'
def plan(season,n):
    h=open(EP.format(s=season,n=n),encoding='utf-8').read()
    head=None
    m=re.search(r'<span class="role">標題</span>.*?class="wlname">([^<]*) - ', h)
    if m: head=html.unescape(m.group(1)).strip().lower()
    toks=[]
    for m in re.finditer(r'<div class="unit"[^>]*data-label="([^"]*)"|class="blankline"|class="wlname">([^<]*) - ', h):
        if m.group(1) is not None: toks.append(('unit',m.group(1)))
        elif m.group(2) is not None: toks.append(('song',html.unescape(m.group(2)).strip().lower()))
        else: toks.append(('blank',''))
    out={}; pend=None
    for k,v in toks:
        if k=='unit': pend=v
        elif k=='song':
            if pend:
                out.setdefault(v,pend); pend=None
    if head: out.setdefault(head,'標題')
    return out
apply='--apply' in sys.argv
changed=[]
for p in glob.glob('music/library/**/index.html',recursive=True):
    s=open(p,encoding='utf-8',errors='ignore').read()
    if 'WOW-Mailbox' not in s: continue
    tname=re.search(r'<h1[^>]*>(.*?)</h1>',s,re.S)
    key=html.unescape(re.sub(r'<[^>]+>','',tname.group(1))).strip().lower() if tname else ''
    ns=s
    for m in re.finditer(r'<li><a href="[^"]*WOW-Mailbox/(S\d+)/(\d+)/">([^<]*)</a>(<span class="lbl">（([^<]*)）</span>)?', s):
        se,n,_,_,lbl=m.group(1),m.group(2),m.group(3),m.group(4),m.group(5)
        try: pl=plan(se,n).get(key)
        except FileNotFoundError: continue
        if (lbl or None)==pl: continue
        full=m.group(0)
        base_li=re.sub(r'<span class="lbl">（[^<]*）</span>','',full)
        if pl: new=base_li[:-5]+'<span class="lbl">（%s）</span></li>'%pl if base_li.endswith('</li>') else base_li
        else: new=base_li
        ns=ns.replace(full,new,1)
        changed.append((p,se,n,key,lbl,pl))
    if ns!=s and apply: open(p,'w',encoding='utf-8').write(ns)
print(('APPLIED' if apply else 'DRY') ,len(changed))
for x in changed[:40]: print(' ',x[0].split('library/')[1],x[1],x[2],x[3],'|',x[4],'→',x[5])
