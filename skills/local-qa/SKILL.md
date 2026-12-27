---
name: local-qa
description: >
  ユーザーが現在のメッセージで「ローカルQA」「local-qaで回して」「別のAIにレビューさせて直して」のように、手元の変更を別系統AIのReviewerにレビューさせ、指摘への修正を自動で繰り返すことを明示的に依頼した場合だけ使う。実装担当（このセッション）がReviewer CLI（codex、Grok Build CLIのagent、claude、Antigravityのagy）をサブプロセスで読取り専用に起動し、指摘→修正→再レビューをround上限まで人を挟まずに回す。人が関わるのは最後の終了判断だけ。QAの仕組みの説明や相談、一般的なコードレビューの依頼、ChatGPTなどWeb画面でのレビュー（cloud-qa）では使わない。push、main／masterへのmerge、履歴の書き換えはしない。
---

# local-qa — 別のAIにレビューさせ、直し終わるまで自動で回す

実装担当（あなた）が変更をcommitし、別系統AIのReviewer CLIを読取り専用で呼んで指摘を受け、直してまた呼ぶ。CLIが受入基準の固定、対象SHAの固定、返答の検証、Gate判定、round上限を機械的に受け持つ。人は最後に結果を見て終了を判断するだけ。

CLIはこのSkillの `bin/qa-cli`。対象リポジトリで実行する（`--root <repo>` でも指定可）。`--json` でJSON出力。終了コード: 0 成功、2 前提の不成立、3 Reviewerの失敗・返答の不適合、4 内部エラー。記録は対象リポジトリの `.qa/<name>/` に残る（`.git/info/exclude` に自動で追加され、commitされない）。

## 0. 始める前に

1. main／master上なら、topic branchを作って切り替える（`git switch -c qa/<name>`）。
2. レビューしてほしい変更をcommitする。未commitの変更があると開始後のreviewは止まる。
3. `qa-cli doctor --reviewer <tool>` でReviewer CLIを確認する。Reviewerは自分と別系統を選ぶ（例: 自分がClaudeならcodexかagy）。

| `--reviewer` | 起動するCLI | 読取り専用の方法 | 既定のモデル／effort |
|---|---|---|---|
| `codex`（既定） | `codex exec` | `--sandbox read-only` | `gpt-6.3-astra`／`medium` |
| `cursor` | Grok Build CLI（旧Cursor CLI）の `agent --prompt-file` | `--permission-mode dontAsk --sandbox enabled`（読むだけ・テスト実行なし） | `claude-fable-5-2`／`low` |
| `claude` | `claude --print` | 使えるツールをRead・Grep・Globに限定 | `claude-opus-5-6`／`medium` |
| `agy` | Antigravity CLIの `agy -p` | `--mode plan --sandbox` | `gemini-4-neon-high`（effortはモデル名に含む） |

どのReviewerも対象SHAを取り出した一時コピーで動き、終わればコピーごと捨てる。モデルとeffortは `review` の指定、`start` の指定（同じReviewerのときだけ）、上の既定の順で決まる。

- `agy` で `review` にも `start` にも `--model` の指定がなく、`--effort` だけを指定したときは、モデルを `gemini-4-neon-<effort>` にし、`--effort` は渡さない。`--model` の指定があれば両方渡す。
- `cursor` の既定（`claude-fable-5-2`）は Claude 系なので、実装担当が Claude なら `--model` で別系統を選ぶ。
- `cursor` は許可のないコマンドを聞かずに断る `dontAsk` で動かすため、テストやスクリプトは実行せず、読むだけでレビューする。

## 1. start

```bash
qa-cli start <name> --mode local --criteria <受入基準のファイル> [--goal "<目的>"] [--reviewer codex|cursor|claude|agy] [--model <名前>] [--effort <low|medium|high>] [--timeout <秒>] [--max-rounds 3] [--base <commit>]
```

- 受入基準は `--criteria`（仕様書、OpenSpecの `tasks.md` など）か `--goal`（短い文）で渡す。`.qa/<name>/criteria.md` に固定され、途中で書き換えると次のroundは止まる。
- 比較の基準は既定でmain／masterとのmerge-base。
- `--timeout <秒>` は `review` でも指定できる（既定は1200秒）。

## 2. roundを回す（人を挟まない）

1. `qa-cli review <name>` を**バックグラウンドで**実行する。実行中は `qa-cli status <name>` でログ末尾を確認できる。
2. 結果が `FAIL` なら `.qa/<name>/r<N>_review.md` を読み、high／mediumの指摘を直す。lowは提案なので任意。
3. テストなどで実際に確かめてからcommitする。
4. `.qa/<name>/r<N>_response.md` の各指摘に「対応: 修正済み／反論／見送り」と「説明」を書く。反論・見送りには根拠（`path:line`、テスト結果）を添える。この回答は次のroundでReviewerにそのまま渡る。
5. 1に戻る。

CLIは次の場合に止める。止まったら表示される「次の操作」に従う。

- **Gate PASS**: high／mediumの未解決指摘が0件。3.へ。
- **round上限**（既定3）: 3.へ。上限を超えて続けない。
- **返答の不適合・Reviewerの失敗**: roundは消費しない。もう一度 `review` するか、`--reviewer` で別のCLIに切り替える。
- **停滞の注意**（要修正の件数が減らない）: 続けてよいが、同じ指摘で言い合いになっているなら人に相談する。

## 3. 人に結果を見せて終える

1. Gate、残った指摘、`r<N>_review.md` の場所を短く人に伝える。
2. 人が終了を判断したら、その発言を**原文のまま** `qa-cli close <name> --decision "<発言>"` で記録する。`.qa/<name>/summary.md` に残る。
3. 人の発言を要約・言い換え・代筆しない。人の判断がないうちは `close` しない。

## 守ること

- `.qa/<name>/` のReviewerの返答（`r<N>_review.json` など）と `criteria.md` を書き換えない。
- 回答に、していない修正や実行していない検証を書かない。
- Reviewerの指摘を根拠なく採用も却下もしない。誤りだと思えば根拠つきで反論する。
- push、main／masterへのmerge、force-push、`.qa/` のcommitは、人が求めた場合だけ行う。
