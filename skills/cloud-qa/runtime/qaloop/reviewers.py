"""ローカルQAのReviewer CLIアダプタ。版で変わるフラグはここに閉じ込める。

各アダプタの責務は「プロンプトを渡す」「読取り専用・承認なしで実行する」「最終出力の文字列を得る」の3点だけ。
"""
from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path

DEFAULT_REVIEWER = 'codex'
DEFAULT_TIMEOUT = 1200
# (model, effort)。agy は effort をモデル名に含むので None
DEFAULT_MODELS = {
    'codex': ('gpt-6.3-astra', 'medium'),
    'agy': ('gemini-4-neon-high', None),
    'cursor': ('claude-fable-5-2', 'low'),
    'claude': ('claude-opus-5-6', 'medium'),
}


def _result_obj(stdout: str):
    """claude は verbose 設定時にイベントの配列を返すので、type=result の要素を取り出す。"""
    data = json.loads(stdout)
    if isinstance(data, list):
        results = [d for d in data if isinstance(d, dict) and d.get('type') == 'result']
        dicts = results or [d for d in data if isinstance(d, dict)]
        return dicts[-1] if dicts else {}
    return data


@dataclass(frozen=True)
class Adapter:
    name: str
    binary: str
    help_args: tuple[str, ...]
    required_flags: tuple[str, ...]
    install_hint: str

    def command(self, exe: str, cwd: Path, out_file: Path, prompt: str, model: str | None,
                effort: str | None) -> tuple[list[str], str | None]:
        """(argv, stdinに渡す文字列) を返す。"""
        if self.name == 'codex':
            argv = [exe, 'exec', '--sandbox', 'read-only', '--ephemeral', '--color', 'never',
                    '-C', str(cwd), '--output-last-message', str(out_file)]
            argv += ['--model', model] if model else []
            argv += ['-c', f'model_reasoning_effort={effort}'] if effort else []
            return argv + ['-'], prompt
        if self.name == 'claude':
            argv = [exe, '--print', '--tools', 'Read,Grep,Glob', '--permission-mode', 'dontAsk',
                    '--permission-prompts', 'none', '--output-format', 'json']
            argv += ['--model', model] if model else []
            argv += ['--effort', effort] if effort else []
            return argv, prompt
        if self.name == 'agy':
            # Antigravity CLI: -p で1回だけ実行。planモードとterminal sandboxで変更を避ける。
            # プロンプトは引数で渡す（stdinはstream-json形式のときだけ読まれるため）。
            argv = [exe, '--output-format', 'json', '--mode', 'plan', '--sandbox']
            argv += ['--model', model] if model else []
            argv += ['--effort', effort] if effort else []
            return argv + ['-p', prompt], None
        # cursor（Grok Build CLIのagent。旧Cursor CLIの --print／--mode ask は無い）:
        # dontAsk は許可のないコマンドを聞かずに断る設定。--sandbox enabled と組み合わせて読取り専用にする。
        # --sandbox enabled では標準入力の依頼文を読めないため、out_file と同じ一時フォルダのUTF-8ファイルを --prompt-file で渡す。
        prompt_file = out_file.parent / 'prompt.txt'
        prompt_file.write_bytes(prompt.encode('utf-8'))
        argv = [exe, '--prompt-file', str(prompt_file), '--output-format', 'json', '--permission-mode', 'dontAsk',
                '--sandbox', 'enabled', '--cwd', str(cwd)]
        argv += ['--model', model] if model else []
        argv += ['--effort', effort] if effort else []
        return argv, None

    def final_text(self, stdout: str, out_file: Path) -> str:
        if self.name == 'codex':
            return out_file.read_text(encoding='utf-8') if out_file.exists() else ''
        data = _result_obj(stdout)
        if self.name == 'agy':
            if data.get('status') != 'SUCCESS':
                raise ValueError(f'agyが {data.get("status")} を返しました: {str(data.get("error", ""))[:500]}')
            return str(data.get('response', ''))
        if data.get('is_error'):
            raise ValueError(f'{self.name}がエラーを返しました: {str(data.get("result", ""))[:500]}')
        return str(data.get('result', ''))

    def model_name(self, stdout: str, requested: str | None) -> str:
        if requested:
            return requested
        if self.name == 'codex':
            return _codex_config_model() or 'CLI既定'
        if self.name in ('cursor', 'agy'):
            return 'CLI既定'
        try:
            usage = _result_obj(stdout).get('modelUsage')
        except (json.JSONDecodeError, AttributeError):
            return 'unknown'
        return ', '.join(usage) if isinstance(usage, dict) and usage else 'unknown'


ADAPTERS = {
    'codex': Adapter('codex', 'codex', ('exec', '--help'),
                     ('--sandbox', '--output-last-message', '--ephemeral'),
                     'npm install -g @openai/codex（または brew install codex）'),
    'cursor': Adapter('cursor', 'agent', ('--help',),
                      ('--prompt-file', '--permission-mode', '--sandbox', '--cwd', '--output-format'),
                      'Grok Build CLI（grok／agent）を導入し、agent login でサインインしてください'),
    'claude': Adapter('claude', 'claude', ('--help',),
                      ('--print', '--tools', '--permission-mode', '--output-format'),
                      'npm install -g @anthropic-ai/claude-code'),
    'agy': Adapter('agy', 'agy', ('--help',),
                   ('--print', '--output-format', '--mode', '--sandbox'),
                   'Antigravity CLI（agy）を導入し、agy を一度起動してサインインしてください'),
}


