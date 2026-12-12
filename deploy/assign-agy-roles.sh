#!/usr/bin/env bash
# Antigravity ハンズオン用に、各プロジェクトで API を有効にし、参加者に権限を追加する。設定は deploy/common.sh。
# 割り当ては PER_PROJECT 人ずつの連番 (user001-050 → 1 つ目、051-100 → 2 つ目 …)。手順書の STEP 1 と同じ。
#
#   DRY_RUN=1 ./deploy/assign-agy-roles.sh   # 割り当てだけ表示
#   ./deploy/assign-agy-roles.sh
#
# 付与するもの (プロジェクト単位)
#   roles/aiplatform.user                     … アプリからの Gemini (Vertex AI) 呼び出しと、agy の Pay As You Go (ADC)
#   roles/serviceusage.serviceUsageConsumer   … ADC で自分のプロジェクトを quota project にするため
# 共有データのバケットが非公開の場合は、BUCKET_READERS=1 で domain:$DOMAIN に閲覧権限を付ける。
set -euo pipefail
source "$(dirname "$0")/common.sh"
DRY_RUN=${DRY_RUN:-0}
ROLES=(roles/aiplatform.user roles/serviceusage.serviceUsageConsumer)

idx=1
for P in "${PROJECTS[@]}"; do
  [ "$idx" -le "$TOTAL" ] || break
  last=$(( idx + PER_PROJECT - 1 )); [ "$last" -le "$TOTAL" ] || last=$TOTAL
  [ "$P" != "${PROJECTS[${#PROJECTS[@]}-1]}" ] || last=$TOTAL   # 最後のプロジェクトで残りを引き受ける (project_for と同じ)
  users=$(for i in $(seq "$idx" "$last"); do printf 'user%03d@%s\n' "$i" "$DOMAIN"; done)
  echo "== $P : user$(printf %03d "$idx") .. user$(printf %03d "$last")"
  idx=$(( last + 1 ))
  [ "$DRY_RUN" = 1 ] && continue

  gcloud services enable aiplatform.googleapis.com cloudshell.googleapis.com --project "$P" --account "$ACCOUNT"

  # IAM はプロジェクトごとに 1 回の get → set でまとめて付与する (etag で競合を検出)
  pol=$(mktemp); trap 'rm -f "$pol"' EXIT
  gcloud projects get-iam-policy "$P" --account "$ACCOUNT" --format=json > "$pol"
  USERS="$users" ROLES="${ROLES[*]}" python3 - "$pol" <<'PY'
import json, os, sys
p = json.load(open(sys.argv[1]))
want = ["user:" + u for u in os.environ["USERS"].split()]
for role in os.environ["ROLES"].split():
    b = next((b for b in p.setdefault("bindings", []) if b["role"] == role and "condition" not in b), None)
    if b is None:
        b = {"role": role, "members": []}; p["bindings"].append(b)
    b["members"] = sorted(set(b["members"]) | set(want))
json.dump(p, open(sys.argv[1], "w"))
PY
  gcloud projects set-iam-policy "$P" "$pol" --account "$ACCOUNT" --format=none
  echo "  付与しました: ${ROLES[*]}"
done

if [ "${BUCKET_READERS:-0}" = 1 ] && [ "$DRY_RUN" != 1 ]; then
  gcloud storage buckets add-iam-policy-binding "gs://$BUCKET" --member="domain:$DOMAIN" --role=roles/storage.objectViewer --account "$ACCOUNT"
fi
