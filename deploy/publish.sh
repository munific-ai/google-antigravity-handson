#!/usr/bin/env bash
# 手順書 (site/) と共有データ (data/) を GCS に配信する。設定は deploy/common.sh。
#   ./deploy/publish.sh                # 手順書を作り直してアップロードする
#   GRANT=1 ./deploy/publish.sh        # 初回: バケットを作成し、domain:$DOMAIN に閲覧権限を付ける
# 参加者が開く URL (userNNN@$DOMAIN でログインしたブラウザで開く):
#   https://storage.cloud.google.com/$BUCKET/index.html
# 注意: 組織でドメイン制限付き共有 (iam.allowedPolicyMemberDomains) を使っていると、allUsers での一般公開はできない。
set -euo pipefail
source "$(dirname "$0")/common.sh"
cd "$HERE"

python3 deploy/build-site.py

if ! gcloud storage buckets describe "gs://$BUCKET" --account "$ACCOUNT" --format="value(name)" >/dev/null 2>&1; then
  gcloud storage buckets create "gs://$BUCKET" --project "$PROJECT" --account "$ACCOUNT" --location "$LOCATION" \
    --uniform-bucket-level-access --public-access-prevention
fi

if [ "${GRANT:-0}" = 1 ]; then
  gcloud storage buckets add-iam-policy-binding "gs://$BUCKET" --account "$ACCOUNT" --member="domain:$DOMAIN" --role=roles/storage.objectViewer --format=none
fi

# 当日に直してもすぐ反映されるよう、キャッシュさせない
cp_nc() { gcloud storage cp "$1" "$2" --account "$ACCOUNT" --cache-control="no-cache" --content-type="$3"; }
cp_nc site/index.html "gs://$BUCKET/index.html" "text/html; charset=utf-8"
cp_nc data/review_criteria.md "gs://$BUCKET/review_criteria.md" "text/markdown; charset=utf-8"
cp_nc data/sample_proposals.json "gs://$BUCKET/sample_proposals.json" "application/json; charset=utf-8"

echo "手順書 ($DOMAIN でログインして開く): https://storage.cloud.google.com/$BUCKET/index.html"
