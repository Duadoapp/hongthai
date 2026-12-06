#!/usr/bin/env bash
# 把 data 分支 worktree（目前目錄）的變更 commit 並推上去（HD20）。用法：push_data.sh <data|events|longrange>
# build.yml（每天四次）、events.yml（每小時）、longrange.yml（每天一次）的 publish job 都用：先由
# tools/restore_data.sh 把收集端（build／collect job）的 patch 套回 worktree，再呼叫這支。
# 三支可能同時推，所以推之前先 rebase 到遠端最新的 data，失敗（被別人先推、網路）重試 3 次、間隔 20 秒。
#
# HD57：收集端給的 patch 只當資料，這裡不照單全收——
# 1. 允許清單：commit 之前用 tools/check_data_changes.py 逐一核對路徑、狀態（新增／往後加／改寫，不能刪）、
#    檔案模式（只能 100644）；rebase 之後、推之前對「遠端最新的 data → 要推的 commit」再核對一次。不合就失敗、不推
# 2. 重跑不重推：commit 訊息帶 `Artifact: <tree>@<base>`（同一份 artifact 重跑時不變）。data 已經推上去、
#    後面的步驟（例如 Pages）失敗後重跑同一份 artifact 時，遠端 base 之後的 commit 已經有同一個識別，
#    就當作已推、直接成功（不會再 rebase 一次，`.jsonl` 不會多出重複的行）
# 3. 先到先贏：兩支流程都可能新增、而且「已存在就跳過」的檔（颱風路徑檔，清單裡標 first_wins）遠端已經有時，
#    保留遠端那份、其餘照推；別的衝突照舊放棄這次 rebase、下一輪重來，四次都不行就失敗
# 4. 每次重試都對剛抓的遠端再確認 base 還在它的歷史上（還原之後遠端被改寫、或分支被刪掉時不推）
set -u
flow=${1:-data}
tools=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
bot=(-c user.name="github-actions[bot]"
  -c user.email="41898282+github-actions[bot]@users.noreply.github.com")

# 只用標準函式庫的檢查腳本；-I：不讀環境變數、不把目前目錄（data 的 worktree）放進 sys.path
check() { python3 -I "$tools/check_data_changes.py" "$@"; }

git add -A
if git diff --cached --quiet; then
  echo "沒有新檔案"
  exit 0
fi
if ! check check "$flow"; then
  exit 1
fi

base=$(git rev-parse --verify --quiet HEAD || true)
tree=$(git write-tree)
id="Artifact: ${tree}@${base:-none}"
git "${bot[@]}" commit -q -m "$flow: $(date -u +%Y-%m-%dT%H:%MZ)" -m "$id" || {
  echo "::error::commit 失敗"
  exit 1
}

# 遠端 base 之後的 commit 有沒有同一個識別（tip 是剛抓的遠端 data；restore_data.sh 確認過 base 是它的祖先）
already_pushed() {
  git log --format=%B ${base:+"$base.."}"$1" | grep -qxF -- "$id"
}

# 這個 commit 新增的檔裡，遠端（$1）已經有的「先到先贏」路徑：從 commit 拿掉、保留遠端那份。
# 拿掉之後沒有東西可推時回傳 3
drop_first_wins() {
  local tip=$1 p dup=()
  while IFS= read -r -d '' p; do
    if git cat-file -e "$tip:$p" 2> /dev/null; then
      dup+=("$p")
    fi
  done < <(git diff-tree -r --root --no-commit-id --no-renames --diff-filter=A --name-only -z HEAD \
    | check first-wins)
  [ "${#dup[@]}" -gt 0 ] || return 0
  printf '遠端已經有（先到先贏，保留遠端那份）：%s\n' "${dup[@]}"
  git rm -q -f -- "${dup[@]}" || return 1
  if [ -n "$base" ] && git diff --cached --quiet HEAD^; then
    return 3
  fi
  git "${bot[@]}" commit -q --amend --no-edit
}

for attempt in 1 2 3 4; do
  if git ls-remote --exit-code --heads origin data > /dev/null; then
    if ! git fetch -q origin data; then
      echo "::warning::第 $attempt 次抓遠端的 data 失敗"
    else
      tip=$(git rev-parse FETCH_HEAD)
      # 還原之後遠端的 data 被改寫、base 已經不在它的歷史上：rebase 會把被拿掉的那段歷史帶回去，不推
      if [ -n "$base" ] && ! git merge-base --is-ancestor "$base" "$tip"; then
        echo "::error::遠端的 data 被改寫了（artifact 的 base 已經不在它的歷史上），不推"
        exit 1
      fi
      if already_pushed "$tip"; then
        echo "這份 artifact 已經推過（遠端有同一個 $id），不重推"
        exit 0
      fi
      drop_first_wins "$tip"
      case $? in
        0) ;;
        3)
          echo "這次的變更遠端都已經有了，沒有東西要推"
          exit 0
          ;;
        *)
          echo "::error::拿掉遠端已經有的檔失敗"
          exit 1
          ;;
      esac
      if ! git "${bot[@]}" rebase -q "$tip"; then
        git rebase --abort 2> /dev/null || true
        echo "::warning::第 $attempt 次 rebase 失敗"
      elif ! check check "$flow" "$tip" HEAD; then
        echo "::error::rebase 之後的變更不在 $flow 的允許清單裡，不推"
        exit 1
      elif git push -q origin HEAD:data; then
        exit 0
      fi
    fi
  elif [ -n "$base" ]; then
    # 還原時遠端有 data（base 在它的歷史上），現在卻不見了：不要拿舊的歷史把分支建回來
    echo "::error::遠端的 data 分支不見了，不推"
    exit 1
  elif git push -q origin HEAD:data; then
    exit 0
  fi
  if [ "$attempt" -lt 4 ]; then
    echo "第 $attempt 次推失敗，20 秒後重試"
    sleep 20
  fi
done
echo "::error::data 分支推了 4 次都失敗"
exit 1
