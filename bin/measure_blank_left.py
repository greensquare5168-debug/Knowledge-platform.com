#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""量空行(.blankline)反白左緣 vs 一般曲目文字 ink 左緣（是否同一條垂直線）
用法: python3 bin/measure_blank_left.py <相對頁面路徑...>"""
import subprocess, sys, time, urllib.request, json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PORT = 8931

JS = r"""
() => {
  const rows = [...document.querySelectorAll('.album-card .entries > li')];
  const data = rows.map(li => {
    const r = li.getBoundingClientRect();
    const cs = getComputedStyle(li);
    const isBlank = li.classList.contains('blankline');
    // 找列內第一個可見的文字節點起點
    let inkX = null, label = (li.textContent || '').trim().slice(0, 18);
    const walker = document.createTreeWalker(li, NodeFilter.SHOW_TEXT);
    let n;
    while ((n = walker.nextNode())) {
      if (!n.nodeValue.trim()) continue;
      const rg = document.createRange(); rg.selectNodeContents(n);
      const rr = rg.getBoundingClientRect();
      if (rr.width > 0) { inkX = +rr.left.toFixed(2); break; }
    }
    // 列內第一個 inline 元素（有背景＝反白）
    const first = li.querySelector(':scope > *');
    let boxX = null, boxBg = null;
    if (first) {
      const fr = first.getBoundingClientRect();
      const fcs = getComputedStyle(first);
      if (fr.width > 0) { boxX = +fr.left.toFixed(2); boxBg = fcs.backgroundColor; }
    }
    return {isBlank, left: +r.left.toFixed(2), pl: cs.paddingLeft, ml: cs.marginLeft,
            inkX, boxX, boxBg, label};
  });
  return data;
}
"""

def run(pages):
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'],
                           cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    bad = 0
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={'width': 1400, 'height': 1000})
            for rel in pages:
                url = f'http://127.0.0.1:{PORT}/{urllib.request.quote(rel)}'
                pg.goto(url, wait_until='load')
                pg.wait_for_timeout(800)
                rows = pg.evaluate(JS)
                # 基準 = 非空行文字 ink 的中位數左緣
                inks = [r['inkX'] for r in rows if not r['isBlank'] and r['inkX'] is not None]
                if not inks:
                    print(f'{rel}: 無一般列可量'); continue
                inks.sort(); base = inks[len(inks)//2]
                print(f'\n== {rel}  基準文字inkX={base}')
                for r in rows:
                    if r['isBlank']:
                        # 空行的反白：blankline 本身或其 inline 子元素
                        x = r['boxX'] if r['boxX'] is not None else r['left']
                        d = x - base
                        flag = 'OK ' if abs(d) < 0.6 else '❌ '
                        if abs(d) >= 0.6: bad += 1
                        print(f'  {flag}反白左={x}  textInk={r["inkX"]}  left={r["left"]} pl={r["pl"]}')
            b.close()
    finally:
        srv.terminate()
    print(f'\n不對齊的空行數：{bad}')
    return bad

if __name__ == '__main__':
    pages = sys.argv[1:]
    if not pages:
        pages = [
            'library-music-lab/yoyo點點名/index.html',
            'library-music-lab/momo親子台/alpha交朋友/alpha-01/index.html',
        ]
    sys.exit(1 if run(pages) else 0)
