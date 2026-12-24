import io
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
import chat


class TerminalTest(unittest.TestCase):
    @patch('chat.time.sleep')
    @patch('chat.post')
    def test_session(self, post, sleep):
        post.side_effect = [
            dict(verification_uri='https://microsoft.com/devicelogin', user_code='TEST',
                 device_code='mock', expires_in=900),
            dict(error='authorization_pending'), dict(error='slow_down'), dict(access_token='mock-token'),
            dict(id='one'), dict(messages=[dict(text='第一答')]),
            dict(messages=[dict(text='第二答')]), dict(id='two'), dict(messages=[dict(text='新回答')])]
        with patch('builtins.input', side_effect=['你好', '继续', '/new', '重来', '/exit']), patch('sys.stdout', new_callable=io.StringIO) as out:
            chat.chat(chat.login('test'))
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [5, 5, 10])
        calls = post.call_args_list
        self.assertEqual(calls[5].args[0], calls[6].args[0])
        self.assertEqual(calls[8].args[0], chat.GRAPH + '/two/chat')
        self.assertEqual(calls[6].args[1]['message']['text'], '继续')
        for answer in ('第一答', '第二答', '新回答'):
            self.assertIn(answer, out.getvalue())
        self.assertNotIn('mock-token', out.getvalue())

    @patch('chat.build_opener')
    def test_denied(self, opener):
        opener.return_value.open.side_effect = HTTPError(chat.GRAPH, 403, 'denied', {}, None)
        with self.assertRaisesRegex(RuntimeError, 'HTTP 403'):
            chat.post(chat.GRAPH, {}, 'mock-token')

    @patch('chat.post', return_value={'id': 'one', 'messages': []})
    def test_empty(self, post):
        with patch('builtins.input', return_value='test'), self.assertRaises(RuntimeError):
            chat.chat('mock-token')

    @patch('chat.proxy', 'http://127.0.0.1:7890')
    @patch('chat.build_opener')
    def test_proxy_denied(self, opener):
        opener.return_value.open.side_effect = chat.URLError('Tunnel connection failed: 403 Forbidden')
        with self.assertRaisesRegex(RuntimeError, 'graph.microsoft.com，CONNECT HTTP 403'):
            chat.post(chat.GRAPH, {}, 'mock-token')
