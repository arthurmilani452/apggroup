#!/usr/bin/env python3
"""
Confere os TESOUROS (Shared/TreasureBook) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/tesouros_check.py            # as duas partes ao mesmo tempo (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/tesouros_check.py --servidor # só o servidor
    python3 avenida/tools/smoke/tesouros_check.py --mundo    # só o desenho dos mostruários na tela de quem olha
    python3 avenida/tools/smoke/tesouros_check.py --script   # só escreve o script

Servidor: os sistemas de verdade (Economy, Plots, Carry, Invasion e Treasures) com malotes entregues no terreno de cada um: a primeira entrega traz um tesouro, o item da
vitrine vai para o lugar, a renda cai no cofre, o botão LEVAR no mostruário, o item nas costas, a pancada que devolve, a entrega que troca de dono e a casa que
cresce. Os jogadores são tabelas e o Data é um gravador: nenhum DataStore é tocado. Mundo: o TreasureStand de verdade em mostruários de mentira, com caixas do tamanho dos modelos:
o lugar de cada item, a plaquinha, a sombra do próximo, o novo que voa, o que está sendo levado, os vizinhos e o celular fraco.
Não exercitado: o desenho dos modelos, a câmera da primeira vez, o som, o dedo e um celular de verdade.
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import casa_check  # noqa: E402
import estante_check  # noqa: E402
import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

EXTRA_SYSTEMS = ("Bonus", "Trophies", "Treasures")
MUNDO = ("UISound", "Skin", "UIKit", "Toy", "Juice", "PanelKit", "PanelBits", "ArmPhoto", "JunkShop", "ShineFX", "PrizeWords", "HaulTag", "DeliveryCard", "FriendPanel", "TrophyShelf", "TreasureStand")

SERVER = r"""
	machines() scenes()
	local Book, Rules = require(Shared.TreasureBook), require(Shared.TreasureRules)
	local T = Registry.Treasures
	local states, sent, told, alarms = {}, {}, {}, {}
	Registry.Tutorial = { Step = function(p) return p.profile.Data.Tutorial end, OnRobbed = function() end, OnDelivered = function() end }
	Registry.Remotes.State = { FireClient = function(_, who, state) states[who.Name] = state end }
	Registry.Remotes.Event = { FireClient = function(_, who, kind, data) table.insert(sent, { who = who.Name, kind = kind, data = data }) end }
	Registry.Remotes.Alarm = { FireClient = function(_, who, on) table.insert(alarms, who.Name .. (if on then " toca" else " para")) end }
	Registry.Remotes.NotifyPlayer = function(who, key) table.insert(told, who.Name .. " " .. key) end
	Registry.Data.PlayTimeNow = function() return 5000 end
	local grown = { Tutorial = 6, House = 1, Wallet = 0, Farm = 1 }
	local function join(name, over)
		local p = fake(name, over)
		p.UserId = 9e9 + #people
		p.profile.CanSave, p.profile.Final = true, false
		p.CharacterAdded = noop
		T.OnLoaded(p)
		Economy.OnLoaded(p)
		Plots.Assign(p)
		return p
	end
	Registry.Carry.PlayerOf = function(id) for _, p in people do if p.UserId == id then return p end end return nil end
	local function text(p) return Rules.Encode(p.profile.Data.Treasures, p.profile.Data.House) end
	local function builtOf(p) return Plots.Of(p):FindFirstChild("Built") end
	local function anchorOf(p) return builtOf(p).Treasures.Anchor end
	local function home(p) pivot(p, baseOf(Plots.IndexOf(p)) * CFrame.new(0, 0.1 + standing(p), 20)) end
	local function last(who, kind) for k = #sent, 1, -1 do if sent[k].who == who.Name and sent[k].kind == kind then return sent[k].data end end return nil end
	local function deliver(p, m)
		home(p)
		if not Carry.Give(p, m) then return "não pegou" end
		waitFor(function() return not Carry.IsCarrying(p) end, 3)
		return (last(p, "Delivered") or {}).treasure
	end

	-- 1) a primeira entrega da vida, só dinheiro: vem um tesouro, o terreno mostra e a renda sobe
	local ana = join("Ana", { Tutorial = 3, House = 1, Farm = 1 })
	r.start = { text(ana), T.Income(ana), Plots.Of(ana):GetAttribute("Treasures") }
	local news = deliver(ana, { Kind = "shop", ShopId = "Pastelaria", Amount = 60 })
	r.first = { news and news.Item, news and news.First, news and news.Rate, Plots.Of(ana):GetAttribute("Treasures") }
	task.wait(0.5)
	r.state = { states.Ana.Income, states.Ana.Treasures.Income, states.Ana.Treasures.Slots, states.Ana.Treasures.Next ~= nil }
	news = deliver(ana, { Kind = "loot", ShopId = "Pastelaria", Item = "TachoOuro", Rarity = "Lendario", Amount = 720 })
	r.second = { news.Item, news.First, news.Place, text(ana) }
	-- a renda cai no cofre: em tantos passos do Economy, o que a máquina e os dois rendem
	local before, from = ana.profile.Data.Vault, os.clock()
	task.wait(4.2)
	r.vault = { math.floor((ana.profile.Data.Vault - before) / (os.clock() - from) * 10 + 0.5) / 10, Config.Farm.Income[1] + 6 }

	-- 2) a peça no quintal, nos quatro níveis da casa: inteira do lado de DENTRO do muro (29/12, pedido do dono), com os lugares, sem prender o caminho do portão
	r.stand = {}
	for level = 1, 4 do
		ana.profile.Data.House = level
		Plots.Rebuild(ana)
		local m = builtOf(ana):FindFirstChild("Treasures")
		local at = m and baseOf(Plots.IndexOf(ana)):PointToObjectSpace(m.Anchor.Position)
		local gate = builtOf(ana).Gate
		local wall = baseOf(Plots.IndexOf(ana)):PointToObjectSpace(gate.Position).Z - gate.Size.Z / 2 -- a face de dentro do muro da frente
		local left, right, front = 1e9, -1e9, -1e9
		for _, d in if m then m:GetDescendants() else {} do
			if d:IsA("BasePart") and d.CanCollide then
				local p = baseOf(Plots.IndexOf(ana)):PointToObjectSpace(d.Position)
				left, right, front = math.min(left, p.X - d.Size.X / 2), math.max(right, p.X + d.Size.X / 2), math.max(front, p.Z + d.Size.Z / 2)
			end
		end
		-- sobra lugar para parar na frente dela sem encostar no muro (o corpo tem 2 de fundo)
		table.insert(r.stand, { m ~= nil and m:GetAttribute("Level"), at ~= nil and wall - front > 3 and left > -(Config.Map.PlotWidth / 2 - Config.PlotLook.Wall), right < -5, m ~= nil and m.Anchor:FindFirstChild("TakePrompt") ~= nil, #Book.Stand[level].Spots, Rules.Slots(level) })
	end
	ana.profile.Data.House = 1
	Plots.Rebuild(ana)

	-- 3) levar o dos outros: na frente do mostruário, com o item nas costas; a dona ouve o alarme
	local bia = join("Bia", { Tutorial = 6, House = 1, Farm = 1, Treasures = { List = { { Item = "TachoOuro", Finish = 1 }, { Item = "CaldoCana", Finish = 1 }, { Item = "Coxinha", Finish = 1 } }, Given = true } })
	local ze = join("Ze", grown)
	home(ze)
	r.far = { T.Try(ze, bia) }
	local function front(p, owner) pivot(p, anchorOf(owner).CFrame * CFrame.new(0, 1.5, 3)) end
	-- pela grade não: da calçada, encostado no muro, a peça fica ao alcance do botão, mas o servidor só aceita quem entrou
	local gate = builtOf(bia).Gate
	local outside = baseOf(Plots.IndexOf(bia)):PointToObjectSpace(gate.Position).Z + gate.Size.Z / 2 + 1
	pivot(ze, baseOf(Plots.IndexOf(bia)) * CFrame.new(Book.At.X, 0.1 + standing(ze), outside))
	r.grid = { (ze.Character.HumanoidRootPart.Position - anchorOf(bia).Position).Magnitude < Book.Steal.Prompt + Book.Steal.Slack, (T.Try(ze, bia)) }
	front(ze, bia)
	r.took = { T.Try(ze, bia) }
	local bag = ze.Character:FindFirstChild("MaloteBack")
	r.bag = { Carry.IsCarrying(ze), bag ~= nil and bag:GetAttribute("Load"), Carry.Get(ze) and Carry.Get(ze).Item }
	r.marked = { text(bia), Plots.Of(bia):GetAttribute("Treasures"), T.Income(bia) }
	-- apanhou no caminho: volta, e nada fica no chão
	Carry.Drop(ze, "knocked")
	r.back = { text(bia), T.Income(bia), Carry.IsCarrying(ze), #Workspace.Drops:GetChildren(), text(ze) }
	front(ze, bia)
	r.rest = { T.Try(ze, bia) }

	-- 4) levou até em casa: muda de dono, uma vez só, e não conta como dinheiro nem como roubo de loja
	local caio = join("Caio", { Tutorial = 6, House = 1, Farm = 1, Treasures = { List = { { Item = "BoiaFlamingo", Finish = 1 }, { Item = "Prancha", Finish = 2 } }, Given = true } })
	front(ze, caio)
	local wallet = ze.profile.Data.Wallet
	r.again = { T.Try(ze, caio) }
	task.wait(1.2)
	local m = Carry.Get(ze)
	if m then m.PickPos = (baseOf(Plots.IndexOf(ze)) * CFrame.new(0, 3, 40)).Position end -- a viagem a pé não é o assunto aqui
	home(ze)
	waitFor(function() return not Carry.IsCarrying(ze) end, 3)
	r.moved = { text(caio), text(ze), ze.profile.Data.Wallet - wallet, (last(ze, "TreasureStolen") or {}).item }
	r.told, r.alarms = table.clone(told), table.clone(alarms)
	-- 5) o dono sai do jogo no meio
	local lia = join("Lia", { Tutorial = 6, House = 1, Farm = 1, Treasures = { List = { { Item = "Prancha", Finish = 1 }, { Item = "Coco", Finish = 1 } }, Given = true } })
	front(ze, lia)
	r.left = { (T.Try(ze, lia)) }
	T.OnPlayerRemoving(lia)
	r.left[2] = text(lia)
	Carry.Drop(ze, "timeout")
	r.json = pcall(function() return HttpService:JSONEncode({ ana.profile.Data, bia.profile.Data, ze.profile.Data }) end)
	r.default = defaultData().Treasures
