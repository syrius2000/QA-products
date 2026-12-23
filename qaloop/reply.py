"""Reviewerの返答（JSON）の取り出し・検証・Gate判定と、人・実装担当向けMarkdownの生成。"""
from __future__ import annotations

import json
import re

SEVERITIES = ('high', 'medium', 'low')
BLOCKING = ('high', 'medium')
STATUSES = ('new', 'resolved', 'unresolved', 'withdrawn')
OPEN = ('new', 'unresolved')
REVIEW_STATUSES = ('reviewed', 'not_reviewed')
ID_RE = re.compile(r'^F-\d{3}$')
SHA40_RE = re.compile(r'^[0-9a-f]{40}$')
RESPONSE_KINDS = ('修正済み', '反論', '見送り')
PLACEHOLDER = '（ここに書く）'


def extract_json(text: str) -> dict:
    """返答全文からレビューJSONを1つ取り出す。コードフェンスや前後の説明文を許容する。"""
    candidates: list[dict] = []
    for block in re.findall(r'```(?:json)?\s*\n(.*?)```', text, flags=re.S):
        try:
            value = json.loads(block)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            candidates.append(value)
    if not candidates:
        decoder = json.JSONDecoder()
        for match in re.finditer(r'\{', text):
            try:
                value, _ = decoder.raw_decode(text[match.start():])
            except json.JSONDecodeError:
                continue
            if isinstance(value, dict):
                candidates.append(value)
    with_findings = [c for c in candidates if 'findings' in c]
    if len(with_findings) > 1:
        raise ValueError('findings を含むJSONが複数あります。1つだけ返してもらってください')
    if with_findings:
        return with_findings[0]
    raise ValueError('返答に findings を含むJSONがありません')


def validate(data: dict, head_sha: str, previous: list[dict], known_ids: set[str], *,
             request_mode: str = 'diff', base_sha: str = '') -> list[str]:
    """契約違反の一覧を返す（空なら適合）。"""
    errors: list[str] = []
    got = str(data.get('head_sha', '')).strip().lower()
    if request_mode == 'reference-only':
        review_status = data.get('review_status')
        if review_status not in REVIEW_STATUSES:
            errors.append(f'review_status は {"/".join(REVIEW_STATUSES)} のいずれかにしてください')
        got_base = str(data.get('base_sha', '')).strip().lower()
        if not SHA40_RE.match(got_base) or got_base != base_sha:
            errors.append(f'base_sha が依頼の基準SHA {base_sha} と一致しません（返答: {got_base or "なし"}）')
        if not SHA40_RE.match(got) or got != head_sha:
            errors.append(f'head_sha が依頼の対象SHA {head_sha} と一致しません（返答: {got or "なし"}）')
        evidence = data.get('access_evidence')
        if not isinstance(evidence, dict):
            errors.append('access_evidence がオブジェクトではありません')
        else:
            compared = evidence.get('compared')
            if not isinstance(compared, bool):
                errors.append('access_evidence.compared は true/false にしてください')
            paths = evidence.get('reviewed_paths')
            if not isinstance(paths, list) or any(not isinstance(p, str) or not p.strip() for p in paths):
                errors.append('access_evidence.reviewed_paths は空文字列を含まない文字列の配列にしてください')
            if review_status == 'reviewed' and (not paths):
                errors.append('review_status が reviewed のとき access_evidence.reviewed_paths は1件以上必要です')
            if review_status == 'reviewed' and compared is not True:
                errors.append('review_status が reviewed のとき access_evidence.compared は true でなければなりません')
            if review_status == 'not_reviewed' and compared is not False:
                errors.append('review_status が not_reviewed のとき access_evidence.compared は false でなければなりません')
    else:
        if len(got) < 7 or not head_sha.startswith(got):
            errors.append(f'head_sha が依頼の対象SHA {head_sha} と一致しません（返答: {got or "なし"}）')
    if not isinstance(data.get('summary'), str) or not data['summary'].strip():
        errors.append('summary（全体所見）がありません')
    findings = data.get('findings')
    if not isinstance(findings, list):
        return errors + ['findings が配列ではありません']
    if request_mode == 'reference-only' and data.get('review_status') == 'not_reviewed':
        if findings:
            errors.append('not_reviewed のとき findings は空配列にしてください')
        return errors
    seen: set[str] = set()
    rejudged: set[str] = set()
    prev_ids = {f['id'] for f in previous}
    for i, f in enumerate(findings):
        where = f'findings[{i}]'
        if not isinstance(f, dict):
            errors.append(f'{where} がオブジェクトではありません')
            continue
        fid = f.get('id')
        if not isinstance(fid, str) or not ID_RE.match(fid):
            errors.append(f'{where}.id は F-001 の形式にしてください（{fid!r}）')
            continue
        if fid in seen:
            errors.append(f'{fid} が重複しています')
        seen.add(fid)
        if f.get('severity') not in SEVERITIES:
            errors.append(f'{fid}.severity は {"/".join(SEVERITIES)} のいずれかにしてください')
        status = f.get('status')
        if status not in STATUSES:
            errors.append(f'{fid}.status は {"/".join(STATUSES)} のいずれかにしてください')
        elif status == 'new' and fid in known_ids:
            errors.append(f'{fid} は既に使われたIDです。新しい指摘には未使用の番号を付けてください')
        elif status != 'new' and fid not in prev_ids:
            errors.append(f'{fid} は前回の未解決指摘ではないので status は new にしてください')
        elif status != 'new':
            rejudged.add(fid)
        for key in ('location', 'problem'):
            if not isinstance(f.get(key), str) or not f[key].strip():
                errors.append(f'{fid}.{key} がありません')
        if status in OPEN and (not isinstance(f.get('fix'), str) or not f['fix'].strip()):
            errors.append(f'{fid}.fix（直し方）がありません')
    for fid in sorted(prev_ids - rejudged):
        errors.append(f'前回の未解決指摘 {fid} が返答にありません（resolved／unresolved／withdrawn で再判定が必要）')
    return errors


