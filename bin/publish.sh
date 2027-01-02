#!/usr/bin/env bash
# 發佈前自動修 404＋檢查，通過才 push
# 用法：bin/publish.sh "commit message"
set -u
cd "$(dirname "$0")/.." || exit 1
MSG="${1:-網站更新}"

echo "① 修麵包屑層數…"; python3 bin/fix_crumb_depth.py
# ② 左欄：預設停用（孝瓏 2026-12-01「把左欄刪掉」）
#   要恢復左欄 → 建立 state 檔：mkdir -p .aside-off && 刪除它就回到重建模式
if [ -f ".aside-off" ]; then
  echo "② 左欄已停用（.aside-off 存在）→ 跳過重建，並確保頁面無左欄…"; python3 bin/remove_aside.py --dry-run | tail -1
else
  echo "② 重建左欄（依 tree-lib，避免幽靈/舊名連結）…"; python3 bin/rebuild_aside.py
fi
echo "③ 修壞連結（舊品牌名／相對連結／空麵包屑）…"; python3 bin/fix_links.py
# ③b 相對連結層數依實際位置解析成站台絕對路徑（2026-12-01：恢復左欄後 ../ 層數多算 → 142 壞連結）
if [ -f bin/fix_rel_links.py ]; then echo "③b 相對連結層數…"; python3 bin/fix_rel_links.py --apply | tail -1; fi
echo "④0 壞標籤檢查（2027-01-01 孝瓏：SCD-578 卡片勾叉跑掉＝`</span<` 少了 >）…"
python3 bin/check_broken_tags.py

echo "④ 頁面完整性健檢（防截斷；2026-11-28 39 集被截斷事故後新增）…"
CHK=$(python3 bin/safe_html.py batchcheck music | tail -1)
echo "$CHK"
if ! echo "$CHK" | grep -q "異常 0 檔"; then
  echo "❌ 有頁面不完整（被截斷／缺 <body>／缺 </html>），先修好再 push："
  python3 bin/safe_html.py batchcheck music | head -20
  exit 4
fi

echo "④b 勾叉同步檢查（專輯頁 ✓/✕ 必須＝曲目頁有無使用作品；2026-12-10 孝瓏要求）…"
SYNC=$(python3 bin/sync_marks.py --check 2>&1); SYNC_RC=$?
echo "$SYNC" | head -6
if [ "$SYNC_RC" != "0" ]; then
  echo "❌ 勾叉與內容不同步 → 先跑 python3 bin/sync_marks.py --apply 修好再 push"
  exit 5
fi

echo "④b2 尚未發現使用作品同步（有作品就不該有那行；2026-12-19 孝瓏要求）…"
python3 bin/sync_has_no_use.py --apply | tail -2

echo "④c 名稱同步（頁面改名 → 曲目頁使用作品連結文字跟著更新；2026-12-11 孝瓏要求）…"
python3 bin/sync_names.py --apply
# ④c-0 曲名 Title Case 同步（孝瓏 2026-12-24；2026-12-28 修撇號：Ain'T→Ain't）
python3 bin/title_case_names.py --apply | tail -2
# ④c-0b 曲目頁麵包屑末段曲名 = 頁面 <h1>（孝瓏 2027-01-01）
python3 bin/sync_crumb_track_name.py --apply | tail -1
python3 bin/sync_track_layout.py --apply | head -3

# ④c0a0 曲目頁頂端結構（曲名→作者→窗口→使用作品；孝瓏 2026-12-21 22:33「窗口蓋到作品了」）
python3 bin/sync_lib_top.py --apply | tail -1

# ④c0a「來源網站／前往網站」一律在視窗上方（2026-12-21 孝瓏要求）
python3 bin/sync_srccap_top.py --apply | tail -2

# ④c0a2 有 YT 框 → 不要「來源網站：…」和「YouTube：… 前往 YouTube ↗」字卡（孝瓏 2026-12-27 / 12-28 09:37）
python3 bin/sync_yt_no_srccap.py --apply | tail -1

# ④c0b 作品頁結構（標題 → 窗口 → 內容；2026-12-20 孝瓏要求）
python3 bin/sync_workframe.py --apply | tail -2

