# 旧Quality Loop一式（2026-12-12 アーカイブ）

2026-12-12に、QA-productsを「ローカルQA」（`skills/local-qa/`）と「クラウドQA」（`skills/cloud-qa/`）の2つに整理した。それまでの仕組みは、Git履歴を保ったまま `git mv` でここへ移した。現在は使わず、保守もしない。

OpenSpecは引き続き使うため、ここではなくリポジトリ直下の [openspec/](../../openspec/) にある。旧capabilityの仕様は完了済みchangeに残り、今回の整理は [2026-12-12-simplify-to-two-qa-flows](../../openspec/changes/archive/2026-12-12-simplify-to-two-qa-flows/proposal.md) として記録した。

| path | 中身 |
|---|---|
| `quality-loop/` | 旧Skill 6つ（`quality-qa`、`blind-qa-cycle`、`quality-review`、`quality-response`、`spec-review-loop`、`pr-openspec`）、正式case（`case.json` 正本、9工程）のruntime・schema・テンプレート・テスト |
| `scripts/sync_productivity_skills.py`、`tests/test_distribution_tools.py` | Productivity-Skillへの同期スクリプトとそのテスト |

新しい2つへ引き継いだもの:

- `spec-review-loop` から: Reviewer CLIのアダプタ（codex／cursor／claude）、一時worktreeでの読取り専用レビュー、出力の逐次ログ、返答JSONの取り出し、round上限、前roundの未解決指摘の再判定。
- `quality-qa` から: クラウドReviewerへの依頼書と、返答の取り込み・検証。
- `plan/qa-agent-orchestration` ブランチの計画から: 初回の依頼に実装担当の自己評価を入れないこと、往復の上限を隠れて増やさないこと、Reviewerの撤回を記録すること。

引き継がなかったもの: 正式caseの9工程とRole照合、Plan Before Fix、Owner裁定の多段階、受入基準のID別判定と指紋、`finish` のsquash、`blind-qa-cycle` の監査ブランチとHuman Understanding Note、`pr-openspec` の要求台帳。

各Skillのテストはこの場所では実行されない（CIの対象外）。旧版を使う必要がある場合は、移動前のcommit `5132c61` をcheckoutする。

Productivity-Skillリポジトリ側の配布版（`quality-review`／`quality-response`）は今回変更していない。同期スクリプトも退役したので、配布版を新しい2つに置き換えるかどうかは別途決める。
