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
システムは、`qa-cli request <name> [--paths ...]` で `.qa/<name>/r<N>_request.md` を作らなければならない（MUST）。依頼書は受入基準、対象のbase・head SHA、差分の統計と本文、前回の指摘と実装担当の回答（round 2以降）、返答のJSON形式を含まなければならない（MUST）。差分本文は200,000文字で打ち切り、打ち切ったことを示さなければならない（MUST）。差分にバッククォートが含まれても囲みが壊れないよう、囲みの長さを調整しなければならない（MUST）。差分がない場合、またはローカルQAのcaseでは依頼書を作ってはならない（MUST NOT）。

#### Scenario: 差分にコードブロックを含む
- **WHEN** 差分に ``` を含むMarkdownがある状態で `request` を実行する
- **THEN** 依頼書の差分の囲みは、差分内の最長のバッククォート列より長くなる

### Requirement: 返答の取り込み
システムは、`qa-cli ingest <name> <ファイル|->` で、人が貼った返答全文を取り込み、依頼書を作った時点のSHAに対するroundとして記録しなければならない（MUST）。依頼書がない状態の取り込み、空の返答は受け付けてはならない（MUST NOT）。返答が不適合なら記録せず、Web画面のAIへ送る修正依頼文を示さなければならない（MUST）。依頼書を作った後にHEADが進んでいる場合は警告しなければならない（MUST）。

#### Scenario: 依頼書なしで取り込む
- **WHEN** `request` を実行せずに `ingest` を実行する
- **THEN** システムは終了コード2で止まり、先に `request` を実行するよう案内する

#### Scenario: 不適合な返答を取り込む
- **WHEN** 必須項目が欠けた返答を `ingest` する
- **THEN** システムは終了コード3を返し、roundを記録せず、修正依頼文を表示する
