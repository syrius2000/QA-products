## MODIFIED Requirements

### Requirement: 止める条件と終了判断の記録
システムは、Gate PASS、またはround上限に達した時点で新しいroundを始めてはならない（MUST NOT）。ただし cloud の reference-only mode では、Gate PASS 後に HEAD が進んだ場合、current head は未レビューとして扱い、別の round を始められなければならない（MAY）。`qa-cli close <name> --decision "<発言>"` は、人の発言を原文のまま `summary.md` と `state.json` に記録しなければならない（MUST）。local-qa と cloud diff mode の `close` は最後の round の Gate と未解決指摘を最終結果として記録しなければならない（MUST）。空の発言や終了済みのcaseへのcloseは受け付けてはならない（MUST NOT）。`qa-cli status` は状態、各roundの結果、次の操作を表示しなければならない（MUST）。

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
