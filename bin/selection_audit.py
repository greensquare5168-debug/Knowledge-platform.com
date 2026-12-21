#!/usr/bin/env python3
"""全站反白（選取範圍）相連稽核
- 開每個頁面（預設抽樣 N 頁），對 .album-card 內每個 ul.entries 的每個子元素列，
  用 Range 選取全部內容 → getClientRects() 得到實際反白矩形（每行一個 rect）。
- 規則：同一資料列「最後一個 rect 的 bottom」==「下一個資料列的 li top」，不能有縫（> 0.6px）也不能重疊（< -0.6px）
- 也檢查同一列內多個 rect 是否重疊（相鄰 rect bottom vs top）
用法：
  python3 bin/selection_audit.py                # 首頁 + 全站抽樣（每 script 一個）
  python3 bin/selection_audit.py --all          # 全站所有頁（慢，~22400 頁）
  python3 bin/selection_audit.py --pages 200    # 隨機抽 200 頁
  python3 bin/selection_audit.py URL...         # 指定頁面（file path 或 http）
"""
import sys, os, json, random, pathlib, time
from concurrent.futures import ProcessPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[1]
TOL = 0.6

JS = r"""
() => {
  const out = [];
  const TOL = 0.6;
  const lineRects = (el) => {
    const rg = document.createRange();
    rg.selectNodeContents(el);
    return [...rg.getClientRects()].filter(x => x.width > 2 && x.height > 0.5)
      .map(x => ({t: x.top, b: x.bottom}));
  };
  const cluster = (rects) => {
    // 同一「文字行」聚合：重疊或頂點差 ≤6px 且不比前一行的 bottom 高過 1.5px
    const grp = [];
    for (const x of rects.slice().sort((a,b)=>a.t-b.t)) {
      const g = grp[grp.length-1];
      if (g && Math.min(g.b, x.b) - Math.max(g.t, x.t) > 0) { g.b = Math.max(g.b, x.b); }
      else if (g && Math.abs(x.t - g.b) <= 1.5) { g.t = Math.min(g.t, x.t); g.b = Math.max(g.b, x.b); }
      else grp.push({t: x.t, b: x.b});
    }
    return grp;
  };
  const ulsA = [...document.querySelectorAll('.album-card ul.entries')];
  for (let ula = 0; ula < ulsA.length; ula++) {
    const ul = ulsA[ula];
    let prevBot = null, prevLabel = null;
    for (const li of [...ul.children]) {
      const box = li.getBoundingClientRect();
      if (box.height < 1) continue;
      const label = (li.textContent || '').trim().slice(0, 40);
      // 子元素裡若有自己一行的 role span，會被 Range 回傳「整列寬」的 rect，造成假重疊 → 改用各行獨立量
      const rows = [];
      if (li.classList.contains('blankline')) {
        // 空行：反白 = li 自己的 ::before/內容盒 → 用 li 盒
        rows.push({t: box.top, b: box.bottom});
      }
      const roleEl = li.querySelector(':scope > span.role, :scope > div.unit.sm');
      if (roleEl && !li.classList.contains('blankline')) {
        const rr = lineRects(roleEl);
        if (rr.length) rows.push({t: Math.min(...rr.map(x=>x.t)), b: Math.max(...rr.map(x=>x.b))});
      }
      const rest = li.classList.contains('blankline') ? [] : [...li.children].filter(c => c !== roleEl);
      if (rest.length) {
        const texts = rest.filter(c => c.tagName !== 'A' || !c.classList.contains('same'));
        if (texts.length) {
          const rg = document.createRange();
          rg.setStartBefore(texts[0]); rg.setEndAfter(texts[texts.length-1]);
          const rr = [...rg.getClientRects()].filter(x=>x.width>2&&x.height>0.5).map(x=>({t:x.top,b:x.bottom}));
          for (const g of cluster(rr)) rows.push(g);
        }
      }
      if (!rows.length) rows.push({t: box.top, b: box.bottom});
      rows.sort((a,b)=>a.t-b.t);
      // 契約：反白行盒＝整列高度（li box）→ 用 box 邊界，內部行距另外檢查
      const top = box.top, bot = box.bottom;
      if (prevBot !== null) {
        const g = +(top - prevBot).toFixed(2);
        if (g > TOL) out.push({type:'gap', gap:g, prev: prevLabel, cur: label, box:'li', dbg:[prevBot, top, box.top, box.bottom, li.className], ul: ula, cls: li.className});
        else if (g < -TOL) out.push({type:'overlap', gap:g, prev: prevLabel, cur: label});
      }
      for (let i=1;i<rows.length;i++){
        const d = +(rows[i].t - rows[i-1].b).toFixed(2);
        if (d < -TOL) { out.push({type:'inner-overlap', gap:d, cur: label}); break; }
        if (d > TOL) { out.push({type:'inner-gap', gap:d, cur: label}); break; }
      }
      prevBot = bot; prevLabel = label;
    }
  }
  return out;
}
"""


