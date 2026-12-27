# reviewer-args の記録

- 日付: 2026-12-27
- 実装: gemini-pro-orchestrator-neon、2回目
- 確かめた版: Python 3.12.15
- 評価したコミット: 8e708eaa195f04fdde2275e06ce8371818814be7
- 持ち主と引き継ぎ: [AI-USE.md](../../AI-USE.md)

## 基準の確認

- AC-1: cursor は依頼文を1字も変えずに --prompt-file で渡し、-p も標準入力も使わず、終わったらファイルを残さない（通過）
- AC-2: agy の effort だけの指定は gemini-4-neon-<effort> になり --effort が付かない。model の指定は変えない（通過）
- AC-3: 2つのruntimeが同じで、両方とも読み込め、文書のリンクが切れていない（通過）

## 評価

高・中・低の指摘なし。2回目の変更は README.md と skills/local-qa/SKILL.md の説明だけ。
未確認: 実物のGrok CLIと実物のagyでのレビュー（テストは偽のCLIで確認）。

## 計画

# 計画: local-qa の cursor と agy の呼び出しを直す
TEST: GIT_CONFIG_COUNT=4 python3 -m unittest discover -s tests
LANG: Python 3.12
PATHS: skills/, tests/, README.md
EDIT: tests/helpers.py, tests/test_local_qa.py

背景: 実物のGrok CLIは --sandbox を付けると標準入力の依頼文を読めず「prompt is empty」で落ちる。agy は gemini-4-neon-high と --effort low のような食い違いを拒否する。
直すもの（正本は skills/local-qa/runtime/qaloop/。最後に python3 scripts/sync_runtime.py で cloud-qa へ写す）:
1. reviewers.py の cursor: 依頼文を一時フォルダ（out_file と同じ場所）のUTF-8のファイルに書き、--prompt-file で渡す。-p と標準入力は使わない。required_flags の --single は --prompt-file に替える。
2. ops.py の review(): agy で effort の指定があり、model の指定が review にも case にもないときは、model を gemini-4-neon-<effort> にし、--effort は渡さない。model の指定があれば今のまま両方渡す。
3. tests/: 偽CLIを --prompt-file に合わせ、1と2のテストを足す。元のテストは、1で変わる所のほかはゆるめない。
4. README.md と local-qa/SKILL.md: Reviewerごとに既定のモデルとeffortがあること、2の動き、cursor の既定はClaude系なので実装担当がClaudeなら --model で別系統を選ぶことを書く。
作らないもの: 既定モデルの変更、codex と claude の変更、設定ファイル。

AC-1: cursor は依頼文を1字も変えずに --prompt-file で渡し、-p も標準入力も使わず、終わったらファイルを残さない
CHECK: python3 .loop/checks/cursor.py
AC-2: agy の effort だけの指定は gemini-4-neon-<effort> になり --effort が付かない。model の指定は変えない
CHECK: GIT_CONFIG_COUNT=4 python3 .loop/checks/agy.py
AC-3: 2つのruntimeが同じで、両方とも読み込め、文書のリンクが切れていない
CHECK: python3 scripts/sync_runtime.py --check && python3 .loop/checks/load.py && python3 scripts/check_markdown_links.py README.md AGENTS.md skills
