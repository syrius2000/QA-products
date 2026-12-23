"""クラウドQA: request → ChatGPTの返答をingest → 修正・回答 → request → ingest → close。"""
import json
import unittest

from helpers import Env, finding, git, run


def chat_reply(head: str, findings: list, summary: str = '所見') -> str:
    body = json.dumps({'head_sha': head, 'summary': summary, 'findings': findings}, ensure_ascii=False, indent=2)
    return f'レビューしました。\n\n```json\n{body}\n```\n\n以上です。'


def reference_reply(base: str, head: str, findings: list, *, summary: str = '所見',
                    review_status: str = 'reviewed', compared: bool = True, reviewed_paths: list[str] | None = None) -> str:
    body = json.dumps({
        'review_status': review_status,
        'base_sha': base,
        'head_sha': head,
        'access_evidence': {'compared': compared, 'reviewed_paths': reviewed_paths or ['calc.py']},
        'summary': summary,
        'findings': findings,
    }, ensure_ascii=False, indent=2)
    return f'```json\n{body}\n```'


class CloudLoopTest(unittest.TestCase):
    def setUp(self):
        self.e = Env()
        code, out = self.e.json('start', 'sub', '--mode', 'cloud', '--goal', 'sub は a - b を返す', skill='cloud-qa')
        self.assertEqual(code, 0, out)

    def tearDown(self):
        self.e.cleanup()

    def test_full_cloud_loop(self):
        code, req = self.e.json('request', 'sub', skill='cloud-qa')
        self.assertEqual(code, 0, req)
        text = self.e.qa('sub', 'r1_request.md').read_text()
        head1 = git(self.e.repo, 'rev-parse', 'HEAD')
        self.assertIn(head1, text)
        self.assertIn('+    return b - a', text)
        self.assertIn('sub は a - b を返す', text)

        # 形式違いは記録せず、ChatGPTへの修正依頼文を返す
        code, bad = self.e.json('ingest', 'sub', '-', skill='cloud-qa', stdin='よさそうです！')
        self.assertEqual(code, 3)
        self.assertIn('fix_request', bad)

        code, r1 = self.e.json('ingest', 'sub', '-', skill='cloud-qa', stdin=chat_reply(head1[:12], [finding('F-001')]))
        self.assertEqual(code, 0, r1)
        self.assertEqual(r1['gate'], 'FAIL')

        (self.e.repo / 'calc.py').write_text('def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n')
        git(self.e.repo, 'commit', '-qam', 'fix')
        path = self.e.qa('sub', 'r1_response.md')
        path.write_text(path.read_text().replace('（ここに書く）', 'a - b に修正'))
        code, req2 = self.e.json('request', 'sub', skill='cloud-qa')
        self.assertEqual(code, 0, req2)
        text2 = self.e.qa('sub', 'r2_request.md').read_text()
        self.assertIn('a - b に修正', text2)
        self.assertIn('F-001', text2)
        self.assertIn('[high] calc.py:5', text2)
        self.assertIn('sub が逆順の差を返す', text2)

        head2 = git(self.e.repo, 'rev-parse', 'HEAD')
        reply_file = self.e.tmp / 'reply.md'
        reply_file.write_text(chat_reply(head2, [finding('F-001', status='resolved')]))
        code, r2 = self.e.json('ingest', 'sub', str(reply_file), skill='cloud-qa')
        self.assertEqual((code, r2['gate']), (0, 'PASS'), r2)
        code, out = self.e.json('close', 'sub', '--decision', 'これでOK', skill='cloud-qa')
        self.assertEqual(code, 0)
        self.assertIn('クラウドQA', self.e.qa('sub', 'summary.md').read_text())

    def test_missing_previous_finding_is_invalid(self):
        self.e.json('request', 'sub', skill='cloud-qa')
        head = git(self.e.repo, 'rev-parse', 'HEAD')
        self.e.json('ingest', 'sub', '-', skill='cloud-qa', stdin=chat_reply(head, [finding('F-001')]))
        (self.e.repo / 'calc.py').write_text('x = 1\n')
        git(self.e.repo, 'commit', '-qam', 'fix')
        path = self.e.qa('sub', 'r1_response.md')
        path.write_text(path.read_text().replace('（ここに書く）', '直した'))
        self.e.json('request', 'sub', skill='cloud-qa')
        head2 = git(self.e.repo, 'rev-parse', 'HEAD')
        code, out = self.e.json('ingest', 'sub', '-', skill='cloud-qa', stdin=chat_reply(head2, [finding('F-001')]))
        self.assertEqual(code, 3)
        joined = ' '.join(out['errors'])
        self.assertIn('F-001 は既に使われたID', joined)
        self.assertIn('前回の未解決指摘 F-001 が返答にありません', joined)

    def test_ingest_without_request(self):
        code, out = self.e.json('ingest', 'sub', '-', skill='cloud-qa', stdin='{}')
        self.assertEqual(code, 2)
        self.assertIn('request', out['action'])

    def test_wrong_mode_command(self):
        code, out = self.e.json('review', 'sub', skill='cloud-qa')
        self.assertEqual(code, 2)
        self.assertIn('クラウドQA', out['message'])

    def test_reference_only_request_and_ingest(self):
        base = git(self.e.repo, 'merge-base', 'HEAD', 'origin/main')
        head = git(self.e.repo, 'rev-parse', 'HEAD')
        code, req = self.e.json('request', 'sub', '--reference-only', '--paths', 'calc.py', skill='cloud-qa')
        self.assertEqual(code, 0, req)
        self.assertEqual(req['request_mode'], 'reference-only')
        text = self.e.qa('sub', 'r1_request.md').read_text()
        self.assertIn('https://github.com/example/qa-products-dummy/compare/', text)
        self.assertIn(base, text)
        self.assertIn(head, text)
        self.assertIn('`calc.py`', text)
        self.assertNotIn('+    return b - a', text)
        self.assertIn('sub は a - b を返す', text)

        code, out = self.e.json('ingest', 'sub', '-', skill='cloud-qa',
                                stdin=reference_reply(base, head, [], review_status='not_reviewed', compared=False,
                                                      reviewed_paths=[], summary='閲覧できませんでした'))
        self.assertEqual(code, 0, out)
        self.assertEqual(out['status'], 'not_reviewed')
        status_code, status = self.e.json('status', 'sub', skill='cloud-qa')
        self.assertEqual(status_code, 0)
        self.assertEqual(status['pending']['round'], 1)
        self.assertEqual(status['reviewed_head_sha'], None)

        code, bad = self.e.json('ingest', 'sub', '-', skill='cloud-qa',
                                stdin=reference_reply(base, head, [], compared=False, reviewed_paths=['calc.py']))
        self.assertEqual(code, 3, bad)
        self.assertIn('review_status が reviewed のとき', ' '.join(bad['errors']))

        code, blank = self.e.json('ingest', 'sub', '-', skill='cloud-qa',
                                  stdin=reference_reply(base, head, [finding('F-001')], reviewed_paths=['']))
        self.assertEqual(code, 3, blank)
        self.assertIn('空文字列を含まない', ' '.join(blank['errors']))

        code, ok = self.e.json('ingest', 'sub', '-', skill='cloud-qa',
                               stdin=reference_reply(base, head, [finding('F-001')], reviewed_paths=['calc.py']))
        self.assertEqual(code, 0, ok)
        self.assertEqual(ok['gate'], 'FAIL')

    def test_reference_only_rejects_short_sha(self):
        base = git(self.e.repo, 'merge-base', 'HEAD', 'origin/main')
        head = git(self.e.repo, 'rev-parse', 'HEAD')
        code, req = self.e.json('request', 'sub', '--reference-only', skill='cloud-qa')
        self.assertEqual(code, 0, req)
        code, out = self.e.json('ingest', 'sub', '-', skill='cloud-qa',
                                stdin=reference_reply(base[:12], head[:12], [], reviewed_paths=['calc.py']))
        self.assertEqual(code, 3)
        self.assertIn('base_sha が依頼の基準SHA', ' '.join(out['errors']))
        self.assertIn('head_sha が依頼の対象SHA', ' '.join(out['errors']))

    def test_reference_only_warns_when_head_moves(self):
        base = git(self.e.repo, 'merge-base', 'HEAD', 'origin/main')
        head1 = git(self.e.repo, 'rev-parse', 'HEAD')
        code, req = self.e.json('request', 'sub', '--reference-only', skill='cloud-qa')
        self.assertEqual(code, 0, req)
        (self.e.repo / 'calc.py').write_text('def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n\n\ndef mul(a, b):\n    return a * b\n')
        git(self.e.repo, 'commit', '-qam', 'advance head')
        code, out = self.e.json('ingest', 'sub', '-', skill='cloud-qa',
                                stdin=reference_reply(base, head1, [finding('F-001')], reviewed_paths=['calc.py']))
        self.assertEqual(code, 0, out)
        self.assertIn('HEADが進んでいます', out['warning'])
        code, status = self.e.json('status', 'sub', skill='cloud-qa')
        self.assertEqual(code, 0, status)
        self.assertEqual(status['current_review_status'], 'NOT_REVIEWED')
        self.assertEqual(status['reviewed_head_sha'], head1)
        code, closed = self.e.json('close', 'sub', '--decision', 'ここで終了', skill='cloud-qa')
        self.assertEqual(code, 0, closed)
        summary = self.e.qa('sub', 'summary.md').read_text()
        self.assertIn('レビュー済みSHA時点の未解決指摘: F-001', summary)

    def test_reference_only_uses_last_reviewed_head_as_base(self):
        base = git(self.e.repo, 'merge-base', 'HEAD', 'origin/main')
        head1 = git(self.e.repo, 'rev-parse', 'HEAD')
        code, req = self.e.json('request', 'sub', '--reference-only', skill='cloud-qa')
        self.assertEqual(code, 0, req)
        code, out = self.e.json('ingest', 'sub', '-', skill='cloud-qa',
                                stdin=reference_reply(base, head1, [finding('F-001')], reviewed_paths=['calc.py']))
        self.assertEqual(code, 0, out)
        path = self.e.qa('sub', 'r1_response.md')
        path.write_text(path.read_text().replace('（ここに書く）', '修正済み'))
        (self.e.repo / 'calc.py').write_text('def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n')
        git(self.e.repo, 'commit', '-qam', 'fix sub')
        head2 = git(self.e.repo, 'rev-parse', 'HEAD')
        git(self.e.repo, 'remote', 'set-url', 'origin', str(self.e.tmp / 'origin.git'))
        git(self.e.repo, 'push', '-q', 'origin', 'feature')
        git(self.e.repo, 'remote', 'set-url', 'origin', 'https://github.com/example/qa-products-dummy.git')
        git(self.e.repo, 'fetch', '-q', str(self.e.tmp / 'origin.git'), 'refs/heads/feature:refs/remotes/origin/feature')
        code, req2 = self.e.json('request', 'sub', '--reference-only', skill='cloud-qa')
        self.assertEqual(code, 0, req2)
        self.assertEqual(req2['request_mode'], 'reference-only')
        state = json.loads(self.e.qa('sub', 'state.json').read_text())
        self.assertEqual(state['pending']['base_sha'], head1)
        self.assertEqual(state['pending']['head_sha'], head2)

    def test_status_text_after_not_reviewed(self):
        base = git(self.e.repo, 'merge-base', 'HEAD', 'origin/main')
        head = git(self.e.repo, 'rev-parse', 'HEAD')
        code, req = self.e.json('request', 'sub', '--reference-only', skill='cloud-qa')
        self.assertEqual(code, 0, req)
        code, out = self.e.json('ingest', 'sub', '-', skill='cloud-qa',
                                stdin=reference_reply(base, head, [], review_status='not_reviewed', compared=False,
                                                      reviewed_paths=[], summary='権限がありませんでした'))
        self.assertEqual(code, 0, out)
        proc = self.e.cli('status', 'sub', skill='cloud-qa')
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn('直近の未レビュー', proc.stdout)
        self.assertIn('.qa/sub/r1_reply.txt', proc.stdout)

    def test_pass_then_commit_still_stops_diff_mode_request(self):
        head = git(self.e.repo, 'rev-parse', 'HEAD')
        code, req = self.e.json('request', 'sub', skill='cloud-qa')
        self.assertEqual(code, 0, req)
        code, out = self.e.json('ingest', 'sub', '-', skill='cloud-qa', stdin=chat_reply(head, []))
        self.assertEqual((code, out['gate']), (0, 'PASS'))
        (self.e.repo / 'calc.py').write_text('def add(a, b):\n    return a + b\n\n# after pass\n')
        git(self.e.repo, 'commit', '-qam', 'after pass')
        code, out = self.e.json('request', 'sub', skill='cloud-qa')
        self.assertEqual(code, 2)
        self.assertIn('既にGate PASSです', out['message'])


if __name__ == '__main__':
    unittest.main()
