#!/usr/bin/env python3
"""
Confere A DISPUTA (a coroa da avenida, o gato da máquina, o sapato de ouro, o placar e a janela) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/disputa_check.py              # as duas partes (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/disputa_check.py --servidor   # só o servidor: quem ganha, quem perde e quanto
    python3 avenida/tools/smoke/disputa_check.py --telas      # só a tela: a coroa voando, o fio, o tênis e a janela, com os módulos de verdade
    python3 avenida/tools/smoke/disputa_check.py --servidor --script   # só imprime o script Luau que seria enviado

Servidor: Economy, Plots, Carry, Invasion, Home, Bonus, Crown e Tap de verdade, com a casa invadida e o saco entregue andando pelas portas. Os jogadores são tabelas com
um corpo do Roblox, os tempos longos foram encurtados e nenhum DataStore é tocado. O vizinho que está fora do jogo é uma linha de mentira do Registry.Neighbors (o de
verdade é do vizinhos_check). Não exercitado aqui: o dedo no botão, o som, a rede entre o servidor e a tela, um celular de verdade e gente de verdade.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import casa_check  # noqa: E402
import game_check  # noqa: E402
import maquina_casa_check as palco  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

EXTRA_SYSTEMS = ("Bonus", "Crown", "Tap")
WINDOWS = ("CrownFX", "TapFX", "ShoeFX", "DisputePanel", "TreadmillFX")


def swap(text, old, new, where):
    if text.count(old) != 1:
        raise SystemExit(f"o {where} não tem mais {old!r} uma vez só (atualize o disputa_check.py)")
    return text.replace(old, new)


def patched(name, text):
    if name == "Invasion":  # quem bate no portão e quem invade aqui é uma tabela
        text = swap(text, 'if typeof(attacker) ~= "Instance" or not attacker:IsA("Player") then', 'if type(attacker) ~= "table" then', name)
    return text


def build_servidor():
    casa_check.WANTED = tuple(casa_check.WANTED) + tuple(s for s in EXTRA_SYSTEMS if s not in casa_check.WANTED)
    names = ", ".join(json.dumps(s) for s in casa_check.systems())
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list([(n, patched(n, t)) for n, t in casa_check.game_sources()]),
        f"local SYSTEMS = {{ {names} }}",
        casa_check.HOOK, game_check.default_data(), casa_check.HEAD, casa_check.BODY, SERVER, casa_check.TAIL,
    ])


def build_telas():
    """O palco do maquina_casa_check (a rua, as casas do PlotBuilder com os modelos do grupo, a câmera e o quadro), com as telas da disputa em cima."""
    casa = palco.casa
    have = set(casa.CLIENTS)
    extra = [n for n in screens_check.with_needs(WINDOWS) if n not in have]
    usual = casa.client_source
    casa.client_source = lambda name: screens_check.client_source(name) if name in extra else usual(name)
    casa.CLIENTS = tuple(casa.CLIENTS) + tuple(extra)
    casa.MODELS = tuple(casa.MODELS) + ("Casa2", "Casa3", "Esteira1", "Esteira2")
    shared, game, clients = casa.sources()
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(shared),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list(clients),
        "local WANTED = { " + ", ".join(f'"{n}"' for n in casa.MODELS) + " }",
        "local SIZES = {}",
        casa.stand_ins(), museum_check.HEAD, casa.STAGE, palco.ANTES, casa.PALCO, TELAS,
    ])


SERVER = r"""
	machines() scenes()
	local Crown, Tap, Bonus = Registry.Crown, Registry.Tap, Registry.Bonus
	local Formulas, TapRules = require(Shared.Formulas), require(Shared.TapRules)
	local K, G = Config.Crown, Config.Tap
	K.Settle, K.Rest = 2, 5 -- só neste teste: a coroa sem dono espera menos, e o primeiro descanso é curto
	local logged, sent, ends, warned, args, mates = {}, {}, {}, {}, {}, false
	local function warned_(...) local list = { ... } for i, v in list do list[i] = tostring(v) end table.insert(warned, table.concat(list, " ")) end
	Crown.Warn, Tap.Warn = warned_, warned_
	Registry.Analytics.Log = function(who, name, value, fields) table.insert(logged, who.Name .. " " .. name .. " " .. math.floor(value) .. " " .. tostring(fields and (fields.de or fields.como))) end
	Registry.Remotes.State = { FireClient = function(_, who, snapshot) sent[who.Name] = snapshot end }
	Registry.Remotes.Event = { FireClient = function() end, FireAllClients = function(_, kind, data) table.insert(ends, { kind, data and data.plot, data and data.from, data and data.how }) end }
	Registry.Remotes.NotifyPlayer = function(player, key, values) table.insert(notes, player.Name .. " " .. key) args[player.Name .. " " .. key] = values end
	Registry.Tutorial = { Step = function(p) return p.profile.Data.Tutorial end, OnRobbed = function() end, OnDelivered = function() end }
	Registry.Ranking = setmetatable({}, { __index = function() return function() end end }) -- a tabela da semana é do ranking_check
	Registry.Data.PlayTimeNow = function(p) return if p.young then 0 else 1e6 end
	Registry.Gangs = { Same = function() return mates end, Delivered = function() end }
	local away = {}
	Registry.Neighbors = { Bases = function() return away end, PlayerList = function() return people end, Avenged = function() end, Yield = function() return nil end, PlotOf = function() return nil end }
	local stats = {}
	Crown.PlayerList = function() return people end
	Crown.StatsOf = function(p) return stats[p.Name] end
	local folder = ReplicatedStorage.Dispute
	local function see(...) local out = {} for i, name in { ... } do out[i] = folder:GetAttribute(name) end return out end
	local function placar() return HttpService:JSONDecode(folder:GetAttribute("Rows") or "[]") end
	local function person(name, over)
		local list = Instance.new("Folder")
		local first = Instance.new("IntValue")
		first.Name, first.Parent = "$", list
		stats[name] = list
		local p = fake(name, over)
		p.profile.CanSave, p.profile.Final = true, false
		p.profile.Data.Tutorial = 6 -- a lição já foi feita
		return p
	end
	local function leave(p)
		for _, name in SYSTEMS do
			if Registry[name].OnPlayerRemoving then Registry[name].OnPlayerRemoving(p) end
		end
		if Plots.IndexOf(p) then Plots.Release(p) end
		table.remove(people, table.find(people, p))
		p.Parent = nil
		p.Character:Destroy()
	end
	local function at_(p, i) pivot(p, baseOf(i) * CFrame.new(0, 0.6 + standing(p), 24)) end
	local function columns(p) local out = {} for _, d in stats[p.Name]:GetChildren() do table.insert(out, d.Name .. "=" .. tostring(d.Value)) end return out end
	-- o botão do gato mora num ponto (Attachment), e não numa peça: a distância é a do mundo
	local function tug(p, prompt, part)
		if not prompt then return "sem botão" end
		if (rootOf(p).Position - prompt.Parent.WorldPosition).Magnitude > prompt.MaxActivationDistance then return "longe" end
		local h = _G.Handlers[prompt] or {}
		if h.PromptButtonHoldBegan then h.PromptButtonHoldBegan(p) end
		task.wait(prompt.HoldDuration * (part or 1) + 0.03)
		if h.Triggered then h.Triggered(p) end -- mesmo soltando antes: um cliente modificado dispararia
		return true
	end
	local function tapPrompt(i) local mint = mintOf(i) local point = mint and mint.Anchor:FindFirstChild("TapPoint") return point and point:FindFirstChild("TapPrompt") end
	local function box() return Workspace:FindFirstChild("TapBox") end

	-- 1) sozinha no servidor: a coroa está na casa de um vizinho que está fora do jogo
	local ana = person("Ana", { House = 2, Farm = 4, Wallet = 100, Treadmill = { Tier = 1, Level = 8 } })
	local a = Plots.Assign(ana)
	at_(ana, a)
	local models = Plots.Models()
	away = { { Plot = #models, Id = 4242, Name = "Vizinha", Income = Formulas.FarmIncome(8), Level = 5 } }
	r.alone = { waitFor(function() return folder:GetAttribute("CrownUser") == 4242 end, 8), see("Crown", "CrownName", "CrownFrom", "CrownHow"), #models }
	r.aloneRest = folder:GetAttribute("CrownRest") <= Workspace:GetServerTimeNow()
	r.aloneNote = noted("Ana CROWN_LOST") or noted("Ana CROWN_TOOK") or noted("Ana CROWN_GOT")
	local rows = placar()
	r.rows = { #rows, rows[1] and rows[1].Name, rows[2] and rows[2].Name, rows[2] and rows[2].Neighbor }

	-- 2) chega gente: uma casa nova melhor não puxa a coroa; o novato de escudo não concorre; a vizinha sai da praça e ela vai para a melhor
	local beto = person("Beto", { House = 2, Farm = 9, Vault = 400, Treadmill = { Tier = 2, Level = 60 } }) -- 200 km/h; o Caio, com a base no 12, mostra 189 no nível 2
	local b = Plots.Assign(beto)
	at_(beto, b)
	local caio = person("Caio", { House = 1, Farm = 12, Vault = 50, Treadmill = { Tier = 1, Level = 2 } })
	caio.young = true
	local c = Plots.Assign(caio)
	at_(caio, c)
	task.wait(K.Settle + 2.5)
	r.stay = see("CrownUser")[1]
	away = {}
	r.next = { waitFor(function() return folder:GetAttribute("CrownUser") == beto.UserId end, 10), see("Crown", "CrownName", "CrownHow"), b, noted("Beto CROWN_GOT") }
	r.shoe = { see("Shoe", "ShoeUser"), b, beto.UserId, noted("Beto SHOE_GOT") }
	task.wait(1.2)
	r.columns = { columns(ana), columns(beto), columns(caio) }

	-- 3) as notas douradas: a máquina dele imprime 10% a mais, e só ela
	local function printed(time)
		local a0, b0 = ana.profile.Data.Vault, beto.profile.Data.Vault
		task.wait(time)
		return ana.profile.Data.Vault - a0, beto.profile.Data.Vault - b0
	end
	local da, db = printed(5)
	local ticks = da / Formulas.FarmIncome(4)
	r.gold = { db / ticks / Formulas.FarmIncome(9), K.Bonus, folder:GetAttribute("CrownGold") - Workspace:GetServerTimeNow(), Crown.Times(beto), Crown.Times(ana) }
	r.other = { Bonus.Pay(beto, "Farm", 1000), Bonus.Pay(ana, "Farm", 1000) }
	r.push = sent.Beto and sent.Beto.Bonus and sent.Beto.Bonus.Farm

	-- 4) o gato: dentro da casa dele, soltar antes não vale; segurou os 2 s, entrou
	caio.young = nil
	local from = tapPrompt(b)
	r.outside = tug(ana, from)
	r.prompt = from and { from.HoldDuration, from:GetAttribute("For"), from:GetAttribute("ActionKey"), from.RequiresLineOfSight }
	r.enter = goIn(ana, b, "RaidPrompt")
	r.toMint = walk(ana, hallOf(b), { 13, -23.5 }) or "livre"
	r.short = { tug(ana, tapPrompt(b), 0.4), folder:GetAttribute("Taps"), noted("Ana TAP_PUT") }
	task.wait(0.6)
	r.put = { tug(ana, tapPrompt(b)), waitFor(function() return folder:GetAttribute("Taps") ~= "" end, 2), folder:GetAttribute("Taps"), noted("Ana TAP_PUT"), noted("Beto TAP_IN") }
	r.decoded = TapRules.Decode and #TapRules.Decode(folder:GetAttribute("Taps"))
	task.wait(0.6)
	r.again = { tug(ana, tapPrompt(b)), noted("Ana TAP_BUSY") }
	-- 20% do que a dele imprime, até 40% do que a dela rende: sai do cofre dele e entra no dela, igual
	da, db = printed(5)
	local own, his = Formulas.FarmIncome(4), Formulas.FarmIncome(9) * K.Bonus
	r.rate = { (da - own * ticks) / ticks, (his * ticks - db) / ticks, TapRules.Rate(his, own), G.Share * his, G.Cap * own }

	-- 5) a caixinha na parede de cada casa: do lado de fora, com o caminho livre até ela, e o botão da máquina volta em cada reforma
	r.boxes = {}
	for house = 1, 4 do
		beto.profile.Data.House = house
		Plots.Rebuild(beto)
		task.wait(0.3)
		local part = box()
		if part then
			local spot = part.Position + part.CFrame.ZVector * 3.4
			local ground = Workspace:Raycast(spot + Vector3.new(0, 2, 0), Vector3.new(0, -14, 0), rayParams)
			local cf = CFrame.lookAt(ground.Position + Vector3.new(0, standing(beto) + 0.05, 0), Vector3.new(part.Position.X, ground.Position.Y + standing(beto) + 0.05, part.Position.Z))
			filters()
			local eye = cf.Position + Vector3.new(0, 1.5, 0)
			local see_ = Workspace:Raycast(eye, part.Position - eye, rayParams)
			local wall = Workspace:Raycast(part.Position + part.CFrame.ZVector * 1.5, -part.CFrame.ZVector * 4, rayParams)
			table.insert(r.boxes, { house, { footing(beto, cf) }, see_ and see_.Instance:GetFullName() or "livre", wall and math.floor(wall.Distance * 100) / 100 or -1, tapPrompt(b) ~= nil, (cf.Position - part.Position).Magnitude })
		else
			table.insert(r.boxes, { house, "sem caixinha" })
		end
	end
	beto.profile.Data.House = 2
	Plots.Rebuild(beto)
	task.wait(0.3)

	-- 6) a mesma invasão leva o cofre, e o saco entregue em casa leva a coroa
	K.Rest = 120
	if not inside(ana, b) then r.back = goIn(ana, b, "RaidPrompt") end
	r.toVault = walk(ana, hallOf(b), { 0, -35.4 }) or "livre"
	task.wait(0.3)
	press(ana, vaultPrompt(b, "StealPrompt"))
	local bag = Carry.Get(ana)
	r.bag = bag and { bag.Kind, bag.Amount, bag.Crown ~= nil }
	r.held = see("CrownUser")[1] == beto.UserId -- roubou, mas ainda não entregou: continua dele
	walk(ana, hallOf(b), { 0, -1.3 })
	waitFor(function() return ana.attrs.HomeIn == nil end, 3)
	task.wait(0.4)
	if Carry.Get(ana) then Carry.Get(ana).PickedAt -= 120 end
	local now = Workspace:GetServerTimeNow()
	at_(ana, a)
	r.home = waitFor(function() return not Carry.IsCarrying(ana) end, 4)
	task.wait(0.3)
	r.took = { see("Crown", "CrownUser", "CrownName", "CrownFrom", "CrownHow"), a, ana.UserId, b }
	r.tookAt = { folder:GetAttribute("CrownAt") - now, folder:GetAttribute("CrownRest") - folder:GetAttribute("CrownAt"), K.Rest }
	r.told = { noted("Beto CROWN_LOST"), noted("Caio CROWN_TOOK"), noted("Ana CROWN_GOT"), args["Beto CROWN_LOST"] and args["Beto CROWN_LOST"].name }
	r.save = { ana.profile.Data.Crown and ana.profile.Data.Crown.Took, beto.profile.Data.Crown and beto.profile.Data.Crown.Took }
	r.event = table.find(logged, "Ana coroa_tomada 1 jogador") ~= nil
	r.moved = { Crown.Times(ana), Crown.Times(beto) }

	-- 7) nos dois minutos de descanso ela não troca: o cofre avisa, e o saco entregue vale só o dinheiro
	ana.profile.Data.Vault = 300
	r.enter2 = goIn(caio, a, "RaidPrompt")
	r.toVault2 = walk(caio, hallOf(a), { 0, -35.4 }) or "livre"
	task.wait(0.3)
	press(caio, vaultPrompt(a, "StealPrompt"))
	r.rest = { noted("Caio CROWN_REST"), args["Caio CROWN_REST"] and args["Caio CROWN_REST"].time, Carry.IsCarrying(caio), Carry.Get(caio) and Carry.Get(caio).Crown ~= nil }
	walk(caio, hallOf(a), { 0, -1.3 })
	waitFor(function() return caio.attrs.HomeIn == nil end, 3)
	task.wait(0.4)
	if Carry.Get(caio) then Carry.Get(caio).PickedAt -= 120 end
	at_(caio, c)
	r.home2 = waitFor(function() return not Carry.IsCarrying(caio) end, 4)
	r.same = see("CrownUser")[1] == ana.UserId

	-- 8) arrancar: quem não é da casa não consegue, de longe também não; o dono corta em 1 s
	local part = box()
	local front = part and CFrame.lookAt(part.Position + part.CFrame.ZVector * 3.4, part.Position)
	local cut = part and part:FindFirstChild("CutPrompt")
	r.cutPrompt = cut and { cut.HoldDuration, cut:GetAttribute("For"), cut:GetAttribute("ActionKey") }
	if cut then
		pivot(caio, front)
		press(caio, cut)
		local others = folder:GetAttribute("Taps") ~= ""
		at_(beto, b)
		local h = _G.Handlers[cut]
		h.PromptButtonHoldBegan(beto) task.wait(1.05) h.Triggered(beto)
		local far = folder:GetAttribute("Taps") ~= ""
		task.wait(0.6)
		pivot(beto, front)
		press(beto, cut)
		task.wait(0.2)
		r.cut = { others, far, folder:GetAttribute("Taps"), noted("Ana TAP_CUT"), noted("Beto TAP_OFF"), box() == nil, args["Ana TAP_CUT"] and args["Ana TAP_CUT"].amount }
		r.ended = ends[#ends]
		local save = ana.profile.Data.Tap
		r.wind = save and { save.Put, math.floor(save.Brought), save.Ready - Workspace:GetServerTimeNow(), G.MinWind }
		r.cutLog = logged[#logged]
	end
	da, db = printed(3)
	r.whole = db / da / (Formulas.FarmIncome(9) / (Formulas.FarmIncome(4) * K.Bonus)) -- a dele voltou inteira, e os 10% agora são dela

	-- 9) o sapato: o Caio treina e passa, com menos níveis de esteira que o Beto (o km/h da tela conta a base: 270)
	caio.profile.Data.Treadmill.Level = 20
	r.shoe2 = { waitFor(function() return folder:GetAttribute("ShoeUser") == caio.UserId end, 4), see("Shoe", "ShoeFrom"), c, b, noted("Caio SHOE_GOT"), noted("Beto SHOE_LOST"), noted("Ana SHOE_LOST") }
	task.wait(1.2)
	r.speed = columns(caio)

	-- 10) a dona da coroa sai do jogo: ela vai para a melhor casa que ficou; saem todos: não é de ninguém
	leave(ana)
	r.left = { waitFor(function() return folder:GetAttribute("CrownUser") == caio.UserId end, 10), see("Crown", "CrownHow"), c, noted("Caio CROWN_GOT"), #placar() }
	leave(caio)
	r.left2 = { waitFor(function() return folder:GetAttribute("CrownUser") == beto.UserId end, 10), waitFor(function() return folder:GetAttribute("ShoeUser") == beto.UserId end, 4), see("Shoe")[1] == b }
	leave(beto)
	r.empty = { waitFor(function() return folder:GetAttribute("Crown") == 0 end, 8), see("CrownUser", "Shoe", "Taps", "Rows") }
	r.warned = warned
"""


TELAS = r"""
local Crown, Tap, Shoe, Kit, Panel = require(Client.CrownFX), require(Client.TapFX), require(Client.ShoeFX), require(Client.DisputeKit), require(Client.DisputePanel)
local PanelKit, Guide = require(Client.PanelKit), require(Client.RouteGuide)
local TapRules, HttpService_ = require(Shared.TapRules), game:GetService("HttpService")
local toasts = {}
PanelKit.Init(playerGui, function(text) table.insert(toasts, text) end)
_G.Tela.Players.GetPlayerByUserId = function(_, id) return if id == 1 then player elseif id == 2 then friend else nil end
local old = ReplicatedStorage:FindFirstChild("Dispute")
if old then old:Destroy() end
local state = Instance.new("Folder")
state.Name, state.Parent = "Dispute", ReplicatedStorage
local function give(...) for _, pair in { ... } do state:SetAttribute(pair[1], pair[2]) end end
local function clock() return Workspace:GetServerTimeNow() end

-- as casas: a da pessoa (4), a do outro (1), as duas com esteira, e a de um vizinho do outro lado da praça (3)
local LEVELS, FAR = { [1] = 4, [2] = 1, [5] = 3 }, 5
local BASES = { [1] = 4, [2] = 1, [5] = 30 } -- o nível da base de cada uma: o prédio da Pedra, o barraco e o prédio inteiro
local LevelRules = require(Shared.LevelRules)
local function house(i)
	local plot = Workspace.Plots["Plot" .. i]
	if plot:FindFirstChild("Built") then plot.Built:Destroy() end
	local built = Builder.Build(plot, i, { House = LEVELS[i], Fence = 0, Farm = BASES[i], Pistons = { Ferro = 1, Aco = 0, Blindado = 0 }, Vault = 1000, Treadmill = { Tier = 2, Level = 12 } })
	built:SetAttribute("LocksOut", 0)
	built.Parent = plot
	plot:SetAttribute("BaseLevel", BASES[i]) -- como o Plots.SetSignAttributes
	if not homes:FindFirstChild("Home" .. i) then
		local home = Instance.new("Model")
		home.Name = "Home" .. i
		home:SetAttribute("PlotIndex", i)
		home.Parent = homes
	end
	homes["Home" .. i]:SetAttribute("Level", LEVELS[i])
	return plot
end
for i in LEVELS do plots[i] = house(i) end
local function models(name) local list = {} for _, d in FX.Folder():GetChildren() do if d.Name == name then table.insert(list, d) end end return list end
local function box(list) -- { menor, maior } canto do mundo, das peças que aparecem
	local lo, hi = Vector3.one * math.huge, Vector3.one * -math.huge
	for _, p in list do
		if p:IsA("BasePart") and p.Transparency < 0.95 and math.abs(p.Position.Y) < 1000 then -- o que está guardado fica longe do mundo
			local h, c = p.Size / 2, p.CFrame
			local reach = Vector3.new(math.abs(c.RightVector.X) * h.X + math.abs(c.UpVector.X) * h.Y + math.abs(c.LookVector.X) * h.Z,
				math.abs(c.RightVector.Y) * h.X + math.abs(c.UpVector.Y) * h.Y + math.abs(c.LookVector.Y) * h.Z, math.abs(c.RightVector.Z) * h.X + math.abs(c.UpVector.Z) * h.Y + math.abs(c.LookVector.Z) * h.Z)
			lo, hi = lo:Min(c.Position - reach), hi:Max(c.Position + reach)
		end
	end
	return lo, hi
end
local function v3(v) return { math.round(v.X * 100) / 100, math.round(v.Y * 100) / 100, math.round(v.Z * 100) / 100 } end
local plain = {} -- a cor de sempre de cada nota
for i in LEVELS do for _, d in plots[i].Built.Mint:GetDescendants() do if d:IsA("BasePart") then plain[d] = d.Color:ToHex() end end end
local function golden(i) -- quantas notas da máquina estão de outra cor (a do ouro)
	local n, all = 0, 0
	for _, d in plots[i].Built.Mint:GetDescendants() do
		if d:IsA("BasePart") and string.sub(d.Name, 1, 5) == "Nota_" then
			all += 1
			if plain[d] ~= d.Color:ToHex() then n += 1 end
		end
	end
	return { n, all }
end

-- 1) entrou no servidor: a coroa já está no telhado do outro, e a coroinha na cabeça dele
player:SetAttribute("LessMotion", nil)
other:PivotTo(base(2) * CFrame.new(3, FLOOR + standing, 14))
put(base(1) * CFrame.new(0, FLOOR + standing, 20))
give({ "Crown", 2 }, { "CrownUser", 2 }, { "CrownName", "Mr Binho" }, { "CrownFrom", 0 }, { "CrownHow", "best" }, { "CrownRest", 0 }, { "CrownGold", clock() + 300 }, { "CrownAt", clock() - 50 })
give({ "Shoe", 2 }, { "ShoeUser", 2 }, { "ShoeFrom", 0 }, { "ShoeAt", clock() - 50 }, { "Taps", "" }, { "Rows", "[]" })
task.spawn(Crown.Start)
task.spawn(Tap.Start)
task.spawn(Shoe.Start)
task.wait(1.6)
run("telhado", function()
	r.telhado = {}
	for _, i in { 2, 1, 5 } do
		player:SetAttribute("LessMotion", true) -- sem o voo: só o lugar
		give({ "Crown", i }, { "CrownFrom", 0 }, { "CrownAt", clock() })
		task.wait(1.2)
		local big = models("CoroaAvenida")
		local lo, hi = box(big[1] and big[1]:GetDescendants() or {})
		local center = (lo + hi) / 2
		-- o telhado de verdade embaixo dela: o ponto mais alto do que ela toca de cima
		-- (no prédio, o enfeite do telhado só vem com o modelo: vale o alto dele, que é o do models.json; tests/test_andares.py)
		local roof = if LevelRules.Roof(BASES[i]) > 0 then plots[i].Anchors.Position.Y + LevelRules.Roof(BASES[i]) else -999
		for _, d in plots[i].Built:GetDescendants() do
			if d:IsA("BasePart") and d.Transparency < 0.95 then
				local a, b = box({ d })
				if b.Y < 60 and b.X > lo.X and a.X < hi.X and b.Z > lo.Z and a.Z < hi.Z then roof = math.max(roof, b.Y) end
			end
		end
		table.insert(r.telhado, { i, LEVELS[i], #big, math.round((lo.Y - roof) * 100) / 100, math.round((hi.Y - lo.Y) * 10) / 10, math.round(base(i):PointToObjectSpace(center).X * 10) / 10, big[1] and #big[1]:GetDescendants() })
	end
	player:SetAttribute("LessMotion", nil)
	give({ "Crown", 2 }, { "CrownFrom", 0 }, { "CrownAt", clock() - 50 })
	task.wait(3.8) -- ela voa de volta, e a coroinha só aparece depois que ela pousa
	local small = models("CoroaCabeca")
	small = small[1] or other:FindFirstChild("CoroaCabeca", true)
	local lo, hi = box(small and small:GetDescendants() or {})
	local head = other.Head
	r.cabeca = { small ~= nil, math.round((lo.Y - head.Position.Y) / head.Size.Y * 100) / 100, math.round((((lo + hi) / 2 - head.Position) * Vector3.new(1, 0, 1)).Magnitude * 100) / 100, math.round((hi.X - lo.X) / head.Size.X * 100) / 100 }
	r.ouro = { golden(2), golden(1) }
	local one = models("CoroaAvenida")[1]
	local part = one and one:FindFirstChildWhichIsA("BasePart", true)
	local a = part and part.CFrame
	task.wait(1)
	r.gira = part and { (a.Position - part.Position).Magnitude > 0.01 or a.LookVector:Dot(part.CFrame.LookVector) < 0.9999, one:FindFirstChildWhichIsA("BasePart", true).Anchored }
end)

-- 2) o voo: do telhado dele ao meu, por cima da praça, com a cena curta só para quem ganhou
local function flight(from, to, user, won)
	local row = { quadros = 0, duas = 0, alto = -999, salto = 0, cenas = 0, lento = 0, custo = 0 }
	local last, t0 = nil, os.clock()
	local wasCam = camera.CameraType
	watch = function(dt)
		row.quadros += 1
		row.lento = math.max(row.lento, math.floor(dt * 1000))
		local list = models("CoroaAvenida")
		if #list ~= 1 then row.duas += 1 end
		if list[1] then
			local lo, hi = box(list[1]:GetDescendants())
			local at = (lo + hi) / 2
			row.alto = math.max(row.alto, at.Y)
			if last then
				local v = (at - last).Magnitude
				row.salto = math.max(row.salto, v)
				if v > 0.15 then row.pousou = math.floor((os.clock() - t0) * 100) / 100 end
			end
			last = at
		end
		if camera.CameraType == Enum.CameraType.Scriptable then row.cenas += 1 end
	end
	give({ "Crown", to }, { "CrownUser", user }, { "CrownName", if user == 1 then "Ana" else "Mr Binho" }, { "CrownFrom", from }, { "CrownHow", "took" }, { "CrownRest", clock() + 120 }, { "CrownGold", clock() + 900 }, { "CrownAt", clock() })
	if won then
		local t1 = os.clock()
		row.filme = Crown.Won({})
		row.tempo = math.floor((os.clock() - t1) * 100) / 100
	end
	task.wait(5)
	watch = nil
	row.camera = camera.CameraType.Name .. " " .. wasCam.Name
	local seat = Crown.Seat(to)
	row.longe = last and math.floor(((last - seat.Position) * Vector3.new(1, 0, 1)).Magnitude * 100) / 100
	row.sobra = playerGui:FindFirstChild("SceneCrown") ~= nil
	return row
end
run("voo", function()
	r.voo = flight(2, 1, 1, true)
	task.wait(3)
	r.voo2 = flight(1, 2, 2, false) -- os outros veem o voo, e a câmera deles não anda
	player:SetAttribute("LessMotion", true)
	r.parado = flight(2, 1, 1, true)
	player:SetAttribute("LessMotion", nil)
	r.minhaCabeca = me:FindFirstChild("CoroaCabeca", true) ~= nil or #models("CoroaCabeca") == 1
	r.ouro2 = { golden(2), golden(1) }
end)

-- 3) o gato: o fio sai da parede do outro, vai rente ao chão e chega na minha; o gatinho na máquina; arrancou, ele pula, corre até o bueiro e some
local function tap(from, to) return TapRules.Encode({ { Plot = from, From = to, At = clock(), Until = clock() + 300 } }) end
run("fio", function()
	r.mapa = Workspace:FindFirstChild("Map") ~= nil
	r.fios = {}
	for _, pair in { { 2, 1 }, { 5, 1 }, { 1, 5 } } do
		give({ "Taps", tap(pair[1], pair[2]) })
		task.wait(3.2)
		local wire = models("FioGato")[1]
		local row = { pair[1], pair[2], #models("FioGato"), wire and #wire:GetChildren(), 0, 0, 0 }
		local params = RaycastParams.new()
		params.FilterType, params.FilterDescendantsInstances = Enum.RaycastFilterType.Exclude, { FX.Folder(), me, other }
		local worst, wide = {}, 0
		for _, part in wire and wire:GetChildren() or {} do
			if part.Name == "Fio" and part.Transparency < 1 then
				row[5] += 1
				local flat = math.abs((part.CFrame * CFrame.Angles(0, 0, 0)).Position.Y - base(pair[1]).Y) < 1.2
				if flat then
					row[6] += 1
					local hit = Workspace:Raycast(part.Position + Vector3.new(0, 2.5, 0), Vector3.new(0, -6, 0), params)
					local gap = if hit then part.Position.Y - hit.Position.Y else 99
					if (gap < 0 or gap > 0.6) and base(pair[1]):PointToObjectSpace(part.Position).Y < 0.6 then table.insert(worst, { math.round(gap * 100) / 100, hit and hit.Instance.Name or "nada", v3(part.Position) }) end
				end
				if part.CanCollide or part.CanTouch or part.CanQuery then row[7] += 1 end
			end
		end
		row[8] = { #worst, worst }
		row[9] = #models("NotaFio")
		row[10] = #models("CaixaGato")
		table.insert(r.fios, row)
		give({ "Taps", "" })
		task.wait(1.2)
	end
	-- a notinha anda do outro para mim
	give({ "Taps", tap(2, 1) })
	task.wait(3.5)
	r.nota = {}
	local coins = {}
	for _, coin in models("NotaFio") do local p = coin:FindFirstChildWhichIsA("BasePart", true) table.insert(coins, { p, p.Position }) end
	task.wait(0.4)
	local line = {} -- os pedaços do fio, na ordem: da parede da vítima até a casa do ladrão
	for _, part in models("FioGato")[1]:GetChildren() do if part.Name == "Fio" then table.insert(line, part.Position) end end
	r.ponta = { math.floor((line[1] - base(2).Position).Magnitude), math.floor((line[#line] - base(1).Position).Magnitude) }
	local function along(at) -- em que altura do fio ela está
		local best, where = math.huge, 0
		for i = 1, #line - 1 do
			local way = line[i + 1] - line[i]
			local k = math.clamp((at - line[i]):Dot(way) / math.max(1e-3, way:Dot(way)), 0, 1)
			local gap = (line[i] + way * k - at).Magnitude
			if gap < best then best, where = gap, i + k end
		end
		return where
	end
	for _, one in coins do
		if math.abs(one[2].Y) < 1000 and math.abs(one[1].Position.Y) < 1000 then table.insert(r.nota, math.floor((along(one[1].Position) - along(one[2])) * 100) / 100) end
	end
	-- dentro da casa dele: o gatinho morde a máquina
	player:SetAttribute("HomeIn", 2)
	put(hall(2) * CFrame.new(8, standing, -20))
	camera.CFrame = CFrame.lookAt(root.Position + Vector3.new(0, 3, 0), hall(2) * Vector3.new(L.Machine.X, 2, L.Machine.Z))
	task.wait(1.2)
	-- são dois na tela: a carinha na caixinha da rua e o que morde a máquina. Vale o mais perto dela (a ordem na pasta muda com a hora em que o modelo chega)
	local mint, cat, lo, hi = plots[2].Built.Mint.Anchor.Position, nil, nil, nil
	for _, one in models("GatoMaquina") do
		local a, b = box(one:GetDescendants())
		if a.X < b.X and (not cat or ((a + b) / 2 - mint).Magnitude < ((lo + hi) / 2 - mint).Magnitude) then
			cat, lo, hi = one, a, b
		end
	end
	r.mordendo = { cat ~= nil, cat and v3((lo + hi) / 2 - mint), cat and v3(hi - lo), #models("GatoMaquina") }
	player:SetAttribute("HomeIn", nil)
	put(base(2) * CFrame.new(-6, FLOOR + standing, 12))
	task.wait(0.6)
	-- arrancou
	local row = { quadros = 0, visto = 0, alto = -999, andou = 0 }
	local first, prev = nil, nil
	Tap.Ended({ plot = 2, from = 1, how = "cut" })
	give({ "Taps", "" })
	watch = function()
		row.quadros += 1
		local c = models("GatoMaquina")[1]
		if c then
			local l, h = box(c:GetDescendants())
			if l.Y < 60 and h.Y > -60 and l.X < h.X then
				row.visto += 1
				local at = (l + h) / 2
				first = first or at
				row.alto = math.max(row.alto, l.Y - base(2).Y)
				if prev then row.andou += (at - prev).Magnitude end
				prev = at
			end
		end
	end
	task.wait(9)
	watch = nil
	row.longe = first and prev and math.floor(((prev - first) * Vector3.new(1, 0, 1)).Magnitude * 10) / 10
	row.sobra = #models("GatoMaquina") + #models("FioGato") + #models("CaixaGato") + #models("NotaFio")
	r.fuga = row
end)

-- 4) o tênis: em cima da esteira dele, voa para a minha, e eu deixo pegadas de ouro
run("tenis", function()
	put(base(1) * CFrame.new(0, FLOOR + standing, 26))
	task.wait(0.5)
	local one = models("TenisAsa")[1]
	local lo, hi = box(one and one:GetDescendants() or {})
	local belt = plots[2].Built.Treadmill.Belt
	r.tenis = { #models("TenisAsa"), one and v3((lo + hi) / 2 - belt.Position), one and v3(hi - lo) }
	local row = { quadros = 0, alto = -999, salto = 0 }
	local last = nil
	watch = function()
		row.quadros += 1
		local s = models("TenisAsa")[1]
		if s then
			local l, h = box(s:GetDescendants())
			local at = (l + h) / 2
			row.alto = math.max(row.alto, at.Y)
			if last then row.salto = math.max(row.salto, (at - last).Magnitude) end
			last = at
		end
	end
	give({ "ShoeFrom", 2 }, { "Shoe", 1 }, { "ShoeUser", 1 }, { "ShoeAt", clock() })
	task.wait(4.5)
	watch = nil
	row.chegou = last and math.floor(((last - plots[1].Built.Treadmill.Belt.Position) * Vector3.new(1, 0, 1)).Magnitude * 100) / 100
	r.tenisVoo = row
	local most = 0
	for k = 1, 60 do
		put(base(1) * CFrame.new(-15 + k * 0.5, FLOOR + standing, 27))
		task.wait()
		if k % 4 == 0 then
			local n = 0
			for _, m in models("PegadaOuro") do local p = m:FindFirstChildWhichIsA("BasePart", true) if p and p.Transparency < 1 then n += 1 end end
			most = math.max(most, n)
		end
	end
	task.wait(3.2)
	local left = 0
	for _, m in models("PegadaOuro") do local p = m:FindFirstChildWhichIsA("BasePart", true) if p and p.Transparency < 1 then left += 1 end end
	r.pegadas = { most, left }
end)

-- 5) a janela: seis telas, duas línguas, e nada passa da folha nem da caixa
run("janela", function()
	give({ "Crown", 5 }, { "CrownUser", 77 }, { "CrownName", "xX_Capivara_BR_2012" }, { "CrownHow", "best" }, { "CrownRest", 0 }, { "CrownAt", clock() - 3000 })
	give({ "Shoe", 2 }, { "ShoeUser", 2 }, { "ShoeAt", clock() - 50 })
	give({ "Rows", HttpService_:JSONEncode({ { Id = 1, Name = "Ana", Plot = 1, Farm = 5, Income = 32, Level = 9 }, { Id = 2, Name = "Mr Binho", Plot = 2, Farm = 9, Income = 350, Level = 30 },
		{ Id = 77, Name = "xX_Capivara_BR_2012", Plot = 5, Farm = 12, Income = 650, Level = 12, Neighbor = true } }) })
	local tight, seen, small = {}, 0, {}
	for _, lang in { "pt", "en" } do
		require(Shared.Locale).Set(lang)
		for name, size in { pc = Vector2.new(1280, 720), celular = Vector2.new(750, 381), empe = Vector2.new(390, 844), iphone = Vector2.new(832, 440), tablet = Vector2.new(1180, 820), tv = Vector2.new(1920, 1080) } do
			view = size
			Panel.Open()
			task.wait(0.35)
			local gui = playerGui:FindFirstChild("AvenidaPanels")
			for _, d in gui:GetDescendants() do
				if d:IsA("TextLabel") and d.Visible and d.Text ~= "" and d.AbsoluteSize.X > 2 and not string.find(d.Name, "^Skin") then
					local up, on = d.Parent, true
					while up and up ~= gui do if up:IsA("GuiObject") and not up.Visible then on = false end up = up.Parent end
					if on then
						seen += 1
						if not d.TextFits then table.insert(tight, name .. " " .. lang .. ": " .. d.ContentText) end
						if d.TextScaled and d.TextBounds.Y < 9 then table.insert(small, name .. " " .. lang .. ": " .. d.ContentText) end
					end
				end
			end
			Panel.Close()
			task.wait(0.15)
		end
	end
	r.janela = { seen, tight, small }
	require(Shared.Locale).Set("pt")
	view = Vector2.new(1280, 720)
	Panel.Open()
	task.wait(0.4)
	local go = playerGui:FindFirstChild("Primary", true)
	r.botao = { Panel.IsOpen(), go ~= nil, go and press[go] ~= nil }
	if go and press[go] then
		Guide.Update({ Tutorial = 6, Weapons = { Soco = 1 } })
		press[go]()
		task.wait(1)
		r.rota = { Panel.IsOpen(), Guide.Marked and Guide.Marked() or "?" }
	end
end)
beat:Disconnect()
Workspace.CurrentCamera = oldCamera
r.avisos = toasts
return HttpService:JSONEncode(out)
"""


def judge(result):
    lines, r = [], result["r"]

    def row(cond, text):
        lines.append((bool(cond), text))
    return r.get, row, lines


def near(a, b, slack):
    return isinstance(a, (int, float)) and isinstance(b, (int, float)) and abs(a - b) <= slack


def check_servidor(result):
    get, row, lines = judge(result)

    def g(name):
        value = get(name)
        return value if isinstance(value, list) else [value] + [None] * 9
    row(not get("err"), f"tudo roda até o fim {get('err') or ''}")
    alone = g("alone")
    row(alone[0] is True and alone[1] == [alone[2], "Vizinha", 0, alone[1][3]] and not get("aloneNote") and get("aloneRest") is True,
        f"sozinha no servidor: a coroa está na casa da vizinha, sem aviso e sem descanso ({alone}, {get('aloneRest')})")
    row(g("rows") == [2, "Ana", "Vizinha", True], f"o placar tem as duas casas ({get('rows')})")
    row(get("stay") == 4242, f"chegou máquina melhor: a coroa não anda sozinha ({get('stay')})")
    nxt = g("next")
    row(nxt[0] is True and nxt[1][:2] == [nxt[2], "Beto"] and nxt[3], f"a vizinha saiu da praça: vai para o Beto, e não para o novato de escudo ({nxt})")
    shoe = g("shoe")
    row(shoe[0] == [shoe[1], shoe[2]] and not shoe[3], f"o tênis está com a esteira mais rápida, sem aviso para quem não treinou agora ({shoe})")
    cols = g("columns")
    row(cols[0] and [[c.split("=")[0] for c in x] for x in cols] == [["$", "$/s", "km/h"]] * 3, f"a lista de jogadores: $, $/s e km/h, nessa ordem ({cols})")
    gold = g("gold")
    row(near(gold[0], gold[1], 0.004) and 0 < gold[2] <= 900 and gold[3:5] == [gold[1], 1], f"a máquina coroada imprime 10% a mais ({gold})")
    row(g("other")[0] == g("other")[1], f"os outros prêmios da máquina não mudam ({get('other')})")
    row(get("outside") == "longe", f"de fora da casa o botão do gato não aparece ({get('outside')})")
    row(g("prompt")[:4] == [2, "Invader", "PROMPT_TAP", False], f"o botão PUXAR UM GATO: 2 s, só para quem invade ({get('prompt')})")
    row(get("enter") and get("toMint") == "livre", f"entra e chega na máquina andando ({get('enter')}, {get('toMint')})")
    row(g("short") == [True, "", False], f"soltou antes: nada ({get('short')})")
    put = g("put")
    row(put[0] is True and put[1] and put[3] and put[4], f"segurou: o gato entra, e os dois ficam sabendo ({put})")
    row(g("again")[1], f"um gato por ladrão ({get('again')})")
    rate = g("rate")
    row(near(rate[0], rate[2], 0.06 * rate[2]) and near(rate[1], rate[2], 0.06 * rate[2]) and near(rate[2], min(rate[3], rate[4]), 0.01),
        f"o que entra no cofre dela é o que sai do dele, dentro do teto ({rate})")
    boxes = get("boxes") or []
    row(len(boxes) == 4 and all(len(b) == 6 and abs(b[1][0]) < 0.3 and len(b[1]) == 1 and b[2] == "livre" and 0 < b[3] < 2.4 and b[4] and b[5] < 10 for b in boxes),
        f"a caixinha na parede das quatro casas, com lugar para o dono ({boxes})")
    row(get("toVault") == "livre" and g("bag")[2] is True and get("held") is True, f"roubou o cofre: o saco vai marcado, e a coroa ainda é dele ({get('bag')}, {get('held')})")
    took = g("took")
    row(get("home") and took[0] == [took[1], took[2], "Ana", took[3], "took"], f"entregou em casa: a coroa é dela ({took})")
    at = g("tookAt")
    row(near(at[1], at[2], 0.5) and at[0] is not None and 0 <= at[0] < 6, f"o voo começa na entrega, e o descanso é de dois minutos ({at})")
    row(g("told") == [True, True, False, "Ana"], f"o antigo dono e os outros ficam sabendo ({get('told')})")
    row(g("save") == [1, 0] and get("event") is True, f"a conta de quem tomou sobe, e a medição sai ({get('save')}, {get('event')})")
    row(g("moved") == [1.1, 1], f"as notas douradas foram com ela ({get('moved')})")
    rest = g("rest")
    row(get("enter2") and rest[0] and rest[2] and not rest[3] and get("home2") and get("same") is True, f"no descanso o cofre avisa e a coroa fica ({rest}, {get('same')})")
    row(g("cutPrompt")[:3] == [1, "Home", "PROMPT_TAP_CUT"], f"o botão ARRANCAR: 1 s, da casa ({get('cutPrompt')})")
    cut = g("cut")
    row(cut[:6] == [True, True, "", True, True, True], f"só o dono, e de perto, arranca o gato ({cut})")
    row(g("ended")[0] == "TapEnd" and g("ended")[3] == "cut", f"todas as telas recebem a fuga do gatinho ({get('ended')})")
    wind = g("wind")
    row(wind[0] == 1 and wind[1] and wind[1] > 0 and wind[2] and wind[3] - 5 < wind[2] < 3600, f"ele fica sem corda antes do próximo ({wind}, {get('cutLog')})")
    row(near(get("whole"), 1, 0.02), f"cortado, a máquina do dono volta inteira ({get('whole')})")
    shoe2 = g("shoe2")
    row(shoe2[0] and shoe2[1] == [shoe2[2], shoe2[3]] and shoe2[4:7] == [True, True, False], f"treinou e passou: o tênis muda de esteira, e os dois ficam sabendo ({shoe2}, {get('speed')})")
    left = g("left")
    row(left[0] and left[1][0] == left[2] and left[3] and left[4] == 2, f"a dona saiu do jogo: vai para a melhor casa que ficou ({left})")
    row(g("left2") == [True, True, True], f"e de novo, com o tênis junto ({get('left2')})")
    row(g("empty")[0] is True and g("empty")[1] == [0, 0, "", "[]"], f"servidor vazio: nada é de ninguém ({get('empty')})")
    row(get("warned") in ([], {}), f"nenhum passo falhou ({get('warned')})")
    errors = [q["text"][:200] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Crown|Tap|Carry|Invasion|Economy)\]", q["text"])]
    row(not errors, f"o Output fica sem erro nem aviso {errors[:4]}")
    return lines


def check_telas(result):
    get, row, lines = judge(result)
    for name in ("telhado", "voo", "fio", "tenis", "janela"):
        row(not get("erro_" + name), f"roda até o fim: {name} {get('erro_' + name) or ''}")
    def g(name, usual=None):
        value = get(name)
        return value if value else (usual if usual is not None else [None] * 12)
    roofs = g("telhado", [])
    row(len(roofs) == 3 and all(n == 1 and 0.2 < gap < 1.7 and abs(x) < 0.2 for _, _, n, gap, _, x, _ in roofs), f"uma coroa só, por cima do telhado de cada casa, sem encostar ({[x[1:5] for x in roofs]})")
    head = g("cabeca")
    row(head[0] is True and 0.2 < head[1] < 1.2 and head[2] < 0.4 and head[3] < 1.3, f"a coroinha fica em cima da cabeça do dono, no meio e do tamanho dela ({head})")
    row(g("ouro") == [[3, 3], [0, 3]] and g("ouro2") == [[0, 3], [3, 3]], f"as notas de quem a tem ficam douradas, e as do outro voltam à cor de sempre ({get('ouro')}, {get('ouro2')})")
    row(g("gira") == [True, True], f"parada, ela gira devagar ({get('gira')})")
    fly, seen, still = g("voo", {}), g("voo2", {}), g("parado", {})
    row(all(f.get("duas") == 0 and f.get("longe") == 0 and f.get("sobra") is False and f.get("camera") == "Custom Custom" for f in (fly, seen, still)), "nunca há duas coroas nem nenhuma, ela pousa no lugar, e a câmera volta")
    row(all(2.4 < (f.get("pousou") or 0) < 3.1 and f.get("alto", 0) > 38 and f.get("salto", 99) < 2.5 for f in (fly, seen)), f"o voo: 3 s, em arco, sem pulo ({fly}, {seen})")
    row(fly.get("filme") is True and 120 < fly.get("cenas", 0) <= 200 and seen.get("cenas") == 0, f"só quem ganhou tem a cena, de até 3 s ({fly.get('cenas')} e {seen.get('cenas')} quadros)")
    row(still.get("filme") is True and still.get("cenas") == 0 and still.get("salto") == 0 and get("minhaCabeca") is True, f"menos movimento: ela já está lá, com o cartão parado ({still})")
    wires = g("fios", [])
    row(get("mapa") is True and len(wires) == 3 and all(w[2] == 1 and w[4] > 40 and w[5] > 40 and w[6] == 0 and w[9] == 1 and all(-0.15 < x[0] < 0.9 for x in w[7][1]) for w in wires),
        f"o fio: um só, rente ao chão do mapa no ar, sem segurar ninguém ({[(w[:7], w[7][0]) for w in wires]})")
    ends, coins = g("ponta"), g("nota", [])
    row(ends[0] is not None and max(ends) < 20 and coins and all(0 < x < 12 for x in coins), f"a notinha anda da vítima para o ladrão ({ends}, {coins})")
    bite = g("mordendo")
    row(bite[0] is True and max(abs(x) for x in bite[1]) < 4 and max(bite[2]) < 4, f"o gatinho morde a máquina, dentro da casa ({bite})")
    run = g("fuga", {})
    row(run.get("visto", 0) > 100 and run.get("alto", 0) > 2 and run.get("andou", 0) > 10 and run.get("sobra") == 0, f"arrancado, ele pula, corre e some, e nada sobra ({run})")
    shoe, fly2, steps = g("tenis"), g("tenisVoo", {}), g("pegadas")
    row(shoe[0] == 1 and 3 < shoe[1][1] < 12 and max(shoe[2]) < 8, f"um tênis só, em cima da esteira ({shoe})")
    row(fly2.get("chegou") is not None and fly2["chegou"] < 7 and fly2.get("salto", 99) < 2.5, f"ele voa para a outra esteira, sem pulo ({fly2})")
    row(steps[0] is not None and 4 <= steps[0] <= 12 and steps[1] == 0, f"as pegadas douradas aparecem e somem ({steps})")
    window = g("janela")
    row(window[0] and window[0] > 200 and window[1] in ([], {}) and window[2] in ([], {}), f"a janela: seis telas, duas línguas, todo texto cabe ({window})")
    row(g("botao") == [True, True, True] and g("rota") == [False, "Crown5"], f"IR ATÉ LÁ fecha a janela e marca a rota ({get('botao')}, {get('rota')})")
    errors = [q["text"][:300] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(CrownFX|TapFX|ShoeFX|DisputePanel|PanelKit|RouteGuide|MalaModel|FX)\]", q["text"])]
    row(not errors, f"o Output fica sem erro nem aviso {errors[:6]}")
    return lines


def main():
    parts = {"servidor": (build_servidor, check_servidor), "telas": (build_telas, check_telas)}
    chosen = [n for n in parts if "--" + n in sys.argv] or list(parts)
    scripts = {n: parts[n][0]() for n in chosen}
    if "--script" in sys.argv:
        print("\n".join(scripts.values()))
        return 0
    total = bad = 0
    for name in chosen:
        print("--", name, len(scripts[name].encode()), "bytes")
        result = game_check.run_one(f"da disputa ({name})", scripts[name], "240s")
        if "--dump" in sys.argv and result:
            with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False)
        for ok, text in parts[name][1](result) if result else [(False, "o Roblox não respondeu")]:
            print("ok     " + text if ok else "FALHOU " + text)
            total, bad = total + 1, bad + (not ok)
    print(f"\n{total - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
