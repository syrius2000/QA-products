# qa-loop-core Specification

## Purpose

ローカルQAとクラウドQAが共有するcaseの記録、受入基準の固定、Reviewer返答の検証、Gate判定、roundの止め方、人の終了判断の記録を定める。実装は `qaloop/`（正本）で、各Skillの `runtime/qaloop/` は同期した複製である。

## Requirements

### Requirement: caseの開始と前提条件
システムは、`qa-cli start <name> --mode local|cloud` でcaseを開始し、対象リポジトリの `.qa/<name>/state.json`（schema `qaloop-state/1`）に方式、branch、比較の基準SHA、受入基準のSHA-256、round上限を記録しなければならない（MUST）。detached HEAD、`main`／`master` 上、同名caseが既にある場合、受入基準が `--criteria` と `--goal` のどちらにもない場合、基準SHAとHEADが同じで差分がない場合は開始してはならない（MUST NOT）。round上限は既定3、指定時は1〜10でなければならない（MUST）。比較の基準は `--base` がなければ `main`／`master`（なければ `origin/main`／`origin/master`）とのmerge-baseとする（MUST）。

#### Scenario: main上で開始しようとする
- **WHEN** 利用者が `main` をcheckoutした状態で `qa-cli start` を実行する
- **THEN** システムは終了コード2で止まり、topic branchへの切り替えを案内する

#### Scenario: topic branchで開始する
- **WHEN** 利用者がtopic branchで新しいcommitを持ち、`--criteria` か `--goal` を渡して `qa-cli start` を実行する
- **THEN** システムは `.qa/<name>/criteria.md` と `state.json` を作り、次の操作（ローカルは `review`、クラウドは `request`）を表示する

### Requirement: 記録の置き場所
システムは、caseの記録を対象リポジトリの `.qa/<name>/` に置き、`.qa/` を `.git/info/exclude` に自動で追加しなければならない（MUST）。case名は英数字と `._-` の64文字以内でなければならない（MUST）。

#### Scenario: 記録がcommit対象にならない
- **WHEN** caseを開始する
- **THEN** `.git/info/exclude` に `/.qa/` が含まれ、`git status` に `.qa/` が現れない

### Requirement: 受入基準の固定
システムは、開始時に受入基準を `criteria.md` に固定し、そのSHA-256を記録しなければならない（MUST）。次のroundを始める前にSHA-256を照合し、一致しなければroundを始めてはならない（MUST NOT）。

#### Scenario: criteria.mdを書き換えた
- **WHEN** 開始後に `criteria.md` を書き換えてから次のroundを実行する
- **THEN** システムは終了コード2で止まり、新しいcase名での開始を案内する

### Requirement: roundを始める条件
システムは、round 2以降を始める前に、作業ツリーに未commitの変更がないこと、前回のroundからHEADが進んでいること、前回の未解決のhigh／medium指摘すべてに `r<N-1>_response.md` で「対応: 修正済み／反論／見送り」と「説明」が書かれていることを確かめなければならない（MUST）。いずれかが欠ける場合はroundを始めず、不足を具体的に示さなければならない（MUST）。round 1のReviewer向け依頼に、実装担当の自己評価を含めてはならない（MUST NOT）。

#### Scenario: 回答を書かずに次のroundへ進む
- **WHEN** 前回FAILの指摘に対する回答が `r<N-1>_response.md` にないまま次のroundを実行する
- **THEN** システムは終了コード2で止まり、回答が足りない指摘IDを列挙する

#### Scenario: 修正をcommitしていない
- **WHEN** 未commitの変更がある状態で次のroundを実行する
- **THEN** システムは変更のあるpathを示して止まる

