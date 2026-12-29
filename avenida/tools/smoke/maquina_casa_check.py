#!/usr/bin/env python3
"""
Confere a máquina de dinheiro DENTRO da casa num servidor do Roblox de verdade: só existe na tela de quem está naquele salão, cabe nele (paredes e
teto), a placa e as notas também, e a festa da máquina nova nas três horas: lá dentro, da rua (a câmera vai e volta) e perseguido (espera a
pessoa entrar). Desde os níveis da base quem compra compra o nível inteiro ("Level"): a festa é a da base, do lado de fora, e aqui se confere que a máquina
nova já está no salão, dentro e da rua; a da máquina sozinha ("Farm", que não se vende mais) é chamada direto no BaseUp. No fim, o cantinho do
quintal onde ela ficava.

    python3 avenida/tools/smoke/maquina_casa_check.py                # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/maquina_casa_check.py --dump <a.json>

O palco é o do casa_cena_check (a cena da porta, o salão, a luz e as travas rodam de verdade), com as máquinas do Blender que já estão no grupo, as
paredes que o servidor levanta (HomeRules.Solids) e o "servidor" sendo o teste: cobra nada, troca a base e avisa. Não exercitado: como fica na tela,
o som e um celular de verdade. A máquina no quintal (Config.Home.On = false) é do maquina_check.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import casa_cena_check as casa  # noqa: E402
import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

EXTRA = ("Toy", "PanelKit", "MintPanel", "BaseSign", "BaseNear", "MintFX", "SceneKit", "BaseUp")
MACHINES = ("Maquina1", "Maquina2", "Maquina3", "Maquina4", "Maquina5", "Maquina6", "Maquina9", "Maquina10")  # a 7 falta de propósito (em blocos)
CORNER = ("BoiaPato", "CadeiraPraia", "Vaso", "TufoFlores", "FonteNobre", "TopiariaBola")

casa.CLIENTS = tuple(casa.CLIENTS) + EXTRA
casa.MODELS = ("Casa1", "Casa4", "Porta", "TravaVazia", "TravaFerro", "TravaAco", "TravaBlindado", "Cofre", "ItemCoroa") + MACHINES + CORNER
_scene_source = casa.client_source
casa.client_source = lambda name: screens_check.client_source(name) if name in EXTRA else _scene_source(name)

ANTES = r"""
_G.Tela.ContextActionService = { BindActionAtPriority = function() end, BindAction = function() end, UnbindAction = function() end }
_G.Tela.UserInputService.GetFocusedTextBox = function() return nil end
for _, name in { "TouchTapInWorld", "InputBegan" } do -- o toque no mundo, que a placa de melhorar também ouve (BaseSign)
	_G.Tela.UserInputService[name] = _G.Tela.UserInputService[name] or { Connect = function() return { Disconnect = function() end } end }
end
local bought = nil
_G.Tela.Buy = { InvokeServer = function(_, kind, id) return bought(kind, id) end }
"""

MAQUINA = r"""
local PanelKit, MintFX, BaseUp, Near = require(Client.PanelKit), require(Client.MintFX), require(Client.BaseUp), require(Client.BaseNear)
local HomeRules, Formulas = require(Shared.HomeRules), require(Shared.Formulas)
local Locale = require(Shared.Locale)
local R = L.Room
local toasts = {}
PanelKit.Init(playerGui, function(text) table.insert(toasts, text) end)
-- as paredes do servidor (Game/Home): a câmera das cenas pergunta por elas
for i = 1, 2 do
	for _, box in HomeRules.Solids(HOUSES[i].House) do
		local p = Instance.new(if box.Wedge then "WedgePart" else "Part")
		p.Name, p.Anchored, p.CanTouch, p.Transparency = box.Name, true, false, 1
		p.Size = Vector3.new(box.Size[1], box.Size[2], box.Size[3])
		p.CFrame = base(i) * CFrame.new(0, L.Up, L.DoorZ) * CFrame.new(box.At[1], box.At[2], box.At[3]) * CFrame.Angles(0, math.rad(box.Yaw or 0), 0)
		p.Parent = homes["Home" .. i]
	end
