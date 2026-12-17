#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""本機網站編輯器（孝瓏電腦版｜2026-12-01 修訂）

設計目標：不必 Supabase、不必 GitHub token、不佔用任何其他人的機器。
- 只在 127.0.0.1 監聽（僅本機可連，外部連不到）
- 同時當「本機網站伺服器」：可以直接開 http://127.0.0.1:8899/ 看整站並就地編輯
- 存檔前在本機 repo 做備份（.editor-backups/YYYYmmdd-HHMMSS/），存完本機 git commit
- 要上線按「推上線」（git push），不自動推

用法：
  python local_editor_server.py            # 開編輯器（預設 port 8899）
  python local_editor_server.py --port 9000

【2026-12-01 修了什麼】
1. do_GET 舊版只認 /status，其他路徑一律 404 → 開首頁就失敗（她截圖那顆「後端還沒就緒」就是這樣來的）
2. 目錄網址（結尾 /）若沒有 index.html，舊版直接 404 → 改成列目錄
3. 中文字路徑解碼、%XX 路徑都吃
"""
import argparse
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, unquote

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                       # …/網站demo2（git repo 根）
LIBDIR = os.path.join(ROOT, "library-music-lab")
BACKUP_ROOT = os.path.join(ROOT, ".editor-backups")
PORT = 8899
ALLOWED_ORIGIN_HOSTS = ("greensquare5168-debug.github.io", "localhost", "127.0.0.1")


# ---------------- 共用 ----------------
def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def safe_page(rel):
    rel = unquote(rel or "").lstrip("/")
    p = os.path.normpath(os.path.join(ROOT, rel))
    if not (p == ROOT or p.startswith(ROOT + os.sep)):
        raise ValueError("路徑不合法")
    if p.endswith(os.sep) or os.path.isdir(p):
        p = os.path.join(p, "index.html")
    if not p.endswith(os.sep + "index.html"):
        raise ValueError("只能編輯 index.html")
    return p


def git(*args):
    return subprocess.run(["git"] + list(args), cwd=ROOT,
                          capture_output=True, text=True)


def backup(paths):
    stamp = time.strftime("%Y%m%d-%H%M%S")
    d = os.path.join(BACKUP_ROOT, stamp)
    for p in paths:
        try:
            rel = os.path.relpath(p, ROOT)
            tgt = os.path.join(d, rel)
            os.makedirs(os.path.dirname(tgt), exist_ok=True)
            shutil.copy2(p, tgt)
        except Exception:
            pass


def git_commit(msg):
    git("add", "-A")
    r = git("commit", "-m", msg)
    if r.returncode != 0 and "nothing to commit" not in (r.stdout + r.stderr):
        log("commit 失敗", r.stderr.strip()[:200])
        return ""
    h = git("rev-parse", "--short", "HEAD").stdout.strip()
    return h


PUSH_CONFLICT_HINT = (
    "線上（GitHub）有你電腦上沒有的新版本，所以不能直接覆蓋。"
    "通常是同一頁在別的視窗／別台電腦也改過。"
    "請關掉這個視窗，重新開一次編輯器（會自動抓最新版），再重做一次修改。"
)


def git_push():
    """推上線：先同步遠端（rebase），衝突就直接說明，不要丟原文給使用者看。"""
    # ① 先把遠端最新版抓下來（不 merge，只更新 origin/master 參照）
    git("fetch", "origin")
    # ② 檢查是不是已經落後遠端
    r = git("rev-list", "--count", "HEAD..origin/master")
    behind = 0
    try:
        behind = int((r.stdout or "0").strip() or 0)
    except Exception:
        behind = 0
    if behind > 0:
        # 嘗試 rebase（本機 commit 疊到遠端最新之上）
        rb = git("rebase", "origin/master")
        if rb.returncode != 0:
            git("rebase", "--abort")
            return False, PUSH_CONFLICT_HINT
    # ③ 真正推送；不要用 side-band，訊息才不會出現 remote:/hint: 雜訊
    r = git("-c", "push.useSideband=false", "push", "origin", "HEAD:master")
    if r.returncode != 0:
        out = ((r.stderr or "") + (r.stdout or ""))
        if "rejected" in out or "non-fast-forward" in out or "fetch first" in out:
            return False, PUSH_CONFLICT_HINT
        if "Authentication failed" in out or "could not read Username" in out or "terminal prompts disabled" in out:
            return False, "這台電腦還沒設定 GitHub 登入（請找 U4 幫你設定一次，之後就不會再問）"
        return False, "推不上去（" + " ".join(out.split())[:160] + "）"
    return True, "ok"


# ---------------- 編輯動作（HTML 就地改） ----------------
def _read(p):
    with open(p, "r", encoding="utf-8") as f:
        return f.read()


def _write(p, s):
    with open(p, "w", encoding="utf-8") as f:
        f.write(s)


def _esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


# ── 與 _admin/inline-edit.js 的 submit(kind, …) 對接 ──
# 前端送三種：save_title{title,artist} / save_usage{items[{href,title,label}]} / save_mark{checked}
H1_RE = re.compile(r"(<h1\b[^>]*>)(.*?)(</h1>)", re.S)
ARTIST_SEL_RE = re.compile(
    r'(<[^>]*class="[^"]*(?:albumartist|artist|creator|composer)[^"]*"[^>]*>)(.*?)(</[a-z0-9]+>)', re.S)


def apply_save_title(rel, payload):
    """改曲名（h1）＋作者（.albumartist/.artist/.creator/.composer）"""
    p = safe_page(rel)
    backup([p])
    html = _read(p)
    title = (payload.get("title") or "").strip()
    artist = (payload.get("artist") or "").strip()
    hit = []
    if title:
        m = H1_RE.search(html)
        if m:
            html = html[:m.start()] + m.group(1) + _esc(title) + m.group(3) + html[m.end():]
            hit.append("曲名")
    if artist:
        m = ARTIST_SEL_RE.search(html)
        if m:
            html = html[:m.start()] + m.group(1) + _esc(artist) + m.group(3) + html[m.end():]
            hit.append("作者")
        else:
            # 頁面沒有作者欄 → 插在 h1 後面（跟前端「自己補一個」的行為一致）
            m = H1_RE.search(html)
            if m:
                ins = '<div class="artist">%s</div>' % _esc(artist)
                html = html[:m.end()] + ins + html[m.end():]
                hit.append("作者（新增）")
    _write(p, html)
    return "已存檔：" + "、".join(hit) if hit else "沒有可改的欄位"


def apply_save_mark(rel, payload):
    """✓ 標記：checked=true → 加 data-u4used="1" 到 <html>；false → 移除"""
    p = safe_page(rel)
    backup([p])
    html = _read(p)
    html = re.sub(r'\s*data-u4used="1"', "", html)
    if payload.get("checked"):
        html = re.sub(r"<html\b", '<html data-u4used="1"', html, count=1)
    _write(p, html)
    return "已更新 ✓ 標記"


def apply_save_usage(rel, payload):
    """使用作品：整段 <ul class="entries"> 換成前端送來的新清單（保留 .same 同曲連結）"""
    p = safe_page(rel)
    backup([p])
    html = _read(p)
    items = payload.get("items") or []
    if not items:
        return "使用作品清單是空的，沒有改動"

    # 既有 <a href> → 對應的 .same 同曲連結，改寫時一併保留
    same_map = {}
    for m in re.finditer(
            r'<a\b[^>]*href="([^"]*)"[^>]*>[^<]*</a>\s*<span class="lbl">[^<]*</span>\s*'
            r'<a class="same" href="([^"]*)"', html):
        same_map[m.group(1)] = m.group(2)

    lis = []
    for it in items:
        href = (it.get("href") or "").strip()
        title = (it.get("title") or "").strip()
        label = (it.get("label") or "").strip()
        if not href or not title:
            continue
        ext = ' target="_blank" rel="noopener"' if href.startswith("http") else ""
        row = '<li><a href="%s"%s>%s</a>' % (_esc(href), ext, _esc(title))
        if label:
            row += '<span class="lbl">（%s）</span>' % _esc(label)
        same = same_map.get(href)
        if same:
            row += ('<a class="same" href="%s" title="查看同曲" style="margin-left:6px;'
                    'font-size:15px;line-height:1;color:#8a97a8;text-decoration:none">↗</a>') % _esc(same)
        row += "</li>"
        lis.append(row)

    block = '<ul class="entries">' + "".join(lis) + "</ul>"
    # 換掉第一個 entries 清單（＝片頭曲那組）；找不到就附加在 h1 後面
    m = re.search(r'<ul class="entries">.*?</ul>', html, re.S)
    if m:
        html = html[:m.start()] + block + html[m.end():]
    else:
        m = H1_RE.search(html)
        pos = m.end() if m else len(html)
        html = html[:pos] + block + html[pos:]
    _write(p, html)
    return "已存檔：使用作品 %d 筆" % len(lis)


APPLY = {
    "save_title": apply_save_title,
    "save_usage": apply_save_usage,
    "save_mark": apply_save_mark,
}


# ---------------- HTTP ----------------
class H(BaseHTTPRequestHandler):
    server_version = "U4LocalEditor/1.1"

    def _cors(self):
        origin = self.headers.get("Origin", "")
        host = urlparse(origin).hostname if origin else ""
        if host in ALLOWED_ORIGIN_HOSTS:
            self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "content-type")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Access-Control-Max-Age", "600")

    def _json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self._cors()
        self.end_headers()
        try:
            self.wfile.write(body)
        except Exception:
            pass

    def _serve_file(self, path):
        rel = unquote(path.lstrip("/")) or "index.html"
        p = os.path.normpath(os.path.join(ROOT, rel))
        if not (p == ROOT or p.startswith(ROOT + os.sep)):
            return self._json(403, {"ok": False, "error": "forbidden"})
        if os.path.isdir(p):
            idx = os.path.join(p, "index.html")
            if os.path.isfile(idx):
                p = idx
            else:
                # 2026-12-01 新增：目錄裡沒有 index.html 就列目錄，不要 404
                try:
                    names = sorted(os.listdir(p))
                except Exception as e:
                    return self._json(500, {"ok": False, "error": str(e)})
                items = []
                for n in names:
                    if n.startswith("."):
                        continue
                    full = os.path.join(p, n)
                    isdir = os.path.isdir(full)
                    href = rel.rstrip("/") + "/" + n + ("/" if isdir else "")
                    items.append('<li><a href="%s">%s%s</a></li>' % (
                        "/" + href.lstrip("/"), _esc(n), "/" if isdir else ""))
                html = ("<!doctype html><meta charset='utf-8'>"
                        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                        "<title>/%s/</title>"
                        "<style>body{font:16px/1.7 -apple-system,'Microsoft JhengHei',sans-serif;"
                        "margin:40px;max-width:760px}li{margin:4px 0}a{color:#1a5fb4}</style>"
                        "<h2>/%s/</h2><p><a href='/'>← 回上一層</a></p><ul>%s</ul>"
                        ) % (_esc(rel), _esc(rel), "".join(items) or "<li>（空目錄）</li>")
                body = html.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self._cors()
                self.end_headers()
                try:
                    self.wfile.write(body)
                except Exception:
                    pass
                return
        if not os.path.isfile(p):
            return self._json(404, {"ok": False, "error": "not found: " + rel})
        ctype = mimetypes.guess_type(p)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        try:
            with open(p, "rb") as f:
                body = f.read()
        except Exception as e:
            return self._json(500, {"ok": False, "error": str(e)})
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self._cors()
        self.end_headers()
        try:
            self.wfile.write(body)
        except Exception:
            pass

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/status", "/health"):
            h = git("rev-parse", "--short", "HEAD").stdout.strip()
            por = git("status", "--porcelain").stdout.strip()
            return self._json(200, {"ok": True, "app": "u4-local-editor", "ver": "1.1",
                                    "repo": ROOT, "head": h,
                                    "uncommitted": len(por.splitlines())})
        # 2026-12-01 修正：其他所有路徑都當靜態檔／目錄服務（原本只認 /status → 開首頁 404）
        return self._serve_file(path)

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return self._json(400, {"ok": False, "error": "請求格式錯誤"})

        if path == "/push":
            ok, msg = git_push()
            return self._json(200 if ok else 500,
                              {"ok": ok,
                               "message": "已推上線（1–3 分鐘後生效）" if ok else "推不上去：" + msg})

        if path != "/save":
            return self._json(404, {"ok": False, "error": "not found"})

        kind = body.get("kind")
        rel = body.get("rel") or ""
        payload = body.get("payload") or {}
        if kind not in APPLY:
            return self._json(400, {"ok": False, "error": "不支援的動作：" + str(kind)})
        try:
            msg = APPLY[kind](rel, payload)
        except Exception as e:
            log("套用失敗", kind, rel, e)
            return self._json(500, {"ok": False, "error": str(e)})
        commit = git_commit("edit(%s): %s" % (kind, (payload.get("title") or rel)[:60]))
        log("OK", kind, rel, commit)
        return self._json(200, {"ok": True, "message": msg, "commit": commit})

    def log_message(self, fmt, *args):
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=PORT)
    a = ap.parse_args()
    if not os.path.isdir(LIBDIR):
        raise SystemExit("找不到網站資料夾：%s\n（請確認這個腳本放在 網站demo2/bin/ 裡）" % LIBDIR)
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", a.port), H)
    except OSError as e:
        raise SystemExit("連接埠 %d 已被占用（可能編輯器已經開著了）。\n"
                         "先關掉舊的黑窗，或改用：python local_editor_server.py --port 9000\n(%s)"
                         % (a.port, e))
    print("=" * 56)
    print(" 🎵 網站編輯器已在你的電腦上啟動（只有這台電腦連得到）")
    print("   port %d ｜ 網站資料夾：%s" % (a.port, ROOT))
    print("   用瀏覽器開： http://127.0.0.1:%d/" % a.port)
    print("   網址後面加 ?local=1 → 進入就地編輯模式")
    print("   這個黑窗請不要關（關了就不能存檔）")
    print("=" * 56)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止編輯器。")


if __name__ == "__main__":
    sys.exit(main())
