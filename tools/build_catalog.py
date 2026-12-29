#!/usr/bin/env python3
"""紹介商品まとめサイトのデータ（products.json）と画像を再生成する。

データ源:
  ~/workspace/amazon-idea-channel/introduced_products.md（台帳）
  各エピソードの metadata.md / description.txt（ASIN）
  各エピソードの assets/*.jpg（商品画像）

使い方（投稿ジョブの自動更新もこれ）:
  python3 tools/build_catalog.py
  git add -A && git commit -m "catalog update" && git push

台帳に新しい回が追記されていれば、次回実行で自動的に取り込まれる。
横動画（long-*）と削除済みの物騒ミックス回（第20回・第23回）は除外する。
"""
import json
import re
import sys
import urllib.parse
from pathlib import Path

from PIL import Image

CHANNEL_DIR = Path(__file__).resolve().parents[2]  # amazon-idea-channel/
SITE_DIR = Path(__file__).resolve().parents[1]     # catalog-site/
TAG = "tensaiidea-22"
EXCLUDE_DIRS = {"episode-020", "episode-023"}  # 物騒ミックス回（削除済み・再提案禁止）
IMG_MAX = 600
IMG_QUALITY = 80


def parse_ledger():
    """台帳から (dir, theme, youtube_url, date, [product names]) のリストを返す。"""
    text = (CHANNEL_DIR / "introduced_products.md").read_text(encoding="utf-8")
    episodes = []
    for sec in re.split(r"^## ", text, flags=re.M)[1:]:
        lines = sec.splitlines()
        head = lines[0]
        m_dir = re.search(r"詳細・URL: ([\w-]+)/metadata\.md", sec)
        if not m_dir:
            continue
        ep_dir = m_dir.group(1)
        if ep_dir.startswith("long-") or ep_dir in EXCLUDE_DIRS:
            continue
        m_theme = re.search(r"^テーマ: (.+)$", sec, flags=re.M)
        theme = m_theme.group(1).strip() if m_theme else head
        # 視聴者向けに内部注記（通常回／新企画／朝巡回など）を落とす
        theme = re.sub(r"（[^）]*）\s*$", "", theme).strip()
        m_yt = re.search(r"(https://(?:www\.)?youtube\.com/(?:shorts/[\w-]+|watch\?v=[\w-]+))", head)
        m_date = re.search(r"(\d{4}-\d{2}-\d{2})投稿", head)
        products = []
        for line in lines[1:]:
            m = re.match(r"^- (?:第\d+位 )?(.*\S)\s*$", line)
            if m and not line.startswith("- カスタム"):
                products.append(m.group(1).strip())
        if len(products) != 10:
            print(f"WARN {ep_dir}: 台帳の商品が{len(products)}件（10件でない）", file=sys.stderr)
        episodes.append({
            "dir": ep_dir,
            "theme": theme,
            "youtube": m_yt.group(1) if m_yt else None,
            "date": m_date.group(1) if m_date else None,
            "names": products,
        })
    return episodes


def extract_asins(ep_dir):
    """metadata/description から台帳の並び順で ASIN リスト（未確定は None）を返す。"""
    p = CHANNEL_DIR / ep_dir
    meta = (p / "metadata.md").read_text(encoding="utf-8", errors="ignore") \
        if (p / "metadata.md").exists() else ""
    entries = []
    for line in meta.splitlines():
        if re.match(r"^\d+\.\s", line) and "ASIN" in line:
            a = re.search(r"ASIN[:：]?\s*(B[0-9A-Z]{9})", line)
            entries.append(a.group(1) if a else None)
        elif re.match(r"^- 第\d+位", line) and "amazon" in line:
            a = re.search(r"/dp/(B[0-9A-Z]{9})", line)
            entries.append(a.group(1) if a else None)
        elif re.match(r"^\| \d+ \|", line):
            a = re.search(r"/dp/(B[0-9A-Z]{9})", line)
            entries.append(a.group(1) if a else None)
    if len(entries) == 10:
        return entries
    # 番号リストのみ（ASIN記録なし）の回
    entries2, in_prod = [], False
    for line in meta.splitlines():
        if line.startswith("商品:") or line.startswith("商品・"):
            in_prod = True
            continue
        if in_prod:
            if re.match(r"^\d+\.\s", line):
                entries2.append(None)
            elif entries2:
                break
    if len(entries2) == 10:
        return entries2
    # description.txt / metadata 内の Amazon URL 10件（dp or 検索）
    for src in ("description.txt", "metadata.md"):
        f = p / src
        if not f.exists():
            continue
        raw = re.findall(r"https://www\.amazon\.co\.jp/(dp/[0-9A-Z]{10}|s\?k=[^\s)]+)",
                         f.read_text(encoding="utf-8", errors="ignore"))
        if len(raw) >= 10:
            return [r[3:] if r.startswith("dp/") else None for r in raw[:10]]
    print(f"WARN {ep_dir}: ASIN抽出失敗（{len(entries)}件）→ 全件検索リンク", file=sys.stderr)
    return [None] * 10


def asset_path(ep_dir, index):
    """台帳の並び index(0-9) に対応する画像ファイル。
    第1〜11回はランキング形式で assets の番号＝順位（台帳は10位→1位）。
    それ以降は紹介順の番号。"""
    assets = CHANNEL_DIR / ep_dir / "assets"
    if ep_dir == "prototype-001" or re.match(r"episode-0(0[2-9]|1[01])$", ep_dir):
        num = 10 - index
    else:
        num = index + 1
    cands = sorted(assets.glob(f"{num:02d}*.jpg")) + sorted(assets.glob(f"{num:02d}*.png")) \
        + sorted(assets.glob(f"{num:02d}*.webp"))
    return cands[0] if cands else None


def copy_image(src, dest):
    with Image.open(src) as im:
        im = im.convert("RGB")
        im.thumbnail((IMG_MAX, IMG_MAX))
        im.save(dest, "JPEG", quality=IMG_QUALITY, optimize=True)


def main():
    episodes = parse_ledger()
    out_eps, n_dp, n_search, n_img = [], 0, 0, 0
    img_dir = SITE_DIR / "images"
    img_dir.mkdir(exist_ok=True)
    for ep in episodes:
        asins = extract_asins(ep["dir"])
        products = []
        for i, name in enumerate(ep["names"]):
            asin = asins[i] if i < len(asins) else None
            if asin:
                url = f"https://www.amazon.co.jp/dp/{asin}?tag={TAG}"
                n_dp += 1
            else:
                url = ("https://www.amazon.co.jp/s?k="
                       + urllib.parse.quote(name) + f"&tag={TAG}")
                n_search += 1
            image = None
            src = asset_path(ep["dir"], i)
            if src:
                dest_name = f"{ep['dir']}-{i + 1:02d}.jpg"
                copy_image(src, img_dir / dest_name)
                image = f"images/{dest_name}"
                n_img += 1
            else:
                print(f"WARN {ep['dir']} #{i + 1}: 画像なし", file=sys.stderr)
            products.append({"name": name, "asin": asin, "url": url, "image": image})
        out_eps.append({
            "id": ep["dir"], "theme": ep["theme"], "youtube": ep["youtube"],
            "date": ep["date"], "products": products,
        })
    # 新しい回を先頭に
    out_eps.reverse()
    data = {"tag": TAG, "episodes": out_eps}
    (SITE_DIR / "products.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    total = n_dp + n_search
    print(f"episodes={len(out_eps)} products={total} dp={n_dp} search={n_search} images={n_img}")


if __name__ == "__main__":
    main()