end
local function missing() -- as máquinas ficam só no servidor (ServerStorage)
	local list, own = {}, game:GetService("ServerStorage"):FindFirstChild("Models3D")
	for _, name in WANTED do if not (ReplicatedStorage.Models3D:FindFirstChild(name) or own and own:FindFirstChild(name)) then table.insert(list, name) end end
	return list
end
do local waited = 0 while waited < 60 and #missing() > 0 do waited += task.wait(0.2) end end
r.modelos = missing()

local farm = 1
local function state()
	return { Wallet = 1e12, Vault = 0, VaultCap = 20000, Income = 32, House = 4, Fence = 0, Farm = farm, MintLook = 0, Delivered = 0, Treadmill = { Tier = 1, Level = 0, Bar = 0 }, Stamina = 2,
		Pistons = HOUSES[1].Pistons, Decoders = {}, Parts = 14, Blueprints = {}, Weapons = { Soco = 1 }, Escape = { Smoke = 0, Banana = 0, Skate = false }, Security = 3, Tutorial = 6, PlotIndex = 1 }
end
local function make() -- como o Plots.Rebuild: tira o velho e põe o novo
	local built = Builder.Build(plots[1], 1, { House = 4, Fence = 0, Farm = farm, Pistons = HOUSES[1].Pistons, Vault = 1000, Treadmill = 0 })
	built:SetAttribute("LocksOut", 0)
	plots[1].Built:Destroy()
	built.Parent = plots[1]
end
bought = function(kind)
	task.wait(0.05)
	farm += 1
	make()
	MintFX.Update(state())
	BaseUp.On.Bought({ kind = kind })
	return true
end
make()
do -- a do vizinho também com o modelo que acabou de chegar
	local built = Builder.Build(plots[2], 2, { House = 1, Fence = 0, Farm = 1, Pistons = HOUSES[2].Pistons, Vault = 1000, Treadmill = 0 })
	built:SetAttribute("LocksOut", 0)
	plots[2].Built:Destroy()
	built.Parent = plots[2]
end
task.spawn(MintFX.Start)
task.spawn(Near.Start)
BaseUp.Start()
MintFX.Update(state())
task.wait(1)

local function fx(name) local n = 0 for _, d in FX.Folder():GetChildren() do if d.Name == name then n += 1 end end return n end
local function mint(i) return plots[i].Built.Mint end
local function skinOf(i) for _, c in mint(i):GetChildren() do if c:GetAttribute("Stage") then return c end end return nil end
local function shown(i) -- quantas peças da máquina esta tela desenha
	local n = 0
	for _, d in mint(i):GetDescendants() do if d:IsA("BasePart") and d.Transparency < 0.9 and d.LocalTransparencyModifier < 1 then n += 1 end end
	return n
end
local function box(i, list) -- { X0, X1, Y0, Y1, Z0, Z1 } no frame do salão
	local lo, hi, at = Vector3.one * math.huge, Vector3.one * -math.huge, hall(i)
	for _, p in list do
		if p:IsA("BasePart") and p.Transparency < 0.9 and not string.find(p.Name, "^Gira") then -- o que gira é redondo: a caixa dele virada mede mais que o desenho
			local rel, h = at:ToObjectSpace(p.CFrame), p.Size / 2
			local reach = Vector3.new(math.abs(rel.RightVector.X) * h.X + math.abs(rel.UpVector.X) * h.Y + math.abs(rel.LookVector.X) * h.Z,
				math.abs(rel.RightVector.Y) * h.X + math.abs(rel.UpVector.Y) * h.Y + math.abs(rel.LookVector.Y) * h.Z, math.abs(rel.RightVector.Z) * h.X + math.abs(rel.UpVector.Z) * h.Y + math.abs(rel.LookVector.Z) * h.Z)
			if rel.Y > -100 then lo, hi = lo:Min(rel.Position - reach), hi:Max(rel.Position + reach) end
		end
	end
	return { lo.X, hi.X, lo.Y, hi.Y, lo.Z, hi.Z }
end
local function viewOf(i) for _, v in FX.Folder():GetChildren() do if v.Name == "MintView" and (v.Shine.Position - hall(i) * Vector3.new(L.Machine.X, 4, L.Machine.Z)).Magnitude < 12 then return v end end return nil end

