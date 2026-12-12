# Spec Delta

## Purpose

旧Quality Loopの capability `blind-qa-cycle` を廃止する。実装・Skill・テストは `archives/legacy-20261212/` に移した。

## REMOVED Requirements

### Requirement: blind QAサイクルの用途と他QA経路を区別する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: QA開始時点と対象コミットを固定する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: LocalとCloudで同じ独立レビュー契約を使う
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: レビュー結果をcycle単位で保存する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: Finding対応後の再QAを追跡する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: Human Understanding Noteを人が作成する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: サイクル終結をGit統合とOwner判断から分離する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: QA Skill間の既存境界を保つ
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。
