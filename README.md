# Google Antigravity ハンズオン

Antigravity CLI (agy) の `/swarm` と Orchestrator で「360 度ツッコミ & 裏どり図解シミュレーター」を作る、40 分のハンズオン資材一式です。
参加者は Cloud Shell だけで、コードを 1 行も書かずに次の 3 つを体験できます。

- **日本語 1. (`/swarm` × Gemini 4 Neon High):** コーディネーターが作業役 (backend・frontend) に分担させ、アプリを一から作る。
- **日本語 2. (Orchestrator):** 新しい会話で、できたアプリに小さな機能 (HTML 保存ボタン) を足す。
- **自分の企画:** 自分のメモを入れ、4 視点のツッコミ・Google 検索での裏どり・図解を受け取る。

入力例の企画メモと社内の決裁ルールはすべて架空のものです。

## 最初に読むもの

| ファイル | 内容 |
|---|---|
| [scenario.md](scenario.md) | 講師用シナリオ。タイムテーブル、見どころ、準備、実測の記録 |
| [feasibility.md](feasibility.md) | 実現性の検証結果と、つまずいた点・その対策 |
| [prompts.md](prompts.md) | 参加者が agy に渡すプロンプト (手順書と同じ文面) |

## フォルダ構成

| パス | 内容 |
|---|---|
| `site/` | 参加者用の手順書。`index.template.html` から `deploy/build-site.py` が `index.html` を作る |
| `data/` | アプリが GCS から読む共有データ: 社内の決裁ルール `review_criteria.md` と、サンプルの企画メモ `sample_proposals.json` |
| `reference/app/` | 講師が用意した完成版のアプリとテスト (予備デモ用。参加者には配らない) |
| `deploy/` | 公開・権限付与のスクリプト。共通の設定は `deploy/common.sh` |

## 開催ごとに変える値

1. **`deploy/common.sh`**
   - `PROJECTS`: 参加者を分散させるプロジェクト (既定は `antigravity-handson-01`〜`05`)
   - `PER_PROJECT`・`TOTAL`: 1 プロジェクトあたりの人数と参加者の総数 (既定は 50 人ずつ、249 人)
   - `PROJECT`: 手順書と共有データのバケットを置く主プロジェクト (既定は `antigravity-handson-05`)
   - `BUCKET`: 手順書と共有データを置くバケット (既定は `antigravity-handson-2026`)
   - `DOMAIN`: 参加者アカウントのドメイン (既定は `example.com`。アカウントは `user001@DOMAIN` 〜)
   - `ACCOUNT`: 準備に使う管理者のアカウント (既定は gcloud の現在のアカウント)
2. **バケット名を直書きしている教材**: `BUCKET` を変えたら、次のファイルの `antigravity-handson-2026` も置き換える。
   - `prompts.md`、`reference/app/main.py`、`scenario.md`
   - 手順書の中のバケット名は `deploy/build-site.py` が `common.sh` から埋め込む。
3. 参加者アカウントの共通パスワードは、どのファイルにも書かず、投影スライドだけに載せる。

## よく使うコマンド

```bash
python3 deploy/build-site.py          # 手順書 site/index.html を作り直す
./deploy/publish.sh                   # 手順書を作り直し、共有データと一緒に GCS に上げる (初回は GRANT=1)
./deploy/assign-agy-roles.sh          # API の有効化と参加者の権限付与 (DRY_RUN=1 で割り当てだけ表示)
```

テスト:

```bash
cd reference/app && python3 -m pytest -q
```
