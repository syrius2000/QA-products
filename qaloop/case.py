"""caseの状態とGit操作。状態は対象リポジトリの .qa/<name>/state.json に置く。"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlparse

QA_DIR = '.qa'
STATE_SCHEMA = 'qaloop-state/1'
DEFAULT_MAX_ROUNDS = 3
PROTECTED_BRANCHES = ('main', 'master')
NAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$')

EXIT_OK, EXIT_CONTRACT, EXIT_REVIEW, EXIT_INTERNAL = 0, 2, 3, 4


class QAError(Exception):
    """利用者へ理由と次の操作を返す失敗。"""

    def __init__(self, message: str, action: str = '', exit_code: int = EXIT_CONTRACT):
        super().__init__(message)
        self.message = message
        self.action = action
        self.exit_code = exit_code

    def as_result(self) -> dict:
        return {'status': 'error', 'message': self.message, 'action': self.action}


def now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).astimezone().isoformat(timespec='seconds')


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def git(root: Path, *args: str, check: bool = True) -> str:
    try:
        proc = subprocess.run(['git', *args], cwd=root, capture_output=True, text=True)
    except OSError as exc:
        raise QAError(f'gitを実行できません: {exc}', 'gitを導入してください') from exc
    if check and proc.returncode != 0:
        raise QAError(f'git {" ".join(args)} が失敗しました: {proc.stderr.strip()}', 'リポジトリの状態を確認してください')
    return proc.stdout


def repo_root(path: Path) -> Path:
    proc = subprocess.run(['git', 'rev-parse', '--show-toplevel'], cwd=path, capture_output=True, text=True)
    if proc.returncode != 0:
        raise QAError(f'Gitリポジトリではありません: {path}', '対象リポジトリで実行するか --root を指定してください')
    return Path(proc.stdout.strip())


def head_sha(root: Path) -> str:
    return git(root, 'rev-parse', 'HEAD').strip()


def current_branch(root: Path) -> str:
    return git(root, 'symbolic-ref', '--quiet', '--short', 'HEAD', check=False).strip()


def dirty_paths(root: Path) -> list[str]:
    """未commitの変更（.qa/ は除く）。"""
    out = git(root, 'status', '--porcelain=v1', '--untracked-files=all')
    lines = [line for line in out.splitlines() if line.strip()]
    return [line for line in lines if not line[3:].startswith(QA_DIR + '/')]


def ensure_excluded(root: Path) -> None:
    """.qa/ をこのcloneだけの除外設定に加える（追跡ファイルの .gitignore は変更しない）。"""
    exclude = Path(git(root, 'rev-parse', '--git-path', 'info/exclude').strip())
    if not exclude.is_absolute():
        exclude = root / exclude
    exclude.parent.mkdir(parents=True, exist_ok=True)
    text = exclude.read_text(encoding='utf-8') if exclude.exists() else ''
    if f'/{QA_DIR}/' not in text.split():
        exclude.write_text(text + ('' if text.endswith('\n') or not text else '\n') + f'/{QA_DIR}/\n', encoding='utf-8')


def default_base(root: Path) -> str:
    """main／master（なければorigin側）とのmerge-baseを基準にする。"""
    for ref in ('main', 'master', 'origin/main', 'origin/master'):
        if git(root, 'rev-parse', '--verify', '--quiet', ref, check=False).strip():
            return git(root, 'merge-base', 'HEAD', ref).strip()
    raise QAError('基準にするmain／masterが見つかりません', '--base <commit> で比較の基準を指定してください')


def resolve(root: Path, ref: str) -> str:
    sha = git(root, 'rev-parse', '--verify', '--quiet', f'{ref}^{{commit}}', check=False).strip()
    if not sha:
        raise QAError(f'commitを解決できません: {ref}', '存在するcommit・branchを指定してください')
    return sha


def remote_url(root: Path, name: str = 'origin') -> str:
    return git(root, 'remote', 'get-url', name, check=False).strip()


def github_repo(root: Path, name: str = 'origin') -> str:
    url = remote_url(root, name)
    if not url:
        raise QAError(f'remote {name} がありません', 'GitHubを参照するには origin を設定してください')
    if url.startswith('git@github.com:'):
        path = url.split(':', 1)[1]
    else:
        parsed = urlparse(url)
        if parsed.netloc != 'github.com':
            raise QAError(f'GitHubのremoteではありません: {url}', 'reference-only は GitHub の origin remote があるリポジトリで使ってください')
        path = parsed.path.lstrip('/')
    repo = path[:-4] if path.endswith('.git') else path
    if repo.count('/') != 1:
        raise QAError(f'GitHubのリポジトリ名を判定できません: {url}', 'owner/repo を判定できる origin URL を設定してください')
    return repo


def compare_url(root: Path, base: str, head: str) -> str:
    return f'https://github.com/{github_repo(root)}/compare/{base}...{head}'


def has_remote_commit(root: Path, sha: str, remote: str = 'origin') -> bool:
    refs = git(root, 'for-each-ref', '--format=%(refname)', f'refs/remotes/{remote}', check=False)
    remote_refs = [line.strip() for line in refs.splitlines() if line.strip()]
    if not remote_refs:
        return False
    out = git(root, 'branch', '-r', '--contains', sha, check=False)
    lines = [line.strip() for line in out.splitlines() if line.strip()]
    return bool(lines) and any(line.startswith(f'{remote}/') for line in lines)


def is_ancestor(root: Path, base: str, head: str) -> bool:
    proc = subprocess.run(['git', 'merge-base', '--is-ancestor', base, head], cwd=root)
    return proc.returncode == 0


def write_text(path: Path, text: str) -> None:
    """途中で壊れないよう一時ファイル経由で書く。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix='.tmp-')
    with os.fdopen(fd, 'w', encoding='utf-8') as fh:
        fh.write(text)
    os.replace(tmp, path)


