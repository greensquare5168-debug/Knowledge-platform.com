#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""壞標籤檢查（2027-01-01 22:49 孝瓏：SCD-578 卡片勾叉位置跑掉 → 因為 HTML 是 `</span<span`）
檢查 music/ 底下 index.html 是否含 `</span<` 這類「少了 >」的破損標籤。
用法：python3 bin/check_broken_tags.py            # 列出
      python3 bin/check_broken_tags.py --fix      # 自動補上 >
"""
import argparse
import glob
import os

ROOT = '/home/jasonlin/clawd/projects/罐頭音樂/網站demo2'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fix', action='store_true')
    a = ap.parse_args()
    bad = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'music/**/index.html'), recursive=True)):
        s = open(p, encoding='utf-8', errors='ignore').read()
        if '</span<' in s:
            bad.append(p)
            if a.fix:
                open(p, 'w', encoding='utf-8').write(s.replace('</span<', '</span><'))
    print('壞標籤檔數：%d' % len(bad))
    for p in bad[:20]:
        print('  ' + p.replace(ROOT + '/', ''))
    if bad and not a.fix:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
