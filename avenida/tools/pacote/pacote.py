#!/usr/bin/env python3
"""
Pacote do jogo: o jeito de atualizar o lugar quando publicar por arquivo não funciona.

    python3 avenida/tools/pacote/pacote.py            # monta o .rbxm, envia ao grupo e imprime a linha da barra de comandos
    python3 avenida/tools/pacote/pacote.py --local    # só monta (avenida/tools/pacote/out/AvenidaPacote.rbxm)

Publicar um arquivo por cima de um jogo de grupo com edição em equipe dá "Save failed. Server is busy" (no Studio e na
Open Cloud). O pacote contorna: ele leva o conteúdo do lugar gerado (avenida/place/AvenidaDoAssalto.rbxlx) como um
modelo do grupo. No Studio, com o jogo da Avenida aberto (edição em equipe), uma linha na barra de comandos carrega o
pacote e o Instalar troca o conteúdo do lugar pelo dele (Lighting, ReplicatedFirst, ReplicatedStorage,
ServerScriptService, StarterPlayerScripts e Workspace; o terreno é limpo, o jogo cria o dele ao rodar) e acerta as propriedades que o gerador
põe nos serviços. Depois é só File > Publish to Roblox. O Instalar não faz nada fora do lugar da Avenida (PlaceId).

A primeira vez cria o modelo e grava o ID em avenida/tools/pacote/pacote.json; as próximas mandam uma versão nova do
mesmo modelo, então a linha da barra de comandos não muda. A chave da API não aparece aqui: o proxy de rede põe o
cabeçalho (ou ROBLOX_API_KEY, se existir). Nunca imprima cabeçalhos.
"""
import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.dirname(os.path.dirname(HERE))
REPO = os.path.dirname(AVENIDA)
sys.path.insert(0, os.path.join(REPO, "tools"))

import roblox_assets  # noqa: E402

PLACE_FILE = os.path.join(AVENIDA, "place", "AvenidaDoAssalto.rbxlx")
PLACE_ID = 106982818972766
GROUP = "group:869887016"
STATE = os.path.join(HERE, "pacote.json")
OUT = os.path.join(HERE, "out")
LUNE = os.environ.get("LUNE", os.path.expanduser("~/.local/bin/lune"))

# serviço do .rbxlx -> como o Instalar acha o serviço no Studio
SERVICES = {
    "Lighting": 'game:GetService("Lighting")',
    "StarterPlayer": 'game:GetService("StarterPlayer")',
    "Players": 'game:GetService("Players")',
    "TextChatService": 'game:GetService("TextChatService")',
    "Workspace": "workspace",
}

INSTALAR = """-- Instalar (pacote da Avenida do Assalto). Gerado por avenida/tools/pacote/pacote.py: não edite à mão.
-- Troca o conteúdo deste lugar pelo do pacote, como publicar o arquivo por cima, e apaga o pacote no fim.
local PLACE_ID = %(place_id)d

return function(pkg: Instance): string
	if game.PlaceId ~= PLACE_ID then
		pkg:Destroy()
		return "NADA FEITO: este não é o lugar da Avenida do Assalto (PlaceId " .. tostring(game.PlaceId) .. ")"
	end
	local targets = {
		Lighting = game:GetService("Lighting"),
		ReplicatedFirst = game:GetService("ReplicatedFirst"),
		ReplicatedStorage = game:GetService("ReplicatedStorage"),
		ServerScriptService = game:GetService("ServerScriptService"),
		StarterPlayerScripts = game:GetService("StarterPlayer"):FindFirstChildOfClass("StarterPlayerScripts"),
		Workspace = workspace,
	}
	local report = {}
	for _, key in { "Lighting", "ReplicatedFirst", "ReplicatedStorage", "ServerScriptService", "StarterPlayerScripts", "Workspace" } do
		local from = pkg:FindFirstChild(key)
		local target = targets[key]
		if from and target then
			local removed, added = 0, 0
			for _, child in target:GetChildren() do
				if not (child:IsA("Terrain") or child:IsA("Camera")) and pcall(child.Destroy, child) then
					removed += 1
				end
			end
			for _, child in from:GetChildren() do
				child.Parent = target
				added += 1
			end
			table.insert(report, key .. " -" .. removed .. " +" .. added)
		end
	end
	pcall(function()
		workspace.Terrain:Clear()
	end)
	local failed = {}
	local function set(inst: Instance, prop: string, value: any)
		if not pcall(function()
			(inst :: any)[prop] = value
		end) then
			table.insert(failed, inst.ClassName .. "." .. prop)
		end
	end
%(sets)s
	pkg:Destroy()
	local tail = if #failed > 0 then " | não deu para mudar: " .. table.concat(failed, ", ") else ""
	return "PRONTO: " .. table.concat(report, ", ") .. tail
end
"""