# ④c0c 卡片列「徽章＋勾叉」位置同步（cfoot 包住 srcb+mark；2026-12-21 孝瓏要求）
python3 bin/sync_card_foot.py --apply | tail -2
# ④c0d 品牌頁卡片缺徽章 → 從專輯頁補回（2026-12-21 孝瓏「卡片上還是沒有徽章」）
python3 bin/sync_card_badge.py --apply | tail -1
# ④c0e 卡片「yt 點點點」徽章（專輯有 yt 也有其他來源 → ytbadge 加 more-src；孝瓏 2026-12-22 16:15）
python3 bin/sync_card_more_src.py --apply | tail -1
# ④c0f 卡片徽章同步（全YT→yt、YT+其他→yt點點點、全非YT→該站徽章；孝瓏 2026-12-25）
python3 bin/sync_card_ytsync.py --apply | tail -1
# ④c0g 專輯列來源徽章 ← 曲目頁視窗連結同步（YT 視窗→yt-logo；官網→該站徽章）｜孝瓏 2026-12-27
python3 bin/sync_src_badges.py --apply | tail -1
# ④c0g 來源徽章樣式統一（孝瓏 2027-01-01：同來源徽章全站固定同一 style）
python3 bin/sync_badge_style.py --apply | tail -1
# ④c0h 來源優先順序（有 YT 用 YT，沒有才用官網；孝瓏 2026-12-29）
python3 bin/sync_src_prefer_yt.py --apply | tail -1
# ④c0h2 非 YT 視窗一律要有「前往網站」按鈕（孝瓏 2027-01-01）
python3 bin/sync_srccap_winlink.py --apply | tail -2
# ④c0h3 卡片多餘 '>' 清除（孝瓏 2027-01-01「出現大於號」）
python3 bin/fix_stray_gt.py --apply | tail -1

# ④c1 作品頁曲目列三件套（曲名-作者＋（編號 專輯名）＋↗；2026-12-19 孝瓏要求）
python3 bin/gen_worklinks.py | tail -1
python3 bin/sync_wl_row.py --apply | tail -2

# ④c2 框尺寸同步（大框 1.286cm／小框 36px／框下間距 3px；2026-12-12 孝瓏要求）
python3 bin/sync_unit_sizes.py --apply | tail -2

# ④c3 品牌頁專輯卡片「依編號排序」（2026-12-19 孝瓏要求：NS-C805 應排最前）
python3 bin/sort_albums_by_code.py --apply | tail -2

# ④c3b 品牌頁篩選器同步器（孝瓏 2026-12-30：篩選器沒同步→每個品牌頁同一支篩選器；
#      結構固定 h1 品牌名 → 篩選器 → 專輯列表）
python3 bin/sync_brand_filter.py --apply | tail -3

# ④c3b2 全站白色內容區外觀同步器（孝瓏 2027-01-01：大頭小狀元白色區域邊角與其他頁不同 →
#        節目限定規則改到 .album-card 外觀一律拉回站台標準：圓角 14px／padding 20px 22px／1px 邊框）
python3 bin/sync_white_card.py --apply | tail -2

# ④c3a 專輯卡片名稱去編號（孝瓏 2026-12-30：編號只能出現在卡片左上角 codechip，卡片名稱不出現）
python3 bin/sync_card_names.py --apply | tail -2

# ④c3b 品牌頁 logo 同步器（孝瓏 2026-12-30：品牌頁標題上方 logo＝音樂圖書館卡片同一張圖）
python3 bin/sync_brand_logo.py --apply | tail -2

# ④c4 專輯頁頁眉同步器（封面→專輯名→編號；不寫風格；2026-12-20 孝瓏要求）
python3 bin/sync_album_header.py --apply | tail -2

# ④c5 小標前空行同步器（孝瓏 2026-12-22：小標上方要看得見的空行）
python3 bin/sync_unit_blanklines.py --apply | tail -1

