"""操作の本体。ローカルQA: review。クラウドQA: request → ingest。共通: start・status・close・doctor。"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

from . import prompt as prompt_mod
from . import reply, reviewers
from .case import (
    EXIT_REVIEW,
    Case,
    QAError,
    compare_url,
    git,
    github_repo,
    has_remote_commit,
    head_sha,
    is_ancestor,
    now,
    write_text,
)


# ---------- 共通 ----------

def start(case: Case, mode: str, criteria: str | None, goal: str | None, base: str | None, max_rounds: int | None,
          reviewer: str | None = None, model: str | None = None, effort: str | None = None,
          timeout: int | None = None) -> dict:
    defaults = {}
    if mode == 'local':
        reviewers.get(reviewer or reviewers.DEFAULT_REVIEWER)
        defaults = {'tool': reviewer or reviewers.DEFAULT_REVIEWER, 'model': model, 'effort': effort,
                    'timeout': timeout or reviewers.DEFAULT_TIMEOUT}
    state = case.start(mode, criteria, goal, base, max_rounds, defaults)
    nxt = (f'review {case.name} を実行する（Reviewer: {defaults["tool"]}）' if mode == 'local'
           else f'request {case.name} で依頼書を作る')
    return {'status': 'ok', 'message': f'case {case.name} を開始しました（{mode}、最大 {state["max_rounds"]} round）',
            'base_sha': state['base_sha'], 'criteria': case.rel('criteria.md'), 'next': nxt}


def _record(case: Case, state: dict, round_no: int, head: str, raw: str, reviewer_label: str,
            prompt_file: str) -> dict:
    """返答を検証してroundとして記録する。不適合ならroundを消費せず理由を返す。"""
    previous = case.previous_findings(state)
    known = case.known_ids(state)
    pending = state.get('pending') or {}
    write_text(case.path(f'r{round_no}_reply.txt'), raw)
    try:
        data = reply.extract_json(raw)
        errors = reply.validate(data, head, previous, known,
                                request_mode=pending.get('request_mode', state.get('request_mode') or 'diff'),
                                base_sha=pending.get('base_sha', state.get('base_sha', '')))
    except ValueError as exc:
        data, errors = None, [str(exc)]
    if errors:
        state['attempts'].append({'round': round_no, 'at': now(), 'reviewer': reviewer_label, 'kind': 'invalid', 'errors': errors})
        case.save(state)
        return {'status': 'invalid', 'round': round_no, 'errors': errors, 'reply': case.rel(f'r{round_no}_reply.txt'),
                'fix_request': reply.fix_request(errors)}
    request_mode = pending.get('request_mode', state.get('request_mode') or 'diff')
    if request_mode == 'reference-only' and data.get('review_status') == 'not_reviewed':
        state['attempts'].append({'round': round_no, 'at': now(), 'reviewer': reviewer_label,
                                  'kind': 'not_reviewed', 'review_status': 'not_reviewed', 'summary': data['summary'],
                                  'reply': case.rel(f'r{round_no}_reply.txt')})
        case.save(state)
        return {'status': 'not_reviewed', 'round': round_no, 'reply': case.rel(f'r{round_no}_reply.txt'),
                'message': 'Reviewer は対象を確認できず、この round は未レビューとして扱いました',
                'next': 'アクセス条件を確認し、同じ依頼書に対する返答をもう一度 ingest してください'}
    findings = [{k: f.get(k, '') for k in ('id', 'severity', 'status', 'location', 'problem', 'fix')} for f in data['findings']]
    clean = {'head_sha': head, 'summary': data['summary'], 'findings': findings}
    if request_mode == 'reference-only':
        clean.update({'review_status': data['review_status'], 'base_sha': data['base_sha'],
                      'access_evidence': data['access_evidence']})
    result = reply.gate(findings)
    rounds = state['rounds']
    stall = bool(rounds) and result['gate'] == 'FAIL' and len(result['blocking']) >= len(rounds[-1]['blocking'])
    write_text(case.path(f'r{round_no}_review.json'), json.dumps(clean, ensure_ascii=False, indent=2) + '\n')
    write_text(case.path(f'r{round_no}_review.md'),
               reply.render_review(case.name, round_no, head, reviewer_label, clean, result, stall))
    if result['open']:
        write_text(case.path(f'r{round_no}_response.md'), reply.response_template(round_no, findings))
    rounds.append({'round': round_no, 'head_sha': head, 'gate': result['gate'], 'open': result['open'],
                   'blocking': result['blocking'], 'reviewer': reviewer_label, 'prompt': prompt_file,
                   'stall': stall, 'at': now()})
    state['pending'] = None
    state['reviewed_head_sha'] = head
    case.save(state)
    return {'status': 'ok', 'round': round_no, **result, 'stall': stall,
            'review': case.rel(f'r{round_no}_review.md'),
            'response': case.rel(f'r{round_no}_response.md') if result['open'] else None,
            'next': _next_action(case, state)}


def _next_action(case: Case, state: dict) -> str:
    if state.get('closed'):
        return '終了済み'
    rounds = state['rounds']
    word = 'review' if state['mode'] == 'local' else 'request'
    if state.get('pending'):
        return f'依頼書 {state["pending"]["request"]} をReviewerに渡し、返答を ingest {case.name} <ファイル> で取り込む'
    if not rounds:
        return f'{word} {case.name}'
    last = rounds[-1]
    close = f'close {case.name} --decision "<人の発言の原文>"'
    if last['gate'] == 'PASS':
        low = f'（low の提案 {len(last["open"])} 件は任意）' if last['open'] else ''
        return f'Gate PASS{low}。結果を人に見せ、人の終了判断を {close} で記録する'
    if len(rounds) >= state['max_rounds']:
        return f'round上限に達した。r{last["round"]}_review.md を人に見せ、人の終了判断を {close} で記録する'
    tail = '要修正の件数が減っていない。続ける前に人へ相談してよい。' if last.get('stall') else ''
    return (f'{tail}r{last["round"]}_review.md の指摘を直してcommitし、r{last["round"]}_response.md に各指摘への対応を書いてから '
            f'{word} {case.name}')


def status(case: Case) -> dict:
    state = case.load()
    running = None
    run_file = case.path('running.json')
    if run_file.exists():
        info = json.loads(run_file.read_text(encoding='utf-8'))
        alive = _alive(info.get('pid'))
        log = case.path(info['log'])
        tail = log.read_text(encoding='utf-8', errors='replace').splitlines()[-15:] if log.exists() else []
        running = {**info, 'alive': alive, 'log_tail': tail}
    current = head_sha(case.root)
    reviewed = case.reviewed_head(state)
    return {'status': 'ok', 'name': case.name, 'mode': state['mode'], 'base_sha': state['base_sha'],
            'max_rounds': state['max_rounds'], 'rounds': state['rounds'], 'pending': state.get('pending'),
            'request_mode': state.get('request_mode') or 'diff', 'reviewed_head_sha': reviewed,
            'current_head_sha': current, 'current_review_status': case.current_review_status(state),
            'last_invalid': state['attempts'][-1] if state['attempts'] else None,
            'closed': state.get('closed'), 'running': running, 'next': _next_action(case, state)}


def close(case: Case, decision: str) -> dict:
    """人の終了判断を原文のまま記録し、summary.md を書く。これが人の関与する唯一の工程。"""
    state = case.load()
    if state.get('closed'):
        raise QAError('既に終了しています')
    if not decision or not decision.strip():
        raise QAError('終了判断が空です', '人の発言を原文のまま --decision に渡してください')
    last = state['rounds'][-1] if state['rounds'] else None
    current = head_sha(case.root)
    reviewed = case.reviewed_head(state)
    if state.get('mode') == 'cloud' and state.get('request_mode') == 'reference-only':
        final_gate = case.current_review_status(state)
        open_ids = last['open'] if last else []
    else:
        final_gate = last['gate'] if last else 'NONE'
        open_ids = last['open'] if last else []
    state['closed'] = {'decision': decision, 'at': now(), 'final_gate': final_gate,
                       'open': open_ids, 'head_sha': current, 'reviewed_head_sha': reviewed,
                       'current_review_status': case.current_review_status(state)}
    case.save(state)
    lines = [f'# QA結果 {case.name}', '', f'- 方式: {"ローカルQA" if state["mode"] == "local" else "クラウドQA"}',
             f'- 基準SHA: `{state["base_sha"]}`', f'- レビュー済み最新SHA: `{state["closed"].get("reviewed_head_sha") or "なし"}`',
             f'- 終了時HEAD: `{state["closed"]["head_sha"]}`',
             f'- 終了時の現在レビュー状態: {state["closed"]["current_review_status"]}',
             f'- 最終Gate: {state["closed"]["final_gate"]}',
             f'- レビュー済みSHA時点の未解決指摘: {", ".join(state["closed"]["open"]) or "なし"}',
             f'- 終了日時: {state["closed"]["at"]}', '', '## 人の終了判断（原文）', '', decision.strip(), '',
             '## round', '', '| round | 対象SHA | Reviewer | Gate | 要修正 | 未解決 |', '|---|---|---|---|---|---|']
    for r in state['rounds']:
        lines.append(f'| {r["round"]} | `{r["head_sha"][:10]}` | {r["reviewer"]} | {r["gate"]} | '
                     f'{", ".join(r["blocking"]) or "-"} | {", ".join(r["open"]) or "-"} |')
    write_text(case.path('summary.md'), '\n'.join(lines) + '\n')
    return {'status': 'ok', 'message': f'case {case.name} を終了しました（最終Gate {state["closed"]["final_gate"]}）',
            'summary': case.rel('summary.md')}


def doctor(selected: str | None) -> dict:
    probes = {name: reviewers.probe(name) for name in reviewers.ADAPTERS}
    git_ok = bool(shutil.which('git'))
    ok = git_ok and (probes[selected]['ok'] if selected else True)
    return {'status': 'ok' if ok else 'error', 'git': git_ok, 'reviewers': probes, 'selected': selected, 'ok': ok}


# ---------- ローカルQA ----------

def review(case: Case, tool: str | None, model: str | None, effort: str | None, timeout: int | None) -> dict:
    state = case.load()
    if state['mode'] != 'local':
        raise QAError('このcaseはクラウドQAです', f'request {case.name} を使ってください')
    if case.path('running.json').exists():
        info = json.loads(case.path('running.json').read_text(encoding='utf-8'))
        if _alive(info.get('pid')):
            raise QAError('Reviewerが実行中です', f'status {case.name} で進行を確認してください')
        case.path('running.json').unlink()
    n = case.next_round(state)
    defaults = state.get('reviewer') or {}
    case_tool = defaults.get('tool') or reviewers.DEFAULT_REVIEWER
    tool = tool or case_tool
    # 別のReviewerに替えたときは、caseの既定（別CLIのモデル名）を渡さない
    case_model, case_effort = (defaults.get('model'), defaults.get('effort')) if tool == case_tool else (None, None)
    default_model, default_effort = reviewers.DEFAULT_MODELS.get(tool, (None, None))
    requested_model = model or case_model
    requested_effort = effort or case_effort
    if tool == 'agy' and requested_effort and not requested_model:
        # agy はモデル名と --effort の食い違いを拒否するため、モデル未指定で effort だけ指定されたらモデル名へ畳み込む
        model = f'gemini-4-neon-{requested_effort}'
        effort = None
    else:
        model = requested_model or default_model
        effort = requested_effort or default_effort
    timeout = timeout or defaults.get('timeout') or reviewers.DEFAULT_TIMEOUT
    info = reviewers.probe(tool)
    if not info['ok']:
        raise QAError(f'Reviewer {tool} を使えません: {info.get("problem")}', f'導入方法: {info["install"]}。または --reviewer で別のCLIを選んでください')
    head = head_sha(case.root)
    text = prompt_mod.build(name=case.name, round_no=n, mode='local', base=state['base_sha'], head=head,
                            criteria=case.criteria(), previous=case.previous_findings(state),
                            responses=case.responses(state), known_ids=case.known_ids(state), reviewer=tool)
    prompt_file = f'r{n}_prompt.md'
    write_text(case.path(prompt_file), text)
    log_name = f'r{n}_reviewer.log'
    label = f'{tool} {info.get("version") or ""}'.strip()
    tmp = Path(tempfile.mkdtemp(prefix='qaloop-wt-'))
    worktree = tmp / 'tree'
    git(case.root, 'worktree', 'add', '--detach', str(worktree), head)
    try:
        def on_start(pid: int) -> None:
            write_text(case.path('running.json'), json.dumps({'pid': pid, 'round': n, 'tool': tool, 'log': log_name,
                                                              'started_at': now()}, ensure_ascii=False))
        result = reviewers.run(tool, info['path'], text, worktree, timeout, model, effort, case.path(log_name), on_start)
        touched = git(worktree, 'status', '--porcelain', check=False).strip()
    finally:
        case.path('running.json').unlink(missing_ok=True)
        git(case.root, 'worktree', 'remove', '--force', str(worktree), check=False)
        shutil.rmtree(tmp, ignore_errors=True)
        git(case.root, 'worktree', 'prune', check=False)
    label = f'{label}／{result["model"]}'
    if not result['ok']:
        state['attempts'].append({'round': n, 'at': now(), 'reviewer': label, 'errors': [result['error']]})
        case.save(state)
        raise QAError(f'Reviewerの実行に失敗しました: {result["error"]}',
                      f'ログ {case.rel(log_name)} を確認し、もう一度 review するか --reviewer で別のCLIを選んでください',
                      exit_code=EXIT_REVIEW)
    out = _record(case, state, n, head, result['text'], label, prompt_file)
    if touched:
        out['warning'] = 'Reviewerが一時コピーのファイルを変更しました（変更は破棄済み。結果は採用しています）'
    if out['status'] == 'invalid':
        out['next'] = f'もう一度 review {case.name} を実行するか、--reviewer で別のCLIを選ぶ'
    return out


def _alive(pid) -> bool:
    if not isinstance(pid, int):
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


# ---------- クラウドQA ----------

def request(case: Case, paths: list[str] | None, reference_only: bool = False) -> dict:
    state = case.load()
    if state['mode'] != 'cloud':
        raise QAError('このcaseはローカルQAです', f'review {case.name} を使ってください')
    n = case.next_round(state)
    head = head_sha(case.root)
    request_mode = 'reference-only' if (reference_only or state.get('request_mode') == 'reference-only') else 'diff'
    effective_base = case.reviewed_head(state) or state['base_sha']
    if request_mode == 'reference-only':
        if not is_ancestor(case.root, effective_base, head):
            raise QAError('base_sha が head_sha の祖先ではありません', 'reference-only では二点差分と compare 範囲が一致する必要があります')
        if not has_remote_commit(case.root, effective_base) or not has_remote_commit(case.root, head):
            raise QAError('base/head のいずれかが origin にあると確認できません', '未pushや stale な remote 情報の可能性があります。必要なら fetch、または git ls-remote origin で確認してから再実行してください')
        repo = github_repo(case.root)
        cmp = compare_url(case.root, effective_base, head)
        text = prompt_mod.build(name=case.name, round_no=n, mode='cloud', base=effective_base, head=head,
                                criteria=case.criteria(), previous=case.previous_findings(state),
                                responses=case.responses(state), known_ids=case.known_ids(state),
                                request_mode=request_mode, repo=repo, branch=state['branch'], compare_url=cmp,
                                paths=paths)
        truncated = False
        meta = {'compare_url': cmp, 'repo': repo}
    else:
        stat, diff = case.diff_text(state['base_sha'], head, paths)
        if not diff.strip():
            raise QAError('差分がありません', '対象のcommitと --paths を確認してください')
        text = prompt_mod.build(name=case.name, round_no=n, mode='cloud', base=state['base_sha'], head=head,
                                criteria=case.criteria(), previous=case.previous_findings(state),
                                responses=case.responses(state), diff_stat=stat, diff=diff, known_ids=case.known_ids(state),
                                request_mode=request_mode)
        truncated = len(diff) > prompt_mod.MAX_DIFF_CHARS
        meta = {}
    filename = f'r{n}_request.md'
    write_text(case.path(filename), text)
    state['request_mode'] = request_mode
    state['pending'] = {'round': n, 'head_sha': head, 'base_sha': effective_base if request_mode == 'reference-only' else state['base_sha'],
                        'request': case.rel(filename), 'at': now(), 'request_mode': request_mode, 'paths': paths or [],
                        'reviewed_head_sha_at_request': case.reviewed_head(state), **meta}
    case.save(state)
    return {'status': 'ok', 'round': n, 'request': case.rel(filename), 'chars': len(text), 'truncated': truncated,
            'request_mode': request_mode,
            'next': f'{case.rel(filename)} をChatGPTに貼る（長ければファイルとして添付）。返答全体をファイルに保存して '
                    f'ingest {case.name} <ファイル>（標準入力なら -）'}


def ingest(case: Case, source: str, reviewer_label: str | None) -> dict:
    state = case.load()
    pending = state.get('pending')
    if not pending:
        raise QAError('取り込み待ちの依頼がありません', f'先に request {case.name} で依頼書を作ってください')
    if source == '-':
        import sys
        raw = sys.stdin.read()
    else:
        path = Path(source)
        if not path.is_file():
            raise QAError(f'返答ファイルがありません: {source}')
        raw = path.read_text(encoding='utf-8')
    if not raw.strip():
        raise QAError('返答が空です')
    out = _record(case, state, pending['round'], pending['head_sha'], raw, reviewer_label or 'クラウド（ChatGPT）',
                  f'r{pending["round"]}_request.md')
    if out['status'] == 'invalid':
        out['next'] = 'fix_request の文面をChatGPTに送り、直った返答をもう一度 ingest する'
    elif head_sha(case.root) != pending['head_sha']:
        out['warning'] = '依頼書を作った後にHEADが進んでいます。レビューは依頼時のSHAに対するものです'
    return out

