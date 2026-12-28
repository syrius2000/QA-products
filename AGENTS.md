# QA-products Agent Guidelines

## 1. 概要

- ローカルQA（`skills/local-qa/`）とクラウドQA（`skills/cloud-qa/`）の2つだけを開発する。共通runtimeの正本は `skills/local-qa/runtime/qaloop/`。
- `skills/cloud-qa/runtime/qaloop/` は `scripts/sync_runtime.py` が作るコピー。直接編集しない。
- Python 3.10以上、標準ライブラリのみ。テストは `python3 -m pytest tests -q`。
- 動作を変えるときは、先にその動作を確かめるテストを `tests/` に足してから直す。利用者から見える変更は README も合わせて直す。
- 旧Quality Loop、OpenSpecの記録、旧runtime `qaloop/` は2026-12-23に削除した。必要なときはタグ `pre-cleanup-20261223` から取り出す（README「以前の仕組み」）。

## 2. 安全弁

- 作業は topic branch で行い、AIが `main` へ直接コミットしない。
- `main` への push と、`main` へのマージ（PR のブランチの取り込みを含む）は、ユーザーがその作業で明示的に指示した場合のみ行う。
- 破壊的な履歴改変（`git reset --hard`、force-push、リモートのブランチ・タグの削除 等）と、外部Skillディレクトリへの配備・上書きは、毎回ユーザーに確認する。
- topic branch への push と定型 commit は、AIが自律的に行ってよい。

## 3. QAループの進め方

local-qa／cloud-qa を使うよう依頼されたら、SKILL.md の手順で round を自律的に回す。途中で計画承認を求めない。人に返すのは次の場合だけ。

- Gate PASS、または round 上限に達したとき（人の終了判断を `close` で原文のまま記録する）。
- 受入基準そのものを変える必要があるとき。
- クラウドQAで、依頼書の受け渡しを人に頼むとき。

未検証の修正を完了扱いにせず、検証の結果を添えて報告する。
