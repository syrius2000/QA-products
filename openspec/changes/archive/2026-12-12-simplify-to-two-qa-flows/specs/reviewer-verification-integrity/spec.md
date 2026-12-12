# Spec Delta

## Purpose

旧Quality Loopの capability `reviewer-verification-integrity` を廃止する。実装・Skill・テストは `archives/legacy-20261212/` に移した。

## REMOVED Requirements

### Requirement: Stale handoff digest を拒否する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: リポジトリ相対 Evidence パスの実在を検証する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: modified_files の存在を検証する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 厳密化の自動テストを提供する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。
