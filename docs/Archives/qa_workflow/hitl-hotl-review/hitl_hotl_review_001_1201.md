# Human-in/on-the-Loop 見直しのための現状整理と論点

created: 2026-12-01 15:30 (JST)
author: AI Agent (Claude Opus 5.5)

## 1. 目的と範囲

AIエージェントがサブプロセス（別CLI、サブエージェント）を呼び出す運用が一般化した前提で、Quality Loop の各workflowにおける人の関与を見直すための材料をまとめる。

- 対象：`quality-loop/` の5つのSkill（`quality-review`／`quality-response`、`quality-qa`、`blind-qa-cycle`、`spec-review-loop`、`pr-openspec`）と、関連する OpenSpec spec、CLI 実装。
- 方法：`main`（`5132c61`）の読取り調査のみ。テスト実行・動作確認はしていない。
- 本書は設計判断の材料であり、方針の決定ではない。採否は Owner が判断する。
- 根拠の区別：**Observed**＝本調査でファイルを読んで確認した事実、**Derived**＝そこから導いたこと、**Hypothesis**＝未検証の見立て。

用語：

- **HITL（Human-in-the-Loop）**：人の判断がないと先へ進めない関与。
- **HOTL（Human-on-the-Loop）**：AIが進め、人は監視し、必要なときに介入・停止できる関与。
- **自律**：決定論的なCLI判定など、人の関与を前提にしない処理。

## 2. 現状の人の関与点（棚卸し）

| workflow | 人が関わる判断 | 関与の型 | 記録方法 | 機械的な強制 |
| --- | --- | --- | --- | --- |
| 正式case（`quality-review`／`quality-response`） | Quality Intent・baseline・許可範囲の設定（`create-case`） | HITL | `role: owner` の入力 | Role名の照合のみ |
| 同上 | 追加サイクル、最終裁定（`adjudicate`、dry-run → `confirm: true`） | HITL | `role: owner` と `confirm` | Role名と confirm の照合のみ |
| 同上 | Response Plan の承認（`review-plan`） | **AI（Reviewer）** | — | Reviewer Role の照合 |
| `quality-qa` | 公開、修正計画の承認、残余判断、終了、反復停止後の続行 | HITL（各工程） | `--message <実際の発言>`、`--plan-hash` | 発言の有無・plan hash の照合。発言の真正性は検証しない |
| `quality-qa` loop | 承認後の commit・提出・再QA依頼・公開 | HOTL（承認後は自動、停止条件あり） | loop の停止記録 | 同一指摘の反復、3サイクル上限 |
| `blind-qa-cycle` | 各モードの明示起動、Human Understanding Note | HITL（`disable-model-invocation: true`） | `04_human_understanding.md` | AIによるNoteの代筆・採点を禁止（spec） |
| `spec-review-loop` | round の進行 | HOTL（既定）／HITL（`--pause round`） | `status`、逐次ログ、`instruct` の原文記録 | 停滞・上限・HOLD で停止。`instruct` の転記漏れで `commit-round` 拒否 |
| 同上 | 基準の再固定、squash、PASS以外での終了 | HITL | `refreeze --reason`、`finish --confirm`、`--accept-residual` | 発言の真正性は検証しない（proposal に明記） |
| `pr-openspec` | 要求台帳からの除外、commit・push・PR作成 | HITL | 承認者と理由を依頼書に記載 | checker は形式と網羅性のみ |

## 3. 論点

### A. 承認の出所を区別できない

- **Observed**：`create-case` と `adjudicate` の Owner 判定は、入力の `role` 文字列の照合だけで行う（`quality_loop/authorization.py`）。`quality-qa` の `--message` と `spec-review-loop` の `instruct` も、AIが渡した文字列をそのまま記録する。`add-in-agent-review-controls` の proposal は「CLIは発言が人のものであることを検証できない」と明記している。TTY確認や対話入力を求める実装は見当たらない。
- **Derived**：これまでは「人と話しているエージェントがCLIを直接呼ぶ」ことを前提に、Skill の手順（「AIが承認発言を作らない」）で担保していた。サブプロセス化すると、人の発言は親エージェント → 子エージェント → CLI と複数段を経由する。途中での要約・言い換え・捏造を、記録からは区別できない。最終裁定（`accepted-with-risk` など）のように不可逆で重い判断ほど、この弱さの影響が大きい。

### B. 「独立」の定義がサブエージェントに対応していない

- **Observed**：正式caseは「ReviewerとImplementerは同一Invocationで兼務しない」「`verify` は `submit-response` と異なるInvocationで行う」と定める。`spec-review-loop` は別系統のCLI（Codex／Cursor／Claude）で独立性を確保する。`quality-qa` は「担当名の申告だけで独立性を完全に証明したとは言わない」としている。
- **Derived**：同じモデルのサブエージェントやforkは「別Invocation」だが、親の文脈やプロンプトの影響を受け得る。独立性に段階があることを明示しないと、別Invocationであることだけで独立QAとみなされる余地がある。

### C. 判断権限がworkflowごとに分散している

- **Observed**：人を指す語が Owner、Requester、利用者、担当者と workflow ごとに異なる。どの判断が人に限られるかは、各 SKILL.md・spec・CLI に分散して書かれている。
- **Observed（要確認）**：`openspec/specs/spec-driven-qa-reviewer-case-lifecycle/spec.md` には「Reviewer SHALL update case status to a valid terminal outcome ('accepted' …)」という要求がある。一方、`authorization.py` と `FUNCTIONAL_SPEC.md` は Reviewer による最終裁定を禁じている。旧系統の spec が残っているだけの可能性があるが、HITL の要である「誰がcaseを閉じるか」で記述が食い違っている。

