from functools import partial

import httpx
import pytest

from examples.common.live import Config
from qca import AsyncForward, AsyncManaged, AsyncServiceAccountCredential, Forward, Managed, ServiceAccountCredential


@pytest.fixture(autouse=True)
def clean_auth_env(monkeypatch):
    for name in (
        "QODER_AUTH_MODE",
        "QODER_SA_KEY",
        "QODER_ACCESS_TOKEN",
        "QODER_SA_REGION",
        "QODER_PAT",
        "QODER_FORWARD_PAT",
        "QODER_MANAGED_PAT",
        "QODER_FORWARD_BASE_URL",
        "QODER_MANAGED_BASE_URL",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("QODER_PAT", "ambient-pat")


@pytest.mark.parametrize("mode,client_type", [("forward", Forward), ("managed", Managed)])
@pytest.mark.parametrize("auth_mode", ["pat", "sa"])
def test_examples_send_selected_token(mode, client_type, auth_mode, monkeypatch, tmp_path):
    monkeypatch.setenv("QODER_AUTH_MODE", auth_mode)
    monkeypatch.setenv("QODER_ACCESS_TOKEN", "static-sat")
    requests = []

    def respond(request):
        requests.append(request)
        return httpx.Response(200, json={"data": []})

    config = Config.load(mode, env_file=tmp_path / "missing.env")
    with config.open_client(
        partial(client_type, http_client=httpx.Client(transport=httpx.MockTransport(respond)))
    ) as client:
        client.models.list()
    assert requests[0].headers["Authorization"] == f"Bearer {'static-sat' if auth_mode == 'sa' else 'ambient-pat'}"
    assert "static-sat" not in repr(config)


@pytest.mark.parametrize("values", [{}, {"QODER_SA_KEY": "key", "QODER_ACCESS_TOKEN": "sat"}])
def test_sa_examples_fail_instead_of_falling_back_to_pat(values, monkeypatch, tmp_path):
    monkeypatch.setenv("QODER_AUTH_MODE", "sa")
    for name, value in values.items():
        monkeypatch.setenv(name, value)
    with pytest.raises(ValueError, match="exactly one"):
        Config.load("forward", env_file=tmp_path / "missing.env")


@pytest.mark.parametrize("is_async", [False, True])
@pytest.mark.parametrize(
    "mode,client_type,async_client_type", [("forward", Forward, AsyncForward), ("managed", Managed, AsyncManaged)]
)
async def test_example_key_exchange_uses_selected_region_and_closes_credential(
    is_async,
    mode,
    client_type,
    async_client_type,
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv("QODER_AUTH_MODE", "sa")
    monkeypatch.setenv("QODER_SA_KEY", "test-key")
    monkeypatch.setenv("QODER_SA_REGION", "global")
    requests = []

    def respond(request):
        requests.append(request)
        if request.url.path.endswith("/exchange"):
            return httpx.Response(
                200, json={"access_token": "exchanged-sat", "token_type": "Bearer", "expires_in": 3600}
            )
        return httpx.Response(200, json={"data": []})

    config = Config.load(mode, env_file=tmp_path / "missing.env")
    transport = httpx.MockTransport(respond)
    if is_async:
        monkeypatch.setattr(
            "examples.common.live.AsyncServiceAccountCredential",
            partial(AsyncServiceAccountCredential, http_client=httpx.AsyncClient(transport=transport)),
        )
        async with config.open_async_client(
            partial(async_client_type, http_client=httpx.AsyncClient(transport=transport))
        ) as client:
            credential = client.credential
            await client.models.list()
        with pytest.raises(RuntimeError, match="closed"):
            await credential.get_token()
    else:
        monkeypatch.setattr(
            "examples.common.live.ServiceAccountCredential",
            partial(ServiceAccountCredential, http_client=httpx.Client(transport=transport)),
        )
        with config.open_client(partial(client_type, http_client=httpx.Client(transport=transport))) as client:
            credential = client.credential
            client.models.list()
        with pytest.raises(RuntimeError, match="closed"):
            credential.get_token()
    assert [r.headers["Authorization"] for r in requests] == ["Bearer test-key", "Bearer exchanged-sat"]
    assert [r.url.host for r in requests] == ["openapi.qoder.sh", "api.qoder.com"]


@pytest.mark.parametrize("is_async", [False, True])
@pytest.mark.parametrize("direct", [False, True], ids=["shared-sat", "managed-direct"])
@pytest.mark.parametrize("region", ["cn", "global"])
async def test_sa_key_example_direct_or_shared_sat(is_async, direct, region, monkeypatch, capsys):
    from examples.auth import sa_key

    monkeypatch.setenv("QODER_SA_KEY", "test-direct-key")
    monkeypatch.setenv("QODER_SA_REGION", region)
    requests = []
    clients = []
    exchange_clients = []

    def respond(request):
        requests.append(request)
        if request.url.path.endswith("/exchange"):
            assert not direct
            return httpx.Response(
                200, json={"access_token": "test-shared-sat", "token_type": "Bearer", "expires_in": 3600}
            )
        return httpx.Response(200, json={"data": []})

    def client_factory(client_type, **options):
        http = (httpx.AsyncClient if is_async else httpx.Client)(transport=httpx.MockTransport(respond))
        client = client_type(http_client=http, **options)
        clients.append(client)
        return client

    def credential_factory(**options):
        assert not direct
        http = (httpx.AsyncClient if is_async else httpx.Client)(transport=httpx.MockTransport(respond))
        exchange_clients.append(http)
        return (AsyncServiceAccountCredential if is_async else ServiceAccountCredential)(http_client=http, **options)

    monkeypatch.setattr(
        sa_key,
        "AsyncManaged" if is_async else "Managed",
        partial(client_factory, AsyncManaged if is_async else Managed),
    )
    monkeypatch.setattr(
        sa_key,
        "AsyncForward" if is_async else "Forward",
        partial(client_factory, AsyncForward if is_async else Forward),
    )
    monkeypatch.setattr(
        sa_key, "AsyncServiceAccountCredential" if is_async else "ServiceAccountCredential", credential_factory
    )
    try:
        if is_async:
            await sa_key.async_main(managed_direct=direct)
        else:
            sa_key.main(managed_direct=direct)
        assert all(client.is_closed() for client in clients)
    finally:
        for http in exchange_clients:
            await http.aclose() if is_async else http.close()
    host = "api.qoder.com.cn" if region == "cn" else "api.qoder.com"
    if direct:
        assert [(request.method, request.url.host, request.url.path) for request in requests] == [
            ("GET", host, "/api/v1/cloud/agents")
        ]
        assert requests[0].headers["authorization"] == "Bearer test-direct-key"
    else:
        exchange_host = "openapi.qoder.com.cn" if region == "cn" else "openapi.qoder.sh"
        assert [request.url.host for request in requests] == [exchange_host, host, host]
        assert [request.headers["authorization"] for request in requests] == [
            "Bearer test-direct-key",
            "Bearer test-shared-sat",
            "Bearer test-shared-sat",
        ]
        assert [request.url.path for request in requests[1:]] == ["/api/v1/forward/templates", "/api/v1/cloud/agents"]
    output = capsys.readouterr()
    assert "test-direct-key" not in output.out + output.err
    assert "test-shared-sat" not in output.out + output.err
