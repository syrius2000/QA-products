# grok-readonly の記録

- 日付: 2026-12-27
- 実装: gemini-helium-high、1回目
- 確かめた版: Python 3.12.15
- 評価したコミット: 2be02b04463a769c4a09f329df170c741e1ea80f
- 持ち主と引き継ぎ: [AI-USE.md](../../AI-USE.md)

## 基準の確認

- AC-1: cursor の依頼文だけが新しい1文になり、r1_prompt.md と同じ文が dontAsk で渡る（通過）
- AC-2: codex、claude、agy の依頼文と呼び方は変わらない（通過）
- AC-3: 2つのruntimeが同じで、両方とも読み込め、文書の説明とリンクが合っている（通過）

## 評価

高・中・低の指摘なし。差分は依頼文の1文、cursor の --permission-mode、テスト1本、README.md と local-qa/SKILL.md の説明だけ。元のテストは dontAsk への置き換えのほかは変わっていない。
同じ直しを写しに入れ、実物のGrok CLI（grok 2.0.15）で最後まで流れることを確認済み。

## 計画

# 計画: Grok CLI（cursor）のレビューを最後まで流す
TEST: GIT_CONFIG_COUNT=4 python3 -m unittest discover -s tests
LANG: Python 3.12
PATHS: skills/, tests/, README.md
EDIT: tests/test_local_qa.py

背景: 依頼文が「副作用のない確認（テストの実行など）は構いません。」と書いているため、Grok CLIのレビュー役がテストを打とうとし、headlessでは許可を聞けずレビュー全体が中止された。下の1〜3と同じ直しを写しに入れて本物で試し、最後まで流れた。
直すもの（正本は skills/local-qa/runtime/qaloop/。最後に python3 scripts/sync_runtime.py で cloud-qa へ写す）:
1. prompt.py の build(): 省略できる引数 reviewer（既定は空文字）を足す。mode が local で reviewer が cursor のときだけ、上の1文を次の文に替える。ほかの場合の依頼文は1字も変えない。
「コマンドは git diff、git log、git show、rg、cat など読むだけのものに限ってください。テストやスクリプトは実行しないでください（許可を求められず、レビュー全体が中止されます）。」
2. ops.py の review(): その回に使うReviewer名を build() に渡す。r<N>_prompt.md と実際に渡す文は今までどおり同じにする。
3. reviewers.py の cursor: --permission-mode を plan から dontAsk に替え、コメントも合わせる（許可のないコマンドは聞かずに断る設定）。
4. tests/: cursor の期待値を dontAsk に替え、1のテストを足す。途中でReviewerを替えた場合も確かめる。ほかの元のテストはゆるめない。
5. README.md と local-qa/SKILL.md: cursor はテストを実行せず、読むだけでレビューすること。SKILL.md の表の読取り専用の方法も直す。
作らないもの: codex、claude、agy の変更、cloud-qa の依頼文の変更、設定ファイル。

AC-1: cursor の依頼文だけが新しい1文になり、r1_prompt.md と同じ文が dontAsk で渡る
CHECK: GIT_CONFIG_COUNT=4 python3 .loop/checks/cursor.py
AC-2: codex、claude、agy の依頼文と呼び方は変わらない
CHECK: GIT_CONFIG_COUNT=4 python3 .loop/checks/others.py
AC-3: 2つのruntimeが同じで、両方とも読み込め、文書の説明とリンクが合っている
CHECK: python3 scripts/sync_runtime.py --check && python3 .loop/checks/load.py && python3 scripts/check_markdown_links.py README.md AGENTS.md skills
