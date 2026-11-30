import csv
from io import BytesIO
import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from openpyxl import load_workbook

from release_service.http_api import create_server
from release_service.service import ReleaseService


class HttpApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        source = root / "source"
        storage = root / "storage"
        source.mkdir()
        (root / "guia_facilitador.md").write_text(
            "## Política de liberação de informação\nPolítica comum.\n\n"
            "### Critérios de concessão\nFinalidade e escopo.\n\n"
            "### Seis perfis e respostas\n|Stakeholder|Tendência|\n|---|---|\n|Comercial Ana Paiva|Agregado.|\n\n"
            "## Entrevistas — segredos de personagem\n- **Ana:** perfil reservado.\n\n"
            "## Eventos inesperados e evolução\nOutro conteúdo.\n",
            encoding="utf-8",
        )
        with (source / "pedidos.csv").open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["pedido_id", "data_pedido", "quantidade_pedida"])
            writer.writeheader()
            writer.writerow({"pedido_id": "P-1", "data_pedido": "2026-05-01", "quantidade_pedida": "10"})
        self.service = ReleaseService(source, storage)
        self.api_token = "a" * 48
        self.workspace_token = "workspace-jwt"
        self.workspace_access = True
        self.server = create_server("127.0.0.1", 0, self.service, self.api_token, self.verify_workspace_access)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def verify_workspace_access(self, authorization):
        return self.workspace_access and authorization == f"Bearer {self.workspace_token}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.temp.cleanup()

    def call(self, method, path, body=None, headers=None, expect_error=None):
        data = json.dumps(body).encode() if body is not None else None
        request_headers = dict(headers or {})
        if data is not None:
            request_headers.setdefault("Content-Type", "application/json")
        request = Request(self.base + path, data=data, method=method, headers=request_headers)
        try:
            with urlopen(request, timeout=3) as response:
                return response.status, response.headers, response.read()
        except HTTPError as error:
            if expect_error is not None:
                self.assertEqual(error.code, expect_error)
                return error.code, error.headers, error.read()
            raise

    def request_body(self):
        return {
            "origin_thread_id": "thread-1",
            "requester_id": "consultor-ana",
            "workspace": "Case Atlas",
            "file": "pedidos.csv",
            "purpose": "investigar atrasos",
            "columns": ["pedido_id", "data_pedido"],
        }

    def test_mutations_require_api_bearer_token(self):
        self.call("POST", "/v1/requests", self.request_body(), expect_error=401)

        status, _, body = self.call("POST", "/v1/requests", self.request_body(), {"Authorization": f"Bearer {self.api_token}"})

        self.assertEqual(status, 201)
        request_id = json.loads(body)["request_id"]
        self.assertEqual(json.loads(body)["status"], "pending")
        _, _, status_body = self.call("GET", f"/v1/requests/{request_id}", headers={"Authorization": f"Bearer {self.api_token}"})
        self.assertEqual(json.loads(status_body)["origin_thread_id"], "thread-1")
        self.assertEqual(json.loads(status_body)["requester_id"], "consultor-ana")

    def test_download_requires_authenticated_anythingllm_workspace_membership(self):
        _, _, body = self.call("POST", "/v1/requests", self.request_body(), {"Authorization": f"Bearer {self.api_token}"})
        request_id = json.loads(body)["request_id"]
        decision = {"outcome": "complete", "reason": "escopo necessário", "scope": {"file": "pedidos.csv", "columns": ["pedido_id", "data_pedido"]}}
        decision_path = f"/v1/requests/{request_id}/decision"
        _, _, decision_body = self.call(
            "POST", decision_path, {"facilitator": decision, "stakeholder": decision},
            {"Authorization": f"Bearer {self.api_token}"},
        )
        release_id = json.loads(decision_body)["release_id"]

        self.call("GET", f"/v1/releases/{release_id}/download", expect_error=401)
        self.call("GET", f"/v1/releases/{release_id}/download", headers={"X-Case-Atlas-Gateway-Token": "d" * 48}, expect_error=401)
        self.workspace_access = False
        self.call("GET", f"/v1/releases/{release_id}/download", headers={"Authorization": f"Bearer {self.workspace_token}"}, expect_error=403)
        self.workspace_access = True
        status, headers, content = self.call("GET", f"/v1/releases/{release_id}/download", headers={"Authorization": f"Bearer {self.workspace_token}"})

        self.assertEqual(status, 200)
        self.assertEqual(headers["Content-Type"], "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        self.assertIn(".xlsx", headers["Content-Disposition"])
        workbook = load_workbook(BytesIO(content), read_only=True, data_only=True)
        self.assertEqual(list(workbook.active.iter_rows(values_only=True)), [("pedido_id", "data_pedido"), ("P-1", "2026-05-01")])
        workbook.close()

    def test_browser_link_returns_same_origin_downloader_shell(self):
        status, headers, content = self.call(
            "GET", f"/v1/releases/{'a' * 32}/download",
            headers={"Accept": "text/html"},
        )
        page = content.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertTrue(headers["Content-Type"].startswith("text/html"))
        self.assertIn("anythingllm_authToken", page)
        self.assertIn("Authorization", page)
        self.assertIn("fetch(location.pathname", page)

    def test_bad_json_and_unknown_routes_return_client_errors(self):
        request = Request(self.base + "/v1/requests", data=b"{bad", method="POST", headers={"Authorization": f"Bearer {self.api_token}", "Content-Type": "application/json"})
        with self.assertRaises(HTTPError) as caught:
            urlopen(request, timeout=3)
        self.assertEqual(caught.exception.code, 400)
        self.call("GET", "/v1/unknown", expect_error=404)

    def test_unknown_request_and_release_ids_return_not_found(self):
        auth = {"Authorization": f"Bearer {self.api_token}"}
        unknown_id = "f" * 32
        self.call("GET", f"/v1/requests/{unknown_id}", headers=auth, expect_error=404)
        self.call("GET", f"/v1/releases/{unknown_id}/download", headers={"Authorization": f"Bearer {self.workspace_token}"}, expect_error=404)

    def test_decision_context_requires_api_auth_and_returns_selected_persona_only(self):
        body = {"stakeholder_id": "ana", "file": "pedidos.csv"}
        self.call("POST", "/v1/decision-context", body, expect_error=401)

        status, _, result = self.call("POST", "/v1/decision-context", body, {"Authorization": f"Bearer {self.api_token}"})
        decoded = json.loads(result)
        self.assertEqual(status, 200)
        self.assertIn("Política comum", decoded["policy"])
        self.assertIn("perfil reservado", decoded["stakeholder_profile"])
        self.assertEqual(decoded["available_columns"], ["pedido_id", "linha_pedido_id", "cliente_id", "sku_id", "data_pedido", "data_prometida", "quantidade_pedida", "preco_unitario", "canal", "pedido_abertura"])

    def test_revoked_release_returns_gone(self):
        _, _, body = self.call("POST", "/v1/requests", self.request_body(), {"Authorization": f"Bearer {self.api_token}"})
        request_id = json.loads(body)["request_id"]
        decision = {"outcome": "complete", "reason": "escopo necessário", "scope": {"file": "pedidos.csv", "columns": ["pedido_id", "data_pedido"]}}
        _, _, body = self.call("POST", f"/v1/requests/{request_id}/decision", {"facilitator": decision, "stakeholder": decision}, {"Authorization": f"Bearer {self.api_token}"})
        release_id = json.loads(body)["release_id"]
        auth = {"Authorization": f"Bearer {self.api_token}"}
        self.call("POST", f"/v1/releases/{release_id}/revoke", {}, auth)

        self.call("GET", f"/v1/releases/{release_id}/download", headers={"Authorization": f"Bearer {self.workspace_token}"}, expect_error=410)


if __name__ == "__main__":
    unittest.main()
