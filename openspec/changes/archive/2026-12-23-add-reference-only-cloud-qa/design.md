# Design: reference-only cloud QA

## Overview

cloud-qa に既存の diff-based request と並ぶ request mode として `reference-only` を追加する。mode は case 全体ではなく cloud case の request mode として保持し、最初の `request --reference-only` 以降は明示省略時も同じ mode を継続する。これにより後続roundで意図せず差分貼り付けへ戻ることを防ぐ。

## State changes

`state.json` に次を追加する。

- `request_mode`: `diff` | `reference-only`（cloud only、未設定時は `diff` 扱い）
- `reviewed_head_sha`: 実際に review 済みとして確定した最新 head
- `attempts[]`: 既存の invalid に加え、`not_reviewed` の監査記録も保持する
- `pending`: 既存の round / head / request に加え、`base_sha`、`request_mode`、`paths`、`compare_url`、`reviewed_head_sha_at_request` を保持する

互換性のため、既存stateでこれらが無い場合は既定値で扱う。

## Request flow

### diff mode

既存どおり `git diff base..head` を本文に載せる。

### reference-only mode

request 時に次を検証する。

1. `base_sha` と `head_sha` が40桁の commit SHA であること
2. `git merge-base --is-ancestor base head` が成功すること
3. `origin/<branch>` または `origin` 側から `base_sha` と `head_sha` を解決できること
4. compare URL が `base...head` の三点比較であっても、base が祖先なので `git diff base..head` と対象範囲が一致すること

依頼書には以下のみを載せる。

- repository identifier（`owner/repo`。remote origin の GitHub URL から抽出できるときのみ）
- branch 名（補助情報）
- base/head の完全SHA
- compare URL
- paths 指定があればその一覧
- 受入基準本文または参照
- 前回未解決指摘の ID と要約、および実装担当の回答
- 返答JSON契約

差分本文、criteria のファイルパス以外の自由記述引用、過去 reply の全文は載せない。

## Reply contract

reference-only mode では reply JSON に次を必須化する。

- `review_status`: `reviewed` | `not_reviewed`
- `base_sha`: pending の base_sha と完全一致
- `head_sha`: pending の head_sha と完全一致
- `access_evidence`: object
  - `compared`: bool
  - `reviewed_paths`: array of strings
  - `note`: optional string
- `summary`
- `findings`

`review_status = not_reviewed` の場合:
- `findings` は空配列必須
- `gate` は評価しない
- round は記録しない
- pending は保持し、attempt に監査記録を残す

`review_status = reviewed` の場合のみ通常の finding validate/gate に進む。

## reviewed head vs current head

有効な review を ingest した時だけ `reviewed_head_sha = pending.head_sha` を更新する。request 後に HEAD が進んでも pending の review 帰属先は変えない。close/status/summary では `reviewed_head_sha` と現在HEADを併記し、現在HEADが未レビューならその旨を表示する。

## Tests

ダミー repo で A→B→C を作り、次を検証する。

- request output に diff/criteria marker/previous free text が漏れない
- not_reviewed は invalid ではなく retry 可能な未レビュー状態になる
- reviewed でのみ Gate を判定する
- 第2roundは reviewed head から新headへ進む
- close は reviewed head と current head を区別する
