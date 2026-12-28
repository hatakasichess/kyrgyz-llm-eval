"""The vendor adapters, with canned responses instead of the network."""

import io
import os
import tempfile
import unittest
import urllib.error
from email.message import Message
from pathlib import Path
from unittest import mock

from kyeval.__main__ import main
from kyeval.providers import VENDORS, RequestFailed, config, load_env, make, price

RESPONSES = {
    "anthropic": {
        "model": "m-1",
        "stop_reason": "end_turn",
        "content": [{"type": "thinking", "thinking": ""}, {"type": "text", "text": "Салам"}],
        "usage": {"input_tokens": 7, "output_tokens": 72},
    },
    "openai": {
        "model": "m-1",
        "status": "completed",
        "output": [
            {"type": "reasoning", "summary": []},
            {"type": "message", "content": [{"type": "output_text", "text": "Салам"}]},
        ],
        "usage": {"input_tokens": 7, "output_tokens": 72},
    },
    "google": {
        "model": "m-1",
        "status": "completed",
        "steps": [{"type": "thought"}, {"type": "model_output", "content": [{"type": "text", "text": "Салам"}]}],
        "usage": {"total_input_tokens": 7, "total_output_tokens": 23, "total_thought_tokens": 49},
    },
}
KEYS = {p.key_name: "secret-key" for p in VENDORS.values()}


def http_error(code, headers=None, body=b""):
    message = Message()
    for k, v in (headers or {}).items():
        message[k] = v
    return urllib.error.HTTPError("https://example.com", code, "", message, io.BytesIO(body))


def provider(vendor, *results):
    """A provider whose requests return or raise the given results in turn."""
    send, sleep = mock.Mock(side_effect=results), mock.Mock()
    with mock.patch.dict(os.environ, KEYS):
        return VENDORS[vendor]("model-x", "low", 4000, send, sleep), send, sleep


class Adapters(unittest.TestCase):
    def test_every_vendor_gives_the_same_answer_shape(self):
        for vendor, response in RESPONSES.items():
            with self.subTest(vendor=vendor):
                p, send, _ = provider(vendor, response)
                self.assertEqual(
                    {k: v for k, v in p.complete({}, "SYSTEM", "USER").items() if k != "stop"},
                    {"text": "Салам", "model": "m-1", "input_tokens": 7, "output_tokens": 72},
                )
                url, headers, body = send.call_args.args
                self.assertTrue(url.startswith("https://"))
                self.assertNotIn("secret-key", url)
                self.assertIn("secret-key", "".join(headers.values()))
                for part in ("SYSTEM", "USER", "model-x", "low", "4000"):
                    self.assertIn(part, str(body))

    def test_refusal_is_an_answer_and_not_an_error(self):
        refusal = RESPONSES["openai"] | {"output": [{"type": "message", "content": [{"type": "refusal", "refusal": "No"}]}]}
        self.assertEqual(provider("openai", refusal)[0].complete({}, "", "")["text"], "No")
        empty = RESPONSES["anthropic"] | {"content": [], "stop_reason": "refusal"}
        self.assertEqual(provider("anthropic", empty)[0].complete({}, "", "")["text"], "")

    def test_temporary_errors_are_retried(self):
        p, send, sleep = provider(
            "anthropic", http_error(429, {"retry-after": "7"}), urllib.error.URLError("down"), RESPONSES["anthropic"]
        )
        self.assertEqual(p.complete({}, "", "")["text"], "Салам")
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [7, 4])

    def test_lasting_errors_give_up(self):
        p, send, _ = provider("google", *[http_error(503)] * 4)
        with self.assertRaises(RequestFailed) as caught:
            p.complete({}, "", "")
        self.assertFalse(caught.exception.fatal)
        self.assertEqual(send.call_count, 4)

    def test_wrong_key_or_empty_balance_stops_the_run(self):
        for code, fatal in ((401, True), (402, True), (400, False)):
            p, send, _ = provider("openai", http_error(code, body=b"bad key secret-key"))
            with self.assertRaises(RequestFailed) as caught:
                p.complete({}, "", "")
            self.assertEqual((caught.exception.fatal, send.call_count), (fatal, 1))
            self.assertNotIn("secret-key", str(caught.exception))

    def test_unexpected_response(self):
        with self.assertRaisesRegex(RequestFailed, "unexpected response"):
            provider("anthropic", {})[0].complete({}, "", "")


class Setup(unittest.TestCase):
    def test_every_model_in_the_config_can_be_built(self):
        with mock.patch.dict(os.environ, KEYS):
            for m in config()["models"]:
                self.assertEqual(make(m["id"]).vendor, m["vendor"])

    def test_introductory_price_ends_on_its_last_day(self):
        self.assertEqual(price("gemini-3.8-flash", "2026-12-31"), (0.75, 3.75))
        self.assertEqual(price("gemini-3.8-flash", "2027-01-01"), (1.5, 7.5))
        self.assertEqual(price("gemini-3.5-flash-lite", "2026-12-31"), price("gemini-3.5-flash-lite", "2027-01-01"))
        self.assertEqual(price("fake-good"), (0, 0))

    def test_missing_key(self):
        with mock.patch.dict(os.environ, {}, clear=True), self.assertRaisesRegex(RequestFailed, "is not set"):
            make(config()["models"][0]["id"])

    def test_env_file(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {"A": "old"}, clear=True):
            path = Path(folder) / ".env"
            path.write_text("# note\nA=new\nB='x=1'\nC=\n", "utf-8")
            load_env(path)
            self.assertEqual(dict(os.environ), {"A": "old", "B": "x=1"})

    def test_a_real_model_needs_a_spending_limit(self):
        with mock.patch("kyeval.providers.post") as post, mock.patch("builtins.print") as out:
            self.assertEqual(main(["run", "--model", "all"]), 1)
        post.assert_not_called()
        self.assertIn("costs money", str(out.call_args_list))


if __name__ == "__main__":
    unittest.main()
