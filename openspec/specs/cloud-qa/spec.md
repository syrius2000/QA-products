# cloud-qa Specification

## Purpose

クオータの安いWeb画面のAI（ChatGPTなど）をReviewerにする。Reviewerは指摘だけを返し、修正は実装担当が手元で行う。人の作業は依頼書を貼る、返答を持ち帰る、最後に終了を判断する、の3つだけにする。PRレビューは使わない。

## Requirements

### Requirement: 明示起動
Skill `cloud-qa` は、利用者が現在のメッセージで、Web画面のAIに指摘だけさせて手元で直すことを明示的に依頼した場合だけ使われなければならない（MUST）。QAの説明・相談、サブプロセスでのレビュー（`local-qa`）の依頼で使われてはならない（MUST NOT）。

#### Scenario: ChatGPTに貼るQAを依頼する
- **WHEN** 利用者が「クラウドQAで」「ChatGPTにレビューさせたい」と依頼する
- **THEN** `cloud-qa` が使われ、`--mode cloud` でcaseを開始する

### Requirement: 依頼書の作成
cloud-qa は、`qa-cli request <name> [--paths ...]` で `.qa/<name>/r<N>_request.md` を作らなければならない（MUST）。通常（diff mode）の依頼書は受入基準、対象のbase・head SHA、差分の統計と本文、前回の指摘と実装担当の回答（round 2以降）、返答のJSON形式を含まなければならない（MUST）。差分本文は200,000文字で打ち切り、打ち切ったことを示さなければならない（MUST）。差分にバッククォートが含まれても囲みが壊れないよう、囲みの長さを調整しなければならない（MUST）。差分がない場合、またはローカルQAのcaseでは依頼書を作ってはならない（MUST NOT）。

#### Scenario: 差分にコードブロックを含む
- **WHEN** 差分に ``` を含むMarkdownがある状態で `request` を実行する
- **THEN** 依頼書の差分の囲みは、差分内の最長のバッククォート列より長くなる

#### Scenario: reference-only 依頼書を作る
- **WHEN** cloud case で `qa-cli request <name> --reference-only` を実行する
- **THEN** `.qa/<name>/r<N>_request.md` は compare 情報、受入基準本文、前回未解決指摘要約を含み、差分本文を含まない

### Requirement: 返答の取り込み
システムは、`qa-cli ingest <name> <ファイル|->` で、人が貼った返答全文を取り込み、依頼書を作った時点のSHAに対するroundとして記録しなければならない（MUST）。依頼書がない状態の取り込み、空の返答は受け付けてはならない（MUST NOT）。返答が不適合なら記録せず、Web画面のAIへ送る修正依頼文を示さなければならない（MUST）。依頼書を作った後にHEADが進んでいる場合は警告しなければならない（MUST）。

#### Scenario: 依頼書なしで取り込む
- **WHEN** `request` を実行せずに `ingest` を実行する
- **THEN** システムは終了コード2で止まり、先に `request` を実行するよう案内する

#### Scenario: 不適合な返答を取り込む
- **WHEN** 必須項目が欠けた返答を `ingest` する
- **THEN** システムは終了コード3を返し、roundを記録せず、修正依頼文を表示する

### Requirement: reference-only request content
cloud-qa の reference-only request は、差分本文の代わりに base/head の40桁SHA、compare URL、対象path、受入基準本文、前回未解決指摘の `id` / `severity` / `location` / `problem` の要約、返答JSON契約を含めなければならない（MUST）。差分本文、過去指摘の自由記述、実装担当回答の自由記述を含めてはならない（MUST NOT）。

#### Scenario: reference-only request は最小要約だけを載せる
- **WHEN** cloud case で `qa-cli request <name> --reference-only` を実行する
- **THEN** 依頼書は受入基準本文と前回未解決指摘要約を含み、過去指摘や回答の自由記述を含まない

### Requirement: reference-only ingest contract
cloud-qa は reference-only の返答で `review_status`、`base_sha`、`head_sha`、`access_evidence` を検証しなければならない（MUST）。`reviewed` のとき `access_evidence.compared` は true、`reviewed_paths` は1件以上でなければならない（MUST）。`not_reviewed` のとき `access_evidence.compared` は false でなければならず、`reviewed_paths` は空配列でもよい（MAY）。

#### Scenario: not_reviewed を取り込む
- **WHEN** reference-only の返答が `review_status: "not_reviewed"`, `compared: false`, `reviewed_paths: []` を返す
- **THEN** システムは round を消費せず再試行可能にする

### Requirement: reference-only の status と close 表示
cloud-qa の reference-only mode では、`status` と `close` は reviewed head と current head を併記し、current head が未レビューなら `NOT_REVIEWED` と表示しなければならない（MUST）。close では、レビュー済みSHA時点の未解決指摘を記録しなければならない（MUST）。

#### Scenario: reviewed head と current head が異なる
- **WHEN** reference-only の review 後に HEAD が進んだ状態で `status` または `close` を実行する
- **THEN** システムは reviewed head と current head を分けて表示し、current review status を `NOT_REVIEWED` とする
