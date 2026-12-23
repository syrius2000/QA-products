## ADDED Requirements

### Requirement: reference-only 依頼書の最小開示
reference-only mode の依頼書は、差分本文や自由記述の回答を転載せず、対象の base/head SHA、GitHub compare 情報、対象path、受入基準、前回未解決指摘の再判定に必要な最小情報だけを載せなければならない（MUST）。受入基準は依頼書で確認できる形で載せなければならない（MUST）。前回未解決指摘は少なくとも `id`、`severity`、`location`、`problem` の短い要約と、実装担当の対応種別を載せなければならない（MUST）。

#### Scenario: reference-only 依頼書を作る
- **WHEN** 利用者が cloud case で `qa-cli request <name> --reference-only` を実行する
- **THEN** 依頼書は差分本文や回答の自由記述を含まず、受入基準と前回未解決指摘の最小要約を含む

### Requirement: reference-only の未レビュー状態
reference-only mode では、Reviewer が `not_reviewed` を返した場合、その round は未レビューとして扱い、round を消費してはならない（MUST NOT）。このとき `reviewed_paths` は空配列でもよい（MAY）。`status` と `close` は reviewed head と current head を分けて示し、current head が未レビューなら `NOT_REVIEWED` と表示しなければならない（MUST）。

#### Scenario: not_reviewed を受け取る
- **WHEN** reference-only の返答が `review_status: "not_reviewed"` と空の `reviewed_paths` を返す
- **THEN** システムは未レビューとして記録し、pending を保持し、`status` に `NOT_REVIEWED` を表示する