-- uma compra, com tudo o que passa na tela enquanto a festa roda
local button = UIKit.button({ Size = UDim2.fromOffset(100, 40), Parent = playerGui.AvenidaPanels }, "Comprar", function() end)
-- kind = "Level": o botão de verdade; sem ele, a festa da máquina sozinha, chamada direto (não está mais à venda)
local function buy(limit, kind)
	local row = { cams = 0, fora = {}, saltos = {}, fases = {}, folga = 0, escondida = true, velha = 0 }
	task.wait(Config.UI.Motion.BuyQuiet)
	table.clear(toasts)
	local before, last, t0, stage = camera.CFrame, camera.CFrame.Position, os.clock(), "nada"
	local lo, hi = { 99, 99, 99 }, { -99, -99, -99 }
	watch = function()
		for _, folder in FX.Folder():GetChildren() do
			if folder.Name == "BaseUpRig" then
				local b = box(1, folder:GetChildren())
				if b[4] > -100 then for k = 1, 3 do lo[k], hi[k] = math.min(lo[k], b[k * 2 - 1]), math.max(hi[k], b[k * 2]) end end
			end
		end
		row.rigs = math.max(row.rigs or 0, fx("BaseUpRig"))
		local at = hall(1):PointToObjectSpace(camera.CFrame.Position)
		if camera.CameraType == Enum.CameraType.Scriptable and at.Y > -100 then
			row.cams += 1
			local safe = at.X >= R.X0 + 0.3 and at.X <= R.X1 - 0.3 and at.Y >= 0.3 and at.Y <= R.H - 0.3 and at.Z >= R.Z0 + 0.3 and at.Z <= R.Z1 - 0.3
			row.indo = row.indo or safe -- a cena sai de onde a câmera da pessoa estava: aqui ninguém a segura dentro da parede da frente
			if row.indo and not safe then table.insert(row.fora, { math.round(at.X * 10) / 10, math.round(at.Y * 10) / 10, math.round(at.Z * 10) / 10 }) end
		end
		if (camera.CFrame.Position - last).Magnitude > 60 then -- trocou de lugar: as duas faixas têm de estar fechadas
			local shut, gui = 0, playerGui:FindFirstChild("BaseUpCut")
			for _, lid in if gui then gui:GetChildren() else {} do if lid:IsA("Frame") then shut += lid.Size.Y.Scale end end
			table.insert(row.saltos, math.round(shut * 100) / 100)
		end
		last = camera.CFrame.Position
		local now = BaseUp.Stage() or "fim"
		if now == "playing" and (Inside.Shown(1)) and shown(1) > 0 then row.escondida = false end
		if now ~= stage then stage = now table.insert(row.fases, now .. " " .. math.floor((os.clock() - t0) * 100) / 100) end
	end
	if kind then
		row.ok = PanelKit.Buy(button, kind, nil, state())
	else
		local done = BaseUp.Before("Farm", nil, state())
		row.ok = bought("Farm")
		if done then done(row.ok) end
	end
	untilTrue(function() return BaseUp.Stage() == nil or BaseUp.Stage() == "later" end, limit or 8)
	untilTrue(function() return not Cutscenes.Busy() end, 3)
	row.tempo = os.clock() - t0
	task.wait(0.8)
	watch = nil
	row.lugar = { lo[1], hi[1], lo[2], hi[2], lo[3], hi[3] }
	row.fim = BaseUp.Stage()
	row.tela = { camera.CameraType.Name, before.LookVector:Dot(camera.CFrame.LookVector), (camera.CFrame.Position - before.Position).Magnitude, playerGui:FindFirstChild("BaseUpCut") == nil, camera.FieldOfView }
	row.sobra = fx("BaseUpRig")
	row.avisos = table.clone(toasts)
	return row
end

