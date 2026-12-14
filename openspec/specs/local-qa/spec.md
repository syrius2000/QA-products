# local-qa Specification

## Purpose

実装担当が、別系統AIのReviewer CLIをサブプロセスで読取り専用に起動し、指摘→修正→再レビューをround上限まで人を挟まずに回す。人が関わるのは最後の終了判断だけ。

## Requirements

### Requirement: 明示起動
Skill `local-qa` は、利用者が現在のメッセージで、手元の変更を別系統AIにレビューさせて自動で直すことを明示的に依頼した場合だけ使われなければならない（MUST）。QAの説明・相談、一般的なコードレビューの依頼、Web画面でのレビュー（`cloud-qa`）の依頼で使われてはならない（MUST NOT）。

#### Scenario: Web画面でレビューしたい
- **WHEN** 利用者がChatGPTの画面でレビューさせたいと依頼する
- **THEN** `local-qa` は使われず、`cloud-qa` が対象になる

### Requirement: Reviewer CLIの起動
システムは、`qa-cli review <name>` で次のReviewer CLIのいずれかを読取り専用で起動しなければならない（MUST）: `codex`（既定、`codex exec --sandbox read-only --ephemeral`）、`cursor`（`agent --print --mode ask --sandbox enabled`）、`claude`（`claude --print --tools Read,Grep,Glob --permission-mode dontAsk`）、`agy`（`agy --output-format json --mode plan --sandbox -p`）。Reviewer、model、effort、timeout（既定1200秒）はcaseの既定値として `start` で、または `review` ごとに指定できなければならない（MUST）。クラウドQAのcaseで `review` を実行してはならない（MUST NOT）。

#### Scenario: agyで回す
- **WHEN** `--reviewer agy` を指定して `review` を実行する
- **THEN** システムは `agy` をplanモードとsandboxで起動し、JSON出力の `response` から返答を取り出してroundを記録する

#### Scenario: クラウドQAのcaseでreviewする
- **WHEN** `--mode cloud` で開始したcaseに `review` を実行する
- **THEN** システムは終了コード2で止まり、`request` の利用を案内する

### Requirement: 一時コピーでの実行
システムは、Reviewerを対象SHAの一時的なgit worktree（detached）で実行し、終了後にworktreeを削除しなければならない（MUST）。Reviewerが一時コピーのファイルを変更した場合、その変更を破棄し、警告を表示しなければならない（MUST）。

#### Scenario: Reviewerがファイルを書き換えた
- **WHEN** Reviewerが一時コピー内のファイルを変更して返答する
- **THEN** 変更は利用者の作業ツリーに反映されず、結果に警告が付く

### Requirement: 実行中の確認と失敗時の扱い
システムは、Reviewerの実行中に `running.json` とログ `r<N>_reviewer.log` を残し、`status` でログ末尾を確認できなければならない（MUST）。同じcaseでReviewerが実行中なら新しい `review` を始めてはならない（MUST NOT）。Reviewerの失敗（終了コード非0、timeout）はroundを消費せず、試行として記録し、終了コード3で止めなければならない（MUST）。

#### Scenario: Reviewerがtimeoutした
- **WHEN** Reviewerがtimeout秒以内に終わらない
- **THEN** システムはroundを記録せず、ログの場所と別のReviewerへの切り替えを案内する
