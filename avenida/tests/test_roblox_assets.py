"""tools/roblox_assets.py sem rede: pedido multipart, espera da operação e arquivos de IDs.

Tudo roda com respostas falsas (FakeHttp); nenhum teste fala com a Open Cloud.
"""
import json
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools"))

import roblox_assets as ra  # noqa: E402


class FakeHttp:
    """Grava cada pedido e devolve as respostas da fila, na ordem."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, method, url, body=None, headers=None):
        self.calls.append({"method": method, "url": url, "body": body, "headers": dict(headers or {})})
        if not self.responses:
            raise AssertionError(f"pedido a mais: {method} {url}")
        return self.responses.pop(0)


def no_sleep(_seconds):
    pass


def parts_of(body, content_type):
    """Divide um corpo multipart em [(cabeçalhos, conteúdo)]."""
    boundary = content_type.split("boundary=", 1)[1]
    sep = b"--" + boundary.encode()
    assert body.endswith(sep + b"--\r\n")
    chunks = body.split(sep)[1:-1]
    result = []
    for chunk in chunks:
        assert chunk.startswith(b"\r\n") and chunk.endswith(b"\r\n")
        head, content = chunk[2:-2].split(b"\r\n\r\n", 1)
        result.append((head.decode(), content))
    return result


# ---------------------------------------------------------------------------
# criador e pedido
# ---------------------------------------------------------------------------

def test_parse_creator():
    assert ra.parse_creator("group:869887016") == {"groupId": "869887016"}
    assert ra.parse_creator("user:42") == {"userId": "42"}
    for bad in ("869887016", "team:1", "group:abc", "group:"):
        with pytest.raises(ValueError):
            ra.parse_creator(bad)


def test_multipart_has_request_json_and_file():
    request = ra.asset_request("Image", "taco_madeira", {"groupId": "869887016"})
    body, ctype = ra.build_multipart(request, "taco_madeira.png", b"\x89PNG fake", "image/png", boundary="BOUNDARY123")
    assert ctype == "multipart/form-data; boundary=BOUNDARY123"
    (head1, json_bytes), (head2, file_bytes) = parts_of(body, ctype)
    assert 'name="request"' in head1
    sent = json.loads(json_bytes)
    assert sent == {
        "assetType": "Image",
        "displayName": "Avenida - taco_madeira",
        "description": "Avenida do Assalto",
        "creationContext": {"creator": {"groupId": "869887016"}},
    }
    assert 'name="fileContent"' in head2 and 'filename="taco_madeira.png"' in head2
    assert "Content-Type: image/png" in head2
    assert file_bytes == b"\x89PNG fake"


def test_content_types():
    assert ra.content_type("a/b/x.png") == "image/png"
    assert ra.content_type("x.JPG") == "image/jpeg"
    assert ra.content_type("Chinelo.fbx") == "model/fbx"
    with pytest.raises(ValueError):
        ra.content_type("notes.txt")


def test_create_asset_posts_without_printing_key(monkeypatch):
    monkeypatch.delenv("ROBLOX_API_KEY", raising=False)
    http = FakeHttp([(200, {"path": "operations/op1", "operationId": "op1", "done": False})])
    op = ra.create_asset(http, "Image", "pecas", "pecas.png", b"png", {"groupId": "1"})
    assert op["operationId"] == "op1"
    call = http.calls[0]
    assert call["method"] == "POST" and call["url"] == "https://apis.roblox.com/assets/v1/assets"
    assert call["headers"]["Content-Type"].startswith("multipart/form-data; boundary=")
    # sem chave no ambiente, o proxy da sessão põe a chave: o script não manda nenhuma
    assert "x-api-key" not in {k.lower() for k in call["headers"]}


def test_create_asset_uses_env_key(monkeypatch):
    monkeypatch.setenv("ROBLOX_API_KEY", "local-test-key")
    http = FakeHttp([(200, {"operationId": "op1", "done": False})])
    ra.create_asset(http, "Image", "pecas", "pecas.png", b"png", {"groupId": "1"})
    assert http.calls[0]["headers"]["x-api-key"] == "local-test-key"


def test_create_asset_error_keeps_status_and_body():
    http = FakeHttp([(403, {"code": "PERMISSION_DENIED", "message": "nope"})])
    with pytest.raises(ra.ApiError) as err:
        ra.create_asset(http, "Image", "pecas", "pecas.png", b"png", {"groupId": "1"})
    assert err.value.status == 403
    assert "PERMISSION_DENIED" in str(err.value)


# ---------------------------------------------------------------------------
# espera da operação
# ---------------------------------------------------------------------------

def test_wait_operation_polls_until_done():
    http = FakeHttp([
        (200, {"path": "operations/op1", "done": False}),
        (200, {"path": "operations/op1", "done": False}),
        (200, {"path": "operations/op1", "done": True, "response": {"assetId": "1234567", "assetType": "Image"}}),
    ])
    slept = []
    asset_id = ra.wait_operation(http, {"path": "operations/op1", "operationId": "op1", "done": False}, sleep=slept.append)
    assert asset_id == "1234567"
    assert [c["url"] for c in http.calls] == ["https://apis.roblox.com/assets/v1/operations/op1"] * 3
    assert all(c["method"] == "GET" for c in http.calls)
    assert len(slept) == 3 and all(s >= 1 for s in slept)  # no máximo 1 pedido por segundo


def test_wait_operation_already_done_needs_no_poll():
    http = FakeHttp([])
    op = {"operationId": "op9", "done": True, "response": {"assetId": "99"}}
    assert ra.wait_operation(http, op, sleep=no_sleep) == "99"
    assert http.calls == []


def test_wait_operation_error_and_timeout():
    http = FakeHttp([(200, {"done": True, "error": {"code": 3, "message": "moderated"}})])
    with pytest.raises(ra.ApiError, match="moderated"):
        ra.wait_operation(http, {"operationId": "op1", "done": False}, sleep=no_sleep)
    http = FakeHttp([(200, {"done": False})] * 3)
    with pytest.raises(ra.ApiError, match="tempo"):
        ra.wait_operation(http, {"operationId": "op1", "done": False}, sleep=no_sleep, max_polls=3)


# ---------------------------------------------------------------------------
# AssetIds.luau
# ---------------------------------------------------------------------------

def test_asset_ids_file_round_trip_sorted():
    ids = {"taco_madeira": "rbxassetid://3", "chinelo": "rbxassetid://1", "pecas": "rbxassetid://2"}
    text = ra.render_asset_ids(ids)
    assert text.index("chinelo") < text.index("pecas") < text.index("taco_madeira")
    assert '\tchinelo = "rbxassetid://1",' in text
    assert text.rstrip().endswith("return AssetIds")
    assert ra.parse_asset_ids(text) == ids
    assert ra.render_asset_ids(ra.parse_asset_ids(text)) == text


def test_parse_asset_ids_empty_file():
    assert ra.parse_asset_ids("local AssetIds: { [string]: string } = {}\n\nreturn AssetIds\n") == {}


def make_files(folder, names, ext=".png"):
    os.makedirs(folder, exist_ok=True)
    for name in names:
        with open(os.path.join(folder, name + ext), "wb") as f:
            f.write(b"data-" + name.encode())


def upload_responses(asset_ids):
    out = []
    for i, asset_id in enumerate(asset_ids):
        out.append((200, {"path": f"operations/op{i}", "operationId": f"op{i}", "done": False}))
        out.append((200, {"done": True, "response": {"assetId": asset_id}}))
    return out


def test_upload_folder_skips_existing_and_is_idempotent(tmp_path):
    icons = tmp_path / "icons"
    make_files(str(icons), ["pecas", "chinelo", "malote"])
    out = tmp_path / "AssetIds.luau"
    out.write_text(ra.render_asset_ids({"chinelo": "rbxassetid://111"}))

    http = FakeHttp(upload_responses(["222", "333"]))
    done = ra.upload_folder(http, str(icons), "image", {"groupId": "869887016"}, str(out), sleep=no_sleep)
    assert done == {"malote": "222", "pecas": "333"}  # ordem alfabética, sem o que já tinha ID
    posts = [c for c in http.calls if c["method"] == "POST"]
    assert len(posts) == 2
    text = out.read_text()
    assert ra.parse_asset_ids(text) == {
        "chinelo": "rbxassetid://111",
        "malote": "rbxassetid://222",
        "pecas": "rbxassetid://333",
    }

    again = FakeHttp([])
    assert ra.upload_folder(again, str(icons), "image", {"groupId": "869887016"}, str(out), sleep=no_sleep) == {}
    assert again.calls == []
    assert out.read_text() == text


def test_upload_folder_only_and_limit(tmp_path):
    icons = tmp_path / "icons"
    make_files(str(icons), ["pecas", "chinelo", "malote"])
    out = tmp_path / "AssetIds.luau"
    http = FakeHttp(upload_responses(["5"]))
    done = ra.upload_folder(http, str(icons), "image", {"groupId": "1"}, str(out), only=["pecas"], sleep=no_sleep)
    assert done == {"pecas": "5"}
    http = FakeHttp(upload_responses(["6"]))
    done = ra.upload_folder(http, str(icons), "image", {"groupId": "1"}, str(out), limit=1, sleep=no_sleep)
    assert done == {"chinelo": "6"}


def test_upload_folder_saves_progress_before_error(tmp_path):
    icons = tmp_path / "icons"
    make_files(str(icons), ["a_um", "b_dois"])
    out = tmp_path / "AssetIds.luau"
    http = FakeHttp(upload_responses(["7"]) + [(401, {"message": "Invalid API Key"})])
    with pytest.raises(ra.ApiError) as err:
        ra.upload_folder(http, str(icons), "image", {"groupId": "1"}, str(out), sleep=no_sleep)
    assert err.value.status == 401
    assert ra.parse_asset_ids(out.read_text()) == {"a_um": "rbxassetid://7"}


# ---------------------------------------------------------------------------
# Config.Models (modelos 3D)
# ---------------------------------------------------------------------------

CONFIG_SAMPLE = """local Config = {}