-- 1) na rua: a máquina não existe nesta tela, nem as notas, nem a placa; o quintal tem o cantinho
run("rua", function()
	atStreet(1)
	task.wait(0.8)
	local corner = plots[1].Built:FindFirstChild("Corner")
	local items, hollow = {}, 0
	for _, m in corner and corner:GetChildren() or {} do
		if m:IsA("Model") then table.insert(items, m.Name) end
		if m:IsA("BasePart") and m.CanCollide then hollow += 1 end
	end
	r.rua = { pecas = { shown(1), shown(2) }, guardada = { MintFX.Skin(plots[1]) and MintFX.Skin(plots[1]).Name or "", MintFX.Skin(plots[2]) and MintFX.Skin(plots[2]).Name or "" }, vivas = fx("MintView"), placa = fx("MintSign"), canto = items, corpos = hollow, escala = mint(1):GetAttribute("Scale") }
end)
-- 2) em casa: ela aparece na hora, cabe no salão, com o nome, a renda e a placa; as notas não passam da parede nem do teto
run("dentro", function()
	atStreet(1)
	enter(1, false, 1.1)
	task.wait(0.15)
	local soon = shown(1) > 0
	quiet()
	task.wait(1)
	local v, sign = viewOf(1), FX.Folder():FindFirstChild("MintSign")
	local tag = v.Shine.MintTag
	local tagAt = hall(1):PointToObjectSpace(v.Shine.Position + tag.StudsOffsetWorldSpace)
	r.dentro = { logo = soon, pecas = shown(1), vizinha = shown(2), vivas = fx("MintView"), placas = fx("MintSign"), lugar = box(1, skinOf(1):GetDescendants()), escala = skinOf(1):GetScale(),
		nome = tag.Name_.Text .. " " .. tag.Rate.Text, quer = Locale.T("MINT_NAME_1") .. " +" .. PanelKit.Money(Formulas.FarmIncome(1)) .. "/s", tag = { tag.Size.X.Scale, tag.Size.Y.Scale, tagAt.Y + tag.Size.Y.Scale / 2, tag.Size.X.Offset },
		placa = box(1, sign:GetChildren()), olha = hall(1):VectorToObjectSpace(sign.Board.CFrame.LookVector), gui = playerGui:FindFirstChild("MintSign") ~= nil, perto = 0 }
	r.dentro.olha = { r.dentro.olha.X, r.dentro.olha.Y, r.dentro.olha.Z }
	local lo, hi, flying, pop = { 99, 99, 99 }, { -99, -99, -99 }, 0, false
	watch = function()
		local bills = {}
		for _, p in v:GetChildren() do if p.Name == "Bill" and p.Transparency < 0.9 then table.insert(bills, p) end end
		flying = math.max(flying, #bills)
		if #bills > 0 then local b = box(1, bills) for k = 1, 3 do lo[k], hi[k] = math.min(lo[k], b[k * 2 - 1]), math.max(hi[k], b[k * 2]) end end
		pop = pop or v.PopSpot.MintPop.Enabled
	end
	task.wait(6)
	watch = nil
	r.dentro.notas = { lo[1], hi[1], lo[2], hi[2], lo[3], hi[3] }
	r.dentro.voando, r.dentro.rendeu = flying, pop
	local stop = counter()
	task.wait(1.5)
	r.dentro.nasce = stop()
end)
-- 3) comprada lá dentro: a do nível 2 (com câmera) cai de baixo do teto
run("compra", function() r.compra = buy() r.compra.agora = { skinOf(1) and skinOf(1).Name or "", shown(1), viewOf(1) ~= nil and viewOf(1).Shine.MintTag.Name_.Text or "" } end)
-- a do nível 3 (sem câmera): a pessoa continua com o controle
run("semcamera", function() r.semcamera = buy() r.semcamera.agora = { skinOf(1) and skinOf(1).Name or "", shown(1) } end)
-- 4) sair: some na hora
run("sair", function()
	leave(1, 0.55)
	task.wait(0.1)
	r.sair = { shown(1), fx("MintView"), fx("MintSign"), MintFX.Skin(plots[1]) and MintFX.Skin(plots[1]).Name or "" }
	quiet()
end)
-- 5) comprada da rua: a tela pisca, mostra o salão por dentro e volta para onde a pessoa estava
run("darua", function()
	atStreet(1)
	task.wait(1.5)
	local zoomNow, body = player.CameraMaxZoomDistance, root.Position
	r.darua = buy()
	r.darua.fica = { Inside.Shown(1), shown(1), stageOf() == nil, player.CameraMaxZoomDistance == zoomNow, (root.Position - body).Magnitude, MintFX.Skin(plots[1]) and MintFX.Skin(plots[1]).Name or "", player:GetAttribute("HomeIn") == nil }
end)
-- 6) perseguido: nada tira a pessoa da rua; um aviso, e a festa toca quando ela entrar em casa
run("perseguido", function()
	atStreet(1)
	player:SetAttribute("Chased", true)
	task.wait(0.3)
	r.perseguido = buy(3)
	r.perseguido.salao = Inside.Shown(1)
	-- outra máquina antes de ver a primeira: uma festa só, com a mais nova
	r.outra = buy(3)
	player:SetAttribute("Chased", nil)
	local stages, seen, oldThere = {}, nil, false
	watch = function()
		local now = BaseUp.Stage() or "fim"
		if now ~= seen then seen = now table.insert(stages, now) end
		if now == "later" or now == "entering" then oldThere = oldThere or fx("BaseUpRig") > 0 end
		if now == "playing" and Scene.Busy() then table.insert(stages, "por cima da porta") end
	end
	enter(1, false, 0.55)
	untilTrue(function() return BaseUp.Stage() == nil end, 9)
	untilTrue(function() return not Cutscenes.Busy() end, 3)
	task.wait(0.8)
	watch = nil
	r.entrou = { fases = stages, antiga = oldThere, agora = skinOf(1) and skinOf(1).Name or "", pecas = shown(1), sobra = fx("BaseUpRig"), tipo = camera.CameraType.Name }
end)
-- 7) a maior de todas (nível 10), lá dentro
run("maior", function()
	farm = 9
	make()
	task.wait(1)
	r.maior = buy()
	r.maior.agora = { skinOf(1) and skinOf(1).Name or "", shown(1) }
	local v, sign = viewOf(1), FX.Folder():FindFirstChild("MintSign")
	local tag = v.Shine.MintTag
	r.maior.parada = box(1, skinOf(1):GetDescendants())
	r.maior.tag = hall(1):PointToObjectSpace(v.Shine.Position + tag.StudsOffsetWorldSpace).Y + tag.Size.Y.Scale / 2
	leave(1, 0.55)
	quiet()
end)
-- 7b) o modelo de um nível que não carregou: a máquina em blocos fica no quintal, e a do nível seguinte nasce dentro de casa sem festa torta
run("troca", function()
	farm = 7
	make()
	enter(1, false, 0.55)
	quiet()
	local blocks = plots[1].Built:FindFirstChild("Mint") == nil
	farm = 8
	r.troca = buy()
	r.troca.agora = { blocks, skinOf(1) and skinOf(1).Name or "", shown(1) }
	leave(1, 0.55)
	quiet()
end)
-- 8) na casa do outro: a dele aparece, a minha não, e não há placa de compra
run("vizinho", function()
	put(base(2) * CFrame.new(0.8, FLOOR + standing, 3.4))
	task.wait(0.1)
	enter(2, true, 0.55)
	quiet()
	task.wait(0.6)
	r.vizinho = { shown(2), shown(1), fx("MintView"), fx("MintSign"), viewOf(2) ~= nil and viewOf(2):FindFirstChild("PopSpot") == nil }
	leave(2, 0.55)
	quiet()
end)
-- 8b) o nível da base, comprado dentro de casa: a máquina nova já está lá, ninguém perde a câmera, e a festa da base espera a pessoa sair
-- (os níveis em que chega minério novo: aqui o prédio é em blocos, e entre eles só o modelo traz peça nova; o cenas_check passa por todos)
run("nivel", function()
	farm = 3
	make()
	atStreet(1)
	enter(1, false, 0.55)
	quiet()
	r.nivel = buy(3, "Level")
	r.nivel.agora = { skinOf(1) and skinOf(1).Name or "", shown(1), viewOf(1) ~= nil and viewOf(1).Shine.MintTag.Name_.Text or "", Locale.T("MINT_NAME_4") }
	local stages, seen, rigs = {}, nil, 0
	watch = function()
		local now = BaseUp.Stage() or "fim"
		if now ~= seen then seen = now table.insert(stages, now) end
		rigs = math.max(rigs, fx("BaseUpRig"))
	end
	leave(1, 0.55)
	untilTrue(function() return BaseUp.Stage() == nil end, 9)
	untilTrue(function() return not Cutscenes.Busy() end, 3)
	task.wait(0.8)
	watch = nil
	r.saiu = { fases = stages, rigs = rigs, sobra = fx("BaseUpRig"), tipo = camera.CameraType.Name }
	quiet()
end)
-- 8c) e da rua: a festa é lá fora; quem entra depois encontra a máquina do nível novo
run("nivelrua", function()
	local Book = require(Shared.LevelBook)
	local open_ = Book.Open
	Book.Open = 11
	farm = 10
	make()
	atStreet(1)
	task.wait(1)
	r.nivelrua = buy(8, "Level")
	Book.Open = open_
	r.nivelrua.fora_ = { Inside.Shown(1), shown(1) }
	enter(1, false, 0.55)
	quiet()
	task.wait(0.4)
	r.nivelrua.agora = { skinOf(1) and skinOf(1).Name or "", shown(1) }
	leave(1, 0.55)
	quiet()
end)
-- 9) menos movimento, da rua: só o aviso; e a base refeita sem compra não faz festa
run("parado", function()
	atStreet(1)
	farm = 3
	make()
	task.wait(0.5)
	player:SetAttribute("LessMotion", true)
	r.parado = buy(3)
	player:SetAttribute("LessMotion", nil)
	r.quieta = { BaseUp.Stage() or "nada", fx("BaseUpRig"), fx("MintView") }
end)
r.erros = {}
for _, line in out.logs do if string.find(line.text, "%[MintFX") or string.find(line.text, "%[BaseUp") or string.find(line.text, "%[BaseNear") or string.find(line.text, "%[HomeInside") then table.insert(r.erros, line.text) end end
beat:Disconnect()
Workspace.CurrentCamera = oldCamera
task.wait(0.2)
return HttpService:JSONEncode(out)
"""


def build_script():
    shared, game, clients = casa.sources()
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(shared),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list(clients),
        "local WANTED = { " + ", ".join(f'"{n}"' for n in casa.MODELS) + " }",
        "local SIZES = {}",
        casa.stand_ins(), museum_check.HEAD, casa.STAGE, ANTES, casa.PALCO, MAQUINA,
    ])


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    print(f"info  script: {len(script.encode('utf-8'))} bytes de {game_check.SIZE_LIMIT}")
    result = game_check.run_one("da máquina dentro de casa", script, "240s")
    if result is None:
        return 1
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
    return judge(result)


BAND = (10.5, 26, -31, -16)  # HomeLayout.Clear: a faixa da máquina, do lado direito do salão


def judge(result):
    r = result.get("r") or {}
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += not ok
        lines.append(("ok     " if ok else "FALHOU ") + text)

    # loose = quanto a caixa de cada peça virada passa do desenho dela (o desenho, triângulo por triângulo, está em tests/test_maquinas.py)
    def fits(b, x0=BAND[0], x1=BAND[1], z0=BAND[2], z1=BAND[3], roof=20, loose=0.05):
        return len(b or []) == 6 and b[0] >= x0 - loose and b[1] <= x1 + loose and b[2] > -0.45 - loose and b[3] < roof and b[4] >= z0 - loose and b[5] <= z1 + loose

    def short(b):
        return [round(v, 1) for v in b or []]

    for key in sorted(k for k in r if k.startswith("erro_")):
        row(False, f"a parte {key[5:]} parou no meio: {r[key][:260]}")
    row(not r.get("modelos"), f"os modelos do grupo chegaram (faltou {r.get('modelos') or 'nenhum'})")
    s = r.get("rua") or {}
    row(s.get("pecas") == [0, 0] and s.get("vivas") == 0 and s.get("placa") == 0 and s.get("guardada") == ["Maquina1", "Maquina1"], f"da rua, nenhuma peça de máquina no céu, nem notas nem placa; as duas ficam guardadas ({s.get('pecas')}, {s.get('guardada')})")
    row(sorted(s.get("canto") or []) == ["FonteNobre"] + ["TopiariaBola"] * 4 and s.get("corpos", 0) >= 1 and s.get("escala") == 0.76, f"o lugar antigo no quintal da mansão tem o chafariz e as quatro topiárias ({s.get('canto')})")
    d = r.get("dentro") or {}
    row(d.get("logo") is True and d.get("pecas", 0) > 3 and d.get("vizinha") == 0 and d.get("vivas") == 1 and d.get("placas") == 1, f"entrou em casa: a máquina já está lá, só a dela ({d.get('pecas')} peças, {d.get('vivas')} viva, {d.get('placas')} placa)")
    row(fits(d.get("lugar")) and abs((d.get("escala") or 0) - 0.76) < 1e-3, f"o modelo de verdade cabe na faixa dela, longe da parede e do teto ({short(d.get('lugar'))}, escala {d.get('escala')})")
    tag = d.get("tag") or [0, 0, 99, 1]
    row(d.get("nome") == d.get("quer") and tag[3] == 0 and tag[0] <= 7.5 and tag[2] < 20, f"em cima, o nome e a renda, do tamanho das coisas do salão ({d.get('nome')}, {tag[0]:.1f} x {tag[1]:.1f} studs, até {tag[2]:.1f} de altura)")
    look = d.get("olha") or [0, 0, 0]
    row(fits(d.get("placa"), z1=-15.9) and (d.get("placa") or [0, 0, 0, 99])[3] < 5 and look[0] < -0.15 and look[2] > 0.5 and d.get("gui") is True, f"a placa de melhorar fica na faixa, olhando a porta e o corredor ({short(d.get('placa'))})")
    row(fits(d.get("notas")) and d.get("voando", 0) > 0 and d.get("rendeu") is True, f"as notas voam da boca até o monte dentro da faixa, e sobe o quanto rendeu ({short(d.get('notas'))})")
    row(not d.get("nasce"), f"parada, nada nasce por quadro ({d.get('nasce')})")

    def party(key, name, film, title):
        p = r.get(key) or {}
        view = p.get("tela") or ["", 0, 0, False, 0]
        now = p.get("agora") or ["", 0, ""]
        row(p.get("ok") is True and p.get("fim") is None and p.get("sobra") == 0 and p.get("rigs", 0) >= 1 and now[0] == name and now[1] > 3, f"{title}: a festa toca e sobra só a máquina de verdade ({p.get('fases')}, {now})")
        row(fits(p.get("lugar"), x0=6, x1=26, z0=-34, z1=-13) and p.get("escondida") is True, f"{title}: nada atravessa o teto nem a parede ({short(p.get('lugar'))}), e a de verdade só aparece no fim")
        if film:
            row(p.get("cams", 0) > 40 and not p.get("fora"), f"{title}: a câmera fica dentro do salão ({p.get('cams')} quadros, fora em {(p.get('fora') or [])[:3]})")
        else:
            row(p.get("cams") == 0, f"{title}: sem tirar a câmera da pessoa")
        row(view[0] == "Custom" and view[1] > 0.99 and view[3] is True and abs(view[4] - 70) < 0.1, f"{title}: a câmera volta para onde olhava ({round(view[1], 3)}, a {view[2]:.1f} studs)")
        return p

    party("compra", "Maquina2", True, "comprada lá dentro")
    party("semcamera", "Maquina3", False, "o nível sem câmera")
    x = r.get("sair") or [9]
    row(x == [0, 0, 0, "Maquina3"], f"saiu de casa: ela some na hora ({x})")
    # (na rua, quem guarda o modelo é a tela: não há peça nenhuma dela no mundo depois da cena)
    p = r.get("darua") or {}
    view, stay = p.get("tela") or ["", 0, 0, False, 0], p.get("fica") or [True]
    row(p.get("ok") is True and p.get("fim") is None and p.get("rigs", 0) >= 1 and p.get("cams", 0) > 40 and not p.get("fora"), f"comprada da rua: a câmera vai ao salão ({p.get('cams')} quadros lá, em {p.get('tempo', 0):.1f} s: {p.get('fases')}; fora em {(p.get('fora') or [])[:3]})")
    row(len(p.get("saltos") or []) == 2 and min(p["saltos"]) >= 1, f"as duas trocas de lugar são no escuro ({p.get('saltos')})")
    row(fits(p.get("lugar"), x0=6, x1=26, z0=-34, z1=-13) and p.get("escondida") is True, f"da rua: a nova cai sem atravessar nada ({short(p.get('lugar'))})")
    row(stay == [False, 0, True, True, 0, "Maquina4", True] and view[0] == "Custom" and view[1] > 0.99 and view[2] < 1 and view[3] is True and p.get("sobra") == 0, f"e volta para onde a pessoa estava, sem salão nem máquina no céu ({stay}, {round(view[1], 3)}, a {view[2]:.2f} studs)")
    p = r.get("perseguido") or {}
    row(p.get("ok") is True and p.get("fim") == "later" and p.get("cams") == 0 and p.get("salao") is False and p.get("avisos") == ["Máquina nova na sua casa! Entre para ver."] and p.get("sobra") == 0, f"perseguido: a câmera não sai, um aviso só, e a festa espera ({p.get('avisos')}, {p.get('fim')})")
    q = r.get("outra") or {}
    row(q.get("ok") is True and q.get("fim") == "later" and q.get("cams") == 0, f"outra compra na mesma hora não quebra a espera ({q.get('fim')}, {q.get('avisos')})")
    e = r.get("entrou") or {}
    row(e.get("fases") in (["later", "entering", "waiting", "playing", "fim"], ["later", "entering", "playing", "fim"]) and e.get("antiga") is True and e.get("agora") == "Maquina6" and e.get("pecas", 0) > 3 and e.get("sobra") == 0 and e.get("tipo") == "Custom",
        f"entrou em casa: vê a antiga, a porta termina e só aí cai a nova, uma vez ({e.get('fases')}, {e.get('agora')})")
    p = party("maior", "Maquina10", True, "a maior de todas")
    row(fits(p.get("parada")) and p.get("tag", 99) < 20, f"a maior cabe na faixa, com o nome embaixo do teto ({short(p.get('parada'))}, nome até {p.get('tag', 99):.1f})")
    p = r.get("troca") or {}
    now = p.get("agora") or [False, "", 0]
    row(p.get("ok") is True and p.get("fim") is None and p.get("sobra") == 0 and now[0] is True and now[1] == "Maquina9" and now[2] > 3 and fits(p.get("lugar"), x0=6, x1=26, z0=-34, z1=-13),
        f"da de blocos, no quintal, para a de dentro de casa: a nova cai no salão, embaixo do teto ({now}, {short(p.get('lugar'))}, {p.get('fases')})")
    v = r.get("vizinho") or []
    row(len(v) == 5 and v[0] > 3 and v[1:] == [0, 1, 0, True], f"na casa do outro: só a dele, sem placa de compra ({v})")
    p = r.get("nivel") or {}
    now = p.get("agora") or ["", 0, "", "?"]
    row(p.get("ok") is True and p.get("fim") == "later" and p.get("cams") == 0 and p.get("avisos") == ["Sua base cresceu! Saia para ver."] and now[0] == "Maquina4" and now[1] > 3 and now[2] == now[3],
        f"subiu a base dentro de casa: a máquina nova já está no salão, com o nome dela, e a festa espera a pessoa sair ({p.get('fim')}, {p.get('avisos')}, {now})")
    e = r.get("saiu") or {}
    row((e.get("fases") or [""])[-1] == "fim" and "playing" in e["fases"] and e.get("rigs", 0) >= 1 and e.get("sobra") == 0 and e.get("tipo") == "Custom", f"saiu: a festa da base toca lá fora, uma vez, e não sobra nada ({e})")
    p = r.get("nivelrua") or {}
    row(p.get("ok") is True and p.get("fim") is None and any(x.startswith("playing") for x in p.get("fases") or []) and p.get("sobra") == 0 and p.get("fora_") == [False, 0] and p.get("agora", [""])[0] == "Maquina10",
        f"subiu a base da rua: a festa é lá fora, sem ir ao salão, e quem entra encontra a máquina nova ({p.get('fases')}, {p.get('fora_')}, {p.get('agora')})")
    p = r.get("parado") or {}
    row(p.get("ok") is True and p.get("fim") is None and p.get("cams") == 0 and p.get("avisos") == ["Máquina nova na sua casa! Entre para ver."] and r.get("quieta") == ["nada", 0, 0], f"menos movimento, da rua: só o aviso ({p.get('avisos')}, {r.get('quieta')})")
    errors = [q["text"][:220] for q in result.get("logs") or [] if q["kind"] == "MessageError" or re.search(r"\[Mint|\[BaseUp|\[BaseNear|\[Home|\[Cutscenes|\[PanelKit", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:3] if errors else ''}")
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
