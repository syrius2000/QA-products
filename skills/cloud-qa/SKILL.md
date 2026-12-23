---
name: cloud-qa
description: >
  ユーザーが現在のメッセージで「クラウドQA」「cloud-qaで」「ChatGPTにレビューさせたい」のように、ChatGPTなどWeb画面のAIに指摘だけをさせ、修正は手元の実装担当（このセッション）が行うQAを明示的に依頼した場合、またはその依頼書への返答を貼り付けて取り込みを頼んだ場合だけ使う。依頼書（受入基準と差分を含むMarkdown）を作り、人がWebに貼って得た返答を取り込み、指摘を直して次の依頼書を作る。Reviewer CLIをサブプロセスで呼ぶ自動ループ（local-qa）、仕組みの説明や相談、一般的なコードレビューでは使わない。push、main／masterへのmerge、履歴の書き換えはしない。
---

# cloud-qa — Webのレビューは指摘だけ、修正は手元で

クオータの安いWeb画面のAI（ChatGPTなど）をReviewerにする。Reviewerは指摘だけを返し、修正は実装担当（あなた）が手元で行う。人の作業は「依頼書を貼る」「返答を持ち帰る」「最後に終了を判断する」の3つだけ。

CLIはこのSkillの `bin/qa-cli`。対象リポジトリで実行する（`--root <repo>` でも指定可）。`--json` でJSON出力。終了コード: 0 成功、2 前提の不成立、3 返答の不適合、4 内部エラー。記録は対象リポジトリの `.qa/<name>/` に残る（`.git/info/exclude` に自動で追加され、commitされない）。

## 0. 始める前に

1. main／master上なら、topic branchを作って切り替える（`git switch -c qa/<name>`）。
2. レビューしてほしい変更をcommitする。

## 1. start

```bash
qa-cli start <name> --mode cloud --criteria <受入基準のファイル> [--goal "<目的>"] [--max-rounds 3] [--base <commit>]
```

受入基準は `.qa/<name>/criteria.md` に固定される。比較の基準は既定でmain／masterとのmerge-base。

## 2. 依頼書を作って人に渡す

1. `qa-cli request <name> [--paths <path>...] [--reference-only]` で `.qa/<name>/r<N>_request.md` を作る。通常は受入基準、対象SHA、差分、返答形式（JSON）が入る。差分が長いときは `--paths` で絞る。
2. GitHub上の許可済みPrivateリポジトリを、base/head の完全SHAで直接読ませたいときは `--reference-only` を付ける。この場合、依頼書には `owner/repo`、compare URL、40桁SHA、対象path、受入基準本文、前回未解決指摘の要約、返答契約だけを載せ、差分本文は載せない。`origin` が GitHub を向いており、base/head が origin 側に存在することが前提。
3. 人に「このファイルの中身をChatGPTに貼ってください（長ければファイルとして添付）。返答は全文をそのままここに貼ってください」と伝える。新しいチャットでも同じチャットでもよい。

## 3. 返答を取り込む

1. 人が貼った返答全文を、手を加えずにファイルへ保存するか標準入力で渡す: `qa-cli ingest <name> <ファイル>`（標準入力なら `-`）。
2. 形式が合わないときは記録されず、ChatGPTへ送る修正依頼文が表示される。それを人に渡し、直った返答をもう一度取り込む。
3. Gateが `FAIL` なら `.qa/<name>/r<N>_review.md` を読んで high／medium の指摘を直す。lowは提案なので任意。テストなどで確かめてcommitする。
4. `.qa/<name>/r<N>_response.md` の各指摘に「対応: 修正済み／反論／見送り」と「説明」を書く。反論・見送りには根拠を添える。次の依頼書にそのまま載る。
5. 2.に戻る。

## 4. 人に結果を見せて終える

- Gate PASS、またはround上限（既定3）で止まる。Gate、残った指摘、`r<N>_review.md` の場所を短く人に伝える。
- 人が終了を判断したら、その発言を**原文のまま** `qa-cli close <name> --decision "<発言>"` で記録する。要約・言い換え・代筆はしない。

## 守ること

- 返答の本文を書き換えたり、自分で作った返答を取り込んだりしない。
- `.qa/<name>/` の `criteria.md` とReviewerの記録を書き換えない。
- 回答に、していない修正や実行していない検証を書かない。
- 通常依頼書には差分がそのまま入る。社外に出せないコードや秘密情報が含まれていないか、人に渡す前に確かめるよう伝える。
- `--reference-only` でも、接続先AIが GitHub 上の本文を読めばそのサービスでのデータ処理は発生する。Private repo と SHA 指定だけで機密性が保証されるわけではない。認可されたサービス・権限・機密条件を人に確認してもらう。
- `review_status: "not_reviewed"` の返答は未レビューであり、PASS扱いにしない。同じ依頼書のまま再試行できる。
- push、main／masterへのmerge、force-push、`.qa/` のcommitは、人が求めた場合だけ行う。