def _codex_config_model() -> str | None:
    home = Path(os.environ.get('CODEX_HOME', Path.home() / '.codex'))
    try:
        import tomllib
        return tomllib.loads((home / 'config.toml').read_text(encoding='utf-8')).get('model')
    except (OSError, ValueError, ImportError):
        return None


def get(name: str) -> Adapter:
    if name not in ADAPTERS:
        raise ValueError(f'未対応のReviewerです: {name}（{"/".join(ADAPTERS)}）')
    return ADAPTERS[name]


def probe(name: str) -> dict:
    """CLIの存在・版・必要フラグを確認する（認証やモデルの可用性までは確かめない）。"""
    adapter = get(name)
    exe = shutil.which(adapter.binary)
    result = {'tool': name, 'binary': adapter.binary, 'path': exe, 'version': None, 'ok': False, 'install': adapter.install_hint}
    if not exe:
        result['problem'] = f'{adapter.binary} が見つかりません'
        return result
    try:
        version = subprocess.run([exe, '--version'], capture_output=True, text=True, timeout=30)
        text = (version.stdout or version.stderr).strip()
        result['version'] = text.splitlines()[0] if text else 'unknown'
        helptext = subprocess.run([exe, *adapter.help_args], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as exc:
        result['problem'] = f'{adapter.binary} を実行できません: {exc}'
        return result
    missing = [flag for flag in adapter.required_flags if flag not in helptext.stdout + helptext.stderr]
    if missing:
        result['problem'] = f'必要なフラグがhelpに見当たりません: {", ".join(missing)}'
        return result
    result['ok'] = True
    return result


def _stream(argv: list[str], stdin: str | None, cwd: Path, timeout: int, log_path: Path, on_start=None) -> dict:
    """子プロセスを起動し、出力を逐次ログへ書きながら終了を待つ。timeoutでは子孫ごと止める。"""
    log = open(log_path, 'a', encoding='utf-8', buffering=1)
    lock = threading.Lock()

    def emit(tag: str, text: str) -> None:
        with lock:
            log.write(f'[{tag}] {text}' if text.endswith('\n') else f'[{tag}] {text}\n')

    started = time.monotonic()
    emit('qa', f'start {time.strftime("%Y-%m-%dT%H:%M:%S%z")} timeout={timeout}s tool={Path(argv[0]).name}')
    env = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}
    try:
        proc = subprocess.Popen(argv, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, env=env, start_new_session=True)
    except BaseException:
        log.close()
        raise
    if on_start:
        on_start(proc.pid)
    chunks: dict[str, list[str]] = {'out': [], 'err': []}

    def pump(pipe, tag: str) -> None:
        for line in iter(pipe.readline, ''):
            chunks[tag].append(line)
            emit(tag, line)

    def feed() -> None:
        try:
            proc.stdin.write(stdin or '')
        except (BrokenPipeError, OSError):
            pass
        finally:
            try:
                proc.stdin.close()
            except OSError:
                pass

    threads = [threading.Thread(target=pump, args=(proc.stdout, 'out'), daemon=True),
               threading.Thread(target=pump, args=(proc.stderr, 'err'), daemon=True),
               threading.Thread(target=feed, daemon=True)]
    for t in threads:
        t.start()
    timed_out = False
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            proc.kill()
        proc.wait()
    for t in threads:
        t.join(timeout=5)
    emit('qa', f'end returncode={proc.returncode} timed_out={timed_out} elapsed={time.monotonic() - started:.1f}s')
    log.close()
    return {'returncode': proc.returncode, 'stdout': ''.join(chunks['out']), 'stderr': ''.join(chunks['err']),
            'timed_out': timed_out}


def run(name: str, exe: str, prompt: str, cwd: Path, timeout: int, model: str | None, effort: str | None,
        log_path: Path, on_start=None) -> dict:
    """Reviewerを1回実行し、最終出力の文字列を返す。失敗は ok=False で返す。"""
    adapter = get(name)
    base = {'tool': name, 'model': model or 'unknown', 'ok': False}
    with tempfile.TemporaryDirectory(prefix='qaloop-out-') as tmp:
        out_file = Path(tmp) / 'last_message.txt'
        argv, stdin = adapter.command(exe, cwd, out_file, prompt, model, effort)
        try:
            proc = _stream(argv, stdin, cwd, timeout, log_path, on_start)
        except OSError as exc:
            return {**base, 'error': f'起動に失敗しました: {exc}'}
        if proc['timed_out']:
            return {**base, 'error': f'timeout（{timeout}秒）'}
        base['model'] = adapter.model_name(proc['stdout'], model) + (f'（effort {effort}）' if effort else '')
        if proc['returncode'] != 0:
            return {**base, 'error': f'終了コード {proc["returncode"]}: {proc["stderr"].strip()[-2000:]}'}
        try:
            text = adapter.final_text(proc['stdout'], out_file)
        except (OSError, ValueError) as exc:
            return {**base, 'error': f'最終出力を読めません: {exc}'}
    return {**base, 'ok': True, 'text': text}