def luau_value(prop):
    """Valor de uma propriedade do .rbxlx em Luau (só os tipos que o gerador põe nos serviços)."""
    tag = prop.tag
    if tag == "Color3":
        r, g, b = (float(prop.find(c).text) for c in ("R", "G", "B"))
        return f"Color3.new({r:g}, {g:g}, {b:g})"
    if tag in ("float", "double", "int", "int64", "token"):
        return prop.text.strip()  # token: o número do Enum (o Roblox aceita o número na propriedade)
    if tag == "bool":
        return "true" if prop.text.strip() == "true" else "false"
    if tag == "string":
        return json.dumps(prop.text or "")
    raise ValueError(f"tipo de propriedade não suportado no Instalar: {tag} ({prop.get('name')})")


def service_sets(place_file):
    """Linhas set(...) com as propriedades que o gerador pôs em cada serviço (menos Name)."""
    root = ET.parse(place_file).getroot()
    lines = []
    for item in root.findall("Item"):
        cls = item.get("class")
        props = item.find("Properties")
        if cls not in SERVICES or props is None:
            continue
        for prop in props:
            if prop.get("name") == "Name":
                continue
            lines.append(f'\tset({SERVICES[cls]}, "{prop.get("name")}", {luau_value(prop)})')
    return "\n".join(lines)


def build(place_file=PLACE_FILE, out_dir=OUT):
    os.makedirs(out_dir, exist_ok=True)
    installer = os.path.join(out_dir, "Instalar.luau")
    with open(installer, "w", encoding="utf-8") as f:
        f.write(INSTALAR % {"place_id": PLACE_ID, "sets": service_sets(place_file)})
    rbxm = os.path.join(out_dir, "AvenidaPacote.rbxm")
    done = subprocess.run(
        [LUNE, "run", os.path.join(HERE, "montar.luau"), place_file, installer, rbxm],
        capture_output=True, text=True, check=False,
    )
    if done.returncode != 0:
        raise SystemExit("montar.luau falhou:\n" + done.stdout + done.stderr)
    print(done.stdout.strip())
    return rbxm


def load_state():
    if os.path.exists(STATE):
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    return {}


def upload(rbxm, http=roblox_assets.urllib_http):
    """Cria o modelo do pacote (1ª vez) ou manda uma versão nova dele. Devolve o assetId (texto)."""
    with open(rbxm, "rb") as f:
        content = f.read()
    state = load_state()
    asset_id = state.get("assetId")
    if asset_id:
        request = {"assetId": asset_id}
        body, ctype = roblox_assets.build_multipart(request, "AvenidaPacote.rbxm", content, "model/x-rbxm")
        status, data = http("PATCH", roblox_assets.ASSET_URL.format(asset_id), body,
                            {"Content-Type": ctype, **roblox_assets.auth_headers()})
        if status != 200 or not isinstance(data, dict):
            raise roblox_assets.ApiError(status, data, "versão nova do pacote: ")
        roblox_assets.wait_operation(http, data)
        return asset_id
    request = roblox_assets.asset_request("Model", "Pacote do jogo", roblox_assets.parse_creator(GROUP))
    body, ctype = roblox_assets.build_multipart(request, "AvenidaPacote.rbxm", content, "model/x-rbxm")
    status, data = http("POST", roblox_assets.ASSETS_URL, body, {"Content-Type": ctype, **roblox_assets.auth_headers()})
    if status != 200 or not isinstance(data, dict):
        raise roblox_assets.ApiError(status, data, "envio do pacote: ")
    asset_id = roblox_assets.wait_operation(http, data)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump({"assetId": asset_id}, f, indent=1)
        f.write("\n")
    return asset_id


def command_line(asset_id):
    return (f'local p = game:GetObjects("rbxassetid://{asset_id}")[1] p.Parent = game:GetService("ServerStorage") '
            "print(require(p.Instalar)(p))")


def main():
    rbxm = build()
    if "--local" in sys.argv:
        print(rbxm)
        return
    asset_id = upload(rbxm)
    print(f"pacote no grupo: {asset_id}")
    print("linha para a barra de comandos do Studio (View > Command Bar), com o jogo da Avenida aberto:")
    print(command_line(asset_id))


if __name__ == "__main__":
    main()
