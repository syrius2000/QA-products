"""返答の取り出し・Gate、回答Markdownの読取り、Skill配布物の整合。"""
import re
import subprocess
import sys
import unittest

from helpers import ROOT

from qaloop import prompt, reply


class ReplyTest(unittest.TestCase):
    def test_extract_prefers_block_with_findings(self):
        text = '例: {"a": 1}\n```json\n{"head_sha": "abc1234", "summary": "s", "findings": []}\n```'
        self.assertEqual(reply.extract_json(text)['head_sha'], 'abc1234')

    def test_extract_rejects_two_answers(self):
        block = '```json\n{"findings": []}\n```\n'
        with self.assertRaises(ValueError):
            reply.extract_json(block * 2)

    def test_gate_counts_only_open_high_medium(self):
        fs = [{'id': 'F-001', 'severity': 'low', 'status': 'new'},
              {'id': 'F-002', 'severity': 'high', 'status': 'resolved'},
              {'id': 'F-003', 'severity': 'medium', 'status': 'withdrawn'}]
        self.assertEqual(reply.gate(fs), {'gate': 'PASS', 'open': ['F-001'], 'blocking': []})
        fs.append({'id': 'F-004', 'severity': 'medium', 'status': 'unresolved'})
        self.assertEqual(reply.gate(fs)['gate'], 'FAIL')

    def test_parse_response(self):
        text = '## F-001\n<!-- x -->\n対応: 反論\n説明: 仕様どおり\n2行目\n\n## F-002\n対応: たぶん\n説明: （ここに書く）\n'
        got = reply.parse_response(text)
        self.assertEqual(got['F-001'], {'kind': '反論', 'explanation': '仕様どおり\n2行目'})
        self.assertEqual(got['F-002'], {'kind': '', 'explanation': ''})

    def test_cloud_prompt_fence_survives_backticks(self):
        text = prompt.build(name='n', round_no=1, mode='cloud', base='a' * 40, head='b' * 40, criteria='c',
                            previous=[], responses={}, diff_stat='1 file', diff='+```\n+code\n+```')
        self.assertIn('````diff', text)

    def test_reference_only_prompt_has_no_diff(self):
        text = prompt.build(name='n', round_no=1, mode='cloud', base='a' * 40, head='b' * 40, criteria='c',
                            previous=[], responses={}, request_mode='reference-only', repo='example/repo',
                            branch='feature', compare_url='https://github.com/example/repo/compare/a...b',
                            paths=['docs/example.md'])
        self.assertIn('Compare URL', text)
        self.assertIn('example/repo', text)
        self.assertNotIn('## 差分', text)


class RepositoryTest(unittest.TestCase):
    def test_runtime_copies_are_in_sync(self):
        proc = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'sync_runtime.py'), '--check'],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_skill_frontmatter_and_versions(self):
        from qaloop import VERSION
        for skill in ('local-qa', 'cloud-qa'):
            text = (ROOT / 'skills' / skill / 'SKILL.md').read_text(encoding='utf-8')
            m = re.match(r'^---\nname: (\S+)\ndescription: (.+?)\n---\n', text, flags=re.S)
            self.assertIsNotNone(m, skill)
            self.assertEqual(m.group(1), skill)
            self.assertEqual((ROOT / 'skills' / skill / 'VERSION').read_text().strip(), VERSION)
            proc = subprocess.run([sys.executable, str(ROOT / 'skills' / skill / 'bin' / 'qa-cli'), '--version'],
                                  capture_output=True, text=True)
            self.assertIn(VERSION, proc.stdout)

    def test_stdlib_only(self):
        allowed = set(sys.stdlib_module_names) | {'qaloop'}
        for path in (ROOT / 'skills' / 'local-qa' / 'runtime' / 'qaloop').glob('*.py'):
            for mod in re.findall(r'^(?:from|import) ([a-zA-Z_]+)', path.read_text(encoding='utf-8'), flags=re.M):
                self.assertIn(mod, allowed, f'{path.name}: {mod}')


if __name__ == '__main__':
    unittest.main()
