#!/usr/bin/env python3
"""給「含 % 編碼（中文）路徑」的內部連結補尾斜線（孝瓏 2026-12-19：中文目錄連結 301 → 未編碼中文 Location → 回首頁）。
只動 href 值、不含 #?、不以 / 結尾、末段沒有 '.'（不是檔案）、值是站內路徑（開頭 /Knowledge-platform.com/ 或相對非 http）。
"""
import re,sys
from pathlib import Path

SKIP_EXT=re.compile(r'\.[A-Za-z0-9]{1,5}$')
def fix_href(v):
    if not v or v.startswith('#') or v.startswith('http') or v.startswith('mailto') or v.startswith('javascript'): return v
    if '?' in v or '#' in v: return v
    if not re.search(r'%[0-9A-Fa-f]{2}', v): return v
    if v.endswith('/'): return v
    last=v.rsplit('/',1)[-1]
    if SKIP_EXT.search(last): return v
    if last in ('.','..'): return v
    return v+'/'

HREF=re.compile(r'href="([^"]+)"')
HREF2=re.compile(r"href='([^']+)'")
n_files=0; n_links=0
for p in Path('.').rglob('*.html'):
    if any(x in p.parts for x in ('.git','.aside-backup','.editor-backups','tmp_shots','_admin')): continue
    s=p.read_text(encoding='utf-8',errors='ignore')
    c=0
    def repl(m):
        global n_links
        nv=fix_href(m.group(1))
        if nv!=m.group(1): n_links+=1; return 'href="%s"'%nv
        return m.group(0)
    s2=HREF.sub(repl,s)
    if s2!=s:
        p.write_text(s2,encoding='utf-8'); n_files+=1
print('files',n_files,'links',n_links)
