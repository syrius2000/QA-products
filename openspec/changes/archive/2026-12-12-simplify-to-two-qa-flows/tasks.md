# Tasks

## 1. 整理と退避

- [x] 1.1 旧 `quality-loop/`、旧スクリプト・テスト、旧文書を `archives/legacy-20261212/` と `docs/Archives/legacy-20261212/` に `git mv` で移す。検証: `git log --follow` で旧履歴を追える。
- [x] 1.2 ブランチ `docs/hitl-hotl-review` と `plan/qa-agent-orchestration` の文書を `docs/Archives/qa_workflow/` に保存する。検証: 両ブランチの文書がmain向けのbranchに含まれる。

## 2. 共通runtime

- [x] 2.1 `qaloop/` に case・reply・prompt・reviewers・ops・cli を実装する（Python 3.10以上、標準ライブラリのみ）。検証: `tests/test_reply_and_repo.py` が通る。
- [x] 2.2 `scripts/sync_runtime.py` で各Skillの `runtime/qaloop/` へ同期し、`--check` でずれを検出する。検証: CIで `--check` が通る。

## 3. ローカルQA

- [x] 3.1 Reviewerアダプタ（codex、cursor、claude、agy）と一時worktreeでの実行を実装する。検証: 偽のReviewer CLIを使う `tests/test_local_qa.py`（PASSまでの一巡、不適合でround非消費、round上限、停滞、agy、書込みの破棄、前提条件、基準の改ざん）が通る。
- [x] 3.2 `skills/local-qa/SKILL.md` を書く。検証: frontmatterとVERSIONの試験が通る。

## 4. クラウドQA

- [x] 4.1 `request` と `ingest` を実装する。検証: `tests/test_cloud_qa.py`（一巡、前回指摘の再判定漏れ、依頼書なしの取込み、方式違いの操作）が通る。
- [x] 4.2 `skills/cloud-qa/SKILL.md` を書く。検証: frontmatterとVERSIONの試験が通る。

## 5. 文書とCI

- [x] 5.1 `README.md` と `AGENTS.md` を2つの方式に合わせて書き直す。検証: Markdownのリンク検査が通る。
- [x] 5.2 CIをPython 3.10／3.12で、同期検査、unittest、リンク検査を行う形にする。検証: PR #14 のCIが通る。

## 6. 記録

- [x] 6.1 OpenSpecを `openspec/` に戻し、本changeを作成してarchiveし、`openspec/specs/` を適用後の状態にする。検証: specsが `qa-loop-core`、`local-qa`、`cloud-qa` の3件で、旧仕様が完了済みchangeに残る。
