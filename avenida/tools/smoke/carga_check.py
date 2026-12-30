#!/usr/bin/env python3
"""
Confere o peso do carregamento num servidor do Roblox de verdade: o que cada aparelho baixa antes de o jogo começar, e os modelos que chegam depois.

    python3 avenida/tools/smoke/carga_check.py             # confere
    python3 avenida/tools/smoke/carga_check.py --script    # só escreve o script

  1. liga, no mapa publicado, os sistemas que montam o cenário (Models, Natal, PlazaMonth, Swaps, TerrainBuilder, Plots) e mede o mapa com o Models3D que
     vai para as telas: tem de ficar bem menor do que com todos os modelos nele, e nenhuma âncora pode ficar em blocos tendo o modelo no servidor;
  2. liga o ModelFeed do servidor e o da tela um no outro: tudo o que é ModelNames.Late chega inteiro ao Models3D, na ordem, e nenhuma caixa sobra.
Dublês: o jogador (uma pasta com atributos e um PlayerGui), o canal entre os dois e o limite de pedidos. Não exercitado: a rede entre o servidor e um
aparelho (as peças de uma caixa chegando aos poucos) e quanto o carregamento encurta num celular.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

BODY = r"""
local Ser, ServerStorage = game:GetService("SerializationService"), game:GetService("ServerStorage")
local old = ServerStorage:FindFirstChild("Models3D")
if old then old:Destroy() end
local Registry = require(GameFolder.Registry)
Registry.Remotes, Registry.Data = require(GameFolder.Remotes), require(GameFolder.Data)
Registry.RateLimit = { Allow = function() return true end }
for _, name in { "Models", "Natal", "PlazaMonth", "Swaps", "TerrainBuilder", "Plots" } do
	local ok, err = pcall(function() Registry[name] = require(GameFolder[name]) Registry[name].Init() end)
	if not ok then out.inits[name] = tostring(err) end
end
task.wait(2)
local Config, Names, Store = require(Shared.Config), require(Shared.ModelNames), require(Shared.ModelStore)
local shared, hidden = ReplicatedStorage.Models3D, ServerStorage.Models3D
local function size(list) return buffer.len(Ser:SerializeInstancesAsync(list)) end
local world = {}
for _, one in Workspace:GetChildren() do
	if not one:IsA("Terrain") and not one:IsA("Camera") then table.insert(world, one) end
end
local function with(extra)
	local list, count = table.clone(world), 0
	for _, one in extra do table.insert(list, one) count += #one:GetDescendants() + 1 end
	return { size(list), count }
end
local before = shared:GetChildren() -- como era: o cenário e o que vem depois também iam para as telas
for _, one in hidden:GetChildren() do
	if Names.Scenery(one.Name) or Names.Late(one.Name) then table.insert(before, one) end
end
r.now, r.was, r.world = with(shared:GetChildren()), with(before), #Workspace:GetDescendants()
-- quem ficou em blocos com o modelo já carregado
r.blocks, r.swapped = {}, 0
for _, d in Workspace:GetDescendants() do
	local name = d:IsA("Model") and d:GetAttribute("Model3D")
	if type(name) == "string" and d:FindFirstChild("Anchor") or type(name) == "string" and d:GetAttribute("Swapped") then
		if d:GetAttribute("Swapped") then r.swapped += 1 elseif Store.Here(name) or Names.Scenery(name) or Names.Late(name) then table.insert(r.blocks, d:GetFullName()) end
	end
end
r.wrong = {}
for _, one in shared:GetChildren() do if Names.ServerOnly(one.Name) then table.insert(r.wrong, one.Name) end end

