import json
import unittest
from unittest.mock import patch

from app import app


class VotingTests(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        self.client = app.test_client()

    def test_page_sets_voter_identity_and_displays_options(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn('voter_id=', response.headers['Set-Cookie'])
        self.assertIn(b'Cats', response.data)
        self.assertIn(b'Dogs', response.data)

    @patch('app.get_redis')
    def test_vote_is_queued_with_existing_voter_identity(self, get_redis):
        self.client.set_cookie('voter_id', 'test-voter')
        response = self.client.post('/', data={'vote': 'a'})
        self.assertEqual(response.status_code, 200)
        queue, payload = get_redis.return_value.rpush.call_args.args
        self.assertEqual(queue, 'votes')
        self.assertEqual(json.loads(payload), {'voter_id': 'test-voter', 'vote': 'a'})

    @patch('app.get_redis')
    def test_missing_vote_does_not_queue_a_message(self, get_redis):
        response = self.client.post('/', data={})
        self.assertEqual(response.status_code, 400)
        get_redis.return_value.rpush.assert_not_called()


if __name__ == '__main__':
    unittest.main()
