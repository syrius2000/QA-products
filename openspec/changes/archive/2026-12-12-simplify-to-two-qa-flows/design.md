# Design

## 方針

- 判定はCLIが機械的に受け持つ。受入基準の固定（SHA-256）、対象SHAの固定、返答の形式検証、Gate、round上限、停滞の注意。実装担当（AI）はこれに従って直すだけにし、人は最後の終了判断だけを行う。
- 記録は対象リポジトリの `.qa/<name>/` に置き、`.git/info/exclude` に入れてcommitしない。旧版の `case.json` 正本と9工程は持たない。
- 返答は1つのJSON（`head_sha`、`summary`、`findings`）。前回の未解決指摘は必ず再判定させ、IDの使い回しを禁じる。不適合はroundを消費しない。
- 実装担当の回答（`r<N>_response.md`）は次のroundでReviewerにそのまま渡す。round 1には自己評価を渡さない。

## ローカルQA

- Reviewerは対象SHAの一時worktree（detached）で動かし、終了後に削除する。各CLIの読取り専用の方法は `local-qa` specに書いた。
- `agy` のフラグはAntigravity CLIの公式ドキュメント（headless／reference）に基づく。実機での確認は未実施。

## クラウドQA

- 依頼書に差分本文を載せる（200,000文字で打ち切り、囲みの長さは差分内の最長のバッククォート列より長くする）。
- 返答は人が全文を貼り、手を加えずに取り込む。依頼書作成時のSHAに対するroundとして記録する。

## 互換性と移行

- 旧Skill・runtime・テストは `archives/legacy-20261212/` に残し、`git log --follow` で履歴を追える。
- 旧OpenSpecの仕様と完了済みchangeは `openspec/` にそのまま残す。現行の `openspec/specs/` は本changeの適用後の状態。

## 開発の経緯

本changeはOpenSpecを使わずに実装し、実装後に本changeを作成してarchiveした（archiveは同CLIで行った。そのため旧capabilityの廃止を `.openspec.yaml` の `retire_capabilities: true` で宣言している）。
