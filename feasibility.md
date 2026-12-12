# 実現性レポート: Antigravity ハンズオン (Cloud Shell × agy)

## 1. 実機で確認できたこと

| # | 項目 | 結果 | 手順書・シナリオへの反映 |
|---|---|---|---|
| 1 | Cloud Shell の agy | `/usr/bin/agy` 1.5.0 がプリインストールされている。ただし **1.5.0 では Gemini 4 系 (Carbon／Neon／Hydrogen／Orchestrator) が出ない**。`agy update` は `/usr/bin` に書き込めず失敗する | STEP 1 で公式インストーラを使い、`~/.local/bin` に 1.5.20 を入れて PATH の先頭に置く。この方法で 1.5.20 になることを確認済み |
| 2 | agy のサインイン (ADC) | `AGY_ADC_AUTH=true` と `GOOGLE_CLOUD_QUOTA_PROJECT` を設定すると、ブラウザのサインインなしで動く。Cloud Shell のメタデータサーバーが本人の認証情報を返すことも確認した | **サインインは ADC を本線にする**。Cloud Shell で報告されている、ブラウザ経由のサインインの 400 エラーとキーリングの問題を避けられる |
| 3 | 選べるモデル (1.5.20、ADC) | `gemini-4-carbon-{low,medium,high}`、`gemini-4-neon-*`、`gemini-4-hydrogen-*`、`gemini-pro-orchestrator`(Orchestrator) が出る | 日本語 1. は `agy --model gemini-4-carbon-low` で起動する (High だと swarm にならない。§3 の 4 を参照)。日本語 2. は `/model` で Orchestrator に切り替える |
| 4 | Vertex AI の検索グラウンディング (global) | Gemini 4 Hydrogen・Carbon・Neon と 3.8・3.5 Flash で、参照元が返る。2.5 Flash は 404 | アプリのモデルは `gemini-4-hydrogen` |
| 5 | 参照実装をまるごと実行 (サンプル C) | 4 視点・Q&A 10 個・参照元 21〜44 件・国税庁と厚労省の根拠を含むブリーフが生成された | — |
| 6 | 応答時間 (Hydrogen) | 思考レベル low:** 約 60 秒** (裏どり 29 秒＋生成 30 秒)。既定のまま: 129〜224 秒 | 日本語 1. のプロンプトに「thinking_level は low」「呼び出しは 2 回まで」を入れた |
| 7 | 共有データと手順書 | `gs://antigravity-handson-2026/`(antigravity-handson-05) に、手順書と 2 ファイルを配置した。**allUsers での一般公開は、組織ポリシー `iam.allowedPolicyMemberDomains`(管理者の組織のドメインのみ許可) により 412 で拒否された**ため、`domain:example.com` に閲覧権限を付けた (IAM 上の表示は組織のプライマリ ドメイン。参加者のドメインは同じ組織のドメイン)。公開アクセス防止は有効のまま | 手順書の URL は `https://storage.cloud.google.com/antigravity-handson-2026/index.html`。**userNNN でログインしたブラウザで開く** |
| 10 | 参加者の権限 | 01〜05 で Vertex AI API と Cloud Shell API を有効にし、user001〜249 に `roles/aiplatform.user` と `roles/serviceusage.serviceUsageConsumer` を付与した (12/1) | — |
| 8 | 食事補助の非課税枠 | **月 7,500 円 (税抜)**。2026/4/1 以後の支給分から、3,500 円から引き上げられた。従業員が半額以上を負担し、現物支給であることが条件で、現金支給は課税される ([国税庁](https://www.nta.go.jp/users/gensen/2026shokuji/index.htm))。実際のアプリも、7,500 円と「1,500 円を全額会社負担にすると課税」を指摘した | 原案の「月 3,500 円」は**古い**。スライドでは 7,500 円にする |
| 9 | Vertex AI API | 主プロジェクトでは**無効だった** (有効にしたのは 05 だけ)。`businessaicode` と `discoveryengine` は有効 | 01〜04 は `deploy/assign-agy-roles.sh` で有効にする |

## 2. 公式ドキュメントで確認したこと 📄

| 項目 | 内容 | 出典 |
|---|---|---|
| `/swarm` | 使えるのは App と CLI だけ。CLI の盤面は `/swarm board` または <kbd>Alt</kbd>+<kbd>S</kbd>。Graph タブのリプレイは App だけ。プレビュー版。ビジネスアカウントでは管理者の承認が必要。**クォータの消費が速く、メンバーがクォータを使い切ると止まったままになる** | https://antigravity.google/docs/swarm |
| モデル | Orchestrator は、計画を Carbon または Neon が、実行を Hydrogen が受け持つ。「Carbon 比でクォータ 24% 減・19% 高速」 (Terminal-Bench 4.1) | https://antigravity.google/docs/models 、https://antigravity.google/blog/gemini-4-hydrogen-in-google-antigravity |
| 「Flash の 2.5 倍速」 | **一次情報が見つからない** (二次報道だけ。独自の計測では約 1.1 倍) | wccftech などの二次報道 |
| ADC と Pay As You Go | `AGY_ADC_AUTH=true`。料金はトークン単位の従量課金で、無料枠はない。`roles/aiplatform.user` が必要 | https://antigravity.google/docs/install?tab=cli 、https://antigravity.google/docs/pay-as-you-go/ |
| 指示ファイル | `AGENTS.md`／`GEMINI.md`／`.agents/rules/*.md` は App・CLI・IDE で共通 | https://antigravity.google/docs/rules |
| VS Code 拡張 | `/swarm` が使えない。**今回は CLI と App だけを前提にする** (12/1 決定) | https://antigravity.google/docs/ide/extensions/vscode |
| `/browser` | ローカルの Chrome が必要。Cloud Shell では使えない見込み | https://antigravity.google/docs/browser |
| Cloud Shell | 週 50 時間まで。操作がないと 40 分で切れる。Web Preview はポート 2000〜65000 (8080 を使う) | https://docs.cloud.google.com/shell/docs/limitations |
| 検索グラウンディングの料金 | Gemini 3 以降は検索クエリ単位の課金 (月 5,000 件まで無料、超えると 1,000 件あたり $14) | https://docs.cloud.google.com/vertex-ai/generative-ai/docs/grounding/grounding-with-google-search |

## 3. 未確認 (本番前に確認すること) ⚠️

### 優先度: 高 (参加者アカウントでなければ確かめられない)
事務局用の user246〜249@example.com のどれかでログインし、Cloud Shell で次を行います。
1. ✅ 手順書の URL が開ける (12/1 確認済み)
2. ✅ 手順書の STEP 1 をそのまま貼ると、`agy models` に `gemini-4-carbon-high` と `gemini-pro-orchestrator` が出る (12/1 確認済み)。参加者アカウントの ADC で、本線のモデルがすべて選べる
   - Claude Opus 5.5／Sonnet 5.5 も一覧に出る。今回のプロンプトとは関係ないので、手順書ではモデル名を明記して、迷わないようにしている
3. ✅ `/swarm` は参加者アカウントでも使える (12/1、user249、headless の小課題で `RESULT SUCCESS`)。管理者の承認は不要だった
   - 最初の「No swarm in this conversation」は、**コーディネーターが Board を作る前 (30〜60 秒) に `/swarm board` を打ったため**と判断した。手順書に「30〜60 秒待つ」と明記した
   - 長文を `/swarm` の後ろに直接貼る渡し方は避け、`REQUEST.md` に書き出して 1 行で渡す方式にした (App でも同じ方式が使える)
4. ✅ **対話モードの `/swarm` は、コーディネーターのモデルで結果が変わる** (12/1、講師のアカウントの Cloud Shell で tmux を使い、対話モードで検証)

   | コーディネーター | 結果 |
   |---|---|
   | Carbon Low (2 回) | 2 回とも約 2〜3 分で作業役 (backend・frontend・ops/runner) 、検証役、監視役が立ち、並行して作業した。入力欄の下に Swarm の行が出た |
   | Carbon High (私の 1 回、user249 の 3 回) | swarm_pane の SKILL.md を読んだあと、作業役を立てずに自分で実装した。`/swarm board` は「No swarm」のまま |

   - swarm の skill には「Do not do the work」とあるが、High はこれを守らなかった。分担を明記した 1 行でも同じだった。**手順書の起動コマンドは `gemini-4-carbon-low` にした**
   - ログ上は、Low のセッションが `auto` モード、High のセッションが request-review (「auto mode is unavailable, falling back to default」) だった。モードの違いも関係している可能性は残る
   - 初回の対話起動では、テーマ選択 → Migration options → **利用規約 (Terms of Service & Data Use) への同意** → フォルダの信頼、の順に画面が出る。手順書に追記した
5. ✅ **日本語 1. の構成を軽量版に決めた** (12/1、講師のアカウントの Cloud Shell、対話モード)

   | 構成 | 作業役がそろうまで | main.py | 8080 応答 | index.html | swarm の完了 | サンプル C |
   |---|---|---|---|---|---|---|
   | Carbon Low・作業役 3＋検証役＋監視役 | 約 2 分 | 約 16 分 | 約 19.5 分 | 約 15 分 | ❌ 約 50 分で認証エラー | 80 秒 |
   | Neon High・作業役 3＋検証役＋監視役 | 約 2〜3 分 | 約 10 分 | 測定不可※ | 約 12 分 | ❌ 約 45 分で認証エラー | 60 秒 |
   | **Neon High・作業役 2 人 (軽量版)** | **約 2 分** | **約 5.5 分** | **約 8 分** | **約 9 分** | ✅ **約 18 分** | 133 秒 |

   - ※ 2 つの swarm を同じ Cloud Shell で同時に動かしたため、8080 番を取り合った
   - どの構成でも、4 視点・3 図・参照元・月 7,500 円の指摘がそろったアプリができた
   - 承認スキップのフラグは使わず、許可リスト方式の自動承認で代わりにした。軽量版の時間には、承認待ち約 1.5 分が含まれる
   - **手順書は「Neon High ＋ 軽量版の 1 行 ＋ `--dangerously-skip-permissions`」にした**
6. ⚠ 日本語 2. は 12 分の枠に収まらない (12/1 計測)
   - Orchestrator を 日本語 1. と同じ会話で使った場合: 45 分を超えた (user249)。日本語 1. の swarm に依頼が回り、frontend の作業に 37 分かかった。作業役が追加した Node のテストが壊れていた
   - Neon High を新しい会話で使い、swarm なし・確認は pytest と curl だけ、という条件にした場合: 約 19 分 (承認待ちを除く)。テストは 8 件すべて通り、機能もそろった
   - 機能を 2 つ (Q&A タブと HTML 保存) に絞り、テストを 3 件までにした場合も約 19 分 (承認待ちを除く)。index.html への出力は半分以下になったが、時間は縮まなかった。考える時間 (「Thought for 10m 23s」) が大半を占めている
   - ✅ **同じ 2 機能版を Neon Low で流すと約 6 分** (Neon High は約 19 分)。テスト 3 件が通り、サンプル C で Q&A 10 件・参照元 8 件・月 7,500 円の指摘がそろった。画面のタブ切り替えと HTML 保存も動いた。日本語 2. は「`/clear` → Neon Low → 2 機能版」にすれば 12 分の枠に収まる
   - ✅ **Orchestrator でも、仕事をごく小さく (HTML 保存ボタン 1 つ、main.py は変えない、テスト 1 件) すれば約 8 分**。考える時間は約 5 分。保存した HTML に図・参照元・7,500 円の指摘が入っていた。Orchestrator を見せたい場合はこちら
7. ✅ 参加者アカウントで Cloud Shell が使える (12/1 確認済み)

### 優先度: 中
- **コスト**: Pay As You Go はトークン単位の課金。`/swarm` × Carbon を 200 人が一斉に動かした場合のコストは、リハーサル 1 回分のトークン量 (Cloud Billing の SKU で確認) の約 200 倍で見積もる
- **429 エラー**: Vertex AI の Standard PayGo は組織単位の TPM の段階制で、429 は「混んでいる」という意味。1 プロジェクトあたり 50 人が同時に `/swarm` を使えるかは、公式に書かれていない。対策: 開始時刻を列ごとに 1 分ずつずらす。日本語 2. の時点で詰まった人は 2 人 1 組にする
- **手順書の閲覧**: user246〜249 でログインしたブラウザで `https://storage.cloud.google.com/antigravity-handson-2026/index.html` が開けるか (組織のプライマリ ドメインへの権限で、同じ組織の参加者のドメインのユーザーも読めるはず)。あわせて、アプリが GCS の 2 ファイルを読めるか

## 4. リスクと対策

| リスク | 起こりやすさ | 対策 |
|---|---|---|
| 日本語 1. が 15 分で収束しない (`/swarm` で検証が繰り返される) | 低〜中 (軽量版で約 9 分に短縮) | 作業役を 2 人にして、検証役と監視役を外した。15 分たっても画面が開けない人は、日本語 1. の代わりの手順 (Orchestrator、`/swarm` なし) に切り替える。講師の画面は参照実装 (`reference/app`) で予備デモをする |
| **agy を起動してから 45〜50 分で、ADC の認証エラー (invalid authentication credentials) になり、作業役が止まる** | 中 (開始前に起動した場合) | STEP 2 の直前に agy を起動する。止まったら `/exit` → `agy -c` で再開する (再開で直るかは未確認) |
| Carbon High をリーダーにすると、swarm にならない | 高 (選んだ場合) | 手順書の起動コマンドで `gemini-4-neon-high` を指定している |
| agy のコマンド承認が多すぎて進まない | 低 | 手順書の起動コマンドに `--dangerously-skip-permissions` を付けている (作業用の Cloud Shell に閉じた環境のため) |
| 生成されたアプリがポートや Web Preview のプロキシで動かない | 低〜中 | プロンプトに「0.0.0.0:8080」「相対パス」を明記した。手順書の困ったとき表に救済用の文を載せた |
| Cloud Shell が切れる | 低 | `agy -c` で会話を再開できる。環境変数は `~/.bashrc` に保存してある |
