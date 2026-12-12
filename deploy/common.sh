# 各スクリプト共通の設定。環境変数で上書きできる。
# 参加者を分散させるプロジェクト。PER_PROJECT 人ずつ連番で割り当てる (user001-050 → 1 つ目、051-100 → 2 つ目 …)。
PROJECTS=(${PROJECTS:-antigravity-handson-01 antigravity-handson-02 antigravity-handson-03 antigravity-handson-04 antigravity-handson-05})
PROJECT=${PROJECT:-antigravity-handson-05}   # 主プロジェクト (手順書と共有データのバケット)
ACCOUNT=${ACCOUNT:-$(gcloud config get-value account 2>/dev/null)}   # 管理者のアカウント (既定は gcloud の現在のアカウント)
DOMAIN=${DOMAIN:-example.com}
BUCKET=${BUCKET:-antigravity-handson-2026}
LOCATION=${LOCATION:-asia-northeast1}
TOTAL=${TOTAL:-249}
PER_PROJECT=${PER_PROJECT:-50}
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
# 参加者 userN の割り当て先 (手順書の STEP 1 と同じ式)。最後のプロジェクトで頭打ちにする。
project_for() {
  local i=$(((10#$1 - 1) / PER_PROJECT))
  [ "$i" -lt "${#PROJECTS[@]}" ] || i=$((${#PROJECTS[@]} - 1))
  echo "${PROJECTS[$i]}"
}
