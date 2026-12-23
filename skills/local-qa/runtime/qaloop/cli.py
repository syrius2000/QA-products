"""qa-cli: ローカルQA・クラウドQAの共通CLI。人向け表示は日本語、--json でJSON。

終了コード: 0 成功、2 前提・契約の不成立、3 Reviewerの失敗・返答の不適合、4 内部エラー。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import VERSION, ops, reviewers
from .case import EXIT_INTERNAL, EXIT_OK, EXIT_REVIEW, Case, QAError


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog='qa-cli', description='ローカルQA（Reviewer CLIをサブプロセスで呼ぶ）とクラウドQA（Webに依頼書を貼る）')
    p.add_argument('--root', type=Path, default=Path.cwd(), help='対象リポジトリ（既定: 現在の作業DIR）')
    p.add_argument('--json', action='store_true', help='JSONで出力する')
    p.add_argument('--version', action='version', version=f'qaloop {VERSION}')
    sub = p.add_subparsers(dest='op', required=True)

    s = sub.add_parser('start', help='caseを開始し、受入基準と比較の基準SHAを固定する')
    s.add_argument('name')
    s.add_argument('--mode', choices=('local', 'cloud'), required=True)
    s.add_argument('--criteria', help='受入基準のファイル（例: openspec/changes/<id>/tasks.md、仕様書）')
    s.add_argument('--goal', help='受入基準を短い文で渡す（--criteriaと併用可）')
    s.add_argument('--base', help='比較の基準（既定: main／masterとのmerge-base）')
    s.add_argument('--max-rounds', type=int, help='最大round数（既定3）')
    s.add_argument('--reviewer', choices=sorted(reviewers.ADAPTERS), help='ローカルQAの既定Reviewer（既定codex）')
    s.add_argument('--model')
    s.add_argument('--effort')
    s.add_argument('--timeout', type=int, help='Reviewerのtimeout秒（既定1200）')

    r = sub.add_parser('review', help='[ローカル] Reviewer CLIを読取り専用で起動し、結果をroundとして記録する')
    r.add_argument('name')
    r.add_argument('--reviewer', choices=sorted(reviewers.ADAPTERS))
    r.add_argument('--model')
    r.add_argument('--effort')
    r.add_argument('--timeout', type=int)

    q = sub.add_parser('request', help='[クラウド] Webに貼る依頼書を作る')
    q.add_argument('name')
    q.add_argument('--paths', nargs='+', help='対象pathを限定する')
    q.add_argument('--reference-only', action='store_true', help='差分本文を載せず、GitHub上のbase/head SHA参照だけで依頼書を作る')

    i = sub.add_parser('ingest', help='[クラウド] 返答（JSONを含む全文）を取り込む')
    i.add_argument('name')
    i.add_argument('source', help='返答を保存したファイル。標準入力なら -')
    i.add_argument('--reviewer-label', help='記録するReviewer名（既定: クラウド（ChatGPT））')

    sub.add_parser('status', help='状態と次の操作を表示する').add_argument('name')

    c = sub.add_parser('close', help='人の終了判断を原文のまま記録する')
    c.add_argument('name')
    c.add_argument('--decision', required=True, help='人の発言の原文')

    d = sub.add_parser('doctor', help='git と Reviewer CLI の有無・必要フラグを確認する')
    d.add_argument('--reviewer', choices=sorted(reviewers.ADAPTERS))
    return p


def execute(a) -> tuple[dict, int]:
    if a.op == 'doctor':
        result = ops.doctor(a.reviewer)
        return result, (EXIT_OK if result['ok'] else 2)
    case = Case(a.root, a.name)
    if a.op == 'start':
        return ops.start(case, a.mode, a.criteria, a.goal, a.base, a.max_rounds, a.reviewer, a.model, a.effort, a.timeout), EXIT_OK
    if a.op == 'review':
        result = ops.review(case, a.reviewer, a.model, a.effort, a.timeout)
        return result, (EXIT_REVIEW if result['status'] == 'invalid' else EXIT_OK)
    if a.op == 'request':
        return ops.request(case, a.paths, a.reference_only), EXIT_OK
    if a.op == 'ingest':
        result = ops.ingest(case, a.source, a.reviewer_label)
        return result, (EXIT_REVIEW if result['status'] == 'invalid' else EXIT_OK)
    if a.op == 'status':
        return ops.status(case), EXIT_OK
    if a.op == 'close':
        return ops.close(case, a.decision), EXIT_OK
    raise QAError('未定義の操作です', exit_code=EXIT_INTERNAL)


def render(op: str, r: dict) -> str:
    if r.get('status') == 'error' and 'message' in r:
        out = [f'エラー: {r["message"]}']
        if r.get('action'):
            out.append(f'次の操作: {r["action"]}')
        return '\n'.join(out)
    out: list[str] = []
    if op == 'doctor':
        out.append(f'git: {"OK" if r["git"] else "見つかりません"}')
        for name, p in r['reviewers'].items():
            mark = 'OK' if p['ok'] else f'NG（{p.get("problem")}。導入: {p["install"]}）'
            out.append(f'{name}（{p["binary"]}）: {mark}' + (f' {p["version"]}' if p.get('version') else ''))
        return '\n'.join(out)
    if r.get('message'):
        out.append(r['message'])
    if r.get('status') == 'invalid':
        out.append(f'round {r["round"]} の返答は形式に合わないため記録していません（roundは消費しません）:')
        out += [f'  - {e}' for e in r['errors']]
        if op == 'ingest':
            out += ['', 'Reviewerへ送る修正依頼:', r['fix_request']]
    elif op in ('review', 'ingest') and r.get('status') == 'not_reviewed':
        out.append(f'round {r["round"]} は未レビューとして扱いました: {r["reply"]}')
    elif op in ('review', 'ingest'):
        out.append(f'round {r["round"]}: Gate {r["gate"]}（要修正 {len(r["blocking"])} 件: {", ".join(r["blocking"]) or "なし"}'
                   f'、未解決 {len(r["open"])} 件）')
        out.append(f'結果: {r["review"]}')
        if r.get('response'):
            out.append(f'回答欄: {r["response"]}')
    elif op == 'request':
        out.append(f'round {r["round"]} の依頼書: {r["request"]}（{r["chars"]:,} 文字）')
        if r['truncated']:
            out.append('差分が長いため一部を省略しました。--paths で対象を絞れます')
    elif op == 'start':
        out.append(f'基準SHA: {r["base_sha"]}  受入基準: {r["criteria"]}')
    elif op == 'status':
        out.append(f'case {r["name"]}（{"ローカル" if r["mode"] == "local" else "クラウド"}、最大 {r["max_rounds"]} round）')
        for x in r['rounds']:
            out.append(f'  round {x["round"]} {x["head_sha"][:10]} {x["gate"]} 要修正 {len(x["blocking"])} 未解決 {len(x["open"])}（{x["reviewer"]}）')
        if r.get('running'):
            run = r['running']
            out.append(f'Reviewer実行中: {run["tool"]} pid {run["pid"]}（{"稼働中" if run["alive"] else "停止"}、開始 {run["started_at"]}）')
            out += ['  ' + line for line in run['log_tail']]
        if r.get('current_head_sha'):
            out.append(f'現在HEAD: {r["current_head_sha"][:10]} / レビュー済み最新SHA: {(r.get("reviewed_head_sha") or "なし")[:10] if r.get("reviewed_head_sha") else "なし"}')
            out.append(f'現在のレビュー状態: {r["current_review_status"]}')
        if r.get('last_invalid') and not r.get('closed'):
            last = r['last_invalid']
            if last.get('kind') == 'not_reviewed':
                out.append(f'直近の未レビュー: round {last["round"]} {last.get("summary", "理由なし")[:300]}')
                if last.get('reply'):
                    out.append(f'  返答原文: {last["reply"]}')
            elif last.get('errors'):
                out.append(f'直近の不適合: round {last["round"]} {"; ".join(last["errors"])[:300]}')
        if r.get('closed'):
            out.append(f'終了: {r["closed"]["at"]} 最終Gate {r["closed"]["final_gate"]}')
    elif op == 'close':
        out.append(f'記録: {r["summary"]}')
    if r.get('warning'):
        out.append(f'注意: {r["warning"]}')
    if r.get('next'):
        out.append(f'次の操作: {r["next"]}')
    return '\n'.join(out)


def main(argv: list[str] | None = None) -> int:
    a = parser().parse_args(argv)
    try:
        result, code = execute(a)
    except QAError as exc:
        result, code = exc.as_result(), exc.exit_code
    except Exception as exc:  # noqa: BLE001 - 想定外は理由を残して内部エラーにする
        result, code = {'status': 'error', 'message': f'内部エラー: {type(exc).__name__}: {exc}'}, EXIT_INTERNAL
    print(json.dumps(result, ensure_ascii=False, indent=2) if a.json else render(a.op, result))
    return code


if __name__ == '__main__':
    sys.exit(main())
