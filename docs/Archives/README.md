# QA-products Archive案内

created: 2026-08-31 22:18 (JST)
update: 2026-12-12 (JST)
author: Claude Code

## 目的

本ディレクトリは、QA-productsの設計、実装、独立QA、Owner裁定、比較検証の経緯を保存する履歴資料の入口です。現行の利用方法は、ルート[README.md](../../README.md)と[AGENTS.md](../../AGENTS.md)を参照してください。

## 2026-12-12 の整理

QA-productsを「ローカルQA」と「クラウドQA」の2つに絞り、旧Quality Loop一式を移しました。下の案内にある `quality-loop/` は、現在 `archives/legacy-20261212/` の下にあります。`openspec/` はリポジトリ直下のままで、今回の整理もOpenSpecのchange `2026-12-12-simplify-to-two-qa-flows` として記録しました。

- [旧コード一式の案内](../../archives/legacy-20261212/README.md): 旧Skill 6つ、正式case。新しい2つに引き継いだもの・引き継がなかったもの
- [旧作業メモ・計画](legacy-20261212/README.md): 旧 `memo.md`、`CODEX_VERIFICATION.md`、`docs/Cases/`、`docs/Artifacts/`
- [QAオーケストレーション計画（未実装で終了）](qa_workflow/qa-agent-orchestration/README.md): 削除した `plan/qa-agent-orchestration` ブランチの文書
- [HITL／HOTL見直しの論点整理](qa_workflow/hitl-hotl-review/README.md): 削除した `docs/hitl-hotl-review` ブランチの文書

## 新しい分類

- [開発史](history/README.md): 時系列の実装・検証・同期の経緯
- [設計判断](decisions/README.md): 方針、境界、採用理由、保留判断
- [Markdown記録](../../archives/legacy-20261212/quality-loop/): 既存のQuality Loop固有記録。リンクを確認しながら段階的に整理する
- [OpenSpec change（完了分）](../../openspec/changes/archive/): 2026-08-25以降に完了したchangeの提案・設計・タスク・仕様差分。今回の整理は`2026-12-12-simplify-to-two-qa-flows`
- [OpenSpec change（add-spec-review-loop）](../../openspec/changes/archive/2026-10-17-add-spec-review-loop/): `spec-review-loop`の仕様と実装記録。`evidence/`にdogfood実行の証跡がある
- [旧spec-driven-qa記録](spec-driven-qa/): 旧版の設計・比較・QA記録
- [Archive方針](adr/): 文書と公開Git履歴の境界に関するADR

## 現行Quality Loopの要約

- [PR向けOpenSpec監査スキル（pr-openspec）関連文書のアーカイブ記録](qa_workflow/pr-openspec/archived_summary_009_1026.md): 2026-10-25〜2026-10-26の計画書および独立レビュー記録（001〜008）計9文書の集約記録
- [完了済みArtifact整理統合アーカイブ](archived_summary_004_0906.md): 2026-08-24〜2026-09-06の完了済み計画・報告・QA・同期記録
- [blind-qa-cycle Cycle 1のアーカイブ](qa_workflow/unify-blind-qa-cycle/archived_summary_007_1011.md): Gate `FAIL`と未解決Findingを保持し、利用者判断で独立再QAを省略した記録
- [blind-qa-cycle関連計画のアーカイブ](qa_workflow/unify-blind-qa-cycle/archived_summary_008_1011.md): Plan 038・039・041の実施状態、確認結果、検証上の制約
- [QA状態表示ChangeのArtifactアーカイブ](qa_workflow/qa-status-display/archived_summary_006_1011.md): 2026-10-11の計画・実装報告・基準・独立QAの6文書
- [QAループ統合Artifactsのアーカイブ記録](archived_summary_005_1005.md): 2026-10-04〜2026-10-05のArtifact 39件を整理。当時はArtifacts直下にPlan 040を保持
- [実装履歴統合アーカイブ](archived_summary_003_0831.md): Plan 011〜016と初期実装・QA・Owner裁定
- [最終独立QA受入サマリー](qa_acceptance_summary_001_0831.md): v1.4.0のQA判定とOwner引き継ぎ
- [原本ZIP・tarball保管場所](../../archives/quality-loop/): 添付計画、QA用パッケージ、圧縮版原本

## 既存記録の分類

- [実装計画・実装履歴](../../archives/legacy-20261212/quality-loop/): 現行Quality Loopの開発記録
- [QA記録](qa_workflow/): Quality Loop固有の独立QA、QA依頼、Owner裁定
- [旧版の設計](spec-driven-qa/design/): 旧Contractの設計検討、Finding、設計資料
- [旧版の圧縮企画](spec-driven-qa/compact/): 旧spec-driven-qa Skillのサイズ削減企画
- [旧版のQAプロンプト](spec-driven-qa/qa/): 旧Skill比較・評価用の実行指示
- [Archive方針ADR](adr/0001-repository-document-archive-policy.md): ルート文書、Archive、公開Git履歴の境界

## 正本と履歴の区別

Archiveの本文は作成時点の判断と状態を保存したもので、現行状態へ自動更新しない。現行の操作・状態遷移・安全契約は`quality-loop/`を正本とし、最終QAの推奨とOwnerの正式裁定は別の記録として扱う。

## 読み方

初めて利用する場合は、ルートREADMEから`quality-loop/README.md`へ進む。過去の設計理由や変更の流れを確認する場合は、実装履歴統合アーカイブを読み、QAの受入状態を確認する場合は最終独立QA受入サマリーを読む。旧spec-driven-qaの比較・圧縮資料は、現行Quality Loopの実装仕様とは混同しない。
