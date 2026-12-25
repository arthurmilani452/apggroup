#!/usr/bin/env python3
"""
O Roblox deixa o jogo carregar cada imagem e cada som que enviamos? Pede todos os números do AssetIds.luau e do Config.Sounds num servidor de verdade
e aponta os que não vieram (número errado, reprovado pela moderação ou sem permissão para esta experiência). Som também tem que ter duração.

    python3 avenida/tools/smoke/arquivos_check.py        (AVENIDA_VERSAO=N para uma versão salva)
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import luau_exec  # noqa: E402

SHARED = Path(__file__).resolve().parents[2] / "src" / "ReplicatedStorage" / "Shared"

SCRIPT = """
local rows = { %s }
local CP = game:GetService("ContentProvider")
local out, waiting = {}, 0
local function ask(row)
	local name, sound, uri = row[1], row[2], row[3]
	local inst: any = Instance.new(if sound then "Sound" else "ImageLabel")
	if sound then inst.SoundId = uri else inst.Image = uri end
	if sound then inst.Parent = workspace end -- fora do mundo o som vem, mas sem a duração
	local status = "sem resposta"
	for _ = 1, 3 do -- a rede falha às vezes: três tentativas
		pcall(function() CP:PreloadAsync({ inst }, function(_, got) status = got.Name end) end)
		if status == "Success" then break end
		task.wait(1)
	end
	local limit = os.clock() + 5
	while sound and status == "Success" and inst.TimeLength <= 0 and os.clock() < limit do task.wait() end
	if status ~= "Success" or (sound and inst.TimeLength <= 0) then table.insert(out, { name, uri, status, if sound then inst.TimeLength else -1 }) end
	inst:Destroy()
	waiting -= 1
end
for _, row in rows do
	while waiting >= 12 do task.wait() end
	waiting += 1
	task.spawn(ask, row)
end
while waiting > 0 do task.wait() end
return { bad = out, asked = #rows, version = game.PlaceVersion }
"""


def ids():
    """[(nome, é som?, endereço)] do AssetIds.luau e dos sons escritos no Config.luau, sem repetir o endereço."""
    text = (SHARED / "AssetIds.luau").read_text(encoding="utf-8")
    rows = [(name, name.startswith("som_"), uri) for name, uri in re.findall(r'^\s*([A-Za-z0-9_]+) = "(rbxassetid://\d+)"', text, re.M)]
    config = (SHARED / "Config.luau").read_text(encoding="utf-8")
    block = re.search(r"^Config\.Sounds = \{(.*?)^\}", config, re.M | re.S)
    rows += [("Sounds." + name, True, uri) for name, uri in re.findall(r'(\w+) = "(rbxassetid://\d+)"', block.group(1) if block else "")]
    seen, once = set(), []
    for row in rows:
        if row[2] not in seen:
            seen.add(row[2])
            once.append(row)
    return once


def main():
    rows = ids()
    script = SCRIPT % ", ".join('{ "%s", %s, "%s" }' % (n, str(s).lower(), u) for n, s, u in rows)
    state, results, error, _logs = luau_exec.run(script)
    if state != "COMPLETE" or not results:
        print("FALHOU a corrida:", state, error)
        return 2
    got = results[0]
    for name, uri, status, length in got["bad"]:
        print(f"FALHOU {name} ({uri}): {status}" + (f", {length} s" if length >= 0 else ""))
    good = int(got["asked"]) - len(got["bad"])
    print(f"ok    {good} de {len(rows)} arquivos carregam no jogo: {sum(not s for _n, s, _u in rows)} imagens e {sum(s for _n, s, _u in rows)} sons")
    print(f"{good} ok, {len(got['bad'])} falharam")
    return 1 if got["bad"] else 0


if __name__ == "__main__":
    sys.exit(main())