# ④c6 使用作品段落標記同步器（作品頁 .unit 大標／.unit.sm 小標／span.role → 曲目頁括號；
#      孝瓏 2026-12-26：Happy Outing 曲目頁第一集要標記「草莓＆大頭」。
#      每個節目段落結構不同：有的大標＋小標（YOYO童話世界）、有的是單獨小標或單獨大標 → 一律照作品頁實際標題取。
python3 bin/sync_usage_from_works.py --apply | tail -2

# ④c6b 巧連智光碟段落標記同步器（大標＋小標，大過關畫面不加小標；孝瓏 2026-12-27）
#      ※ 必須排在 sync_usage_from_works 之後（它會依節目頁 [data-label] 重算 lbl，會蓋掉本規則）
python3 bin/sync_qle_labels.py --apply | tail -2

# ④c6c YOYO點點名 圖像單元（shape/WOW-1…）標記同步器（標題曲→（標題）；孝瓏 2026-12-27）
#      ※ 同樣排在 sync_usage_from_works 之後
python3 bin/sync_wow_shape_labels.py --apply | tail -2

# ④c6d 料理甜甜圈段落標記同步器（開場／材料／美味開動／回顧；空行後曲目只顯示作品不加標記；
#      孝瓏 2026-12-27 S2、2026-12-28 S3）※ 排在 sync_usage_from_works 之後
python3 bin/sync_cuisine_labels.py --season all --apply | tail -2

# ④c6e YOYO嘻遊記 第05季 段落標記同步器（片頭曲／片尾曲／下段預告；
#      孝瓏 2026-12-28：Beat Bodge 標片頭曲、Caribbean Cocktail 標片尾曲、Luv Conga 標下段預告，
#      Beat Bodge 與下面曲目之間要空行）※ 排在 sync_usage_from_works 之後
python3 bin/sync_fun_travelogue_labels.py --apply | tail -2

# ④c6f 作者同步器（多位作者依首字母排序；孝瓏 2026-12-28。曲目頁 albumartist 為正本）
python3 bin/sync_composer_order.py --apply | tail -3

# ④c6g 作者筆名→本全名 全站同步器（孝瓏 2026-12-31：作品頁列／search-index／tree.json／worklinks 對齊曲目頁）
python3 bin/sync_author_fullname.py --apply | tail -2

# ④c6h 曲目頁標記文字←作品頁段落顯示文字（孝瓏 2027-01-01：data-label 與顯示文字不一致時對齊）
python3 bin/sync_usage_label_text.py --apply | tail -2

# ④c6i 專輯封面自動補（孝瓏 2027-01-01 22:26：封面同步器，不用她再上傳圖）
python3 bin/sync_covers.py --apply | tail -3

# ④c6j 卡片編號位置（孝瓏 2027-01-02 09:58：編號放專輯名下面，不放封面角落）
python3 bin/sync_card_code.py --apply | tail -2

# ④c6k 使用公司卡片型別（孝瓏 2027-01-02 12:15：跟音樂圖書館卡片分開）
python3 bin/sync_company_cards.py --apply | tail -1

# ④d 使用作品排序同步器（曲目頁作品順序＝網站排法；2026-12-11 孝瓏要求，先前漏接）
( cd music && python3 ../bin/sync_usage_order.py --apply | tail -3 )

# ④d2 空行重疊同步器（孝瓏 2026-12-29：空行只出現一次，不准兩個重疊）
python3 bin/sync_no_double_blank.py --apply | tail -2

echo "⑤ 連結健檢…"
OUT=$(python3 bin/linkcheck_site.py | head -1)
echo "$OUT"
BROKEN=$(echo "$OUT" | python3 -c "import sys,json;print(json.load(sys.stdin).get('broken_total',0))" 2>/dev/null || echo "?")
if [ "$BROKEN" != "0" ]; then
  echo "❌ 仍有 $BROKEN 個壞連結，先不 push"
  python3 bin/linkcheck_site.py | head -20
  exit 3
fi

git add -A
if git diff --cached --quiet; then
  echo "沒有變更"
else
  git commit -q -m "$MSG"
fi
echo "⑥ push…"
git push -q origin master && echo "✅ 已推上 GitHub（等 Pages 建置）"
