import unittest
from unittest.mock import patch
from service import response


class ReleaseTests(unittest.TestCase):
    def test_healthy_release(self):
        with patch.dict("os.environ", {"RELEASE_FAULT": "0", "RELEASE": "v1"}):
            self.assertEqual(response("/"), (200, "v1"))

    def test_failure_is_visible_to_users_even_when_ready(self):
        with patch.dict("os.environ", {"RELEASE_FAULT": "1"}):
            self.assertEqual(response("/health")[0], 200)
            self.assertEqual(response("/")[0], 503)
