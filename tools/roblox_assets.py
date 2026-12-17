#!/usr/bin/env python3
"""
Envio de arte para o Roblox pela Open Cloud (Assets API), sem abrir o Studio.

  python3 tools/roblox_assets.py upload avenida/art/icons --creator group:869887016 --kind image \\
      --out avenida/src/ReplicatedStorage/Shared/AssetIds.luau
      Envia cada .png da pasta como imagem e grava { nome = "rbxassetid://<id>" } no AssetIds.luau
      (em ordem alfabética). Pula os nomes que já têm ID: pode rodar de novo quando quiser.

  python3 tools/roblox_assets.py upload avenida/art/blender/out --creator group:869887016 --kind model \\
      --out avenida/src/ReplicatedStorage/Shared/Config.luau
      Envia cada .fbx como Model e grava o ID em Config.Models (só os que ainda estão com 0).

  python3 tools/roblox_assets.py upload avenida/art/sons --creator group:869887016 --kind audio \\
      --out avenida/src/ReplicatedStorage/Shared/AssetIds.luau
      Envia cada .mp3/.ogg da pasta (não as subpastas) como Audio e grava { som_<nome> = "rbxassetid://<id>" } no AssetIds.luau.
      O Roblox modera cada áudio e tem uma cota mensal de envios de áudio: um envio recusado para no erro (os anteriores ficam).

  Opções: --only nome1,nome2 (só esses; no áudio vale o nome do arquivo ou a chave som_<nome>), --limit N (no máximo N envios),
  --asset-type Decal (se a API não aceitar Image), --dry-run (só lista o que seria enviado).

  python3 tools/roblox_assets.py update avenida/art/blender/out --kind model --out avenida/src/ReplicatedStorage/Shared/Config.luau \\
      --only Chinelo,Pistola
      Manda uma versão nova do MESMO asset (PATCH) para cada nome que já tem ID em Config.Models; os IDs não mudam.

  python3 tools/roblox_assets.py info <assetId>
      Mostra o que a Open Cloud diz do asset (tipo, nome, moderação).

Chave: nesta sessão o proxy põe a chave da Open Cloud sozinho, então o script não manda nenhuma.
Fora dela, exporte ROBLOX_API_KEY (a chave precisa de asset:read e asset:write no grupo ou na conta).
O script nunca mostra cabeçalhos nem a chave.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import uuid

API = "https://apis.roblox.com"
ASSETS_URL = API + "/assets/v1/assets"
OPERATION_URL = API + "/assets/v1/operations/{}"
ASSET_URL = API + "/assets/v1/assets/{}"

DISPLAY_PREFIX = "Avenida - "
DESCRIPTION = "Avenida do Assalto"

REQUEST_GAP = 1.1  # segundos entre pedidos (no máximo 1 por segundo)

CONTENT_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".bmp": "image/bmp",
    ".tga": "image/tga",
    ".fbx": "model/fbx",
    ".glb": "model/gltf-binary",
    ".mp3": "audio/mpeg",
    ".ogg": "audio/ogg",
}
KIND_EXTENSIONS = {
    "image": (".png", ".jpg", ".jpeg", ".bmp", ".tga"),
    "model": (".fbx", ".glb"),
    "audio": (".mp3", ".ogg"),
}
KIND_ASSET_TYPE = {"image": "Image", "model": "Model", "audio": "Audio"}
# a chave do ID no arquivo de saída: o nome do arquivo (imagem e modelo) ou som_<nome> (áudio, no AssetIds.luau)
KIND_KEY_PREFIX = {"audio": "som_"}
# os tipos que gravam no AssetIds.luau (os outros gravam no Config.Models)
ASSET_ID_KINDS = ("image", "audio")

IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class ApiError(Exception):
    """Resposta de erro da Open Cloud (status HTTP e corpo, que não tem segredo)."""

    def __init__(self, status, body, what=""):
        self.status = status
        self.body = body
        text = body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)
        super().__init__(f"{what}HTTP {status}: {text[:800]}")


# ---------------------------------------------------------------------------
# pedido
# ---------------------------------------------------------------------------

def parse_creator(text):
    """'group:<id>' ou 'user:<id>' -> creator da creationContext."""
    kind, _, number = text.partition(":")
    if not number.isdigit():
        raise ValueError(f"criador inválido: {text!r} (use group:<id> ou user:<id>)")
    if kind == "group":
        return {"groupId": number}
    if kind == "user":
        return {"userId": number}
    raise ValueError(f"criador inválido: {text!r} (use group:<id> ou user:<id>)")


def content_type(path):
    ext = os.path.splitext(path)[1].lower()
    if ext not in CONTENT_TYPES:
        raise ValueError(f"tipo de arquivo não suportado: {path}")
    return CONTENT_TYPES[ext]


def asset_request(asset_type, name, creator):
    return {
        "assetType": asset_type,
        "displayName": DISPLAY_PREFIX + name,
        "description": DESCRIPTION,
        "creationContext": {"creator": creator},
    }


def build_multipart(request, filename, content, ctype, boundary=None):
    """Corpo multipart/form-data com os campos 'request' (JSON) e 'fileContent' (o arquivo)."""
    boundary = boundary or uuid.uuid4().hex
    head = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="request"\r\n\r\n'
        f"{json.dumps(request, ensure_ascii=False)}\r\n"
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="fileContent"; filename="{filename}"\r\n'
        f"Content-Type: {ctype}\r\n\r\n"
    ).encode()
    body = head + content + f"\r\n--{boundary}--\r\n".encode("ascii")
    return body, f"multipart/form-data; boundary={boundary}"


def auth_headers():
    """Só manda chave se ROBLOX_API_KEY existir; nesta sessão quem põe a chave é o proxy."""
    key = os.environ.get("ROBLOX_API_KEY")
    return {"x-api-key": key} if key else {}


def urllib_http(method, url, body=None, headers=None):
    """(status, json ou texto). Usa o proxy e os certificados do ambiente."""
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            status, raw = resp.status, resp.read()
    except urllib.error.HTTPError as err:
        status, raw = err.code, err.read()
    try:
        return status, json.loads(raw)
    except ValueError:
        return status, raw.decode("utf-8", "replace")


def create_asset(http, asset_type, name, filename, content, creator):
    """POST /assets/v1/assets. Devolve a operação (dict)."""
    body, ctype = build_multipart(asset_request(asset_type, name, creator), filename, content, content_type(filename))
    headers = {"Content-Type": ctype, **auth_headers()}
    status, data = http("POST", ASSETS_URL, body, headers)
    if status != 200 or not isinstance(data, dict):
        raise ApiError(status, data, f"envio de {name}: ")
    return data


def update_asset(http, asset_id, filename, content):
    """PATCH /assets/v1/assets/{id}: versão nova do MESMO asset (o ID não muda). Devolve a operação (dict)."""
    body, ctype = build_multipart({"assetId": str(asset_id)}, filename, content, content_type(filename))
    headers = {"Content-Type": ctype, **auth_headers()}
    status, data = http("PATCH", ASSET_URL.format(asset_id), body, headers)
    if status != 200 or not isinstance(data, dict):
        raise ApiError(status, data, f"versão nova de {asset_id}: ")
    return data


def operation_id(op):
    if op.get("operationId"):
        return op["operationId"]
    return str(op.get("path", "")).rsplit("/", 1)[-1]


def wait_operation(http, op, sleep=time.sleep, max_polls=60):
    """Espera a operação terminar (GET /assets/v1/operations/{id}) e devolve o assetId (texto)."""
    op_id = operation_id(op)
    polls = 0
    while not op.get("done"):
        if polls >= max_polls:
            raise ApiError(0, op, f"operação {op_id} passou do tempo: ")
        polls += 1
        sleep(REQUEST_GAP)
        status, data = http("GET", OPERATION_URL.format(op_id), None, auth_headers())
        if status != 200 or not isinstance(data, dict):
            raise ApiError(status, data, f"operação {op_id}: ")
        op = data
    if op.get("error"):
        raise ApiError(200, op["error"], f"operação {op_id}: ")
    asset_id = (op.get("response") or {}).get("assetId")
    if not asset_id:
        raise ApiError(200, op, f"operação {op_id} sem assetId: ")
    return str(asset_id)


def asset_info(http, asset_id):
    status, data = http("GET", ASSET_URL.format(asset_id), None, auth_headers())
    if status != 200:
        raise ApiError(status, data, f"asset {asset_id}: ")
    return data


# ---------------------------------------------------------------------------
# AssetIds.luau (ícones)
# ---------------------------------------------------------------------------

ASSET_IDS_HEADER = """-- IDs de imagem enviados ao Roblox, por nome de ícone (os arquivos de avenida/art/icons, sem o .png), e de som, som_<nome>
-- (os laços de avenida/art/sons). Gerado por tools/roblox_assets.py (rodar de novo pula os nomes que já têm ID).
-- Nome sem ID: a tela mostra um rótulo de texto; som sem ID fica mudo.
"""

_ASSET_LINE = re.compile(r'^\s*(?:([A-Za-z_][A-Za-z0-9_]*)|\["([^"]+)"\])\s*=\s*"(rbxassetid://\d+)"\s*,?\s*$')


def _key(name):
    return name if IDENT.match(name) else f'["{name}"]'


def render_asset_ids(ids):
    if not ids:
        table = "{}"
    else:
        lines = [f'\t{_key(name)} = "{ids[name]}",' for name in sorted(ids)]
        table = "{\n" + "\n".join(lines) + "\n}"
    return f"{ASSET_IDS_HEADER}local AssetIds: {{ [string]: string }} = {table}\n\nreturn AssetIds\n"


def parse_asset_ids(text):
    ids = {}
    for line in text.splitlines():
        m = _ASSET_LINE.match(line)
        if m:
            ids[m.group(1) or m.group(2)] = m.group(3)
    return ids


# ---------------------------------------------------------------------------
# Config.Models (modelos 3D)
# ---------------------------------------------------------------------------

_MODEL_LINE = re.compile(r"^\t([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(\d+)\s*,")


def _models_block(text):
    lines = text.split("\n")
    try:
        start = next(i for i, line in enumerate(lines) if line.startswith("Config.Models = {"))
    except StopIteration as err:
        raise ValueError("Config.Models = { ... } não encontrado") from err
    end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith("}"))
    return lines, start, end


def parse_config_models(text):
    lines, start, end = _models_block(text)
    out = {}
    for line in lines[start + 1:end]:
        m = _MODEL_LINE.match(line)
        if m:
            out[m.group(1)] = int(m.group(2))
    return out


def update_config_models(text, ids):
    """Põe os IDs novos em Config.Models (em ordem alfabética); o resto do arquivo fica igual."""
    lines, start, end = _models_block(text)
    models = parse_config_models(text)
    for name, asset_id in ids.items():
        models[name] = int(asset_id)
    body = [f"\t{name} = {models[name]}," for name in sorted(models)]
    return "\n".join(lines[:start + 1] + body + lines[end:])


# ---------------------------------------------------------------------------
# envio de uma pasta
# ---------------------------------------------------------------------------

def id_key(kind, name):
    """A chave do ID no arquivo de saída para o arquivo `name` (sem extensão): som_<nome> no áudio, o próprio nome no resto."""
    return KIND_KEY_PREFIX.get(kind, "") + name


def _read(path):
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return f.read()


def _write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def existing_ids(kind, out):
    text = _read(out)
    if kind in ASSET_ID_KINDS:
        return set(parse_asset_ids(text or ""))
    if text is None:
        raise ValueError(f"{out} não existe")
    return {name for name, value in parse_config_models(text).items() if value}


def save_id(kind, out, name, asset_id):
    if kind in ASSET_ID_KINDS:
        ids = parse_asset_ids(_read(out) or "")
        ids[id_key(kind, name)] = f"rbxassetid://{asset_id}"
        _write(out, render_asset_ids(ids))
    else:
        _write(out, update_config_models(_read(out), {name: asset_id}))


def pending_files(folder, kind, out, only=None, limit=None):
    """[(nome, caminho)] em ordem alfabética, sem os nomes que já têm ID (a chave id_key no arquivo de saída).
    `only` aceita o nome do arquivo ou a chave (som_<nome> no áudio)."""
    have = existing_ids(kind, out)
    files = {}
    for entry in sorted(os.listdir(folder)):
        name, ext = os.path.splitext(entry)
        if ext.lower() in KIND_EXTENSIONS[kind] and name not in files and os.path.isfile(os.path.join(folder, entry)):
            files[name] = os.path.join(folder, entry)
    todo = [
        (name, files[name]) for name in sorted(files)
        if id_key(kind, name) not in have and (not only or name in only or id_key(kind, name) in only)
    ]
    return todo[:limit] if limit else todo


def upload_folder(http, folder, kind, creator, out, only=None, limit=None, asset_type=None, sleep=time.sleep, log=None):
    """Envia o que falta e grava cada ID assim que sai (um erro no meio não perde os anteriores). Devolve {chave: id}
    (a chave é a do arquivo de saída: som_<nome> no áudio)."""
    asset_type = asset_type or KIND_ASSET_TYPE[kind]
    done = {}
    for i, (name, path) in enumerate(pending_files(folder, kind, out, only, limit)):
        if i:
            sleep(REQUEST_GAP)
        with open(path, "rb") as f:
            content = f.read()
        key = id_key(kind, name)
        op = create_asset(http, asset_type, key, os.path.basename(path), content, creator)
        asset_id = wait_operation(http, op, sleep=sleep)
        save_id(kind, out, name, asset_id)
        done[key] = asset_id
        if log:
            log(f"{key}: {asset_id}")
    return done


def update_folder(http, folder, kind, out, only=None, sleep=time.sleep, log=None):
    """Manda uma versão nova do mesmo asset para cada nome que já tem ID no Config.Models (os IDs não mudam)."""
    if kind != "model":
        raise ValueError("update só vale para --kind model")
    ids = {name: value for name, value in parse_config_models(_read(out) or "").items() if value}
    files = {}
    for entry in sorted(os.listdir(folder)):
        name, ext = os.path.splitext(entry)
        if ext.lower() in KIND_EXTENSIONS[kind] and name not in files:
            files[name] = os.path.join(folder, entry)
    done = {}
    for name in sorted(files):
        if name not in ids or (only and name not in only):
            continue
        if done:
            sleep(REQUEST_GAP)
        with open(files[name], "rb") as f:
            content = f.read()
        op = update_asset(http, ids[name], os.path.basename(files[name]), content)
        asset_id = wait_operation(http, op, sleep=sleep)
        if asset_id != str(ids[name]):
            raise ApiError(200, {"esperado": ids[name], "veio": asset_id}, f"{name}: a versão nova trouxe outro ID: ")
        done[name] = asset_id
        if log:
            log(f"{name}: versão nova de {asset_id}")
    return done


# ---------------------------------------------------------------------------
# linha de comando
# ---------------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(description="Envio de arte para o Roblox pela Open Cloud")
    sub = parser.add_subparsers(dest="command", required=True)
    up = sub.add_parser("upload", help="envia os arquivos de uma pasta")
    up.add_argument("folder")
    up.add_argument("--creator", required=True, help="group:<id> ou user:<id>")
    up.add_argument("--kind", choices=sorted(KIND_EXTENSIONS), required=True)
    up.add_argument("--out", required=True, help="AssetIds.luau (image e audio) ou Config.luau (model)")
    up.add_argument("--only", help="nomes separados por vírgula")
    up.add_argument("--limit", type=int)
    up.add_argument("--asset-type", help="Image, Decal, Model ou Audio (padrão: Image, Model e Audio pelo --kind)")
    up.add_argument("--dry-run", action="store_true")
    upd = sub.add_parser("update", help="manda uma versão nova do mesmo asset (IDs do Config.Models não mudam)")
    upd.add_argument("folder")
    upd.add_argument("--kind", choices=["model"], required=True)
    upd.add_argument("--out", required=True, help="Config.luau")
    upd.add_argument("--only", help="nomes separados por vírgula")
    info = sub.add_parser("info", help="mostra um asset")
    info.add_argument("asset_id")
    args = parser.parse_args(argv)

    try:
        if args.command == "info":
            print(json.dumps(asset_info(urllib_http, args.asset_id), indent=2, ensure_ascii=False))
            return 0
        if args.command == "update":
            only = [n.strip() for n in args.only.split(",")] if args.only else None
            done = update_folder(urllib_http, args.folder, args.kind, args.out, only, log=lambda line: print(line, flush=True))
            print(f"{len(done)} atualizado(s); IDs de {args.out} intactos")
            return 0
        creator = parse_creator(args.creator)
        only = [n.strip() for n in args.only.split(",")] if args.only else None
        if args.dry_run:
            for name, path in pending_files(args.folder, args.kind, args.out, only, args.limit):
                print(f"enviaria {id_key(args.kind, name)} ({path})")
            return 0
        done = upload_folder(urllib_http, args.folder, args.kind, creator, args.out, only, args.limit,
                             args.asset_type, log=lambda line: print(line, flush=True))
        print(f"{len(done)} enviado(s); IDs em {args.out}")
        return 0
    except (ApiError, ValueError) as err:
        print(f"erro: {err}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
