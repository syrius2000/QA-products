# Spec Delta

## Purpose

旧Quality Loopの capability `spec-review-loop` を廃止する。実装・Skill・テストは `archives/legacy-20261212/` に移した。

## REMOVED Requirements

### Requirement: 明示起動と他QA経路との区別
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: OpenSpec changeから受入基準を固定する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: roundごとにcommitでレビュー対象を固定する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 別系統のAI Reviewerが読取り専用で独立レビューする
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: レビュー結果を構造検証してGateを判定する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 停止条件に達したら止めて引き継ぐ
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 終了時にround commitを検証付きでsquashする
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: レビュー成果物をchangeとともに残す
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: Reviewerの実行中に進行を確認できる
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 人の指示を原文のまま次のroundへ引き継ぐ
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 保存したプロンプトと結果の書換えを検知する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。
