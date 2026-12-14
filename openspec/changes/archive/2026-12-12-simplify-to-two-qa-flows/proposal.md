# Proposal

## Why

旧Quality Loopは、正式caseの9工程、Role照合、Owner裁定の多段階、6つのSkillなどを持ち、人が介在する前提（HiL／HoL）で複雑になっていた。実際には人が管理しきれず、使われる流れは2つに限られていた。

1. ローカルQA: 実装担当が別系統AIのReviewer CLIをサブプロセスで呼び、指摘→修正→再レビューを人を挟まずに回す。
2. クラウドQA: クオータの安いWeb画面のAI（ChatGPT）に指摘だけさせ、修正は手元で行う。

このchangeは、この2つだけを残して仕組みを作り直す。開発はOpenSpecの外（Claude Duet）で行ったため、完了後に本changeとして経緯と仕様を記録した。

## What Changes

- 共通runtime `qaloop/`（正本）を新設し、Skill `local-qa` と `cloud-qa` の `runtime/qaloop/` に同期する（`scripts/sync_runtime.py`、CIで `--check`）。
- CLI `qa-cli` を `start`、`review`（ローカル）、`request`・`ingest`（クラウド）、`status`、`close`、`doctor` に絞る。
- ローカルQAのReviewerは `codex`、Cursorの `agent`、`claude`、Antigravityの `agy`。どれも読取り専用で、一時worktreeで動かす。
- 旧 `quality-loop/` 一式と旧スクリプト・テストを `archives/legacy-20261212/` に `git mv` で移す（履歴は残る）。Productivity-Skillへの同期は廃止する。
- 旧capability 11件（`blind-qa-cycle`、`pr-openspec`、`proportional-qa-gates`、`qa-status-display`、`quality-loop-skill-deployment`、`reviewer-verification-integrity`、`spec-driven-qa`、`spec-driven-qa-author-response-submission`、`spec-driven-qa-reviewer-case-lifecycle`、`spec-review-loop`、`unified-qa-workflow`）の要求95件を削除し、`qa-loop-core`、`local-qa`、`cloud-qa` を追加する。
- ブランチ `docs/hitl-hotl-review` と `plan/qa-agent-orchestration` の文書を `docs/Archives/qa_workflow/` に保存する。

## Non-goals

- Productivity-Skillリポジトリの変更。
- PRレビューを使ったクラウドQA（Web側のAIは修正できないため）。
- 旧正式caseからの移行ツール。旧caseは旧runtimeで読む。

## Impact

- 実装: `qaloop/`、`skills/local-qa/`、`skills/cloud-qa/`、`scripts/sync_runtime.py`、`tests/`、`.github/workflows/skills-tests.yml`、`README.md`、`AGENTS.md`。
- 仕様: `openspec/specs/` は `qa-loop-core`、`local-qa`、`cloud-qa` の3件になる。旧仕様は `openspec/changes/archive/` の各changeに残る。
- 経緯: PR #14（branch `refactor/two-qa-flows`）。
