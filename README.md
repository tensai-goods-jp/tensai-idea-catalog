# 天才アイデア商品 紹介商品まとめ（静的サイト）

YouTube「天才アイデア商品」で紹介した商品のまとめページ。
MuseのSpace公開コピーはデータが同期されないため、外部ホスティング（GitHub Pages）で
完全自動更新するために作った静的サイト一式。

## ファイル構成

| ファイル | 内容 |
|---|---|
| `index.html` | ページ本体（検索 → テーマ一覧 → 商品一覧の縦並び） |
| `style.css` | スタイル（スマホ対応、2カラム） |
| `app.js` | products.json 読み込み・検索・テーマ絞り込み |
| `products.json` | 商品データ（生成物。直接編集しない） |
| `images/*.jpg` | 商品画像（最大600pxにリサイズ済み、生成物） |
| `tools/build_catalog.py` | 台帳・metadata・assets から products.json と images を再生成 |
| `.nojekyll` | GitHub Pages の Jekyll 処理を無効化 |

## データの作り方・新エピソードの追加

データ源はチャンネルの作業フォルダ側にある。

- `~/workspace/amazon-idea-channel/introduced_products.md`（紹介済み商品台帳）
- 各エピソードの `metadata.md` / `description.txt`（ASIN）
- 各エピソードの `assets/*.jpg`（商品画像）

新しい回を投稿して台帳に追記したら、次を実行するだけでサイト側が更新される。

```sh
cd ~/workspace/amazon-idea-channel/catalog-site
python3 tools/build_catalog.py
git add -A && git commit -m "catalog update" && git push
```

- 横動画（long-*）と削除済みの物騒ミックス回（第20回・第23回）は自動で除外される。
- 「通常回／新企画」の区別は表示しない（視聴者は判別できないため）。
- ASIN確定商品は `https://www.amazon.co.jp/dp/<ASIN>?tag=tensaiidea-22`、
  未確定商品はタグ付きAmazon検索リンクになる。
- 画像は最大600px・JPEG品質80にリサイズして `images/` にコピーされる。

### 自動更新の仕組み（投稿ジョブへの組み込み）

投稿ジョブ（tensai-idea-continuous / tensai-idea-new-idea）の投稿後処理に
上記3行（build → commit → push）を足すと、投稿のたびにサイトが自動更新される。
GitHub Pages は push を検知して数分で公開ページへ反映する（Sync操作は不要）。
push には GitHub の認証情報が要るため、初回セットアップ時に
リポジトリへの書き込み権限を持つトークン等を安全な方法で用意すること
（トークンをこのリポジトリや台帳に平文で書かない）。

## GitHub Pages へのデプロイ手順（初回のみ・ユーザー操作）

アカウント作成・ログインはユーザー本人が行う。

1. GitHubにログインし、新規リポジトリを作成する（例: `tensai-idea-catalog`、Public）。
   README等の初期ファイルは追加しない。
2. このフォルダをリポジトリとして初期化して push する。

   ```sh
   cd ~/workspace/amazon-idea-channel/catalog-site
   git init -b main
   git add -A
   git commit -m "initial catalog site"
   git remote add origin https://github.com/<ユーザー名>/tensai-idea-catalog.git
   git push -u origin main
   ```

3. GitHubのリポジトリ画面で Settings → Pages → Build and deployment の
   Source を「Deploy from a branch」、Branch を `main` / `(root)` にして Save。
4. 数分後、`https://<ユーザー名>.github.io/tensai-idea-catalog/` で公開される。
5. **公開URLをAmazonアソシエイトに登録し直す**（URLが変わるため必須。
   未登録URLでのアフィリエイトリンク使用は規約リスク）。
   管理画面の「ウェブサイトとモバイルアプリの変更」から追加する。
6. 登録が終わったら、YouTube概要欄・Xプロフィール等のリンク先を新URLに差し替える。

以降の更新は push だけで自動反映される。

## ローカル確認

```sh
cd ~/workspace/amazon-idea-channel/catalog-site
python3 -m http.server 8000
# ブラウザで http://localhost:8000/ を開く
```

（`file://` で直接開くと products.json の fetch が失敗するため、必ずHTTPサーバー経由で見る。）
