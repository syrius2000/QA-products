# QA-products

AIが書いた変更を、別のAIにレビューさせて直すためのSkillを2つ置いています。人が関わるのは最後の終了判断だけです。

| | ローカルQA（`skills/local-qa/`） | クラウドQA（`skills/cloud-qa/`） |
|---|---|---|
| Reviewer | 手元のCLI（codex、Cursorの`agent`、claude、Antigravityの`agy`） | ChatGPTなどのWeb画面 |
| やり取り | 実装担当のAIがサブプロセスで呼び、自動で往復する | 人が依頼書を貼り、返答を持ち帰る |
| 修正 | 手元の実装担当 | 手元の実装担当 |
| 向いている場面 | 人が席を外していても回したい | CLIのクオータを節約したい |

どちらも同じCLI（`qa-cli`）と同じ記録の形を使います。Python 3.10以上の標準ライブラリだけで動き、外部パッケージは要りません。

## 入れ方

Skillのディレクトリをそのまま、使うエージェントのSkill置き場へコピーします。

```bash
cp -R skills/local-qa skills/cloud-qa ~/.claude/skills/     # Claude Code
cp -R skills/local-qa skills/cloud-qa ~/.agents/skills/     # Codexなど
```

## ローカルQAの最小例

対象リポジトリのtopic branchで、変更をcommitしてから実行します。エージェントには「local-qaで回して」と頼めば、SKILL.mdの手順で次を繰り返します。

```bash
Q=~/.claude/skills/local-qa/bin/qa-cli
$Q doctor --reviewer codex
$Q start add-auth --mode local --criteria docs/spec.md --reviewer codex
$Q review add-auth          # Reviewerが指摘 → .qa/add-auth/r1_review.md
# 直してcommitし、.qa/add-auth/r1_response.md に各指摘への対応を書く
$Q review add-auth          # PASSか上限（既定3 round）まで繰り返す
$Q close add-auth --decision "<人の発言をそのまま>"
```

## クラウドQAの最小例

```bash
Q=~/.claude/skills/cloud-qa/bin/qa-cli
$Q start add-auth --mode cloud --goal "ログインに失敗したら5回でロックする"
$Q request add-auth         # .qa/add-auth/r1_request.md をChatGPTに貼る
$Q ingest add-auth reply.md # ChatGPTの返答全文を保存して取り込む
# 直してcommitし、r1_response.md に回答を書いて、次の request へ
$Q close add-auth --decision "<人の発言をそのまま>"
```

GitHub上の許可済みPrivateリポジトリを、base/head の完全SHAで直接参照させたい場合は `request --reference-only` を使います。

```bash
$Q start chapter5 --mode cloud --criteria docs/acceptance.md
$Q request chapter5 --reference-only --paths chapters_revised/ch05.md docs/glossary.md
```

このモードでは依頼書に差分本文を載せません。GitHub の `owner/repo`、compare URL、40桁SHA、対象path、受入基準本文、前回未解決指摘の要約、返答契約を載せます。`origin` が GitHub を向いており、base/head の両SHAが origin 側に存在し、base が head の祖先であることが前提です。閲覧できなかった返答は `review_status: "not_reviewed"` として取り込み、PASS扱いにしません。

## 判定のしかた

- Reviewerは指摘ごとに `high`／`medium`／`low` を付けます。high と medium が残っていれば Gate `FAIL`、なければ `PASS` です。low は提案で、直すかどうかは任意です。
- 2 round目以降、Reviewerは前回の指摘をすべて「解消／未解消／撤回」で判定し直します。実装担当は各指摘に「修正済み／反論／見送り」で答えます。
- 返答の形が合わないときは記録せず、roundも数えません。
- 記録は対象リポジトリの `.qa/<name>/` に残ります（`.git/info/exclude` に自動で追加されるのでcommitされません）。

詳しい手順は [local-qa](skills/local-qa/SKILL.md) と [cloud-qa](skills/cloud-qa/SKILL.md) を見てください。

## 開発

`qaloop/` が正本です。編集したら各Skillへコピーしてからテストします。

```bash
python3 scripts/sync_runtime.py           # qaloop/ → skills/*/runtime/qaloop/
python3 -m pytest tests -q                # または python3 -m unittest discover -s tests
```

仕様は [openspec/](openspec/) で管理します。現行の仕様は `openspec/specs/` の `qa-loop-core`、`local-qa`、`cloud-qa` の3つです。動作を変えるときは `openspec/changes/<id>/` にchangeを作り、完了したら `openspec/changes/archive/` へ移して `openspec/specs/` を更新します。2026-12-12の整理は [simplify-to-two-qa-flows](openspec/changes/archive/2026-12-12-simplify-to-two-qa-flows/proposal.md) として記録しています。

## 以前の仕組み

2026-12-12までの Quality Loop（Skill 6つと9工程の正式case）は [archives/legacy-20261212/](archives/legacy-20261212/README.md) に、Git履歴を保ったまま移しました。旧capabilityの仕様は `openspec/changes/archive/` の各changeに残っています。経緯は [docs/Archives/](docs/Archives/README.md) から辿れます。Productivity-Skillリポジトリへの同期は退役しました。
