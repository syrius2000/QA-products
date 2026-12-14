# QA-products Agent Guidelines

## 1. 概要

- ローカルQA（`skills/local-qa/`）とクラウドQA（`skills/cloud-qa/`）の2つだけを開発する。共通runtimeの正本は `qaloop/`。
- `skills/*/runtime/qaloop/` は `scripts/sync_runtime.py` が作るコピー。直接編集しない。
- Python 3.10以上、標準ライブラリのみ。テストは `python3 -m pytest tests -q`。
- 仕様は `openspec/`（OpenSpec）で管理する。動作を変える作業は `openspec/changes/<id>/` にchange（proposal、tasks、spec delta）を作ってから進め、完了したらarchiveして `openspec/specs/` を実装に合わせる。現行specは `qa-loop-core`、`local-qa`、`cloud-qa`。
- `archives/` と `docs/Archives/` は履歴。現行の作業で参照しても、変更・復活させない。

## 2. 安全弁

- 作業は topic branch で行い、`main` へ直接コミットしない。
- `main` へのマージは、ユーザーがその作業で明示的に指示した場合のみ行う。
- 破壊的な履歴改変（`git reset --hard`、force-push 等）と、外部Skillディレクトリへの配備・上書きは、毎回ユーザーに確認する。
- topic branch への push と定型 commit は、AIが自律的に行ってよい。

## 3. QAループの進め方

local-qa／cloud-qa を使うよう依頼されたら、SKILL.md の手順で round を自律的に回す。途中で計画承認を求めない。人に返すのは次の場合だけ。

- Gate PASS、または round 上限に達したとき（人の終了判断を `close` で原文のまま記録する）。
- 受入基準そのものを変える必要があるとき。
- クラウドQAで、依頼書の受け渡しを人に頼むとき。

未検証の修正を完了扱いにせず、検証の結果を添えて報告する。
