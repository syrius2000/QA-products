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


def _previous_section(previous: list[dict], responses: dict) -> str:
    if not previous:
        return ''
    lines = ['## 前回の未解決指摘と実装担当の回答', '',
             '実装担当の回答は主張であり、事実かどうかは対象SHAで確かめてください。', '']
    for f in previous:
        answer = responses.get(f['id'], {})
        lines += [f'### {f["id"]} [{f["severity"]}] {f["location"]}', '',
                  f'- 指摘: {f["problem"].strip()}',
                  f'- 実装担当の対応: {answer.get("kind") or "回答なし"}',
                  f'- 説明: {answer.get("explanation") or "なし"}', '']
    return '\n'.join(lines)


def build(*, name: str, round_no: int, mode: str, base: str, head: str, criteria: str,
          previous: list[dict], responses: dict, diff_stat: str = '', diff: str = '',
          known_ids: set[str] | None = None) -> str:
    used = ', '.join(sorted(known_ids)) if known_ids else 'なし'
    if mode == 'local':
        target = (f'- 作業ディレクトリは対象SHAを取り出した一時的なコピーです。\n'
                  f'- 変更は `git diff {base}..{head}` と `git log {base}..{head}` で確認し、必要に応じて周辺のファイルも読んでください。\n'
                  '- ファイルを作成・変更・削除しないでください。commit、push、依存の導入、ネットワーク利用もしないでください。'
                  '副作用のない確認（テストの実行など）は構いません。')
    else:
        target = ('- 下の「差分」が対象です。リポジトリに直接アクセスできる場合は対象SHAのファイルも読んで構いません。\n'
                  '- 差分だけでは判断できない点は、推測で埋めずに problem へ「確認できない」と書いてください。')
    parts = [
        f'# QAレビュー依頼 {name} round {round_no}', '',
        'あなたは独立したReviewerです。実装担当とは別のAIとして変更をレビューし、指摘だけを返してください。'
        'コードの修正は実装担当が行います。', '',
        '## 対象', '', f'- 基準SHA: `{base}`', f'- 対象SHA: `{head}`', target, '',
        '## 受入基準', '', criteria.strip(), '',
    ]
    prev = _previous_section(previous, responses)
    if prev:
        parts += [prev, '']
    parts += [
        '## 返答の形式', '',
        'JSONを ```json のコードブロック1つで返してください。前後に短い説明があっても構いません。', '',
        '```json', json.dumps(REPLY_EXAMPLE, ensure_ascii=False, indent=2), '```', '',
        RULES, f'- これまでに使われた指摘ID: {used}', '',
    ]
    if mode == 'cloud':
        body = diff
        note = ''
        if len(body) > MAX_DIFF_CHARS:
            body = body[:MAX_DIFF_CHARS]
            note = (f'\n（差分が長いため先頭 {MAX_DIFF_CHARS:,} 文字で切っています。'
                    '残りを確認できなかったことを summary に書いてください。）\n')
        fence = '`' * max(3, _longest_backticks(body) + 1)
        parts += ['## 差分', '', '```text', diff_stat.rstrip(), '```', '', fence + 'diff', body.rstrip(), fence, note]
    return '\n'.join(parts).rstrip() + '\n'