### Requirement: Reviewer返答の形式と検証
システムは、Reviewerの返答から `head_sha`、`summary`、`findings` を持つJSONを1つだけ取り出さなければならない（MUST）。各findingは `id`（`F-NNN`）、`severity`（high／medium／low）、`status`（new／resolved／unresolved／withdrawn）、`location`、`problem`、`fix` を持たなければならない（MUST）。`head_sha` がレビュー対象のSHAと一致しない返答、前回の指摘IDの再判定が欠けた返答、既存IDを新規として扱う返答は不適合としなければならない（MUST）。不適合の返答は記録せず、roundを消費してはならない（MUST NOT）。

#### Scenario: 返答の形式が合わない
- **WHEN** Reviewerの返答にJSONがない、または必須項目が欠けている
- **THEN** システムは終了コード3を返し、roundを記録せず、同じround番号でやり直せる

#### Scenario: 前回の指摘を再判定していない
- **WHEN** round 2の返答が、round 1の指摘IDの一部を含まない
- **THEN** システムは返答を不適合として扱う

### Requirement: Gate判定と停滞の注意
システムは、未解決（new／unresolved）のhigh／medium指摘が1件でもあればGateをFAIL、0件ならPASSと判定しなければならない（MUST）。lowは提案としてGateに数えてはならない（MUST NOT）。FAILが続き、要修正の件数が前回のroundより減っていない場合は停滞の注意を記録・表示しなければならない（MUST）。判定結果は `r<N>_review.md` と `r<N>_review.json` に残し、回答の雛形 `r<N>_response.md` を作らなければならない（MUST）。

#### Scenario: lowだけが残る
- **WHEN** 返答の未解決指摘がlowだけである
- **THEN** GateはPASSになる

#### Scenario: 件数が減らない
- **WHEN** 前回FAILで要修正が2件、今回も2件でFAILになる
- **THEN** システムは停滞の注意を出し、人への相談を案内する

### Requirement: 止める条件と終了判断の記録
システムは、Gate PASS、またはround上限に達した時点で新しいroundを始めてはならない（MUST NOT）。ただし cloud の reference-only mode では、Gate PASS 後に HEAD が進んだ場合、current head は未レビューとして扱い、別の round を始めてもよい（MAY）。`qa-cli close <name> --decision "<発言>"` は、人の発言を原文のまま `summary.md` と `state.json` に記録しなければならない（MUST）。local-qa と cloud diff mode の `close` は最後の round の Gate と未解決指摘を最終結果として記録しなければならない（MUST）。空の発言や終了済みのcaseへのcloseは受け付けてはならない（MUST NOT）。`qa-cli status` は状態、各roundの結果、次の操作を表示しなければならない（MUST）。

#### Scenario: round上限に達した
- **WHEN** round数が上限に達した後に次のroundを実行する
- **THEN** システムは止まり、人の終了判断を `close` で記録するよう案内する

#### Scenario: 人の判断を記録する
- **WHEN** 人の発言を `--decision` に渡して `close` を実行する
- **THEN** `summary.md` に発言が原文のまま残り、caseは終了済みになる

#### Scenario: PASS 後に local で再開しようとする
- **WHEN** local-qa の case が Gate PASS になった後で、さらに commit して `review` を実行する
- **THEN** システムは `既にGate PASSです` で止まる

#### Scenario: PASS 後に reference-only cloud で HEAD が進む
- **WHEN** cloud reference-only の case が Gate PASS になった後で、HEAD が進み `request` を実行する
- **THEN** システムは current head を `NOT_REVIEWED` と表示し、新しい round を始められる

### Requirement: CLIの出力と終了コード
システムは、`--json` でJSONを出力し、終了コードを 0（成功）、2（前提の不成立）、3（Reviewerの失敗・返答の不適合）、4（内部エラー）としなければならない（MUST）。`qa-cli doctor` はgitとReviewer CLIの有無・必要なフラグを確認しなければならない（MUST）。実行環境はPython 3.10以上の標準ライブラリだけとする（MUST）。

#### Scenario: Reviewer CLIがない
- **WHEN** 指定したReviewer CLIがPATHにない状態で `doctor --reviewer <tool>` を実行する
- **THEN** システムは使えないことと導入方法を表示し、終了コード2を返す
