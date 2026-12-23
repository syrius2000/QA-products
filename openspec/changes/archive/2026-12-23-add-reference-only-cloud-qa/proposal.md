# Proposal: add reference-only cloud QA mode

## Why

クラウドQAの依頼書は現在、差分本文を貼り付ける前提で作られている。そのため、Privateリポジトリを許可済みクラウドAIに読ませられる環境でも、依頼書へ差分や原稿断片を複製する必要があり、文字数制限・貼り付け漏れ・版の取り違え・未閲覧なのに空findingsで通る余地を残している。

書籍プロジェクトでは、base/headの完全SHAを固定し、許可されたGitHub接続先から対象コミットを直接参照する運用へ移したい。既存の差分添付方式を壊さずに、参照型の依頼・検証・状態遷移を追加する必要がある。

## What Changes

- `qa-cli request` に `--reference-only` を追加し、差分本文を載せない参照型依頼書を生成する
- cloud case の state/pending に request mode、固定した base/head、対象paths を保持する
- 参照型依頼書に、許可されたリポジトリ識別子・補助的なブランチ名・完全SHA・対象paths・返答契約・許可された参照先のみを記載する
- base が head の祖先であること、対象SHAがローカル／origin に存在すること、比較リンクの意味が二点差分と食い違わないことを request 時に検証する
- 参照型 reply 契約として `review_status`、`base_sha`、`head_sha`、`access_evidence` を必須化し、`not_reviewed` は round を消費せず retry 可能にする
- close/status に「レビュー済みhead」と「現在HEAD」がずれる場合の表示を追加する
- README、cloud-qa Skill、OpenSpec、テストを更新する

## Non-Goals

- local-qa の挙動変更
- 既存caseの再判定や自動移行
- 自動 push、GitHub への自動送信、外部Skill配置の自動実施
