from fastapi.testclient import TestClient

from steam_agent.api.main import app

client = TestClient(app)


def test_health():
    resposta = client.get("/health")
    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok"}


def test_cors_libera_frontend_local():
    resposta = client.options(
        "/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert resposta.headers.get("access-control-allow-origin") == "http://localhost:5173"
