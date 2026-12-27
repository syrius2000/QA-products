"""Reviewerへの依頼文。ローカル（サブプロセス）とクラウド（Webに貼る）で共通の本文を使う。

round 1 には実装担当の自己評価や会話履歴を入れない。round 2 以降は前回の未解決指摘と、
それに対する実装担当の回答（修正済み／反論／見送り）だけを渡す。
"""
from __future__ import annotations

import json

MAX_DIFF_CHARS = 200_000

REPLY_EXAMPLE = {
    'head_sha': '<対象SHAをそのまま>',
    'summary': '全体の所見を日本語で2〜5文',
    'findings': [
        {'id': 'F-001', 'severity': 'high', 'status': 'new', 'location': 'src/example.py:42',
         'problem': '何が起きるか（根拠つき）', 'fix': 'どう直すか'},
    ],
}

REFERENCE_REPLY_EXAMPLE = {
    'review_status': 'reviewed',
    'base_sha': '<基準SHAをそのまま>',
    'head_sha': '<対象SHAをそのまま>',
    'access_evidence': {'compared': True, 'reviewed_paths': ['docs/example.md']},
    'summary': '比較と確認の結果を日本語で2〜5文',
    'findings': [
        {'id': 'F-001', 'severity': 'high', 'status': 'new', 'location': 'src/example.py:42',
         'problem': '何が起きるか（根拠つき）', 'fix': 'どう直すか'},
    ],
}

RULES = """\
- severity: high＝受入基準の未達・不具合・データ破損など直さないと出せないもの／medium＝直すべき不具合やテスト不足／low＝改善提案（必須ではない）。
- status: 新しい指摘は new。前回の未解決指摘は全IDを同じIDで含め、resolved（解消）／unresolved（未解消）／withdrawn（反論が妥当なので撤回）のいずれかにする。
- 新しい指摘のIDは、これまでに使われていない F-NNN にする。
- location は path:line で示す。確認できないことは推測で埋めず、problem にそう書く。
- 受入基準と関係のない好みの改善は low にする。指摘がなければ findings は空配列にする。
- head_sha は「対象SHA」の値をそのまま返す。"""


def _longest_backticks(text: str) -> int:
    longest = run = 0
    for ch in text:
        run = run + 1 if ch == '`' else 0
        longest = max(longest, run)
    return longest


def _previous_section(previous: list[dict], responses: dict, *, reference_only: bool = False) -> str:
    if not previous:
        return ''
    lines = ['## 前回の未解決指摘と実装担当の回答', '']
    if reference_only:
        lines += ['前回の自由記述本文は載せません。各IDの再判定と、最小限の要約だけを確認してください。', '']
        for f in previous:
            answer = responses.get(f['id'], {})
            summary = f['problem'].strip().replace('\n', ' ')[:120]
            lines += [f'- {f["id"]} [{f["severity"]}] {f["location"]}: {summary} / 実装担当の対応 = {answer.get("kind") or "回答なし"}']
        lines.append('')
        return '\n'.join(lines)
    lines += ['実装担当の回答は主張であり、事実かどうかは対象SHAで確かめてください。', '']
    for f in previous:
        answer = responses.get(f['id'], {})
        lines += [f'### {f["id"]} [{f["severity"]}] {f["location"]}', '',
                  f'- 指摘: {f["problem"].strip()}',
                  f'- 実装担当の対応: {answer.get("kind") or "回答なし"}',
                  f'- 説明: {answer.get("explanation") or "なし"}', '']
    return '\n'.join(lines)


