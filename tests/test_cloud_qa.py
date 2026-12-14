"""クラウドQA: request → ChatGPTの返答をingest → 修正・回答 → request → ingest → close。"""
import json
import unittest

from helpers import Env, finding, git


def chat_reply(head: str, findings: list, summary: str = '所見') -> str:
    body = json.dumps({'head_sha': head, 'summary': summary, 'findings': findings}, ensure_ascii=False, indent=2)
    return f'レビューしました。\n\n```json\n{body}\n```\n\n以上です。'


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


if __name__ == '__main__':
    unittest.main()