### D. HOTL に必要な要素がworkflow間で不揃い

HOTL が成り立つには、少なくとも次の4つが要る。

1. 進行の観測
2. 介入の経路
3. 停止・エスカレーションの条件
4. 事後の監査

- **Observed**：`spec-review-loop` は4つとも備える（`status` と逐次ログ、`instruct` と `--pause`、停滞・上限・HOLD、プロンプトと review の SHA-256 記録）。`quality-qa` の loop は停止条件はあるが、実行中の観測と介入の経路は `spec-review-loop` ほど明示されていない。正式caseは `status` による観測のみ。
- **Derived**：`spec-review-loop` が HOTL の参照実装になり得る。

### E. 重い指摘の計画承認がAI同士で完結する

- **Observed**：正式caseでは、Critical／High の Finding に Plan Before Fix を課すが、Plan の承認（`review-plan`）は Reviewer（AI）が行う。Owner が関わるのは開始時と最終裁定だけである。
- **Derived**：比例性ゲート（Critical／High／Medium／Low）は既にある。これを人の関与の強さにも使えば、例えば「Critical の plan-accepted は Owner に通知する（HOTL）、または Owner の同意を要する（HITL）」と段階づけられる。

### F. 人の判断の質（承認疲れ・自動化バイアス）

- **Observed**：`quality-qa` は工程ごとに人の発言を求める。`blind-qa-cycle` だけが、人が自分の言葉で書く Human Understanding Note を持つ。
- **Hypothesis**：承認の回数が多いほど、人は AI の要約を読んで承認するだけになりやすい。HITL を減らして HOTL に移すなら、残った HITL の判断では、人が中身を理解していることを確かめる仕組みの比重が上がる。

## 4. 改善の方向（案）

いずれも案であり、採否と優先度は Owner が決める。

1. **判断権限マトリクスを1枚にまとめる。** 判断の種類ごとに「HITL必須／HOTL可／自律」を、可逆性とリスクの大きさで決める。たたき台は次のとおり。
   - **HITL必須**：不可逆な操作、または外部に影響する操作（リスク受容、最終裁定、main へのmerge、配備、履歴改変、受入基準の変更）
   - **HOTL可**：許可された範囲内で可逆な操作（round の進行、許可済み計画に基づく修正と再QA）
   - **自律**：決定論的な検査（構造検証、hash照合、check の実行）
2. **承認の経路を記録する。** 承認の記録に、経路（例：人が直接実行／エージェントが中継／GitHub PR review）と中継の段数を残す。HITL必須の判断だけは、エージェントを経由しない経路でしか受理しないモードを設ける。経路の候補（人が手元で実行するコマンド、GitHub の PR approval、署名付きcommit）には、それぞれ手間と偽装耐性のトレードオフがあるので、比較してから選ぶ。
3. **独立性のレベルを明示する。** 例：L0 同一文脈、L1 同一モデルの別文脈（サブエージェント）、L2 別系統モデル、L3 人。workflow ごとに必要な最低レベルを定め、Evidence に実際のレベルを記録する。
4. **HOTL の共通要件を定める。** 観測・介入・停止・監査の4要素を、`spec-review-loop` を参照実装として共通契約にし、`quality-qa` の loop と正式caseに広げる。
5. **重さに応じたエスカレーション。** 比例性ゲートを人の関与にも使い、Critical の計画承認を Owner に通知するか、同意を要するかを選べるようにする。
6. **人の理解を確かめる。** 最終裁定やリスク受容の際に、人が自分の言葉で理由を書く（Human Understanding Note の汎用化）。AI は代筆しない。

## 5. Owner に決めてもらいたいこと

1. 見直しの範囲：5つの workflow すべてか、まず正式case と `quality-qa` に絞るか。
2. 承認経路の検証をどこまで求めるか：記録だけにとどめるか、HITL必須の判断で直接経路を必須にするか。
3. 正式case（`case.json` 正本）の位置づけ：今後も主軸にするか、`quality-qa`／`spec-review-loop` 系へ寄せるか。
4. 論点Cの spec の食い違い：旧spec の整理として扱うか、別 change で直すか。

決まり次第、OpenSpec change（proposal・design・tasks）に落とす。

## 6. 未確認事項

- テストは実行していない。CLI の挙動は、コードと文書を読んだ範囲での理解である。
- `memo.md`（2026-10-05）は現在の作業状態と一致していない可能性がある（現 branch は `main`、記載は `codex/unify-qa-skill-workflow`）。

## 7. 付記：正本と配布版が両方向にずれている

- **Observed**：`quality-review` と `quality-response` の `VERSION` は、QA-products の `main` と Productivity-Skill（`ac1fb6d`）でどちらも 1.5.0／1.4.0 だが、中身が異なる。
  - Productivity-Skill にだけある：`runtime/quality_loop/prepare.py`、`guidance.py`（2026-09-13、Productivity-Skill に直接コミットされた「AI-assisted quality loop case preparation」。`prepare-case` の手順は SKILL.md にも記載）
  - QA-products にだけある：`runtime/quality_loop/status_display.py`（2026-10-11 の QA状況表示の変更）
  - `SKILL.md`、`cli.py`、`CHANGELOG.md`、`evals.json` なども相違
- **Derived**：「QA-products が正本、確定版を Productivity-Skill へコピー」という流れから外れた変更が配布版側にある。同期スクリプトは宛先にだけあるファイルを保護して停止する設計なので、このままでは同期できない。また、同じ VERSION で中身が違うため、版番号から内容を特定できない。
- **Owner に決めてもらいたいこと（5番目）**：`prepare-case`（9/13）を QA-products へ取り込むか、配布版から外すか。どちらにしても、取り込み後に VERSION を上げて同期する。