def audit_one(args):
    url, is_file = args
    from playwright.sync_api import sync_playwright
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={'width': 1400, 'height': 1200})
            pg.goto(url, wait_until='load', timeout=60000)
            pg.wait_for_timeout(700)
            issues = pg.evaluate(JS)
            b.close()
        return (url, issues)
    except Exception as e:
        return (url, [{'type': 'error', 'msg': str(e)[:200]}])


def main():
    args = sys.argv[1:]
    base = 'https://greensquare5168-debug.github.io/Knowledge-platform.com/'
    if '--local' in args:
        base = 'http://127.0.0.1:8899/Knowledge-platform.com/'
    pages = []
    if '--all' in args:
        pages = [base + str(p.relative_to(ROOT).as_posix()).replace('index.html', '') for p in sorted(ROOT.glob('music/**/index.html'))]
    elif '--pages' in args:
        n = int(args[args.index('--pages') + 1])
        allp = sorted(ROOT.glob('music/**/index.html'))
        random.seed(1)
        pages = [base + str(p.relative_to(ROOT).as_posix()).replace('index.html', '') for p in random.sample(allp, min(n, len(allp)))]
    else:
        urls = [a for a in args if a.startswith('http') or os.path.exists(a)]
        if urls:
            pages = [u if u.startswith('http') else 'file://' + os.path.abspath(u) for u in urls]
        else:
            # 每種樣板各抽 1 頁
            seen = {}
            for p in sorted(ROOT.glob('music/company/**/index.html')):
                key = '/'.join(p.parts[2:5]) if len(p.parts) > 5 else str(p.parent)
                seen.setdefault(key, p)
            for p in sorted(ROOT.glob('music/library/*/*/index.html'))[:3]:
                seen.setdefault('library' + str(p), p)
            pages = [base + str(p.relative_to(ROOT).as_posix()).replace('index.html', '') for p in seen.values()]
    print(f'# 檢查 {len(pages)} 頁', flush=True)
    bad = []
    with ProcessPoolExecutor(max_workers=10) as ex:
        for i, (url, issues) in enumerate(ex.map(audit_one, [(u, u.startswith('file')) for u in pages])):
            if issues:
                bad.append((url, issues))
            if (i + 1) % 50 == 0:
                print(f'  ... {i+1}/{len(pages)}  有問題 {len(bad)} 頁', flush=True)
    print(f'# 完成：{len(pages)} 頁，{len(bad)} 頁有問題')
    for url, issues in bad[:40]:
        print('\n' + url)
        agg = {}
        for it in issues:
            k = it['type']
            agg[k] = agg.get(k, 0) + 1
        print('   ', agg)
        for it in issues[:4]:
            print('    ', json.dumps(it, ensure_ascii=False))
    if len(bad) > 40:
        print(f'... 還有 {len(bad)-40} 頁')
    # 存完整報告
    with open('/tmp/selection_audit.json', 'w') as f:
        json.dump([{'url': u, 'issues': i} for u, i in bad], f, ensure_ascii=False)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
