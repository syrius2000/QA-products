"""テスト用の一時リポジトリと偽Reviewer CLI。"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'skills' / 'local-qa' / 'runtime'))

FAKE = r'''#!/usr/bin/env python3
import json, os, re, sys
from pathlib import Path
name = Path(sys.argv[0]).name
args = sys.argv[1:]
if '--version' in args:
    print(f'{name} 9.9.9-fake'); sys.exit(0)
if '--help' in args:
    print('--sandbox --output-last-message --ephemeral --print --output-format --mode --tools --permission-mode --prompt-file --cwd'); sys.exit(0)
if name == 'agy':
    prompt = args[args.index('-p') + 1]
elif name == 'agent':
    prompt = open(args[args.index('--prompt-file') + 1], encoding='utf-8', newline='').read()
else:
    prompt = sys.stdin.read()
state = Path(os.environ['FAKE_DIR'])
Path(state / 'argv.json').write_text(json.dumps(args))
fail = os.environ.get('FAKE_FAIL')
if fail == 'exit':
    print('fake failure', file=sys.stderr, flush=True); sys.exit(7)
if fail == 'timeout':
    import time; time.sleep(60)
if name == 'agent':
    Path(state / 'stdin.txt').write_text(sys.stdin.read(), encoding='utf-8')
count = int((state / 'count').read_text()) + 1 if (state / 'count').exists() else 1
(state / 'count').write_text(str(count))
Path(state / f'prompt{count}.md').write_bytes(prompt.encode('utf-8'))
reply = (state / f'{count}.json').read_text()
head = re.search(r'対象SHA: `([0-9a-f]{40})`', prompt).group(1)
reply = reply.replace('AUTO', head)
if os.environ.get('FAKE_TOUCH'):
    Path('touched.txt').write_text('x')
if name == 'codex':
    out = args[args.index('--output-last-message') + 1]
    Path(out).write_text('前置き\n```json\n' + reply + '\n```\n')
elif name == 'agy':
    print(json.dumps({'status': 'SUCCESS', 'response': reply}))
elif os.environ.get('FAKE_ARRAY'):
    print(json.dumps([{'type': 'system', 'subtype': 'init'},
                      {'type': 'result', 'result': reply, 'is_error': False, 'modelUsage': {'claude-opus-5-6': {}}}]))
else:
    print(json.dumps({'result': reply, 'is_error': False}))
'''


def run(cmd: list[str], cwd: Path, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, **kw)


def git(cwd: Path, *args: str) -> str:
    proc = run(['git', *args], cwd)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


def make_repo(tmp: Path) -> Path:
    repo = tmp / 'repo'
    bare = tmp / 'origin.git'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    git(repo, 'config', 'user.name', 'test')
    git(repo, 'config', 'user.email', 'test@example.invalid')
    git(repo, 'remote', 'add', 'origin', 'https://github.com/example/qa-products-dummy.git')
    (repo / 'calc.py').write_text('def add(a, b):\n    return a + b\n', encoding='utf-8')
    (repo / 'spec.md').write_text('- add は2数の和を返す\n- sub は差を返す\n', encoding='utf-8')
    git(repo, 'add', '.')
    git(repo, 'commit', '-q', '-m', 'init')
    git(bare.parent, 'init', '--bare', '-q', str(bare))
    git(repo, 'remote', 'set-url', 'origin', str(bare))
    git(repo, 'push', '-q', '-u', 'origin', 'main')
    git(repo, 'remote', 'set-url', 'origin', 'https://github.com/example/qa-products-dummy.git')
    git(repo, 'fetch', '-q', str(bare), 'refs/heads/main:refs/remotes/origin/main')
    git(repo, 'switch', '-q', '-c', 'feature')
    (repo / 'calc.py').write_text('def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return b - a\n', encoding='utf-8')
    git(repo, 'commit', '-qam', 'add sub')
    git(repo, 'remote', 'set-url', 'origin', str(bare))
    git(repo, 'push', '-q', '-u', 'origin', 'feature')
    git(repo, 'remote', 'set-url', 'origin', 'https://github.com/example/qa-products-dummy.git')
    git(repo, 'fetch', '-q', str(bare), 'refs/heads/main:refs/remotes/origin/main')
    git(repo, 'fetch', '-q', str(bare), 'refs/heads/feature:refs/remotes/origin/feature')
    return repo


def make_fakes(tmp: Path) -> tuple[Path, Path]:
    bindir = tmp / 'bin'
    bindir.mkdir()
    for name in ('codex', 'agent', 'claude', 'agy'):
        path = bindir / name
        path.write_text(FAKE, encoding='utf-8')
        path.chmod(0o755)
    state = tmp / 'fake'
    state.mkdir()
    return bindir, state


def write_replies(state: Path, *replies: dict) -> None:
    for i, reply in enumerate(replies, 1):
        (state / f'{i}.json').write_text(json.dumps(reply, ensure_ascii=False), encoding='utf-8')


def finding(fid: str, severity: str = 'high', status: str = 'new', **kw) -> dict:
    return {'id': fid, 'severity': severity, 'status': status, 'location': kw.get('location', 'calc.py:5'),
            'problem': kw.get('problem', 'sub が逆順の差を返す'), 'fix': kw.get('fix', 'a - b にする')}


class Env:
    """一時リポジトリ・偽CLI・PATHを用意する。"""

    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix='qaloop-test-')
        self.tmp = Path(self._tmp.name)
        self.repo = make_repo(self.tmp)
        self.bin, self.state = make_fakes(self.tmp)
        self.env = {**os.environ, 'PATH': f'{self.bin}{os.pathsep}{os.environ["PATH"]}', 'FAKE_DIR': str(self.state)}

    def cli(self, *args: str, skill: str = 'local-qa', stdin: str | None = None) -> subprocess.CompletedProcess:
        script = ROOT / 'skills' / skill / 'bin' / 'qa-cli'
        return subprocess.run([sys.executable, str(script), *args], cwd=self.repo, capture_output=True, text=True,
                              env=self.env, input=stdin)

    def json(self, *args: str, **kw) -> tuple[int, dict]:
        proc = self.cli('--json', *args, **kw)
        return proc.returncode, json.loads(proc.stdout)

    def qa(self, name: str, filename: str) -> Path:
        return self.repo / '.qa' / name / filename

    def cleanup(self) -> None:
        self._tmp.cleanup()