def build(*, name: str, round_no: int, mode: str, base: str, head: str, criteria: str,
          previous: list[dict], responses: dict, diff_stat: str = '', diff: str = '',
          known_ids: set[str] | None = None, request_mode: str = 'diff',
          repo: str = '', branch: str = '', compare_url: str = '', paths: list[str] | None = None,
          reviewer: str = '') -> str:
    used = ', '.join(sorted(known_ids)) if known_ids else 'なし'
    if mode == 'local':
        # Grok CLI（cursor）は headless でコマンド許可を求められず中止されるため、読むだけのコマンドに限る
        check_note = (
            'コマンドは git diff、git log、git show、rg、cat など読むだけのものに限ってください。'
            'テストやスクリプトは実行しないでください（許可を求められず、レビュー全体が中止されます）。'
            if reviewer == 'cursor'
            else '副作用のない確認（テストの実行など）は構いません。'
        )
        target = (f'- 作業ディレクトリは対象SHAを取り出した一時的なコピーです。\n'
                  f'- 変更は `git diff {base}..{head}` と `git log {base}..{head}` で確認し、必要に応じて周辺のファイルも読んでください。\n'
                  '- ファイルを作成・変更・削除しないでください。commit、push、依存の導入、ネットワーク利用もしないでください。'
                  f'{check_note}')
    elif request_mode == 'reference-only':
        path_lines = '\n'.join(f'  - `{p}`' for p in (paths or [])) or '  - （指定なし。比較範囲全体を確認してください）'
        target = ('- 下記の GitHub compare と対象SHAのファイルを、許可された接続先から直接参照してレビューしてください。\n'
                  '- 差分本文や原稿抜粋はこの依頼には含めません。閲覧できなければ推測せず、`review_status: "not_reviewed"` で返してください。\n'
                  '- compare URL は base が head の祖先である前提で、`git diff base..head` と同じ範囲です。\n'
                  f'- リポジトリ: `{repo}`\n'
                  f'- ブランチ（補助情報）: `{branch}`\n'
                  f'- Compare URL: {compare_url}\n'
                  '- 対象path（必要なら重点確認）:\n'
                  f'{path_lines}')
    else:
        target = ('- 下の「差分」が対象です。リポジトリに直接アクセスできる場合は対象SHAのファイルも読んで構いません。\n'
                  '- 差分だけでは判断できない点は、推測で埋めずに problem へ「確認できない」と書いてください。')
    criteria_section = ['## 受入基準', '', criteria.strip(), '']
    parts = [
        f'# QAレビュー依頼 {name} round {round_no}', '',
        'あなたは独立したReviewerです。実装担当とは別のAIとして変更をレビューし、指摘だけを返してください。'
        'コードの修正は実装担当が行います。', '',
        '## 対象', '', f'- 基準SHA: `{base}`', f'- 対象SHA: `{head}`', target, '',
        *criteria_section,
    ]
    prev = _previous_section(previous, responses, reference_only=(request_mode == 'reference-only'))
    if prev:
        parts += [prev, '']
    reply_example = REPLY_EXAMPLE
    rules = RULES
    if request_mode == 'reference-only':
        reply_example = REFERENCE_REPLY_EXAMPLE
        rules = RULES + ('\n- review_status: reviewed（実際に base/head を比較して確認した）または not_reviewed（閲覧不能・確認不能）にしてください。'
                         '\n- reference-only では base_sha と head_sha に依頼の40桁SHAをそのまま返してください。短縮しないでください。'
                         '\n- access_evidence.compared は実際に比較できたら true、できなければ false にしてください。'
                         '\n- reviewed のとき access_evidence.reviewed_paths は1件以上必要です。not_reviewed のときは空配列でも構いません。'
                         '\n- not_reviewed のときは findings を空配列にし、summary に確認できなかった理由を書いてください。')
    parts += [
        '## 返答の形式', '',
        'JSONを ```json のコードブロック1つで返してください。前後に短い説明があっても構いません。', '',
        '```json', json.dumps(reply_example, ensure_ascii=False, indent=2), '```', '',
        rules, f'- これまでに使われた指摘ID: {used}', '',
    ]
    if mode == 'cloud' and request_mode == 'diff':
        body = diff
        note = ''
        if len(body) > MAX_DIFF_CHARS:
            body = body[:MAX_DIFF_CHARS]
            note = (f'\n（差分が長いため先頭 {MAX_DIFF_CHARS:,} 文字で切っています。'
                    '残りを確認できなかったことを summary に書いてください。）\n')
        fence = '`' * max(3, _longest_backticks(body) + 1)
        parts += ['## 差分', '', '```text', diff_stat.rstrip(), '```', '', fence + 'diff', body.rstrip(), fence, note]
    return '\n'.join(parts).rstrip() + '\n'
