import json
import unittest
from unittest.mock import patch
from urllib.error import URLError

from release_service.workspace_auth import (
    AnythingLLMWorkspaceVerifier,
    WorkspaceAuthorizationUnavailable,
)


class Response:
    status = 200

    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self, limit):
        return self.payload[:limit]


class WorkspaceAuthTests(unittest.TestCase):
    def setUp(self):
        self.verifier = AnythingLLMWorkspaceVerifier(
            "http://anythingllm:3001/api/workspace/case_atlas", "case_atlas"
        )

    @patch("release_service.workspace_auth.urlopen")
    def test_forwards_bearer_to_anythingllm_and_checks_target_workspace(self, urlopen):
        urlopen.return_value = Response({"workspace": {"slug": "case_atlas"}})

        self.assertTrue(self.verifier("Bearer user-jwt"))
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "http://anythingllm:3001/api/workspace/case_atlas")
        self.assertEqual(request.get_header("Authorization"), "Bearer user-jwt")

    @patch("release_service.workspace_auth.urlopen")
    def test_denies_users_without_workspace_membership(self, urlopen):
        urlopen.return_value = Response({"workspace": None})

        self.assertFalse(self.verifier("Bearer valid-user-without-workspace"))

    @patch("release_service.workspace_auth.urlopen")
    def test_does_not_call_anythingllm_without_a_bearer_token(self, urlopen):
        self.assertFalse(self.verifier(""))
        self.assertFalse(self.verifier("Basic credentials"))
        urlopen.assert_not_called()

    @patch("release_service.workspace_auth.urlopen", side_effect=URLError("offline"))
    def test_fails_closed_when_anythingllm_is_unavailable(self, _urlopen):
        with self.assertRaises(WorkspaceAuthorizationUnavailable):
            self.verifier("Bearer user-jwt")


if __name__ == "__main__":
    unittest.main()
