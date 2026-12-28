"""ローカルQA: start → review → 修正・回答 → review → close の一巡と、止まるべき場面。"""
import json
from pathlib import Path
import unittest

from helpers import Env, finding, git, write_replies
from qaloop import prompt


class LocalLoopTest(unittest.TestCase):
    def setUp(self):
        self.e = Env()

    def tearDown(self):
        self.e.cleanup()

    def start(self, *extra):
        code, out = self.e.json('start', 'sub', '--mode', 'local', '--criteria', 'spec.md', *extra)
        self.assertEqual(code, 0, out)
        return out

    def fix_and_answer(self, kind='修正済み', text='a - b に直し、テストを追加した'):
        (self.e.repo / 'calc.py').write_text('def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n')
        git(self.e.repo, 'commit', '-qam', 'fix sub')
        path = self.e.qa('sub', 'r1_response.md')
        path.write_text(path.read_text().replace('対応: 修正済み', f'対応: {kind}').replace('（ここに書く）', text))

    def test_full_loop_until_pass_and_close(self):
        self.start()
        write_replies(self.e.state,
                      {'head_sha': 'AUTO', 'summary': 'subが逆', 'findings': [finding('F-001'), finding('F-002', 'low')]},
                      {'head_sha': 'AUTO', 'summary': '解消', 'findings': [finding('F-001', status='resolved'),
                                                                          finding('F-002', 'low', 'unresolved')]})
        code, r1 = self.e.json('review', 'sub')
        self.assertEqual(code, 0, r1)
        self.assertEqual((r1['gate'], r1['blocking'], r1['open']), ('FAIL', ['F-001'], ['F-001', 'F-002']))
        self.assertIn('F-001', self.e.qa('sub', 'r1_response.md').read_text())
        # round 1 の依頼に実装担当の自己評価を入れない
        prompt1 = self.e.qa('sub', 'r1_prompt.md').read_text()
        self.assertNotIn('実装担当の回答', prompt1)
        self.assertIn('sub は差を返す', prompt1)

        # 修正せず回答もないままでは次へ進めない
        code, out = self.e.json('review', 'sub')
        self.assertEqual(code, 2)
        self.assertIn('commit', out['message'])
        (self.e.repo / 'calc.py').write_text('def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n')
        git(self.e.repo, 'commit', '-qam', 'fix sub')
        code, out = self.e.json('review', 'sub')
        self.assertEqual(code, 2)
        self.assertIn('回答が不足', out['message'])

        path = self.e.qa('sub', 'r1_response.md')
        path.write_text(path.read_text().replace('（ここに書く）', 'a - b に直した', 1).replace('（ここに書く）', '範囲外なので見送る'))
        code, r2 = self.e.json('review', 'sub')
        self.assertEqual(code, 0, r2)
        self.assertEqual(r2['gate'], 'PASS')
        prompt2 = self.e.qa('sub', 'r2_prompt.md').read_text()
        self.assertIn('前回の未解決指摘と実装担当の回答', prompt2)
        self.assertIn('a - b に直した', prompt2)

        code, out = self.e.json('review', 'sub')
        self.assertEqual(code, 2)
        self.assertIn('PASS', out['message'])
        decision = 'OK、これで終わりにしてマージします。F-002は次回。'
        code, out = self.e.json('close', 'sub', '--decision', decision)
        self.assertEqual(code, 0, out)
        summary = self.e.qa('sub', 'summary.md').read_text()
        self.assertIn(decision, summary)
        self.assertIn('最終Gate: PASS', summary)

    def test_invalid_reply_does_not_consume_round(self):
        self.start()
        write_replies(self.e.state,
                      {'head_sha': '0' * 40, 'summary': 'x', 'findings': [finding('F-1')]},
                      {'head_sha': 'AUTO', 'summary': '問題なし', 'findings': []})
        code, out = self.e.json('review', 'sub')
        self.assertEqual(code, 3)
        self.assertEqual(out['status'], 'invalid')
        self.assertTrue(any('head_sha' in e for e in out['errors']))
        self.assertTrue(any('F-001 の形式' in e for e in out['errors']))
        code, out = self.e.json('review', 'sub')
        self.assertEqual((code, out['round'], out['gate']), (0, 1, 'PASS'))

    def test_round_limit_stops(self):
        self.start('--max-rounds', '1')
        write_replies(self.e.state, {'head_sha': 'AUTO', 'summary': 'x', 'findings': [finding('F-001')]})
        self.e.json('review', 'sub')
        self.fix_and_answer()
        code, out = self.e.json('review', 'sub')
        self.assertEqual(code, 2)
        self.assertIn('上限', out['message'])
        self.assertIn('close', out['action'])

    def test_stall_is_flagged(self):
        self.start()
        write_replies(self.e.state,
                      {'head_sha': 'AUTO', 'summary': 'x', 'findings': [finding('F-001')]},
                      {'head_sha': 'AUTO', 'summary': 'x', 'findings': [finding('F-001', status='unresolved')]})
        self.e.json('review', 'sub')
        self.fix_and_answer('反論', '仕様どおり（spec.md:2）')
        code, out = self.e.json('review', 'sub')
        self.assertEqual((code, out['gate'], out['stall']), (0, 'FAIL', True))
        self.assertIn('相談', out['next'])

    def test_agy_reviewer(self):
        self.start('--reviewer', 'agy', '--model', 'gemini-x', '--effort', 'high')
        write_replies(self.e.state, {'head_sha': 'AUTO', 'summary': '問題なし', 'findings': []})
        code, out = self.e.json('review', 'sub')
        self.assertEqual((code, out['gate']), (0, 'PASS'), out)
        argv = json.loads((self.e.state / 'argv.json').read_text())
        for flag in ('--output-format', 'json', '--mode', 'plan', '--sandbox', '--model', 'gemini-x', '--effort', 'high', '-p'):
            self.assertIn(flag, argv)
        state = json.loads(self.e.qa('sub', 'state.json').read_text())
        self.assertTrue(state['rounds'][0]['reviewer'].startswith('agy'))

    def test_cursor_reviewer_uses_grok_cli(self):
        self.start('--reviewer', 'cursor', '--model', 'grok-x', '--effort', 'high')
        write_replies(self.e.state, {'head_sha': 'AUTO', 'summary': '問題なし', 'findings': []})
        code, out = self.e.json('review', 'sub')
        self.assertEqual((code, out['gate']), (0, 'PASS'), out)
        argv = json.loads((self.e.state / 'argv.json').read_text())
        for flag in ('--prompt-file', '--output-format', 'json', '--permission-mode', 'dontAsk', '--sandbox', 'enabled',
                     '--cwd', '--model', 'grok-x', '--effort', 'high'):
            self.assertIn(flag, argv)
        for old in ('-p', '--single', '--print', '--mode', '--trust', '--workspace'):
            self.assertNotIn(old, argv)
        prompt_path = Path(argv[argv.index('--prompt-file') + 1])
        self.assertFalse(prompt_path.exists())
        self.assertEqual((self.e.state / 'stdin.txt').read_text(encoding='utf-8'), '')
        received = (self.e.state / 'prompt1.md').read_bytes().decode('utf-8')
        expected = self.e.qa('sub', 'r1_prompt.md').read_bytes().decode('utf-8')
        self.assertEqual(received, expected)

    def test_cursor_prompt_restricts_to_readonly_commands(self):
        old_line = '副作用のない確認（テストの実行など）は構いません。'
        new_line = (
            'コマンドは git diff、git log、git show、rg、cat など読むだけのものに限ってください。'
            'テストやスクリプトは実行しないでください（許可を求められず、レビュー全体が中止されます）。'
        )
        # cursor（開始時指定・review時の切り替え）だけが新しい1文になり、dontAskで同じ文を渡す
        for start_tool, review_args in (('cursor', ()), ('agy', ('--reviewer', 'cursor'))):
            with self.subTest(start=start_tool, review=review_args):
                self.tearDown()
                self.setUp()
                self.start('--reviewer', start_tool)
                argv = self.review_argv(*review_args)
                self.assertEqual(argv[argv.index('--permission-mode') + 1], 'dontAsk')
                self.assertEqual(argv[argv.index('--sandbox') + 1], 'enabled')
                received = (self.e.state / 'prompt1.md').read_bytes().decode('utf-8')
                expected = self.e.qa('sub', 'r1_prompt.md').read_bytes().decode('utf-8')
                self.assertEqual(received, expected)
                self.assertEqual(received.count(new_line), 1)
                self.assertNotIn(old_line, received)

        # ほかのReviewer（およびcursorからの切り替え）は元の1文のまま
        for start_tool, review_args in (('codex', ()), ('claude', ()), ('agy', ()), ('cursor', ('--reviewer', 'agy'))):
            with self.subTest(start=start_tool, review=review_args):
                self.tearDown()
                self.setUp()
                self.start('--reviewer', start_tool)
                self.review_argv(*review_args)
                received = (self.e.state / 'prompt1.md').read_bytes().decode('utf-8')
                expected = self.e.qa('sub', 'r1_prompt.md').read_bytes().decode('utf-8')
                self.assertEqual(received, expected)
                self.assertEqual(received.count(old_line), 1)
                self.assertNotIn(new_line, received)

        # cloud では reviewer='cursor' でも差し替えない
        base = 'a' * 40
        head = 'b' * 40
        cloud_default = prompt.build(name='n', round_no=1, mode='cloud', base=base, head=head, criteria='c',
                                     previous=[], responses={}, diff_stat='1 file', diff='+x')
        cloud_cursor = prompt.build(name='n', round_no=1, mode='cloud', base=base, head=head, criteria='c',
                                    previous=[], responses={}, diff_stat='1 file', diff='+x', reviewer='cursor')
        self.assertEqual(cloud_cursor, cloud_default)
        self.assertNotIn(new_line, cloud_cursor)
        # local で reviewer を省略したときも元の1文のまま
        local_default = prompt.build(name='n', round_no=1, mode='local', base=base, head=head, criteria='c',
                                     previous=[], responses={})
        self.assertEqual(local_default.count(old_line), 1)
        self.assertNotIn(new_line, local_default)

    def test_agy_effort_only_maps_to_model(self):
        cases = [
            ([], ['--effort', 'low'], 'gemini-4-neon-low', None),
            (['--effort', 'medium'], [], 'gemini-4-neon-medium', None),
            (['--model', 'g'], ['--effort', 'low'], 'g', 'low'),
            ([], [], 'gemini-4-neon-high', None),
        ]
        for start_args, review_args, expected_model, expected_effort in cases:
            with self.subTest(start=start_args, review=review_args):
                self.tearDown()
                self.setUp()
                self.start('--reviewer', 'agy', *start_args)
                self.assert_model(self.review_argv(*review_args), expected_model, expected_effort)

    def review_argv(self, *extra):
        write_replies(self.e.state, {'head_sha': 'AUTO', 'summary': '問題なし', 'findings': []})
        code, out = self.e.json('review', 'sub', *extra)
        self.assertEqual((code, out.get('gate')), (0, 'PASS'), out)
        return json.loads((self.e.state / 'argv.json').read_text())

    def assert_model(self, argv, model, effort, effort_flag='--effort'):
        self.assertEqual(argv[argv.index('--model') + 1], model)
        if effort is None:
            self.assertNotIn('--effort', argv)
            self.assertFalse(any(a.startswith('model_reasoning_effort=') for a in argv))
        elif effort_flag == '-c':
            self.assertIn(f'model_reasoning_effort={effort}', argv)
        else:
            self.assertEqual(argv[argv.index('--effort') + 1], effort)

    def test_default_models_per_reviewer(self):
        cases = {'codex': ('gpt-6.3-astra', 'medium', '-c'), 'agy': ('gemini-4-neon-high', None, '--effort'),
                 'cursor': ('claude-fable-5-2', 'low', '--effort'), 'claude': ('claude-opus-5-6', 'medium', '--effort')}
        for tool, (model, effort, flag) in cases.items():
            with self.subTest(tool=tool):
                self.tearDown()
                self.setUp()
                self.start('--reviewer', tool)
                self.assert_model(self.review_argv(), model, effort, flag)
                state = json.loads(self.e.qa('sub', 'state.json').read_text())
                self.assertIn(model, state['rounds'][0]['reviewer'])

    def test_case_model_overrides_default(self):
        self.start('--reviewer', 'cursor', '--model', 'grok-x')
        self.assert_model(self.review_argv(), 'grok-x', 'low')

    def test_switching_reviewer_drops_case_model(self):
        self.start('--reviewer', 'cursor', '--model', 'grok-x', '--effort', 'high')
        self.assert_model(self.review_argv('--reviewer', 'agy'), 'gemini-4-neon-high', None)

    def test_claude_array_output(self):
        self.start('--reviewer', 'claude')
        self.e.env['FAKE_ARRAY'] = '1'
        self.assert_model(self.review_argv(), 'claude-opus-5-6', 'medium')

    def test_failed_review_leaves_nothing_behind(self):
        for tool in ('codex', 'cursor', 'claude', 'agy'):
            for mode, expected in (('exit', '終了コード 7'), ('timeout', 'timeout')):
                with self.subTest(tool=tool, mode=mode):
                    self.tearDown()
                    self.setUp()
                    tmpdir = self.e.tmp / 'tmpdir'
                    tmpdir.mkdir()
                    self.e.env['TMPDIR'] = str(tmpdir)
                    self.e.env['FAKE_FAIL'] = mode
                    self.start('--reviewer', tool)
                    extra = ('--timeout', '1') if mode == 'timeout' else ()
                    code, out = self.e.json('review', 'sub', *extra)
                    self.assertEqual(code, 3, out)
                    self.assertIn(expected, out['message'])
                    self.assertTrue((self.e.state / 'argv.json').exists())
                    self.assertEqual(list(tmpdir.iterdir()), [])
                    self.assertEqual(len(git(self.e.repo, 'worktree', 'list').splitlines()), 1)
                    self.assertFalse(self.e.qa('sub', 'running.json').exists())
                    state = json.loads(self.e.qa('sub', 'state.json').read_text())
                    self.assertEqual(len(state['attempts']), 1)
                    self.assertEqual(len(state['rounds']), 0)

    def test_agy_unknown_effort_is_reported(self):
        self.start('--reviewer', 'agy')
        self.e.env['FAKE_FAIL'] = 'exit'
        code, out = self.e.json('review', 'sub', '--effort', 'zzz')
        self.assertEqual(code, 3, out)
        self.assertIn('終了コード 7', out['message'])
        argv = json.loads((self.e.state / 'argv.json').read_text())
        self.assert_model(argv, 'gemini-4-neon-zzz', None)
        state = json.loads(self.e.qa('sub', 'state.json').read_text())
        self.assertEqual(len(state['attempts']), 1)
        self.assertEqual(len(state['rounds']), 0)

    def test_reviewer_writes_are_discarded(self):
        self.start('--reviewer', 'claude')
        self.e.env['FAKE_TOUCH'] = '1'
        write_replies(self.e.state, {'head_sha': 'AUTO', 'summary': '問題なし', 'findings': []})
        code, out = self.e.json('review', 'sub')
        self.assertEqual(code, 0, out)
        self.assertIn('warning', out)
        self.assertFalse((self.e.repo / 'touched.txt').exists())
        self.assertEqual(git(self.e.repo, 'worktree', 'list').count('\n'), 0)

    def test_preconditions(self):
        code, out = self.e.json('start', 'sub', '--mode', 'local')
        self.assertEqual(code, 2)
        self.assertIn('受入基準', out['message'])
        git(self.e.repo, 'switch', '-q', 'main')
        code, out = self.e.json('start', 'sub', '--mode', 'local', '--goal', 'x')
        self.assertEqual(code, 2)
        self.assertIn('main', out['message'])
        git(self.e.repo, 'switch', '-q', 'feature')
        self.start()
        (self.e.repo / 'calc.py').write_text('dirty\n')
        code, out = self.e.json('review', 'sub')
        self.assertEqual(code, 2)
        self.assertIn('未commit', out['message'])
        # .qa/ は除外設定に入り、作業ツリーを汚さない
        git(self.e.repo, 'checkout', 'calc.py')
        self.assertEqual(git(self.e.repo, 'status', '--porcelain'), '')

    def test_criteria_tamper_is_refused(self):
        self.start()
        self.e.qa('sub', 'criteria.md').write_text('緩めた基準\n')
        code, out = self.e.json('review', 'sub')
        self.assertEqual(code, 2)
        self.assertIn('criteria.md', out['message'])

    def test_text_output_and_status(self):
        self.start()
        proc = self.e.cli('status', 'sub')
        self.assertEqual(proc.returncode, 0)
        self.assertIn('次の操作: review sub', proc.stdout)
        self.assertIn('現在のレビュー状態: NONE', proc.stdout)

    def test_pass_then_commit_still_stops_local_review(self):
        self.start()
        write_replies(self.e.state, {'head_sha': 'AUTO', 'summary': '問題なし', 'findings': []})
        code, out = self.e.json('review', 'sub')
        self.assertEqual((code, out['gate']), (0, 'PASS'))
        (self.e.repo / 'calc.py').write_text('def add(a, b):\n    return a + b\n\n# comment\n')
        git(self.e.repo, 'commit', '-qam', 'after pass')
        code, out = self.e.json('review', 'sub')
        self.assertEqual(code, 2)
        self.assertIn('既にGate PASSです', out['message'])

    def test_close_after_fail_keeps_last_round_gate(self):
        self.start()
        write_replies(self.e.state, {'head_sha': 'AUTO', 'summary': 'x', 'findings': [finding('F-001')]})
        code, out = self.e.json('review', 'sub')
        self.assertEqual((code, out['gate']), (0, 'FAIL'))
        (self.e.repo / 'calc.py').write_text('def add(a, b):\n    return a + b\n\n# keep failing\n')
        git(self.e.repo, 'commit', '-qam', 'after fail')
        code, out = self.e.json('close', 'sub', '--decision', 'ここで終了')
        self.assertEqual(code, 0, out)
        summary = self.e.qa('sub', 'summary.md').read_text()
        self.assertIn('最終Gate: FAIL', summary)
        self.assertIn('レビュー済みSHA時点の未解決指摘: F-001', summary)

    def test_close_after_pass_and_commit_keeps_pass_for_local(self):
        self.start()
        write_replies(self.e.state, {'head_sha': 'AUTO', 'summary': '問題なし', 'findings': []})
        code, out = self.e.json('review', 'sub')
        self.assertEqual((code, out['gate']), (0, 'PASS'))
        (self.e.repo / 'calc.py').write_text('def add(a, b):\n    return a + b\n\n# post pass\n')
        git(self.e.repo, 'commit', '-qam', 'after pass')
        code, out = self.e.json('close', 'sub', '--decision', '終了')
        self.assertEqual(code, 0, out)
        summary = self.e.qa('sub', 'summary.md').read_text()
        self.assertIn('最終Gate: PASS', summary)


if __name__ == '__main__':
    unittest.main()
