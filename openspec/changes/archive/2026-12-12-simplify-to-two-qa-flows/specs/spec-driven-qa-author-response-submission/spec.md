# Spec Delta

## Purpose

旧Quality Loopの capability `spec-driven-qa-author-response-submission` を廃止する。実装・Skill・テストは `archives/legacy-20261212/` に移した。

## REMOVED Requirements

### Requirement: Author回答をFinding単位で提出する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 修正提出の整合性を検証する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: Authorの書込み境界を強制する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 依存欠落環境でも提出検証を継続する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。
