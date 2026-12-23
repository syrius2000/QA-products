# Tasks

1. OpenSpec
   - [ ] `qa-loop-core` と `cloud-qa` の spec に reference-only mode の要件、reply 契約、state 遷移、close/status 表示を追記する
2. Runtime
   - [ ] `qaloop/cli.py` に `request --reference-only` を追加する
   - [ ] `qaloop/case.py` に request mode / reviewed head / pending metadata を保持する処理を追加する
   - [ ] `qaloop/prompt.py` に reference-only 依頼書と reply 例を追加する
   - [ ] `qaloop/reply.py` に reference-only reply の検証と Gate 判定前の reviewed/not_reviewed 判定を追加する
   - [ ] `qaloop/ops.py` に request / ingest / close / status の reference-only 分岐を追加する
3. Tests
   - [ ] 既存 cloud/local テストの回帰を維持する
   - [ ] reference-only 初回依頼、再依頼、not_reviewed、SHA不一致、HEAD進行、送信用出力の非漏えいを自動テストで追加する
4. Docs / Skill
   - [ ] README と `skills/cloud-qa/SKILL.md` に新モード、機密境界、利用例、reply 契約を反映する
   - [ ] `python3 scripts/sync_runtime.py` で runtime コピーを同期する