class Case:
    """1件のQA（case）。round・Gate・終了判断を state.json に記録する。"""

    def __init__(self, root: Path, name: str):
        if not NAME_RE.match(name or ''):
            raise QAError(f'case名が不正です: {name!r}', '英数字・._- の64文字以内で指定してください')
        self.root = repo_root(root)
        self.name = name
        self.dir = self.root / QA_DIR / name
        self.state_path = self.dir / 'state.json'

    # ---- 状態 ----
    def exists(self) -> bool:
        return self.state_path.exists()

    def load(self) -> dict:
        if not self.exists():
            raise QAError(f'case {self.name} がありません', f'start {self.name} で開始してください')
        state = json.loads(self.state_path.read_text(encoding='utf-8'))
        if state.get('schema') != STATE_SCHEMA:
            raise QAError('state.json の形式が違います', '新しいcase名で start し直してください')
        return state

    def save(self, state: dict) -> None:
        write_text(self.state_path, json.dumps(state, ensure_ascii=False, indent=2) + '\n')

    def path(self, filename: str) -> Path:
        return self.dir / filename

    def rel(self, filename: str) -> str:
        return f'{QA_DIR}/{self.name}/{filename}'

    def criteria(self) -> str:
        return self.path('criteria.md').read_text(encoding='utf-8')

    # ---- 開始 ----
    def start(self, mode: str, criteria_file: str | None, goal: str | None, base: str | None,
              max_rounds: int | None, reviewer: dict | None = None) -> dict:
        if self.exists():
            raise QAError(f'case {self.name} は既にあります', f'status {self.name} で状態を確認するか、別の名前で開始してください')
        branch = current_branch(self.root)
        if not branch:
            raise QAError('detached HEADでは開始できません', 'topic branchへ切り替えてください')
        if branch in PROTECTED_BRANCHES:
            raise QAError(f'{branch} では開始できません', '修正commitを積むtopic branchへ切り替えてください（例: git switch -c qa/<name>）')
        parts = []
        if criteria_file:
            src = (self.root / criteria_file) if not Path(criteria_file).is_absolute() else Path(criteria_file)
            if not src.is_file():
                raise QAError(f'受入基準ファイルがありません: {criteria_file}', '存在するファイルを指定してください')
            parts.append(f'（{criteria_file} より）\n\n' + src.read_text(encoding='utf-8').strip())
        if goal:
            parts.append(goal.strip())
        if not parts:
            raise QAError('受入基準がありません', '--criteria <file> か --goal "<目的>" のどちらかを指定してください')
        rounds = max_rounds or DEFAULT_MAX_ROUNDS
        if not 1 <= rounds <= 10:
            raise QAError('--max-rounds は1〜10で指定してください')
        base_sha = resolve(self.root, base) if base else default_base(self.root)
        head = head_sha(self.root)
        if base_sha == head:
            raise QAError('基準と現在のHEADが同じで、レビューする差分がありません', '変更をcommitしてから開始するか --base を指定してください')
        ensure_excluded(self.root)
        text = '\n\n'.join(parts) + '\n'
        write_text(self.path('criteria.md'), text)
        state = {
            'schema': STATE_SCHEMA, 'name': self.name, 'mode': mode, 'branch': branch,
            'base_sha': base_sha, 'criteria_sha256': sha256_text(text), 'max_rounds': rounds,
            'reviewer': reviewer or {}, 'created_at': now(), 'rounds': [], 'pending': None,
            'attempts': [], 'closed': None,
            'request_mode': 'diff' if mode == 'cloud' else None,
            'reviewed_head_sha': None,
        }
        self.save(state)
        return state

    # ---- round の前提 ----
    def reviewed_head(self, state: dict) -> str | None:
        return state.get('reviewed_head_sha') or (state['rounds'][-1]['head_sha'] if state.get('rounds') else None)

    def current_review_status(self, state: dict) -> str:
        reviewed = self.reviewed_head(state)
        current = head_sha(self.root)
        if not reviewed:
            return 'NOT_REVIEWED' if state.get('mode') == 'cloud' and state.get('request_mode') == 'reference-only' else 'NONE'
        if reviewed != current:
            return 'NOT_REVIEWED' if state.get('mode') == 'cloud' and state.get('request_mode') == 'reference-only' else 'NONE'
        if state.get('rounds') and state['rounds'][-1]['head_sha'] == reviewed:
            return state['rounds'][-1]['gate']
        return 'NOT_REVIEWED' if state.get('mode') == 'cloud' and state.get('request_mode') == 'reference-only' else 'NONE'

    def next_round(self, state: dict) -> int:
        """次のroundを始めてよいか確認し、round番号を返す。"""
        if state.get('closed'):
            raise QAError('このcaseは終了済みです', '新しいQAは別のcase名で start してください')
        if sha256_text(self.criteria()) != state['criteria_sha256']:
            raise QAError('criteria.md が開始後に書き換えられています', '基準を変えるなら新しいcase名で start し直してください')
        rounds = state['rounds']
        if rounds and rounds[-1]['gate'] == 'PASS':
            if state.get('mode') == 'cloud' and state.get('request_mode') == 'reference-only':
                if self.reviewed_head(state) == head_sha(self.root):
                    raise QAError('既にGate PASSです', f'人の終了判断を close {self.name} --decision "<発言の原文>" で記録してください')
            else:
                raise QAError('既にGate PASSです', f'人の終了判断を close {self.name} --decision "<発言の原文>" で記録してください')
        if len(rounds) >= state['max_rounds']:
            raise QAError(f'round上限（{state["max_rounds"]}）に達しました',
                          f'r{len(rounds)}_review.md を人に見せ、close {self.name} --decision "<発言の原文>" で終了判断を記録してください')
        dirty = dirty_paths(self.root)
        if dirty:
            raise QAError('未commitの変更があります: ' + ', '.join(dirty[:10]),
                          'レビュー対象を固定するため、変更をcommitするか退避してから実行してください')
        n = len(rounds) + 1
        if rounds:
            prev = rounds[-1]
            if prev['head_sha'] == head_sha(self.root):
                raise QAError('前回のroundからcommitが進んでいません', '指摘を修正してcommitしてから実行してください')
            missing = self.response_problems(prev)
            if missing:
                response = self.rel(f'r{prev["round"]}_response.md')
                raise QAError(f'{response} の回答が不足しています: ' + '; '.join(missing),
                              f'{response} の各指摘に「対応: 修正済み／反論／見送り」と説明を書いてください')
        return n

    def response_problems(self, prev: dict) -> list[str]:
        """前roundの未解決指摘すべてに、実装担当の回答があるか確認する。"""
        from .reply import parse_response  # 循環importを避ける
        if not prev.get('open'):
            return []
        path = self.path(f'r{prev["round"]}_response.md')
        if not path.exists():
            return ['ファイルがありません']
        answers = parse_response(path.read_text(encoding='utf-8'))
        problems = []
        for fid in prev['open']:
            if fid not in answers:
                problems.append(f'{fid} の回答がありません')
            elif not answers[fid]['kind']:
                problems.append(f'{fid} の対応が 修正済み／反論／見送り のいずれでもありません')
            elif not answers[fid]['explanation']:
                problems.append(f'{fid} の説明が空です')
        return problems

    def responses(self, state: dict) -> dict:
        from .reply import parse_response
        if not state['rounds']:
            return {}
        prev = state['rounds'][-1]
        path = self.path(f'r{prev["round"]}_response.md')
        return parse_response(path.read_text(encoding='utf-8')) if path.exists() else {}

    def previous_findings(self, state: dict) -> list[dict]:
        """前roundの未解決指摘（再判定の対象）。"""
        if not state['rounds']:
            return []
        prev = state['rounds'][-1]
        data = json.loads(self.path(f'r{prev["round"]}_review.json').read_text(encoding='utf-8'))
        return [f for f in data['findings'] if f['id'] in prev['open']]

    def known_ids(self, state: dict) -> set[str]:
        ids: set[str] = set()
        for r in state['rounds']:
            data = json.loads(self.path(f'r{r["round"]}_review.json').read_text(encoding='utf-8'))
            ids.update(f['id'] for f in data['findings'])
        return ids

    def diff_text(self, base: str, head: str, paths: list[str] | None = None) -> tuple[str, str]:
        pathspec = ['--', *paths] if paths else []
        stat = git(self.root, 'diff', '--stat', '--no-color', f'{base}..{head}', *pathspec)
        patch = git(self.root, 'diff', '--no-color', '--find-renames', f'{base}..{head}', *pathspec)
        return stat, patch
