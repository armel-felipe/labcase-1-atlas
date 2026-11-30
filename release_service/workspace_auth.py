"""Verify download callers against AnythingLLM workspace membership."""

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

MAX_WORKSPACE_RESPONSE_BYTES = 128 * 1024


class WorkspaceAuthorizationUnavailable(RuntimeError):
    """Raised when AnythingLLM cannot be reached for an authorization check."""


class AnythingLLMWorkspaceVerifier:
    def __init__(self, verify_url: str, workspace_slug: str, timeout: float = 5):
        if not verify_url.startswith(("http://", "https://")):
            raise ValueError("workspace verification URL must use HTTP or HTTPS")
        if not workspace_slug:
            raise ValueError("workspace slug is required")
        self.verify_url = verify_url
        self.workspace_slug = workspace_slug
        self.timeout = timeout

    def __call__(self, authorization: str) -> bool:
        if not isinstance(authorization, str) or not authorization.startswith("Bearer "):
            return False
        if not authorization[7:].strip():
            return False

        request = Request(
            self.verify_url,
            headers={"Authorization": authorization, "Accept": "application/json"},
            method="GET",
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                if response.status != 200:
                    return False
                body = response.read(MAX_WORKSPACE_RESPONSE_BYTES + 1)
        except HTTPError as error:
            if error.code in {401, 403, 404}:
                return False
            raise WorkspaceAuthorizationUnavailable from error
        except (URLError, TimeoutError, OSError) as error:
            raise WorkspaceAuthorizationUnavailable from error

        if len(body) > MAX_WORKSPACE_RESPONSE_BYTES:
            raise WorkspaceAuthorizationUnavailable("AnythingLLM workspace response was too large")
        try:
            result = json.loads(body)
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise WorkspaceAuthorizationUnavailable("AnythingLLM returned invalid workspace data") from error

        workspace = result.get("workspace") if isinstance(result, dict) else None
        return isinstance(workspace, dict) and workspace.get("slug") == self.workspace_slug