def gate(findings: list[dict]) -> dict:
    """決定論的なGate。high／mediumの未解決指摘が1件でもあればFAIL。"""
    open_ids = [f['id'] for f in findings if f['status'] in OPEN]
    blocking = [f['id'] for f in findings if f['status'] in OPEN and f['severity'] in BLOCKING]
    return {'gate': 'FAIL' if blocking else 'PASS', 'open': open_ids, 'blocking': blocking}


def render_review(name: str, round_no: int, head: str, reviewer: str, data: dict, result: dict, stall: bool) -> str:
    lines = [f'# QAレビュー結果 {name} round {round_no}', '',
             f'- Gate: **{result["gate"]}**（要修正 {len(result["blocking"])} 件、未解決 {len(result["open"])} 件）',
             f'- 対象SHA: `{head}`', f'- Reviewer: {reviewer}', '', '## 全体所見', '', data['summary'].strip(), '']
    if stall:
        lines += ['> 要修正の件数が前回から減っていません。同じ指摘で行き詰まっていないか、人に相談してください。', '']
    lines += ['## 指摘', '']
    if not data['findings']:
        lines.append('なし')
    for f in data['findings']:
        mark = '要修正' if f['status'] in OPEN and f['severity'] in BLOCKING else ('提案' if f['status'] in OPEN else '済')
        lines += [f'### {f["id"]} [{f["severity"]}／{f["status"]}／{mark}]', '',
                  f'- 場所: {f["location"]}', f'- 問題: {f["problem"].strip()}']
        if f.get('fix'):
            lines.append(f'- 直し方: {f["fix"].strip()}')
        lines.append('')
    return '\n'.join(lines).rstrip() + '\n'


def response_template(round_no: int, findings: list[dict]) -> str:
    lines = [f'# round {round_no} の指摘への回答', '',
             '各指摘に「対応」（修正済み／反論／見送り）と「説明」を書く。反論・見送りは根拠（path:line、テスト結果）を添える。',
             '次のroundでReviewerにそのまま渡す。', '']
    for f in findings:
        if f['status'] not in OPEN:
            continue
        lines += [f'## {f["id"]}', '', f'<!-- [{f["severity"]}] {f["location"]}: {f["problem"].strip()[:200]} -->',
                  '対応: 修正済み', f'説明: {PLACEHOLDER}', '']
    return '\n'.join(lines).rstrip() + '\n'


def parse_response(text: str) -> dict:
    """回答Markdownを {F-001: {'kind': ..., 'explanation': ...}} に読む。"""
    text = re.sub(r'<!--.*?-->', '', text, flags=re.S)
    answers: dict = {}
    sections = re.split(r'^##\s+(F-\d{3})\s*$', text, flags=re.M)
    for i in range(1, len(sections) - 1, 2):
        fid, body = sections[i], sections[i + 1]
        kind = re.search(r'^対応[:：]\s*(\S+)', body, flags=re.M)
        expl = re.search(r'^説明[:：]\s*(.*)', body, flags=re.M | re.S)
        explanation = expl.group(1).strip() if expl else ''
        if explanation == PLACEHOLDER or explanation.startswith(PLACEHOLDER):
            explanation = ''
        value = kind.group(1) if kind else ''
        answers[fid] = {'kind': value if value in RESPONSE_KINDS else '', 'explanation': explanation}
    return answers


def fix_request(errors: list[str]) -> str:
    """クラウドReviewerへ返答形式の修正を頼む文面。"""
    return ('返答のJSONが形式に合っていませんでした。次の点を直し、JSONだけを ```json のコードブロック1つで返してください。\n'
            + '\n'.join(f'- {e}' for e in errors))
