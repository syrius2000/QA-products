# cleanup-tests の記録

- 日付: 2026-12-28
- 実装: gemini-helium-high、1回目
- 確かめた版: Python 3.12.15
- 評価したコミット: 378b4496a32fdf14d71be0a5993f90779505597a
- 持ち主と引き継ぎ: [AI-USE.md](../../AI-USE.md)

## 基準の確認

- AC-1: 2つのテストが今のコードで通る（通過）
- AC-2: 後片付けをわざと壊した3通りで、テストが必ず落ちる（通過）
- AC-3: 偽CLIは FAKE_FAIL がなければ前と同じで、skills/ は変わらない（通過）

## 評価

差分を全部読み、合格。高0、中0。
変更は tests/ の2ファイルだけで、計画の3点を満たす。元のテストは変わっていない。
- [低] tests/test_local_qa.py: 時間切れのテストは --timeout 1 なので、とても遅い機械では argv.json を書く前に切れて落ちうる。直さなくてよい。

## 計画

# 計画: レビューが失敗したときの後片付けと、agyの未知のeffortをテストで守る
TEST: GIT_CONFIG_COUNT=4 python3 -m unittest discover -s tests
LANG: Python 3.12
PATHS: tests/
EDIT: tests/helpers.py, tests/test_local_qa.py

背景: 失敗時と時間切れ時に一時ファイルが残らないことは、コードではそうなっているが、確かめるテストがない。
直すもの（tests/ だけ。skills/ は変えない）:
1. helpers.py の偽CLI: 環境変数 FAKE_FAIL が exit なら標準エラーに1行書いて終了コード 7 で終わり、timeout なら60秒眠る。どちらも argv.json を書いたあとに分かれる。FAKE_FAIL がなければ今と同じ動き。
2. test_failed_review_leaves_nothing_behind: codex、cursor、claude、agy のそれぞれで、exit と timeout（--timeout 1）を試す。TMPDIR をそのテスト専用の空フォルダにして review を打ち、次を全部確かめる。終了コード 3、出力に「終了コード 7」か「timeout」がある、CLIが実際に動いた（argv.json がある）、TMPDIR が空、git worktree が1つだけ、running.json がない、state.json の attempts が1件で rounds が0件。
3. test_agy_unknown_effort_is_reported: agy に --effort zzz だけを渡し、偽CLIを exit で失敗させる。モデルが gemini-4-neon-zzz で --effort は渡らないこと、終了コード 3 で失敗が報告されること、回数を使わないことを確かめる。
作らないもの: skills/ の変更、effort の一覧による検査（agyの対応が変わると古くなるため）、元のテストの変更。

AC-1: 2つのテストが今のコードで通る
CHECK: GIT_CONFIG_COUNT=4 python3 .loop/checks/mut.py base
AC-2: 後片付けをわざと壊した3通りで、テストが必ず落ちる
CHECK: GIT_CONFIG_COUNT=4 python3 .loop/checks/mut.py out tree running
AC-3: 偽CLIは FAKE_FAIL がなければ前と同じで、skills/ は変わらない
CHECK: git diff --exit-code bf92d558dde42dc0f91d2d2fc01dbd3404f75a16 -- skills README.md && python3 scripts/sync_runtime.py --check