-- o servidor e a tela, um ligado no outro
local asked = Instance.new("BindableEvent")
local told = {}
Registry.Remotes = { ModelFeed = { OnServerEvent = asked.Event } }
Registry.Analytics = { Entry = function(_, step, seconds) table.insert(told, { step, seconds }) end }
local player = Instance.new("Folder")
player.Name = "Jogador"
local gui = Instance.new("Folder")
gui.Name, gui.Parent, player.Parent = "PlayerGui", player, ServerStorage
local body, title = Instance.new("Folder"), Instance.new("Folder") -- o boneco já nasceu, atrás da abertura
body.Name, body.Parent, title.Name, title.Parent = "Character", player, "AvenidaTitle", gui
player:SetAttribute("Loaded", true)
player:SetAttribute("Tutorial", 0)
player:SetAttribute("TitleStage", "Pronto")
_G.Tela = setmetatable({ Players = { LocalPlayer = player } }, { __index = function(_, service) return game:GetService(service) end })
_G.Carga = { Remote = { FireServer = function(_, turn, missing) asked:Fire(player, turn, missing) end } }
local order, most = {}, 0
gui.ChildAdded:Connect(function(box)
	most = math.max(most, #gui:GetChildren() - (if title.Parent then 1 else 0))
	for _, model in box:GetChildren() do table.insert(order, model.Name) end
end)
local list = Names.LateList(Config.Models)
require(GameFolder.ModelFeed).Init()
local Screen = makeFolder(ReplicatedStorage, "Tela", CLIENT_SOURCES)
local began = os.clock()
task.spawn(function() require(Screen.ModelFeed).Start() end)
task.wait(0.6)
player:SetAttribute("Tutorial", 2) -- a lição anda no segundo em que o boneco nasce, com o filme ainda passando
task.wait(Config.ModelFeed.Wait + 2.4)
r.early = #order -- a abertura ainda está na tela: nada chega
r.bank, r.bankSeen = {}, 0
for _, name in { "CofraoSala", "CofraoRelogio", "CofraoMontanha" } do
	for _, d in Workspace:GetDescendants() do
		if d:GetAttribute("Model3D") == name then
			r.bankSeen += 1
			if d:GetAttribute("Swapped") then table.insert(r.bank, name) end
		end
	end
end
player:SetAttribute("Landed", true)
task.delay(0.4, title.Destroy, title)
while #told == 0 and os.clock() - began < 60 do task.wait(0.2) end
r.took, r.told, r.boxes, r.most, r.left = os.clock() - began, told, shared:GetAttribute("Stock"), most, #gui:GetChildren()
r.late, r.missing, r.broken = #list, {}, {}
for i, name in list do
	local got, own = shared:FindFirstChild(name), hidden:FindFirstChild(name)
	if not own then
		continue -- o Roblox não entregou este ao servidor nesta corrida
	elseif not got then
		table.insert(r.missing, name)
	elseif #got:GetDescendants() ~= #own:GetDescendants() or got:GetAttribute("Whole") ~= nil then
		table.insert(r.broken, name)
	end
end
local place, back = {}, 0
for i, name in list do place[name] = i end
r.house = { table.find(order, "CasaDentro2En") or 0, table.find(order, "CasaDentro2") or 0, table.find(order, "PacPizza") or 0 }
player:Destroy()
return HttpService:JSONEncode(out)
"""


def build_script():
    game = [(n, t) for n, t in game_check.modules(game_check.GAME)]
    client = screens_check.client_source("ModelFeed")
    client = screens_check.swap(client, 'local remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("ModelFeed", 20)', "local remote = _G.Carga.Remote", "ModelFeed")
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([("ModelFeed", client)]),
        # (o museum_check monta os golpes grandes de novo e tira os do mapa; aqui o mapa é o de verdade, com o Banco)
        screens_check.swap(museum_check.HEAD, ', Workspace:FindFirstChild("BigHeists") }', " }", "museum_check"), BODY,
    ])


def check(result):
    r, lines, bad = result["r"], [], 0

    def tell(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok    " if ok else "FALHA ") + text)

    tell(not result["inits"], f"os sistemas do cenário ligaram {result['inits'] or ''}")
    now, was = r["now"], r["was"]
    tell(now[0] < 0.65 * was[0], f"o mapa e os modelos que vão para as telas: {now[0] / 1e6:.1f} MB (eram {was[0] / 1e6:.1f}), {now[1]} peças no depósito (eram {was[1]}), {r['world']} no mapa")
    tell(not r["wrong"], f"nada do servidor foi para as telas {r['wrong'][:5] or ''}")
    tell(r["swapped"] > 1500 and not r["blocks"], f"{r['swapped']} coisas do mapa com o modelo, e nenhuma em blocos tendo o dela {r['blocks'][:5] or ''}")
    tell(r["early"] == 0, "durante a abertura, nada chega, nem depois de a lição andar")
    tell(r["bankSeen"] == 3 and not r["bank"], f"as {r['bankSeen']} peças do miolo do Banco esperam o golpe: ninguém as baixa na entrada {r['bank'] or ''}")
    told = r["told"]
    tell(len(told) == 1 and told[0][0] == "Rest", f"o resto chegou em {told[0][1] if told else 0:.0f} s, em {r.get('boxes')} caixas")
    tell(not r["missing"] and not r["broken"] and r["late"] >= 90, f"os {r['late']} modelos que vêm depois chegaram inteiros {r['missing'][:6]} {r['broken'][:6]}")
    tell(r["most"] == 1 and r["left"] == 0, f"uma caixa por vez, e nenhuma sobra no jogador ({r['most']}, {r['left']})")
    words, house, gift = r["house"]
    tell(0 < words < house < gift, f"os letreiros em inglês antes da casa, e a casa antes dos presentes {r['house']}")
    errors = [q["text"][:200] for q in result["logs"] if q["kind"] == "MessageError" or "[ModelFeed]" in q["text"] or "[Swaps]" in q["text"]]
    tell(not errors, "nada de erro na saída" + "".join("\n        " + e for e in errors[:6]))
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("do peso do carregamento", script, "150s")
    if result is None:
        return 1
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
