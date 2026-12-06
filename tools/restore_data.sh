#!/usr/bin/env bash
# 發布 job：把收集端（build／collect job）artifact 裡的 data 變更還原到 ./data 這個 worktree（HD45／HD51／HD54），
# 之後交給 tools/push_data.sh。用法（在 repo 的根目錄）：restore_data.sh <data|events|longrange> <artifact 目錄>
#
# artifact 的三個檔（base、tree、data.patch）都是收集端給的，只當資料（HD57）：
# - base、tree 先檢查格式（40 位十六進位；base 只有 build 在還沒有 data 分支時可以是空的）
# - base 要在遠端 data 的歷史上：就是遠端的 data，或是它的祖先。base 先用深度 1 抓（和以前一樣）；不是遠端
#   最新的那個時，再不限深度抓一次 data——base 先記在 refs/hd57/base，伺服器才只送 base 之後的東西（正常是 0 到幾個 commit），接得上 base 才算。
#   base 不在 data 的歷史上時這一步會把整條 data 抓下來（2026-12 整個 repo 約 100 MB），所以加了時間上限；
#   抓完接不上、或逾時，都失敗
# - 遠端已經有 data 分支時 base 不能是空的（不然等於拿一棵全新的樹去蓋）；遠端沒有時 base 不能有值
# - patch 只用 git apply 套在 worktree 裡，套完的樹要和 tree 一樣
# 路徑、狀態、檔案模式的允許清單在 push_data.sh（commit 之前）用 tools/check_data_changes.py 核對。
set -euo pipefail
flow=$1
in=$2

fail() {
  echo "::error::$1"
  exit 1
}

base=$(cat "$in/base")
tree=$(cat "$in/tree")
if ! [[ "$tree" =~ ^[0-9a-f]{40}$ && "$base" =~ ^([0-9a-f]{40})?$ ]]; then
  fail "artifact 的 base／tree 格式不對"
fi
if [ -z "$base" ] && [ "$flow" != data ]; then
  fail "artifact 的 base／tree 格式不對（$flow 的 base 不能是空的）"
fi

remote=$(git ls-remote origin refs/heads/data) || fail "讀不到遠端的 data 分支"
remote=${remote%%[[:space:]]*}
if [ -z "$base" ]; then
  [ -z "$remote" ] || fail "遠端已經有 data 分支，artifact 的 base 卻是空的"
  git worktree add -q --orphan -b data data
else
  [ -n "$remote" ] || fail "遠端沒有 data 分支，artifact 卻有 base"
  git fetch -q --depth=1 origin "$base" || fail "抓不到 artifact 的 base"
  # base 要落在一個 ref 上，下面抓 data 時 git 才會把它當成「已經有的」、只要 base 之後的東西；
  # 只在 FETCH_HEAD 時伺服器會把之後每個 commit 的整棵樹再送一次（2026-12 約 90 MB）
  git update-ref refs/hd57/base "$base"
  if [ "$remote" != "$base" ]; then
    timeout 300 git fetch -q origin data || fail "抓遠端的 data 失敗或逾時"
    if ! git merge-base --is-ancestor "$base" FETCH_HEAD; then
      fail "artifact 的 base 不在 data 分支的歷史上"
    fi
  fi
  git worktree add -q -B data data "$base"
fi

cd data
if [ -s "$in/data.patch" ]; then
  git apply --index --binary --whitespace=nowarn "$in/data.patch"
fi
if [ "$(git write-tree)" != "$tree" ]; then
  fail "套用 patch 之後的樹和收集端的不一樣"
fi
git diff --cached --shortstat
