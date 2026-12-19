#!/usr/bin/env python3
"""給「未編碼中文（CJK）路徑」的連結補尾斜線（孝瓏 2026-12-19：YOYO點點名 單元 按鈕點擊跳回首頁）。
同 add_slash_percent_links.py 的規則一樣：只動 href、不含 #?、不以 / 結尾、末段沒副檔名、非 http。"""
import re
from pathlib import Path
SKIP_EXT=re.compile(r'\.[A-Za-z0-9]{1,5}$')
CJK=re.compile(r'[^\x00-\x7f]')
def fix(v):
    if not v or v.startswith('#') or v.startswith('http') or v.startswith('mailto') or v.startswith('javascript') or v.startswith('file:'): return v
    if '?' in v or '#' in v: return v
    if not CJK.search(v): return v
    if v.endswith('/'): return v
    last=v.rsplit('/',1)[-1]
    if SKIP_EXT.search(last): return v
    if last in ('.','..'): return v
    return v+'/'
H=re.compile(r'href="([^"]+)"')
nf=nl=0
for p in Path('.').rglob('*.html'):
    if any(x in p.parts for x in ('.git','.aside-backup','.editor-backups','tmp_shots','_admin')): continue
    s=p.read_text(encoding='utf-8',errors='ignore')
    def r(m):
        global nl
        nv=fix(m.group(1))
        if nv!=m.group(1): nl+=1; return 'href="%s"'%nv
        return m.group(0)
    s2=H.sub(r,s)
    if s2!=s: p.write_text(s2,encoding='utf-8'); nf+=1
print('files',nf,'links',nl)
