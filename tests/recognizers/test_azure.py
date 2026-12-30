import json
from unittest import TestCase
from unittest.mock import MagicMock, patch

from speech_recognition import Recognizer
from speech_recognition.audio import AudioData


def _response(body: bytes) -> MagicMock:
    response = MagicMock()
    response.read.return_value = body
    return response


RECOGNITION_RESULT = json.dumps(
    {
        "RecognitionStatus": "Success",
        "NBest": [{"Display": "Hello.", "Confidence": 0.9}],
    }
).encode("utf-8")


@patch("speech_recognition.urlopen")
class RecognizeAzureTokenCacheTestCase(TestCase):
    def setUp(self):
        self.recognizer = Recognizer()
        self.audio_data = AudioData(b"\x00\x00" * 160, 16_000, 2)

    def _fake_urlopen(self, request, timeout=None):
        url = request.full_url
        if "/sts/v1.0/issueToken" in url:
            key = request.get_header("Ocp-apim-subscription-key")
            region = url.split("//")[1].split(".")[0]
            return _response(f"token-for-{key}-{region}".encode("utf-8"))
        return _response(RECOGNITION_RESULT)

    def _recognition_authorizations(self, urlopen):
        return [
            call.args[0].get_header("Authorization")
            for call in urlopen.call_args_list
            if "/sts/v1.0/issueToken" not in call.args[0].full_url
        ]

    def test_reuses_token_for_same_key_and_location(self, urlopen):
        urlopen.side_effect = self._fake_urlopen

        self.recognizer.recognize_azure(self.audio_data, key="key-a")
        self.recognizer.recognize_azure(self.audio_data, key="key-a")

        token_requests = [
            call
            for call in urlopen.call_args_list
            if "/sts/v1.0/issueToken" in call.args[0].full_url
        ]
        self.assertEqual(len(token_requests), 1)
        self.assertEqual(
            self._recognition_authorizations(urlopen),
            ["Bearer token-for-key-a-westus"] * 2,
        )

    def test_does_not_reuse_token_for_another_key(self, urlopen):
        urlopen.side_effect = self._fake_urlopen

        self.recognizer.recognize_azure(self.audio_data, key="key-a")
        self.recognizer.recognize_azure(self.audio_data, key="key-b")

        self.assertEqual(
            self._recognition_authorizations(urlopen),
            [
                "Bearer token-for-key-a-westus",
                "Bearer token-for-key-b-westus",
            ],
        )

    def test_does_not_reuse_token_for_another_location(self, urlopen):
        urlopen.side_effect = self._fake_urlopen

        self.recognizer.recognize_azure(
            self.audio_data, key="key-a", location="westus"
        )
        self.recognizer.recognize_azure(
            self.audio_data, key="key-a", location="eastus"
        )

        self.assertEqual(
            self._recognition_authorizations(urlopen),
            [
                "Bearer token-for-key-a-westus",
                "Bearer token-for-key-a-eastus",
            ],
        )
