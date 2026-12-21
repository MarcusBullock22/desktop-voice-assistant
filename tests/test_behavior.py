from unittest import TestCase
from unittest.mock import Mock

from voice.responses import generate_gpt_response


class ResponseTests(TestCase):
    def test_single_request(self):
        client = Mock()
        client.responses.create.return_value.output_text = "answer"
        self.assertEqual(generate_gpt_response("question", client), "answer")
        client.responses.create.assert_called_once()
        self.assertFalse(client.responses.create.call_args.kwargs["store"])
