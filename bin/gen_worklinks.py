#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""worklinks 正本產生器（孝瓏 2026-12-17：「作品頁『曲目 - 作者（編號 專輯名）↗』相同曲目像頁眉一樣共用」）
唯一正本 = worklinks.json（曲目頁相對路徑 → [外部網址, 曲目 - 作者, （編號 專輯名）]）
  · 外部網址 = 曲目頁的 ytframe/srcframe data-src（ytframe→watch?v=）
  · 名稱/括號 = 該曲在作品頁實際使用的寫法（多數決；同票時偏好專輯名）
作品頁列只留 data-wl="<曲目頁相對路徑>"，文字與 href 由 worklinks.js 注入。
用法：python3 bin/gen_worklinks.py
"""
import os,re,html,urllib.parse,json,collections,sys
SITE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP={'.git','.aside-backup','_admin','.editor-backups'}
# WOW信箱人物大標（曲目頁段落標記，不是曲目資訊）
WOW_ROLES=('香Q博士','美莓老師','瓜子教授','甜在心','O咿喔')
CR=re.compile(r'<div class="crumb">([\s\S]*?)</div>')
H1=re.compile(r'<h1>([\s\S]*?)</h1>')
ART=re.compile(r'<div class="albumartist">([\s\S]*?)</div>')
FR=re.compile(r'<div class="(ytframe|srcframe)"[^>]*?(?:data-src|src)="([^"]+)"')
def T(s): return html.unescape(re.sub(r'<[^>]+>','',s)).strip()
def album(h):
    m=CR.search(h)
    if not m: return ''
    p=[T(x) for x in re.findall(r'<a[^>]*>([^<]*)</a>',m.group(1))]
    return p[-2].strip('/ ') if len(p)>=3 else ''
def window(tp):
    try: h=open(tp,encoding='utf-8',errors='ignore').read()
    except Exception: return ''
    m=FR.search(h)
    if not m: return ''
    k,u=m.groups(); u=html.unescape(u)
    if k=='ytframe':
        v=re.search(r'/embed/([A-Za-z0-9_-]+)',u)
        if not v: return u
        st=re.search(r'[?&]start=(\d+)',u)
        if st:
            # 2027-01-02 孝瓏：曲目頁 yt 有定位時間 → 作品頁外部連結也要帶時間（youtu.be/ID?t=秒）
            return 'https://youtu.be/%s?t=%s'%(v.group(1),st.group(1))
        return 'https://www.youtube.com/watch?v='+v.group(1)
    return u
def main():
    info={}
    def one(seg, tgt):
        am=re.search(r'<a href="(https?://[^"]+)"[^>]*>([^<]*)</a>',seg)
        lm=None
        for x in re.finditer(r'<span class="lbl">([^<]*)</span>',seg): lm=x
        rec=info.setdefault(tgt,{'n':'','ls':collections.Counter(),'tp':None})
        if am and not rec['n']: rec['n']=html.unescape(re.sub(r'<[^>]+>','',am.group(2))).strip()
        if lm: rec['ls'][html.unescape(lm.group(1)).strip()]+=1
        if rec['tp'] is None:
            tp=os.path.join(SITE,'music/'+tgt.split('music/')[1]+'/index.html') if 'music/' in tgt else os.path.join(SITE,tgt,'index.html')
            rec['tp']=tp if os.path.isfile(tp) else ''
    for dp,ds,fs in os.walk(SITE):
        ds[:]=[d for d in ds if d not in SKIP and not d.startswith('.')]
        if 'index.html' not in fs: continue
        p=os.path.join(dp,'index.html')
        h=open(p,encoding='utf-8',errors='ignore').read()
        for m in re.finditer(r'<li[^>]*>((?:(?!</li>).)*?)</li>',h,re.S):
            li=m.group(1)
            sms=list(re.finditer(r'<a class="same"[^>]*?href="([^"]+)"|href="([^"]+)"[^>]*?class="same"',li))
            if not sms: continue
            pos0=0
            for si,sm0 in enumerate(sms):
                u=(sm0.group(1) or sm0.group(2) or '')
                # 段落：上一個 same 結束到這次 same 的 href
                hstart=li.rfind('<a',pos0,sm0.start()+1)
                if hstart<0: hstart=pos0
                seg=li[hstart:sm0.start()]
                pos0=sm0.end()
                u=html.unescape(u).split('#')[0].split('?')[0]
                if not u.startswith('/Knowledge-platform.com/'): continue
                tgt=urllib.parse.unquote(u).split('/Knowledge-platform.com/')[1].strip('/')
                one(seg,tgt)
    out={}
    for tgt,rec in info.items():
        if tgt.startswith('music/company/'): continue   # 作品頁（集數頁）不是曲目頁 → 不進 worklinks
        tp=rec['tp']; w=''; a=''; h1=''; ar=''
        if tp:
            w=window(tp)
            h=open(tp,encoding='utf-8',errors='ignore').read()
            a=album(h)
            m=H1.search(h); h1=T(m.group(1)) if m else ''
            m=ART.search(h); ar=T(m.group(1)) if m else ''
        lbl=''
        if rec['ls']:
            pref='（%s）'%a if a else ''
            lbl=max(rec['ls'].items(), key=lambda kv:(kv[1], 1 if kv[0]==pref else 0))[0]
        if not lbl and a: lbl='（%s）'%a
        # 2026-12-27 孝瓏：「Secret Agent 曲目頁要標記人物」「Belly Laughs 要標題」→ 曲目頁自己
        #   的段落標記（（香Q博士）／（標題））不是曲目資訊，不能進 worklinks 正本（否則會把
        #   段落標記當成『編號 專輯名』散播、蓋掉真的專輯名）。
        #   判準：括號內容＝曲目頁的段落標記（人物名／標題／回來／哥哥姐姐／動畫／廣告後片段）
        #   → 視為沒標籤，改用專輯名（麵包屑倒數第 2 層）。
        bad_lbl=('標題','回來','哥哥姐姐','動畫','廣告後片段')+tuple(WOW_ROLES)
        if lbl and lbl.strip('（）() ').split(' ')[0] in bad_lbl:
            lbl='（%s）'%a if a else ''
            rec['ls']={}
        name=rec['n'] or (h1+(' - '+ar if ar else ''))
        # 2026-12-24 孝瓏：「大小寫沒跟曲目相同，加入同步器」
        #   曲目頁 h1 是曲名大小寫的正本 → 作品頁寫法若只差大小寫，一律改用曲目頁寫法
        if h1 and name:
            head=name.split(' - ')[0].strip()
            if head and head.lower()==h1.lower() and head!=h1:
                name=h1+(' - '+ar if ar else '')
        # 2026-12-28 孝瓏：「曲目的作者如有多位，應按照開頭字母排序，加入網站同步器」
        #   曲目頁 albumartist 是作者寫法／順序的正本 → 作品頁寫的若是多位作者（& 連接）且順序不同 → 用曲目頁寫法
        if h1 and ar and ' - ' in name:
            head, tail = name.split(' - ', 1)
            if head.strip().lower() == h1.lower() and '&' in tail and tail.strip() != ar.strip():
                name = h1 + ' - ' + ar
        out[tgt]=[w, name, lbl]
    # 2026-12-19 補：作品頁沒寫名稱（或 only 空）→ 用曲目頁 h1 + albumartist 當名稱
    for tgt,rec in info.items():
        v=out.get(tgt)
        if not v: continue
        if (v[1] or '').strip(): continue
        tp=rec['tp']
        if not tp: continue
        h=open(tp,encoding='utf-8',errors='ignore').read()
        m=H1.search(h); h1=T(m.group(1)) if m else ''
        m=ART.search(h); ar=T(m.group(1)) if m else ''
        if h1: v[1]=h1+(' - '+ar if ar else '')
    # 2026-12-27 孝瓏：「食物由來 EP01 的 Sneaky Combo 沒連上」→ 根因：作品頁那列還沒有 ↗ 同曲時，
    #   gen_worklinks 只掃 class="same" → 抓不到這首 → worklinks.json 沒這筆 → sync_wl_row 視為
    #   「曲目頁還沒建」不補括號不補箭頭 → 永遠補不起來。改：data-wl 指向的曲目頁存在但 worklinks 沒這筆
    #   → 用曲目頁自己（h1／albumartist／麵包屑專輯）補一筆。
    for dp,ds,fs in os.walk(SITE):
        ds[:]=[d for d in ds if d not in SKIP and not d.startswith('.')]
        if 'index.html' not in fs: continue
        h=open(os.path.join(dp,'index.html'),encoding='utf-8',errors='ignore').read()
        if 'data-wl="' not in h: continue
        for wl in re.findall(r'data-wl="([^"]+)"',h):
            tgt=wl.strip('/')
            if tgt in out: continue
            if tgt.startswith('music/company/'): continue   # 作品頁（集數頁）不是曲目頁，不進 worklinks
            tp=os.path.join(SITE,tgt,'index.html')
            if not os.path.isfile(tp): continue
            th=open(tp,encoding='utf-8',errors='ignore').read()
            m=H1.search(th); h1=T(m.group(1)) if m else ''
            m=ART.search(th); ar=T(m.group(1)) if m else ''
            m=CR.search(th)
            pp=[T(x) for x in re.findall(r'<a[^>]*>([^<]*)</a>',m.group(1))] if m else []
            a=pp[-1].strip('/ ') if len(pp)>=3 else ''
            out[tgt]=[window(tp), h1+(' - '+ar if ar else ''), '（%s）'%a if a else '']
    json.dump(out,open(os.path.join(SITE,'worklinks.json'),'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
    print('worklinks.json:',len(out),'筆',os.path.getsize(os.path.join(SITE,'worklinks.json')),'bytes')
if __name__=='__main__': main()
