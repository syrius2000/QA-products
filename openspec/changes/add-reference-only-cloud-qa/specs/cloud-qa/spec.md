## MODIFIED Requirements

### Requirement: 依頼書の作成
cloud-qa は、`qa-cli request <name> [--paths ...]` で `.qa/<name>/r<N>_request.md` を作らなければならない（MUST）。reference-only の場合、依頼書には base/head の40桁SHA、compare URL、対象path、受入基準本文、前回未解決指摘の `id` / `severity` / `location` / `problem` の要約、返答JSON契約を含めなければならない（MUST）。差分本文、過去指摘の自由記述、実装担当回答の自由記述を含めてはならない（MUST NOT）。差分本文は200,000文字で打ち切り、打ち切ったことを示さなければならない（MUST）。差分にバッククォートが含まれても囲みが壊れないよう、囲みの長さを調整しなければならない（MUST）。差分がない場合、またはローカルQAのcaseでは依頼書を作ってはならない（MUST NOT）。

#### Scenario: 差分にコードブロックを含む
- **WHEN** 差分に ``` を含むMarkdownがある状態で `request` を実行する
- **THEN** 依頼書の差分の囲みは、差分内の最長のバッククォート列より長くなる

#### Scenario: reference-only 依頼書を作る
- **WHEN** cloud case で `qa-cli request <name> --reference-only` を実行する
- **THEN** `.qa/<name>/r<N>_request.md` は compare 情報、受入基準本文、前回未解決指摘要約を含み、差分本文を含まない

### Requirement: reference-only ingest contract
cloud-qa は reference-only の返答で `review_status`、`base_sha`、`head_sha`、`access_evidence` を検証しなければならない（MUST）。`reviewed` のとき `access_evidence.compared` は true、`reviewed_paths` は1件以上でなければならない（MUST）。`not_reviewed` のとき `access_evidence.compared` は false でなければならず、`reviewed_paths` は空配列でもよい（MAY）。

#### Scenario: not_reviewed を取り込む
- **WHEN** reference-only の返答が `review_status: "not_reviewed"`, `compared: false`, `reviewed_paths: []` を返す
- **THEN** システムは round を消費せず再試行可能にする