Config.Sounds = { Hit = "" }

Config.Models = {
	TacoMadeira = 0,
	Chinelo = 555,
}

Config.Analytics = {
	Enabled = true,
}

return Config
"""


def test_config_models_update_sorted_and_keeps_rest():
    text = ra.update_config_models(CONFIG_SAMPLE, {"Pistola": "777"})
    assert ra.parse_config_models(text) == {"Chinelo": 555, "Pistola": 777, "TacoMadeira": 0}
    block = text[text.index("Config.Models = {"):text.index("Config.Analytics")]
    assert block.index("Chinelo") < block.index("Pistola") < block.index("TacoMadeira")
    assert 'Config.Sounds = { Hit = "" }' in text and "Enabled = true," in text
    assert ra.update_config_models(text, {}) == text


def test_upload_models_skips_nonzero(tmp_path):
    out_dir = tmp_path / "out"
    make_files(str(out_dir), ["Chinelo", "TacoMadeira"], ext=".fbx")
    (out_dir / "Chinelo.png").write_bytes(b"preview")  # prévia não é enviada
    config = tmp_path / "Config.luau"
    config.write_text(CONFIG_SAMPLE)
    http = FakeHttp(upload_responses(["888"]))
    done = ra.upload_folder(http, str(out_dir), "model", {"groupId": "1"}, str(config), sleep=no_sleep)
    assert done == {"TacoMadeira": "888"}
    sent = parts_of(http.calls[0]["body"], http.calls[0]["headers"]["Content-Type"])
    assert json.loads(sent[0][1])["assetType"] == "Model"
    assert "Content-Type: model/fbx" in sent[1][0]
    assert ra.parse_config_models(config.read_text()) == {"Chinelo": 555, "TacoMadeira": 888}


def test_every_model_number_lives_in_the_block_the_tool_reads():
    """Um `Config.Models.X = 0` solto, fora da tabela, roda depois dela: o número que o envio grava lá dentro voltaria a ser 0 no jogo."""
    src = os.path.join(REPO, "avenida", "src")
    for folder, _, names in os.walk(src):
        for name in names:
            if name.endswith(".luau"):
                with open(os.path.join(folder, name), encoding="utf-8") as f:
                    assert not re.findall(r"(?m)^\s*Config\.Models\.\w+ = .*$", f.read()), name


# ---------------------------------------------------------------------------
# update: versão nova do mesmo asset (PATCH)
# ---------------------------------------------------------------------------

def test_update_asset_patches_same_id_with_multipart(monkeypatch):
    monkeypatch.delenv("ROBLOX_API_KEY", raising=False)
    http = FakeHttp([(200, {"path": "operations/op1", "operationId": "op1", "done": False})])
    op = ra.update_asset(http, "555", "Chinelo.fbx", b"FBXDATA")
    assert op["operationId"] == "op1"
    call = http.calls[0]
    assert call["method"] == "PATCH" and call["url"] == "https://apis.roblox.com/assets/v1/assets/555"
    assert call["headers"]["Content-Type"].startswith("multipart/form-data; boundary=")
    assert "x-api-key" not in {k.lower() for k in call["headers"]}
    (head1, json_bytes), (head2, file_bytes) = parts_of(call["body"], call["headers"]["Content-Type"])
    assert 'name="request"' in head1 and json.loads(json_bytes) == {"assetId": "555"}
    assert 'name="fileContent"' in head2 and 'filename="Chinelo.fbx"' in head2
    assert "Content-Type: model/fbx" in head2 and file_bytes == b"FBXDATA"


def test_update_asset_error_keeps_status():
    http = FakeHttp([(400, {"code": "INVALID_ARGUMENT", "message": "no versions for Model"})])
    with pytest.raises(ra.ApiError) as err:
        ra.update_asset(http, "555", "Chinelo.fbx", b"x")
    assert err.value.status == 400 and "INVALID_ARGUMENT" in str(err.value)


def test_update_folder_only_known_ids_keeps_config(tmp_path):
    out_dir = tmp_path / "out"
    make_files(str(out_dir), ["Chinelo", "TacoMadeira", "Pistola"], ext=".fbx")
    config = tmp_path / "Config.luau"
    config.write_text(CONFIG_SAMPLE)  # Chinelo = 555, TacoMadeira = 0; Pistola nem existe
    http = FakeHttp([(200, {"operationId": "op1", "done": True, "response": {"assetId": "555"}})])
    done = ra.update_folder(http, str(out_dir), "model", str(config), sleep=no_sleep)
    assert done == {"Chinelo": "555"}  # só quem já tem ID; TacoMadeira (0) e Pistola (sem entrada) ficam de fora
    assert [c["method"] for c in http.calls] == ["PATCH"]
    assert http.calls[0]["url"].endswith("/assets/555")
    assert config.read_text() == CONFIG_SAMPLE  # os IDs não mudam


def test_update_folder_only_filter_and_changed_id_is_an_error(tmp_path):
    out_dir = tmp_path / "out"
    make_files(str(out_dir), ["Chinelo", "Pistola"], ext=".fbx")
    config = tmp_path / "Config.luau"
    config.write_text(CONFIG_SAMPLE.replace("TacoMadeira = 0,", "Pistola = 9,"))
    http = FakeHttp([(200, {"operationId": "op2", "done": True, "response": {"assetId": "9"}})])
    done = ra.update_folder(http, str(out_dir), "model", str(config), only=["Pistola"], sleep=no_sleep)
    assert done == {"Pistola": "9"} and http.calls[0]["url"].endswith("/assets/9")
    http = FakeHttp([(200, {"operationId": "op3", "done": True, "response": {"assetId": "12345"}})])
    with pytest.raises(ra.ApiError):
        ra.update_folder(http, str(out_dir), "model", str(config), only=["Chinelo"], sleep=no_sleep)


# ---------------------------------------------------------------------------
# --kind audio: os sons de cada lugar (Task 23), IDs no AssetIds.luau com a chave som_<nome>
# ---------------------------------------------------------------------------

def test_audio_content_types_and_kind():
    assert ra.content_type("sons/praia.mp3") == "audio/mpeg"
    assert ra.content_type("sons/praia.OGG") == "audio/ogg"
    assert ra.KIND_EXTENSIONS["audio"] == (".mp3", ".ogg")
    assert ra.KIND_ASSET_TYPE["audio"] == "Audio"
    assert ra.id_key("audio", "praia") == "som_praia"
    assert ra.id_key("image", "chinelo") == "chinelo" and ra.id_key("model", "Chinelo") == "Chinelo"


def test_upload_audio_writes_som_keys_and_is_idempotent(tmp_path):
    sons = tmp_path / "sons"
    make_files(str(sons), ["praca", "neon"], ext=".ogg")
    make_files(str(sons), ["boing"], ext=".mp3")
    make_files(str(sons / "originais"), ["praca", "neon"], ext=".mp3")  # os originais ficam numa subpasta: não sobem
    (sons / "make.py").write_text("# o script que faz os laços\n")
    out = tmp_path / "AssetIds.luau"
    out.write_text(ra.render_asset_ids({"chinelo": "rbxassetid://111"}))

    http = FakeHttp(upload_responses(["21", "22", "23"]))
    done = ra.upload_folder(http, str(sons), "audio", {"groupId": "869887016"}, str(out), sleep=no_sleep)
    assert done == {"som_boing": "21", "som_neon": "22", "som_praca": "23"}  # ordem alfabética
    posts = [c for c in http.calls if c["method"] == "POST"]
    assert len(posts) == 3
    sent = parts_of(posts[1]["body"], posts[1]["headers"]["Content-Type"])
    request = json.loads(sent[0][1])
    assert request["assetType"] == "Audio" and request["displayName"] == "Avenida - som_neon"
    assert request["creationContext"] == {"creator": {"groupId": "869887016"}}
    assert 'filename="neon.ogg"' in sent[1][0] and "Content-Type: audio/ogg" in sent[1][0]
    assert sent[1][1] == b"data-neon"
    boing = parts_of(posts[0]["body"], posts[0]["headers"]["Content-Type"])
    assert "Content-Type: audio/mpeg" in boing[1][0]
    text = out.read_text()
    assert ra.parse_asset_ids(text) == {
        "chinelo": "rbxassetid://111",
        "som_boing": "rbxassetid://21",
        "som_neon": "rbxassetid://22",
        "som_praca": "rbxassetid://23",
    }

    again = FakeHttp([])
    assert ra.upload_folder(again, str(sons), "audio", {"groupId": "869887016"}, str(out), sleep=no_sleep) == {}
    assert again.calls == [] and out.read_text() == text


def test_upload_audio_only_takes_file_or_key_names(tmp_path):
    sons = tmp_path / "sons"
    make_files(str(sons), ["praca", "praia", "neon"], ext=".ogg")
    out = tmp_path / "AssetIds.luau"
    out.write_text(ra.render_asset_ids({"som_praia": "rbxassetid://5"}))
    assert [n for n, _ in ra.pending_files(str(sons), "audio", str(out))] == ["neon", "praca"]  # praia já tem ID
    assert [n for n, _ in ra.pending_files(str(sons), "audio", str(out), only=["praca"])] == ["praca"]
    assert [n for n, _ in ra.pending_files(str(sons), "audio", str(out), only=["som_neon"])] == ["neon"]


def test_cli_audio_dry_run_lists_som_keys(tmp_path, capsys):
    sons = tmp_path / "sons"
    make_files(str(sons), ["deserto"], ext=".ogg")
    out = tmp_path / "AssetIds.luau"
    assert ra.main(["upload", str(sons), "--creator", "group:869887016", "--kind", "audio", "--out", str(out), "--dry-run"]) == 0
    printed = capsys.readouterr().out
    assert "som_deserto" in printed and "deserto.ogg" in printed
    assert not out.exists()  # dry-run não grava nada
