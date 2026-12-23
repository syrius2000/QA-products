# Tasks

1. OpenSpec
   - [x] `qa-loop-core` と `cloud-qa` の spec に reference-only mode の要件、reply 契約、state 遷移、close/status 表示を追記する
2. Runtime
   - [x] `qaloop/cli.py` に `request --reference-only` を追加する
   - [x] `qaloop/case.py` に request mode / reviewed head / pending metadata を保持する処理を追加する
   - [x] `qaloop/prompt.py` に reference-only 依頼書と reply 例を追加する
   - [x] `qaloop/reply.py` に reference-only reply の検証と Gate 判定前の reviewed/not_reviewed 判定を追加する
   - [x] `qaloop/ops.py` に request / ingest / close / status の reference-only 分岐を追加する
3. Tests
   - [x] 既存 cloud/local テストの回帰を維持する
   - [x] reference-only 初回依頼、再依頼、not_reviewed、SHA不一致、HEAD進行、送信用出力の非漏えいを自動テストで追加する
4. Docs / Skill
   - [x] README と `skills/cloud-qa/SKILL.md` に新モード、機密境界、利用例、reply 契約を反映する
   - [x] `python3 scripts/sync_runtime.py` で runtime コピーを同期する
5. Follow-up from cloud QA
   - [x] reference-only 依頼書に受入基準の本文を載せる
   - [x] 前回指摘欄に id / severity / location / problem の要約を載せる
   - [x] spec delta を MODIFIED Requirements に整理し、tasks を更新する
   - [x] `NOT_REVIEWED` の表示を cloud reference-only に限定する
   - [x] `not_reviewed` では `reviewed_paths: []` を許容する
   - [x] 低優先の F-007 / F-008 / F-010 / F-013 は別作業に回した（この change の範囲外）
