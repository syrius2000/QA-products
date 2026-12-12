# Spec Delta

## Purpose

旧Quality Loopの capability `unified-qa-workflow` を廃止する。実装・Skill・テストは `archives/legacy-20261212/` に移した。

## REMOVED Requirements

### Requirement: 平易な単一入口と次工程の案内
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 初回基準と今回対象の固定
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: QA依頼前に安全なGit基準点を確認する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 必須・任意の実行検証契約を固定する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 自己完結したクラウド依頼
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 明示指示に限定したクラウド公開
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: ローカルとクラウドの独立レビュー
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: クラウドレビューは一つのMarkdownで提出する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 結果だけを回収する複数の返却経路
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 結果の整合確認と原文保持
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 目的に比例した指摘整理と修正計画
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 承認範囲内のローカル修正
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 再QAで元要求と指摘を保持する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 終了判断と統合を技術結果から分離する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 採番された履歴と再試行の一貫性
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 旧運用の読込互換と非破壊維持
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 汎用配置と確認状態の正確な報告
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 承認済み修正をloop操作で再QAまで進める
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 軽微な変更の判定規則を機械的に適用する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 修正commitは承認文の範囲に限る
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 公開前の検査と再QA前の祖先関係を必須とする
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: loopの途中失敗から安全に再開する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 同一指摘の反復と上限で停止する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 反復による停止は利用者の発言で個別に続行できる
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: loopでも再QAの判定を修正担当に委ねない
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。

### Requirement: 承認文は利用者の発言をそのまま記録する
**Reason**: QA-productsをローカルQA（`local-qa`）とクラウドQA（`cloud-qa`）の2つに絞り、旧Quality Loop一式を廃止したため。
**Migration**: 手元で別系統AIに回させる場合は `local-qa`、Web画面のAIに指摘させる場合は `cloud-qa` を使う。共通の判定と記録は `qa-loop-core` を参照。旧仕様は `changes/archive/` と `archives/legacy-20261212/` に残る。