"""


WORLD = r"""
local ok, err = xpcall(function()
	local Book, Rules, Trophy = require(Shared.TreasureBook), require(Shared.TreasureRules), require(Shared.TrophyRules)
	local L = Book.Look
	Locale.Set("pt")
	player.FindFirstChildOfClass = function() return playerGui end
	step.Wait = function() return task.wait() end
	local sounds, puffs, films, pops = {}, 0, 0, {}
	_G.Tela.FX = {
		Sound = function(name) table.insert(sounds, name) end,
		Puff = function(_, kind) assert(kind.Texture and kind.Life and kind.Count, "o sopro sem receita") puffs += 1 end,
		Prop = function(name)
			local box = BOXES[name] or (string.sub(name, 1, 10) == "Estandarte" and { { -1.5, 0, -1 }, { 1.5, 8, 1 } })
			if not box then return nil end
			local m, p = Instance.new("Model"), Instance.new("Part")
			local low, high = Vector3.new(table.unpack(box[1])), Vector3.new(table.unpack(box[2]))
			p.Name, p.Anchored, p.Size, p.CFrame, p.Color, p.Parent = "Corpo_E0A766", true, high - low, CFrame.new((low + high) / 2), Color3.fromRGB(224, 167, 102), m
			-- como os de verdade: o item começa 0,3 acima do chão, e a peça Pivot, invisível, fica no chão
			p.Size, p.CFrame = p.Size - Vector3.new(0, 0.35, 0), p.CFrame + Vector3.new(0, 0.175, 0)
			local foot = Instance.new("Part")
			foot.Name, foot.Anchored, foot.Transparency, foot.Size, foot.CFrame, foot.Parent = "Pivot", true, 1, Vector3.one * 0.1, CFrame.identity, m
			m.WorldPivot = CFrame.identity
			return m
		end,
	}
	_G.Tela.Cutscenes = { Busy = function() return false end, Film = function(at) films += 1 local a, b = at() assert(typeof(a) == "CFrame" and b == L.First.Fov, "a câmera") return true end }
	local Fx = require(Client.TreasureStand)
	local Juice = require(Client.Juice)
	Juice.MoneyPop = function(_, text) table.insert(pops, text) end
	local toasts = {}
	Fx.Toast = function(text, kind) table.insert(toasts, kind .. " " .. text) end
	local function stand(where, at, owner, level, text)
		where:SetAttribute("Owner", owner) where:SetAttribute("Treasures", text)
		local old = where:FindFirstChild("Built")
		if old then old:Destroy() end
		local anchors = where:FindFirstChild("Anchors") or Instance.new("Part")
		anchors.Name, anchors.Anchored, anchors.CFrame, anchors.Parent = "Anchors", true, at, where
		local built, m = Instance.new("Folder"), Instance.new("Model")
		built.Name, m.Name = "Built", "Treasures"
		m:SetAttribute("Level", level)
		for n, cf in { Anchor = CFrame.new(0, 1.6, 3), Board = CFrame.new(0, 1, 3.8) * CFrame.Angles(0, math.pi, 0) } do
			local q = Instance.new("Part")
			q.Name, q.Anchored, q.Transparency, q.Size, q.CFrame, q.Parent = n, true, 1, Vector3.one * 0.2, at * CFrame.new(Book.At.X, 0, Book.At.Z) * cf, m
		end
		m.Parent, built.Parent = built, where
		return m
	end
	local base = CFrame.new(40, 0, -20) * CFrame.Angles(0, math.rad(35), 0)
	local frame = base * CFrame.new(Book.At.X, 0, Book.At.Z)
	local eye = (frame * CFrame.new(0, 5, 16)).Position
	local mine = stand(plot, base, 1, 3, "TachoOuro=2,Prancha=1,Coxinha=1")
	local function folder(m) return m:FindFirstChild("TreasureItems") end
	local function list(m) local t = {} for _, c in folder(m):GetChildren() do if c:IsA("Model") then table.insert(t, c.Name) end end table.sort(t) return table.concat(t, " ") end
	-- 1) de longe nada; de perto os três e, com o próximo combinado, a sombra dele no lugar vago
	Fx.Scan(eye + Vector3.new(900, 0, 0))
	r.far = folder(mine) == nil
	Fx.Scan(eye)
	r.near, r.quiet = list(mine), #sounds
	Fx.SetSnapshot({ Treasures = { Next = { Item = "BoiaFlamingo", Rate = 3 } } })
	Fx.Scan(eye)
	r.shade = { list(mine), folder(mine).BoiaFlamingo.Corpo_E0A766.Transparency, folder(mine).Coxinha.Corpo_E0A766.Transparency }
	r.sign = folder(mine).TreasureSign.Text.Text
	-- cada um no meio do seu lugar, de pé no tampo, sem passar do tamanho, de frente para a praça
	local bad = {}
	for place, name in { "TachoOuro", "Prancha", "Coxinha", "BoiaFlamingo" } do
		local cf, size = folder(mine)[name].Corpo_E0A766.CFrame, folder(mine)[name].Corpo_E0A766.Size
		local at, spot = frame:ToObjectSpace(cf), Book.Stand[3].Spots[place]
		if math.abs(at.X - spot[1]) > 0.02 or math.abs(at.Z - spot[3]) > 0.02 or math.abs(at.Y - size.Y / 2 - spot[2]) > 0.02 then table.insert(bad, name .. " fora do lugar") end
		if size.X > L.Item[1] + 0.02 or size.Y > L.Item[2] + 0.02 or size.Z > L.Item[3] + 0.02 then table.insert(bad, name .. " grande") end
		if frame:VectorToObjectSpace(folder(mine)[name]:GetPivot().LookVector).Z < 0.9 then table.insert(bad, name .. " de costas") end
	end
	r.bad = bad
	r.gold = folder(mine).TachoOuro.Corpo_E0A766.Reflectance > 0.1
	-- 2) um novo: sai do dono, faz o arco e pousa; a sombra vai para o lugar seguinte
	root.CFrame = frame * CFrame.new(0, 3, 14)
	table.clear(sounds)
	plot:SetAttribute("Treasures", "TachoOuro=2,Prancha=1,BoiaFlamingo=1,Coxinha=1")
	Fx.SetSnapshot({ Treasures = { Next = { Item = "CaldoCana", Rate = 2 } } })
	Fx.Scan(eye)
	local from, high = nil, 0
	local limit = os.clock() + L.Fly + 1.2
	while os.clock() < limit do
		local m = folder(mine):FindFirstChild("BoiaFlamingo")
		if m then local at = m:GetPivot().Position from = from or at high = math.max(high, at.Y) end
		task.wait()
	end
	local cf, size = folder(mine).BoiaFlamingo.Corpo_E0A766.CFrame, folder(mine).BoiaFlamingo.Corpo_E0A766.Size
	local at, spot = frame:ToObjectSpace(cf), Book.Stand[3].Spots[3]
	r.flight = { from and (from - root.Position).Magnitude or -1, high, math.abs(at.X - spot[1]) < 0.05 and math.abs(at.Y - size.Y / 2 - spot[2]) < 0.05 }
	r.sounds, r.after = table.concat(sounds, " "), list(mine)
	-- 3) de tempos em tempos um mostra quanto rende
	workspace.CurrentCamera.CFrame = CFrame.lookAt(eye, frame.Position)
	local until_ = os.clock() + L.Pop * 2 + 0.6
	while os.clock() < until_ do Fx.Scan(eye) task.wait(0.2) end
	r.pops = pops
	-- 4) alguém está levando a prancha: some do lugar e da conta; voltou: reaparece sem festa
	table.clear(sounds)
	plot:SetAttribute("Treasures", "TachoOuro=2,Prancha=1*,BoiaFlamingo=1,Coxinha=1")
	Fx.Scan(eye)
	r.out = { list(mine), folder(mine).TreasureSign.Text.Text }
	plot:SetAttribute("Treasures", "TachoOuro=2,Prancha=1,BoiaFlamingo=1,Coxinha=1")
	Fx.Scan(eye)
	r.back = { list(mine), #sounds }
	-- 5) os avisos: o primeiro da vida tem câmera
	Fx.Delivered({ Item = "Coxinha", Rate = 1, First = true })
	task.wait(0.3)
	Fx.Delivered({ Item = "Prancha", Rate = 3 })
	Fx.Delivered(nil)
	Fx.On("TreasureTaken", { item = "Prancha" })
	Fx.On("TreasureStolen", { item = "Prancha", news = { Rate = 3 } })
	Fx.On("TreasureStolen", { item = "Coxinha", cash = 1200 })
	r.toasts, r.films = table.clone(toasts), films
	-- 6) os vizinhos: até cinco, sem sombra; no celular fraco, dois
	local others = {}
	for i = 2, 7 do
		local f = Instance.new("Folder")
		f.Name, f.Parent = "Plot" .. i, plots
		others[i] = stand(f, base * CFrame.new(0, 0, i * 4), i, 4, "Coxinha=1,Prancha=1")
	end
	Fx.Scan(eye)
	local function open_() local n = 0 for _, m in others do if folder(m) then n += 1 r.other = list(m) end end return n + (if folder(mine) then 1 else 0) end
	r.open = { open_(), folder(mine) ~= nil }
	player:SetAttribute("LowGfx", true)
	Fx.Scan(eye)
	r.low = { open_(), folder(mine) ~= nil, list(mine) }
	player:SetAttribute("LowGfx", nil)
	-- 7) longe de tudo: não sobra nada
	Fx.Scan(eye + Vector3.new(900, 0, 0))
	r.left = open_()
	-- 8) a disputa: os estandartes, a colocação na plaquinha, e quem passou quem
	for _, m in others do m.Parent.Parent:Destroy() end
	Book.Rank.Rest, Book.Rank.Wait = 0, 0.05
	table.clear(toasts)
	local rivals = {}
	for i, one in { { "Bia", "TachoOuro=1" }, { "Zé", "CaldoCana=1" } } do
		local f = Instance.new("Folder")
		f.Name, f.Parent = "Plot2" .. i, plots
		stand(f, base * CFrame.new(0, 0, i * 70), 20 + i, 2, one[2])
		f:SetAttribute("OwnerName", one[1])
		rivals[i] = f
	end
	plot:SetAttribute("Treasures", "Coxinha=1")
	local function flags() local t = {} for _, c in workspace:GetChildren() do if string.sub(c.Name, 1, 12) == "TreasureFlag" then
		local who = "?" for _, q in { plot, rivals[1], rivals[2] } do if q:FindFirstChild("Anchors") and (c:GetPivot().Position - (q.Anchors.CFrame * CFrame.new(Book.At.X, 0, Book.At.Z) * CFrame.new(table.unpack(Book.Rank.At))).Position).Magnitude < 0.1 then who = q:GetAttribute("OwnerName") or "eu" end end
		table.insert(t, string.sub(c.Name, 13) .. who) end end table.sort(t) return table.concat(t, " ") end
	Fx.Scan(eye) task.wait(0.6)
	r.rank = { flags(), folder(mine).TreasureSign.Text.Text, #toasts }
	plot:SetAttribute("Treasures", "TachoOuro=2,Coxinha=1")
	Fx.Scan(eye) task.wait(0.6)
	r.up = { flags(), folder(mine).TreasureSign.Text.Text, toasts[1] }
	rivals[1]:SetAttribute("Treasures", "TachoOuro=3")
	Fx.Scan(eye) task.wait(0.6)
	r.down = { flags(), folder(mine).TreasureSign.Text.Text, toasts[2] }
	rivals[1]:Destroy()
	Fx.Scan(eye) task.wait(0.2)
	r.gone = { flags(), #toasts }
	-- 9) na frente do mostruário, quanto cada um rende; de longe, nada
	local function tags() local t = {} for _, c in folder(mine):GetChildren() do if c.Name == "TreasureTag" then table.insert(t, c.Text.Text) end end table.sort(t) return table.concat(t, " ") end
	root.CFrame = frame * CFrame.new(0, 3, 9)
	Fx.Scan(eye)
	r.tags = { tags() }
	plot:SetAttribute("Treasures", "TachoOuro=2*,Coxinha=1")
	Fx.Scan(eye)
	r.tags[2] = tags()
	root.CFrame = frame * CFrame.new(0, 3, 60)
	Fx.Scan(eye)
	r.tags[3] = tags()
end, function(e) return debug.traceback(tostring(e), 2) end)
r.err = if ok then nil else tostring(err)
task.wait(0.2)
return HttpService:JSONEncode(out)
"""


def client_source(name):
    text = screens_check.client_source(name)
    if name in ("TrophyShelf", "TreasureStand"):
        text = screens_check.swap(text, 'require(script.Parent:WaitForChild("FX"))', "_G.Tela.FX", name)
    if name == "TreasureStand":
        text = screens_check.swap(text, 'require(script.Parent:WaitForChild("Cutscenes"))', "_G.Tela.Cutscenes", name)
    return text


def build_mundo():
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in ("Models", "Registry")]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in MUNDO]),
        "local ICONS_WITHOUT_ID = {}", "local WEAPONS = {}", estante_check.models(), museum_check.HEAD, screens_check.PRELUDE, WORLD,
    ])


def build_servidor():
    casa_check.WANTED = tuple(casa_check.WANTED) + tuple(s for s in EXTRA_SYSTEMS if s not in casa_check.WANTED)
    names = ", ".join(json.dumps(s) for s in casa_check.systems())
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(casa_check.game_sources()),
        f"local SYSTEMS = {{ {names} }}",
        casa_check.HOOK, game_check.default_data(), casa_check.HEAD, casa_check.BODY, SERVER, casa_check.TAIL,
    ])


def check_servidor(result):
    bad = [0, 0]

    def row(ok, text):
        bad[0 if ok else 1] += 1
        print(("ok     " if ok else "FALHOU ") + text)

    g = result["r"].get
    row(all(i["ok"] for i in result["inits"]), f"os sistemas ligam ({[i for i in result['inits'] if not i['ok']] or len(result['inits'])})")
    row(not g("err"), f"a conferência roda até o fim {g('err') or ''}")
    row(g("start") == ["", 0, ""], f"quem é novo começa sem nada ({g('start')})")
    row(g("first") == ["Coxinha", True, 1, "Coxinha=1"], f"a primeira entrega da vida traz o primeiro ({g('first')})")
    row(g("state") == [3, 1, 3, True], f"a tela recebe a renda, os lugares e o próximo ({g('state')})")
    row(g("second") == ["TachoOuro", False, 1, "TachoOuro=1,Coxinha=1"], f"o da vitrine vai para o lugar do meio ({g('second')})")
    v = g("vault") or [0, 1]
    row(abs(v[0] - v[1]) <= 2.2, f"a renda dos dois cai no cofre, com a da máquina ({v[0]} por segundo, esperado {v[1]})")
    for level, one in enumerate(g("stand") or [], 1):
        row(one[:4] == [level, True, True, True] and one[4] == one[5], f"casa {level}: a peça dentro do muro, longe do caminho, com o botão e {one[5]} lugares ({one})")
    row((g("far") or [True])[0] is False, f"de longe não leva ({g('far')})")
    row(g("grid") == [True, False], f"da calçada, pela grade do muro, também não ({g('grid')})")
    row((g("took") or [None])[0] is True, f"na frente, leva ({g('took')})")
    row((g("bag") or [None])[0] is True and g("bag")[2] == "CaldoCana", f"o item nas costas: o segundo que mais rende ({g('bag')})")
    row(g("marked") == ["TachoOuro=1,CaldoCana=1*,Coxinha=1"] * 2 + [6], f"no mostruário ele some e para de render ({g('marked')})")
    row(g("back") == ["TachoOuro=1,CaldoCana=1,Coxinha=1", 9, False, 0, ""], f"apanhou: volta para a dona, nada no chão ({g('back')})")
    row(g("rest") == [False, "TREASURE_REST"], f"dez minutos de sossego ({g('rest')})")
    row((g("again") or [None])[0] is True and g("moved")[2] == 0 and g("moved")[3] in ("BoiaFlamingo", "Prancha") and g("moved")[3] in g("moved")[1] and g("moved")[3] not in g("moved")[0], f"entregou: trocou de dono, sem dinheiro ({g('moved')})")
    row(g("alarms") == ["Bia toca", "Bia para", "Caio toca", "Caio para"], f"o alarme toca e para ({g('alarms')})")
    row([t for t in g("told") or [] if "TREASURE" in t] == ["Bia TREASURE_THIEF", "Bia TREASURE_BACK", "Ze TREASURE_LOST", "Caio TREASURE_THIEF", "Caio TREASURE_GONE"], f"os avisos ({g('told')})")
    row(g("left") == [True, "Prancha=1,Coco=1"], f"a dona saiu no meio: fica com ela ({g('left')})")
    row(g("json") is True and g("default") == {"List": [], "Given": False}, f"o save aceita ({g('json')}, {g('default')})")
    return bad


def check_mundo(result):
    bad = [0, 0]

    def row(ok, text):
        bad[0 if ok else 1] += 1
        print(("ok     " if ok else "FALHOU ") + text)

    g = result["r"].get
    row(not g("err"), f"a conferência roda até o fim {g('err') or ''}")
    row(g("far") is True and g("near") == "Coxinha Prancha TachoOuro" and g("quiet") == 0, f"de longe nada, de perto os três, sem festa ({g('far')}, {g('near')}, {g('quiet')})")
    s = g("shade") or ["", 0, 1]
    row(s[0] == "BoiaFlamingo Coxinha Prancha TachoOuro" and abs(s[1] - 0.45) < 0.01 and s[2] == 0, f"a sombra do próximo no lugar vago ({s})")
    row(g("sign") == "RENDE $12/s", f"a plaquinha diz quanto rende ({g('sign')})")
    row(g("bad") == [] and g("gold") is True, f"cada um no seu lugar, de frente, e o dourado brilha ({g('bad')}, {g('gold')})")
    f = g("flight") or [-1, 0, False]
    row(0 <= f[0] < 5 and f[1] > 7 and f[2] is True, f"o novo voa do dono até o lugar ({f})")
    row(g("sounds") == "Throw Grab_Epico" and g("after") == "BoiaFlamingo CaldoCana Coxinha Prancha TachoOuro", f"o som, e a sombra seguinte ({g('sounds')}, {g('after')})")
    row(len(g("pops") or []) in (2, 3) and all(p.startswith("+$") for p in g("pops")), f"um por vez mostra quanto rende ({g('pops')})")
    row(g("out") == ["BoiaFlamingo CaldoCana Coxinha TachoOuro", g("out")[1]] and g("out")[1] != g("sign"), f"o que levam some do lugar e da conta ({g('out')})")
    row((g("back") or [""])[0] == "BoiaFlamingo CaldoCana Coxinha Prancha TachoOuro" and g("back")[1] == 0, f"voltou: reaparece sem festa ({g('back')})")
    row(len(g("toasts") or []) == 5 and g("films") == 1 and not any("{" in t or "ITEM_" in t for t in g("toasts")), f"os avisos e a câmera do primeiro ({g('toasts')}, {g('films')})")
    row(g("open") == [5, True] and g("other") == "Coxinha Prancha", f"até cinco mostruários por vez ({g('open')}, {g('other')})")
    row(g("low") == [2, True, "BoiaFlamingo Coxinha Prancha TachoOuro"], f"no celular fraco dois, sem sombra ({g('low')})")
    row(g("left") == 0, f"longe de tudo não sobra nada ({g('left')})")
    row(g("rank") == ["1Bia 2Zé", "RENDE $1/s", 0], f"a disputa: ouro e prata para as duas da frente, e o último sem nada ({g('rank')})")
    row(g("up") == ["1eu 2Bia", "1º LUGAR: $9/s", "good Você passou Bia! 1º em tesouros"], f"passei: o ouro vem para a minha base ({g('up')})")
    row(g("down") == ["1Bia 2eu", "2º LUGAR: $9/s", "bad Bia passou você! Faltam $4/s"], f"me passaram: o quanto falta ({g('down')})")
    row(g("gone") == ["1eu", 2], f"quem sai do jogo leva o estandarte, e ninguém é avisado de virada ({g('gone')})")
    row(g("tags") == ["$1/s $8/s", "$1/s", ""], f"na frente, quanto cada um rende; de longe, nada ({g('tags')})")
    return bad


def main():
    parts = {"servidor": (build_servidor, check_servidor), "mundo": (build_mundo, check_mundo)}
    chosen = [n for n in parts if "--" + n in sys.argv] or list(parts)
    scripts = {n: parts[n][0]() for n in chosen}
    if "--script" in sys.argv:
        print("\n".join(scripts.values()))
        return 0
    with ThreadPoolExecutor(len(chosen)) as pool:
        results = dict(zip(chosen, pool.map(lambda n: game_check.run_one(f"dos tesouros ({n})", scripts[n], "180s"), chosen)))
    good = wrong = 0
    for name in chosen:
        print("--", name)
        a, b = parts[name][1](results[name]) if results[name] else (print("FALHOU o Roblox não respondeu"), [0, 1])[1]
        good, wrong = good + a, wrong + b
    print(f"\n{good} ok, {wrong} falharam")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
