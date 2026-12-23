## ADDED Requirements

### Requirement: reference-only cloud request
cloud-qa は `qa-cli request <name> --reference-only` で、GitHub 上の固定SHAを直接参照する依頼書を作らなければならない（MUST）。依頼書には base/head の40桁SHA、compare URL、対象path、受入基準、前回未解決指摘の最小要約、返答JSON契約を含めなければならない（MUST）。差分本文、過去指摘の自由記述、実装担当回答の自由記述を含めてはならない（MUST NOT）。

#### Scenario: reference-only 依頼書を作る
- **WHEN** cloud case で `qa-cli request <name> --reference-only` を実行する
- **THEN** `.qa/<name>/r<N>_request.md` は compare 情報と受入基準を含み、差分本文を含まない

### Requirement: reference-only ingest contract
cloud-qa は reference-only の返答で `review_status`、`base_sha`、`head_sha`、`access_evidence` を検証しなければならない（MUST）。`reviewed` のとき `access_evidence.compared` は true、`reviewed_paths` は1件以上でなければならない（MUST）。`not_reviewed` のとき `access_evidence.compared` は false でなければならず、`reviewed_paths` は空配列でもよい（MAY）。

#### Scenario: not_reviewed を取り込む
- **WHEN** reference-only の返答が `review_status: "not_reviewed"`, `compared: false`, `reviewed_paths: []` を返す
- **THEN** システムは round を消費せず再試行可能にする
