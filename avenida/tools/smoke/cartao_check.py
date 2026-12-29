#!/usr/bin/env python3
"""
Confere o CARTÃO DO LADRÃO (Game/Cards, CardFX, CardArt e CardPanel) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/cartao_check.py                # confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/cartao_check.py --dump ui.json # também grava as árvores das telas (a foto de estudo é desenhada delas)
    python3 avenida/tools/smoke/cartao_check.py --arte         # com um ID de mentira em cada desenho (Marca...): as telas de quando as imagens chegarem
    python3 avenida/tools/smoke/cartao_check.py --script       # só escreve o script

O servidor é o Game/Cards de verdade, ligado pelo Init dele, com os 12 pontos do mapa montados pelo gerador de agora. Dois ladrões de mentira (tabela
com UserId e um corpo R15 ancorado) roubam e saem; a tela é a de um deles: o cartão tem de sair da mão, voar, grudar na hora que o servidor marcou e a
plaquinha voltar exatamente ao lugar, sem a câmera se mexer. Depois os avisos, a cobertura, o dono da zona e da avenida, o mural com a aba nos três
tamanhos e o pedido de trocar o desenho passando pelo RemoteFunction do jogo. O perfil é uma tabela daqui: nenhum DataStore é tocado.
Não exercitado: o dedo num botão, o som, a física e o desenho na tela de um aparelho de verdade.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import cenas_check  # noqa: E402
import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

SERVER = ("Models", "Registry", "Remotes", "RateLimit", "Cards")
SCREEN = ("CardFX", "CardPanel", "PhonePanel", "Hud", "ScreenTurn", "UISound")


def client_source(name):
    if name == "CardFX":  # aqui com o FX e o BodyAnim de verdade
        text = game_check.read(os.path.join(screens_check.CLIENT, name + ".luau"))
        for service in screens_check.FAKES:
            text = text.replace(f'game:GetService("{service}")', f"(_G.Tela.{service} :: any)")
        return text
    return cenas_check.client_source(name)


def needs(names):
    out = list(names)
    for name in out:
        for need in re.findall(r'require\(script\.Parent:WaitForChild\("(\w+)"\)\)', client_source(name)):
            if need not in out and os.path.exists(os.path.join(screens_check.CLIENT, need + ".luau")):
                out.append(need)
    return out


def server_sources():
    items = []
    for name, text in game_check.modules(game_check.GAME):
        if name in SERVER:
            if name == "Cards":
                text = screens_check.swap(text, 'local Players = game:GetService("Players")', "local Players = _G.Cidade", name)
            items.append((name, text))
    return items


def spots():
    sys.path.insert(0, os.path.join(game_check.AVENIDA, "builder"))
    import cartao

    return cartao.build()


def build_script():
    arte = "--arte" in sys.argv
    return "\n".join([
        f"local ARTE = {'true' if arte else 'false'}",
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(server_sources()),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in needs(SCREEN)]),
        "local TREE = " + game_check.lua_inst(spots()),
        game_check.default_data(), museum_check.HEAD, museum_check.build_node_source(),
        STAGE, DUMP, BODY, "return answer_(out)",
    ])


# do palco do cenas_check, só a parte do mundo (o chão, os bonecos, os serviços trocados, a câmera): as telas são ligadas aqui
STAGE = cenas_check.WORLD[:cenas_check.WORLD.index("local Config = require(Shared.Config)")]
DUMP = r"""local press = setmetatable({}, { __mode = "k" })
local TextService = game:GetService("TextService")
local AssetIds = require(Shared.AssetIds)
local PICTURES = { "MarcaMoldura", "DonoDaRua", "MeuCartao", "Quadrilha" }
for _, style in require(Shared.Config).Card.Styles do table.insert(PICTURES, "Marca" .. style.Id) end
for _, name in PICTURES do AssetIds[name] = if ARTE then "estudo://" .. name else "" end -- só neste teste: com todas ou sem nenhuma
""" + cenas_check._tree() + "\nout.shots = {}\nlocal tidy = round\n"

BODY = r"""
local ok, err = xpcall(function()
	local Config = require(Shared.Config)
	local CardRules, Formulas, Locale = require(Shared.CardRules), require(Shared.Formulas), require(Shared.Locale)
	Locale.Set("pt")
	for name in table.clone(Config.Models) do Config.Models[name] = nil end
	require(GameFolder.Models).Init()
	local map = Instance.new("Folder")
	map.Name, map.Parent = "Map", Workspace
	buildNode(TREE, map)
	r.spots = #map.CardSpots:GetChildren()
	local function waitFor(fn, secs) local t = os.clock() while not fn() and os.clock() - t < secs do task.wait() end return fn() end

	---------------------------------------------------------------------
	-- o servidor de verdade, com dois ladrões de mentira
	---------------------------------------------------------------------
	local bia, zeca = player, friend
	local people = { bia, zeca }
	local SAFE = Config.Tutorial.Steps + 1
	thief:Destroy() -- o segundo boneco também é R15
	zeca.Character = rig("R15", HOME + Vector3.new(12, 0, 60))
	bia.Parent, zeca.Parent = true, true
	_G.Cidade = { GetPlayers = function() return people end, GetPlayerByUserId = function(_, id) for _, p in people do if p.UserId == id then return p end end return nil end }
	_G.Tela.Players.GetPlayerByUserId = _G.Cidade.GetPlayerByUserId
	_G.Tela.Players.GetPlayerFromCharacter = function(_, m) for _, p in people do if p.Character == m then return p end end return nil end
	local Registry = require(GameFolder.Registry)
	local Remotes = require(GameFolder.Remotes)
	local heard, mail, shouts, pushes = signal(), { [bia] = {}, [zeca] = {} }, {}, 0
	Registry.Remotes = setmetatable({
		Event = { FireClient = function(_, who, kind, data)
			local copy = HttpService:JSONDecode(HttpService:JSONEncode(data)) -- pela rede vai uma cópia
			table.insert(mail[who], copy)
			if who == bia then heard:Fire(kind, copy) end
		end },
		NotifyAll = function(key, args) table.insert(shouts, key .. " " .. args.name) end,
		Mark = {}, -- o pedido do jogador: a função que o servidor liga aqui é chamada pela tela lá embaixo
	}, { __index = Remotes })
	Registry.RateLimit = require(GameFolder.RateLimit)
	local profiles = {}
	for _, p in people do
		profiles[p] = { Data = defaultData() }
		profiles[p].Data.Tutorial, profiles[p].Data.Farm = SAFE, 5
	end
	Registry.Data = { Get = function(p) return profiles[p] end }
	local Phone
	local legs = 80 -- o nível da esteira dela: corre o que qualquer zona pede (Config.SpeedGate)
	local function snapshot()
		local d = profiles[bia].Data
		return { Wallet = d.Wallet, Vault = 1250, VaultCap = 20000, Income = Formulas.FarmIncome(d.Farm), House = 2, Fence = 1, Farm = d.Farm, Treadmill = { Tier = 1, Level = legs, Bar = 10 }, Stamina = 2, Pistons = { Ferro = 1 },
			Decoders = { Comum = 3, Raro = 1 }, Parts = 14, Blueprints = {}, Weapons = { Soco = 1, Chinelo = 2, TacoMadeira = 1 }, Escape = { Smoke = 2, Banana = 0, Skate = false }, Security = 3, ProtectedUntil = 0, ShieldLeft = 0,
			Cooldowns = {}, Tutorial = SAFE, PlotIndex = 1, Mark = Registry.Cards.State(bia),
			Missions = { Left = 5 * 3600, Kit = "wait", List = { { Kind = "Vitrine", Goal = 2, Have = 1, Paid = false, Money = 900 }, { Kind = "Fuga", Goal = 1, Have = 0, Paid = false, Money = 900 }, { Kind = "Esteira", Goal = 60, Have = 35, Paid = false, Money = 900 } } } }
	end
	Registry.Economy = {
		AddWallet = function(p, n) profiles[p].Data.Wallet += n end,
		Push = function(p) if p == bia then pushes += 1 if Phone then Phone.Update(snapshot()) end end end,
	}
	Registry.Cards = require(GameFolder.Cards)
	Registry.Cards.Init()
	local Cards = Registry.Cards
	local wait0 = Config.Card.Covered
	Config.Card.Covered = 0 -- só neste teste: o aviso de cobertura sem o minuto entre um e outro (a regra do minuto é do cards_spec)

	-- a rua: chão e parede da frente de cada porta, para a foto e para o boneco ter onde estar
	local function stand(p, id, out, side)
		local d = CardRules.Door(id)
		local at = Vector3.new(d.X + d.OutX * out - d.OutZ * (side or 0), 0, d.Z + d.OutZ * out + d.OutX * (side or 0))
		local body = p.Character
		body:PivotTo(CFrame.lookAt(at + Vector3.new(0, 3, 0), at + Vector3.new(d.OutX, 0, d.OutZ) * 10 + Vector3.new(0, 3, 0)))
	end
	local function spot(id) return map.CardSpots[id] end
	local function rob(p, id, side) -- entra, rouba e sai
		stand(p, id, -9, side)
		Cards.Robbed(p, id)
		task.wait(0.25)
		local before = spot(id):GetAttribute("Stick")
		stand(p, id, 5, side)
		waitFor(function() return spot(id):GetAttribute("Stick") ~= before end, 1)
		return before
	end

	---------------------------------------------------------------------
	-- a tela da Bia
	---------------------------------------------------------------------
	bia:SetAttribute("Tutorial", SAFE)
	local remotes = ReplicatedStorage:WaitForChild("Remotes")
	local realEvent = remotes.Event
	local Client = Instance.new("Folder")
	Client.Name, Client.Parent = "ClientCheck", ReplicatedStorage
	for _, item in CLIENT_SOURCES do
		local m = Instance.new("ModuleScript")
		local text = item[2]
		if item[1] == "CardFX" then text = string.gsub(text, 'local event = remotes:WaitForChild%("Event"%) :: RemoteEvent', "local event = _G.Tela.Event") end
		if item[1] == "PhonePanel" then text = string.gsub(text, '%(ReplicatedStorage:WaitForChild%("Remotes"%):WaitForChild%("Mark"%) :: RemoteFunction%)', "_G.Tela.Mark") end
		m.Name, m.Source, m.Parent = item[1], text, Client
	end
	_G.Tela.Event = { OnClientEvent = heard }
	local asked = {}
	_G.Tela.Mark = { InvokeServer = function(_, ...) table.insert(asked, table.concat({ ... }, " ")) task.wait(0.05) return Registry.Remotes.Mark.OnServerInvoke(bia, ...) end }
	_G.Tela.Alarm = { On = false, IsActive = function() return _G.Tela.Alarm.On end }
	_G.Tela.StarterGui = { SetCoreGuiEnabled = function() end }
	_G.Tela.ProximityPromptService.PromptShown, _G.Tela.ProximityPromptService.PromptHidden = signal(), signal()
	local UIKit = require(Client.UIKit)
	local view = Vector2.new(812, 375)
	UIKit.viewport = function() return view end
	local realButton = UIKit.button
	UIKit.button = function(props, text, fn)
		local b, t = realButton(props, text, fn)
		press[b] = fn
		return b, t
	end
	local realCreate = UIKit.create
	UIKit.create = function(class, props, children)
		local o = realCreate(class, props, children)
		return o
	end
	require(Client.Skin).Enable()
	local toasts, sounds = {}, {}
	require(Client.PanelKit).Init(playerGui, function(text) table.insert(toasts, text) end)
	local FX, CardFX, CardArt = require(Client.FX), require(Client.CardFX), require(Client.CardArt)
	FX.Sound = function(name) table.insert(sounds, name) end
	Phone = require(Client.PhonePanel)
	local Route, Hud = require(Client.RouteGuide), require(Client.Hud)
	Route.Update(snapshot())
	Phone.Update(snapshot())
	-- a tela do jogo por baixo e a coluna dos avisos no lugar de verdade (ClientMain: meio do alto)
	local hudGui = Instance.new("ScreenGui")
	hudGui.Name, hudGui.Parent = "AvenidaHud", playerGui
	for k, v in { MaxStamina = 120, Stamina = 98 } do me:SetAttribute(k, v) end
	Hud.Mount(hudGui)
	Hud.Update(snapshot())
	local T = Config.UI.Toast
	local host = UIKit.create("Frame", { Name = "Toasts", AnchorPoint = Vector2.new(0.5, 0), BackgroundTransparency = 1, Position = UDim2.new(0.5, 0, 0, math.max(Hud.CenterTop(), UIKit.TOP_INSET + T.Margin)), Size = UDim2.fromOffset(T.Width, (T.Height + T.Gap) * 5), Parent = hudGui }, {
		UIKit.create("UIListLayout", { Padding = UDim.new(0, T.Gap), SortOrder = Enum.SortOrder.LayoutOrder, HorizontalAlignment = Enum.HorizontalAlignment.Center }),
	})
	UIKit.autoScale(host)
	local function screen(w, h)
		view = Vector2.new(w, h)
		_G.Tela.UserInputService.TouchEnabled = w < 1000
		for _, o in { hudGui.Left, hudGui.Stats, hudGui.Stamina, hudGui.Right, host } do UIKit.autoScale(o) end
		Hud.Place()
		host.Position = UDim2.new(0.5, 0, 0, math.max(Hud.CenterTop(), UIKit.TOP_INSET + T.Margin))
	end
	screen(812, 375)
	-- a câmera na frente da Pastelaria, atrás de quem sai
	local P = CardRules.Door("Pastelaria")
	local eye = CFrame.lookAt(Vector3.new(P.X + 6, 9, P.Z + P.OutZ * 26), Vector3.new(P.X, 5, P.Z))
	camera.CameraType, camera.CFrame = Enum.CameraType.Scriptable, eye
	local opened = {}
	local order = 0
	task.spawn(function()
		local fine, why = pcall(CardFX.Start, { Host = host, Order = function() order += 1 return order end, Open = function(style) table.insert(opened, style or "-") Phone.Show("Card", style) end })
		if not fine then r.startErr = tostring(why) end
	end)
	local function show(id) for _, s in CardFX.Shows() do if s.Id == id then return s end end return {} end
	waitFor(function() return show("Pastelaria").Drawn ~= nil end, 3)
	local street = Workspace:FindFirstChild("Cartoes")
	local function made(id) return street:FindFirstChild(id) end

	-- 1) a rua antes de qualquer roubo: só as de perto existem, vazias, e o botão diz a pergunta
	do
		local near, all = 0, CardFX.Shows()
		for _, s in all do if s.Visible then near += 1 end end
		local p = made("Pastelaria")
		local prompt = p and p.Cartao.Botao:FindFirstChild("CardPrompt")
		r.start = { #all, near, show("Pastelaria").Drawn, show("Cofrao").Drawn == nil and made("Cofrao") == nil, prompt and prompt.ObjectText, prompt and prompt.ActionText, prompt and prompt.HoldDuration, prompt and prompt.MaxActivationDistance }
		local parts, solid = 0, 0
		for _, d in p:GetDescendants() do if d:IsA("BasePart") then parts += 1 if d.CanCollide or d.CanTouch or d.CanQuery or not d.Anchored then solid += 1 end end end
		r.parts = { parts, solid }
		bia:SetAttribute("Tutorial", 2)
		task.wait(Config.Card.Look.Tick + 0.2)
		r.lesson = p.Cartao.Botao:FindFirstChild("CardPrompt") == nil
		bia:SetAttribute("Tutorial", SAFE)
		task.wait(Config.Card.Look.Tick + 0.2)
		r.lessonOver = p.Cartao.Botao:FindFirstChild("CardPrompt") ~= nil
	end

	-- 2) o arremesso de outra pessoa, visto de perto: da mão até a plaquinha, na hora do servidor
	local FXF = FX.Folder()
	local function watchFlight(p, id, side) -- rouba, sai e anota cada quadro do cartão no ar
		local path, sizes, drawn, swing = {}, {}, nil, 0
		local card = made(id).Cartao
		local rest = card.CFrame
		local where = rest.Position
		local hand = p.Character:FindFirstChild("RightHand")
		local trail, hands = false, math.huge
		local stick = nil
		local arm = p.Character:FindFirstChild("RightUpperArm")
		local moved = 0
		local armRest = nil
		local conn = RealRun.Heartbeat:Connect(function()
			local fly = FXF:FindFirstChild("CartaoVoando")
			stick = spot(id):GetAttribute("Stick")
			if fly then
				table.insert(path, { Workspace:GetServerTimeNow(), fly.Position })
				table.insert(sizes, fly.Size.X)
				hands = math.min(hands, (fly.Position - hand.Position).Magnitude)
				local t = fly:FindFirstChildOfClass("Trail")
				trail = trail or (t ~= nil and t.Enabled)
				drawn = drawn or show(id).Drawn
				local joint = arm:FindFirstChildWhichIsA("Motor6D") or arm:FindFirstChildWhichIsA("AnimationConstraint")
				if joint then
					armRest = armRest or joint.Transform
					moved = math.max(moved, math.deg(select(2, armRest:ToObjectSpace(joint.Transform):ToAxisAngle())))
				end
			end
			swing = math.max(swing, math.deg(math.acos(math.clamp(rest.XVector:Dot(card.CFrame.XVector), -1, 1))))
		end)
		table.clear(sounds)
		local cam = camera.CFrame
		rob(p, id, side)
		waitFor(function() return #path > 0 end, 1)
		waitFor(function() return not show(id).Flying end, 2)
		local landed = Workspace:GetServerTimeNow()
		task.wait(1.6)
		conn:Disconnect()
		local far, high = 0, 0
		for i = 2, #path do far = math.max(far, (path[i][2] - path[i - 1][2]).Magnitude) high = math.max(high, path[i][2].Y) end
		return {
			frames = #path, from = hands, to = #path > 0 and (path[#path][2] - where).Magnitude or -1, late = landed - stick, long = #path > 0 and path[#path][1] - path[1][1] or -1, jump = far, high = high - math.max(where.Y, path[1] and path[1][2].Y or 0),
			small = sizes[1], big = sizes[#sizes], full = card.Size.X, trail = trail, before = drawn, after = show(id).Drawn, swing = swing, back = (card.CFrame.Position - rest.Position).Magnitude < 1e-4 and (card.CFrame.XVector - rest.XVector).Magnitude < 1e-4,
			camera = camera.CFrame == cam, sounds = table.concat(sounds, " "), left = FXF:FindFirstChild("CartaoVoando") == nil, arm = moved, controls = me.HumanoidRootPart.Anchored,
		}
	end
	r.fly = watchFlight(zeca, "Pastelaria", 3)
	for _, d in made("Pastelaria").Cartao:GetDescendants() do if d:IsA("TextLabel") and d.Text ~= "" then r.name = (if r.name then r.name .. " + " else "") .. d.Text end end
	r.who = made("Pastelaria").Cartao.Botao.CardPrompt.ObjectText
	r.picture = made("Pastelaria").Cartao.CardFront.Card:FindFirstChild("Picture") ~= nil
	r.zeca = mail[zeca][#mail[zeca]]

	-- 3) a Bia cobre: o aviso dela, e o do Zeca
	local function call() return host:FindFirstChild("MissionCall") end
	local function said() local c = call() return c and c.Title.Text .. " | " .. c:FindFirstChild("Text").Text .. (if c:FindFirstChild("Money") then " " .. c.Money.Text else "") end
	local function clear() for _, c in host:GetChildren() do if c.Name == "MissionCall" then c:Destroy() end end end
	local function hudShot(name) out.shots[name] = { w = view.X, h = view.Y, lang = Locale.Language(), tree = tidy(dump(hudGui)) } end
	rob(bia, "Pastelaria", 3)
	waitFor(call, 2)
	task.wait(0.35)
	r.mine = said()
	hudShot("celular_marca")
	r.covered = mail[zeca][#mail[zeca]]
	do
		local c = call()
		r.mineWide = c.Size.X.Offset
	end
	clear()

	-- 4) a zona inteira: o prêmio, e a segunda vez no mesmo dia não paga
	local income = Formulas.FarmIncome(5)
	for _, door in CardRules.Doors() do -- as outras portas do bairro, menos a última
		if door.Zone == 1 and door.Id ~= "Pastelaria" and door.Id ~= "Padaria" then
			rob(bia, door.Id, -3)
			waitFor(call, 2)
			task.wait(0.35)
			r.last = said()
			clear()
		end
	end
	local wallet = profiles[bia].Data.Wallet
	rob(bia, "Padaria", -3)
	waitFor(call, 2)
	task.wait(0.35)
	r.zone = { said(), profiles[bia].Data.Wallet - wallet, CardRules.Worth(1, income) }
	hudShot("celular_zona")
	for _, junk in hudGui:GetChildren() do if junk.Name == "Confetti" then junk:Destroy() end end
	clear()
	-- 5) o Zeca cobre a Padaria: o aviso na tela da Bia, e o toque nele traça a rota
	task.wait(0.3)
	rob(zeca, "Padaria", -3)
	waitFor(call, 2)
	task.wait(0.35)
	r.cover = said()
	hudShot("celular_cobriu")
	clear()
	wallet = profiles[bia].Data.Wallet
	rob(bia, "Padaria", -3)
	waitFor(call, 2)
	task.wait(0.35)
	r.again = { said(), profiles[bia].Data.Wallet - wallet }
	clear()

	-- 6) longe da porta (o bueiro): o cartão aparece sem voar
	do
		stand(zeca, "Pastelaria", -9, 3)
		Cards.Robbed(zeca, "Pastelaria")
		task.wait(0.25)
		stand(zeca, "Pastelaria", 60, 3)
		local seen = false
		local conn = RealRun.Heartbeat:Connect(function() if FXF:FindFirstChild("CartaoVoando") then seen = true end end)
		waitFor(function() return spot("Pastelaria"):GetAttribute("Owner") == 2 end, 1)
		task.wait(0.4)
		conn:Disconnect()
		r.sewer = { seen, show("Pastelaria").Drawn }
		clear()
	end

	-- 7) menos movimento: sem voo e sem balanço, na mesma hora
	do
		bia:SetAttribute("LessMotion", true)
		local card = made("Pastelaria").Cartao
		local rest, still, seen = card.CFrame, true, false
		local conn = RealRun.Heartbeat:Connect(function()
			if FXF:FindFirstChild("CartaoVoando") then seen = true end
			if (card.CFrame.XVector - rest.XVector).Magnitude > 1e-4 then still = false end
		end)
		rob(bia, "Pastelaria", 3)
		waitFor(function() return show("Pastelaria").Drawn and string.sub(show("Pastelaria").Drawn, 1, 2) == "1 " end, 2)
		task.wait(0.4)
		conn:Disconnect()
		r.less = { still, not seen, show("Pastelaria").Drawn }
		bia:SetAttribute("LessMotion", nil)
		clear()
	end

	-- 8) o modelo de verdade chega (um dublê com os rótulos do Blender): saem os blocos, o cartão fica na face lisa dele e o balanço leva as peças
	do
		local door = CardRules.Door("Pastelaria")
		local frame = CFrame.new(door.X, door.Y, door.Z) * CFrame.Angles(0, math.rad(door.Turn), 0)
		local clone = Instance.new("Model")
		clone.Name = "Model3D"
		for _, part in { { "Madeira_8A5A30", { 2.6, 1.9, 0.26 }, { 0, 0, -0.13 } }, { "Cartao_FFFFFF", { 2.06, 1.416, 0.04 }, { 0, 0, -0.3 } }, { "Prego_9AA0AA", { 0.3, 0.3, 0.2 }, { 0, 0.98, -0.36 } } } do
			local p = Instance.new("Part")
			p.Name, p.Size, p.Anchored, p.CFrame, p.Parent = part[1], Vector3.new(table.unpack(part[2])), true, frame * CFrame.new(table.unpack(part[3])), clone
		end
		clone.Parent = spot("Pastelaria")
		task.wait(Config.Card.Look.Tick + 0.2)
		local wood = 0
		for _, d in made("Pastelaria"):GetChildren() do if string.sub(d.Name, 1, 7) == "Madeira" then wood += 1 end end
		local at = frame:ToObjectSpace(made("Pastelaria").Cartao.CFrame)
		r.model = { wood, at.Z, show("Pastelaria").Parts, show("Pastelaria").Drawn }
		local rest = clone["Madeira_8A5A30"].CFrame
		local most = 0
		local conn = RealRun.Heartbeat:Connect(function() most = math.max(most, (clone["Madeira_8A5A30"].CFrame.XVector - rest.XVector).Magnitude) end)
		rob(zeca, "Pastelaria", 3)
		waitFor(function() return show("Pastelaria").Flying end, 0.5) -- o voo começa um instante depois do atributo
		waitFor(function() return not show("Pastelaria").Flying end, 2)
		task.wait(1.6)
		conn:Disconnect()
		r.modelSwing = { most > 0.03, (clone["Madeira_8A5A30"].CFrame.Position - rest.Position).Magnitude < 1e-4 }
		clone:Destroy()
		task.wait(Config.Card.Look.Tick + 0.2)
		r.modelGone = show("Pastelaria").Parts
		clear()
	end

	-- 9) o mural com a aba: os tamanhos, o toque num que é dela, num que falta e na tira
	local panels = playerGui.AvenidaPanels
	local function shot(name) out.shots[name] = { w = view.X, h = view.Y, lang = Locale.Language(), tree = tidy(dump(panels)) } end
	local function find(name) return panels:FindFirstChild(name, true) end
	local settle = Config.UI.Motion.CloseTime + 0.15
	rob(bia, "Pastelaria", 3)
	rob(bia, "Sorveteria", 3)
	rob(zeca, "Quiosque", 3)
	task.wait(1)
	clear()
	local save = profiles[bia].Data
	save.Mark.Own.Coxinha, save.Mark.Own.Raio = true, true
	save.Mark.Counts = { Pastelaria = 10, Hacker = 1, Fuga = 7, Bueiro = 2, Noite = 11 }
	save.Stats.Robberies, save.Stats.Loot = 38, 21
	Phone.Update(snapshot())
	local t0 = os.clock()
	Phone.Show("Card")
	r.openMs = (os.clock() - t0) * 1000
	task.wait(0.8)
	shot("celular_cartao")
	r.tab = { find("TabCard") ~= nil, find("TabHeists") ~= nil, find("TabMissions") ~= nil, find("MyCard") ~= nil }
	local function cellText(id) return find("Card_" .. id).Tag:FindFirstChild("Text").Text end
	r.cells = { cellText("Pombo"), cellText("Coxinha"), cellText("Fantasma"), cellText("Capivara"), cellText("Fogo"), find("Count").Text, find("Deed").Text }
	local bar = find("Primary")
	r.strip = { bar:FindFirstChild("Text").Text, bar.Where.Text, bar.Money.Text, bar.Money.Visible }
	-- faltando duas na zona 1 e uma na 2: quem corre o bastante vai para a que falta menos; quem não treinou, para a que ela já pode roubar
	local owners = CardFX.Owners
	CardFX.Owners = function()
		local all = owners()
		for _, id in CardRules.Zone(2) do all[id] = if id == "Quiosque" then nil else { UserId = bia.UserId, Name = "", Style = "Pombo" } end
		all.Padaria, all.Pastelaria = nil, nil
		return all
	end
	r.legs = {}
	for i, level in { 80, 0 } do
		legs = level
		local now = snapshot()
		now.Mark = table.clone(now.Mark)
		now.Mark.Zones = 0 -- nenhuma zona paga ainda
		Phone.Update(now)
		r.legs[i] = find("Primary"):FindFirstChild("Text").Text
	end
	CardFX.Owners = owners
	legs = 80
	Phone.Update(snapshot())
	bar = find("Primary")
	-- o mesmo prêmio, no papelzinho da linha do próximo prêmio (NextPrize.Source): o texto, o desenho da loja que falta e quanto já encheu
	local line = CardFX.Prize({ Snapshot = snapshot(), Pace = { Trip = 60 } })
	r.line = { Locale.T(line.Key, { n = line.N, money = "$" .. line.Money }), line.Icon, line.Have, line.Need, line.Money == CardRules.Worth(2, Formulas.FarmIncome(save.Farm)), CardFX.Prize({ Pace = { Trip = 60 } }) == nil }
	-- o toque num que falta: o cartão grande mostra o feito e o servidor nem fica sabendo
	press[find("Card_Fantasma")]()
	task.wait(Config.Card.Panel.Flip + 0.2)
	r.locked = { #asked, find("Deed").Text, find("Turn").Card:FindFirstChild("Veil") ~= nil }
	shot("celular_falta")
	-- num que é dela: usa na hora, e o cartão que já está na rua troca junto
	press[find("Card_Raio")]()
	task.wait(Config.Card.Panel.Flip + 0.3)
	r.pick = { asked[1], profiles[bia].Data.Mark.Style, cellText("Raio"), cellText("Pombo"), spot("Pastelaria"):GetAttribute("Style"), show("Pastelaria").Drawn, find("Turn").Card:FindFirstChild("Veil") == nil, #asked }
	local paper = find("Card_Raio")
	Phone.Update(snapshot())
	r.kept = find("Card_Raio") == paper
	-- a tira traça a rota e fecha o mural
	press[find("Primary")]()
	r.route = { Route.Marked(), panels:FindFirstChild("PhoneScrim") == nil or true }
	task.wait(settle)
	r.closed = find("MyCard") == nil
	for _, s in { { "pc_cartao", 1280, 720, "pt" }, { "empe_cartao", 390, 844, "pt" }, { "celular_cartao_en", 812, 375, "en" }, { "pc_golpes", 1280, 720, "pt", "Heists" }, { "celular_missoes", 812, 375, "pt", "Missions" }, { "empe_golpes", 390, 844, "pt", "Heists" } } do
		screen(s[2], s[3])
		Locale.Set(s[4])
		Phone.Show(s[5] or "Card")
		task.wait(0.8)
		shot(s[1])
		Phone.Toggle()
		task.wait(settle)
	end
	Locale.Set("pt")
	-- o mural com as quatro placas (a da quadrilha é do GangPanel): cabem, na ordem, sem encostar uma na outra nem no X
	require(Client.MissionBoard).Add("Gang", "GANG_TITLE", "GANG_TAB", "Quadrilha")
	r.four = {}
	for _, s in { { "quatro_celular", 812, 375, "Missions" }, { "quatro_empe", 390, 844, "Heists" }, { "quatro_pc", 1280, 720, "Card" }, { "quatro_tablet", 1024, 768, "Missions" }, { "quatro_menor", 640, 320, "Card" } } do
		screen(s[2], s[3])
		Phone.Show(s[4])
		task.wait(0.8)
		shot(s[1])
		local bar, x, fits = find("Tabs"), Config.UI.Missions.TabSide - 1, true
		for _, name in { "TabHeists", "TabMissions", "TabCard", "TabGang" } do
			local tab = bar:FindFirstChild(name)
			fits = fits and tab ~= nil and tab.Position.X.Offset >= x
			x = if tab then tab.Position.X.Offset + tab.Size.X.Offset + 1 else x
		end
		table.insert(r.four, { s[1], fits, x <= bar.Parent.Size.X.Offset - Config.UI.Missions.TabSide + 6 })
		Phone.Toggle()
		task.wait(settle)
	end
	screen(1280, 720)

	-- 10) as 12: dono da avenida, a moldura dourada em todas e o servidor inteiro sabendo
	wallet = profiles[bia].Data.Wallet
	for _, door in CardRules.Doors() do
		stand(bia, door.Id, -9)
		Cards.Robbed(bia, door.Id)
		task.wait(0.2)
		stand(bia, door.Id, 60)
		task.wait(0.35)
	end
	waitFor(function() return map.CardSpots:GetAttribute("King") == 1 end, 2)
	task.wait(0.5)
	local last = mail[bia][#mail[bia]]
	for i = #mail[bia], 1, -1 do if mail[bia][i].Avenue then last = mail[bia][i] break end end
	r.avenue = { map.CardSpots:GetAttribute("King"), last.Avenue, last.AvenueMoney, CardRules.Worth("Avenue", income), table.concat(shouts, ", "), profiles[bia].Data.Mark.Counts.Avenida, last.Marks }
	r.gold = made("Pastelaria").Cartao.CardFront.Card:FindFirstChild("Jewel") ~= nil or made("Pastelaria").Cartao.CardFront.Card:FindFirstChild("Gold") ~= nil
	waitFor(function() -- as 12 em poucos segundos deixam uma fila de avisos: aqui cada um sai na hora, até o da avenida
		if (said() or ""):find("AVENIDA!") then return true end
		clear()
		return false
	end, 14)
	task.wait(0.3)
	r.avenueSaid = said()
	hudShot("pc_avenida")
	for _, junk in hudGui:GetChildren() do if junk.Name == "Confetti" then junk:Destroy() end end
	-- o cartão como ele é na rua, para a foto do mapa
	local function face(name, id) out.shots[name] = { w = 512, h = 352, lang = "pt", tree = tidy(dump(made(id).Cartao.CardFront)) } end
	face("rua_dourado", "Pastelaria")
	waitFor(function() return profiles[bia].Data.Mark.Own.Diamante end, 4)
	r.diamond = profiles[bia].Data.Mark.Own.Diamante == true
	clear()
	Phone.Show("Card")
	task.wait(0.8)
	shot("pc_dono")
	r.done = { find("Count").Text, find("Primary"):FindFirstChild("Text").Text }
	Phone.Toggle()
	task.wait(settle)
	rob(zeca, "Pastelaria", 3)
	task.wait(1.2)
	r.fallen = { map.CardSpots:GetAttribute("King") }
	face("rua_zeca", "Pastelaria")

	-- 11) gráficos leves: a plaquinha existe mais perto só, e o cartão voa sem risco de luz
	bia:SetAttribute("LowGfx", true)
	camera.CFrame = CFrame.lookAt(Vector3.new(P.X + 120, 9, P.Z), Vector3.new(P.X, 5, P.Z))
	task.wait(Config.Card.Look.Tick + 0.2)
	r.low = { made("Pastelaria") == nil }
	camera.CFrame = eye
	task.wait(Config.Card.Look.Tick + 0.2)
	r.low[2] = made("Pastelaria") ~= nil
	local lowFly = watchFlight(bia, "Pastelaria", 3)
	r.low[3], r.low[4] = lowFly.trail, lowFly.frames
	bia:SetAttribute("LowGfx", nil)

	-- o peso: montar os 12 cartões e um quadro da rua com um cartão no ar
	do
		local gui = Instance.new("ScreenGui")
		gui.Parent = playerGui
		local t = os.clock()
		for _, style in Config.Card.Styles do CardArt.Card(gui, { Style = style.Id, Name = "Bia_Relampago" }) end
		r.cost = { (os.clock() - t) * 1000, #gui:GetDescendants() }
		gui:Destroy()
	end
	Config.Card.Covered = wait0
	r.toasts = toasts
	r.opened = opened
	street:Destroy()
end, function(e) return tostring(e) .. " " .. string.sub(debug.traceback(), 1, 400) end)
if not ok then r.err = tostring(err) end
playerGui:Destroy()
"""


def check(result):
    lines = []
    r = result["r"]

    def row(ok, text):
        lines.append((bool(ok), f"{'ok    ' if ok else 'FALHOU'} {text}"))

    def near(a, b, tol):
        return isinstance(a, (int, float)) and abs(a - b) <= tol

    g = r.get
    row(not g("err") and not g("startErr"), f"tudo monta sem erro {g('err') or ''} {g('startErr') or ''}")
    s = g("start") or [None] * 8
    doors = len(re.findall(r"^\t\t\w+ = \{", re.search(r"^\tDoors = \{\n(.*?)^\t\}", game_check.read(os.path.join(game_check.SHARED, "Config.luau")).split("Config.Card = {")[1], re.S | re.M)[1], re.M))
    row(doors >= 12 and g("spots") == doors and s[0] == doors and 0 < (s[1] or 0) < doors and s[2] == "vazia" and s[3] is True, f"as {doors} plaquinhas; {s[1]} existem perto da câmera, vazias, e a do Banco, longe, não ({s[2]})")
    row(s[4] == "Quem vai ser o primeiro?" and s[5] == "Meu cartão" and s[6] == 0 and s[7] == 6, f"o botão de perto: {s[4]!r}, {s[5]!r}")
    p = g("parts") or [None, None]
    row(p == [9, 0], f"cada uma são {p[0]} peças soltas no ar, sem colisão ({p[1]} erradas)")
    row(g("lesson") is True and g("lessonOver") is True, "no tutorial o botão não existe; depois, sim")
    f = g("fly") or {}
    row(f.get("frames", 0) >= 15 and f.get("from", 9) < 1.2 and f.get("to", 9) < 1.2 and f.get("jump", 9) < 3, f"o cartão sai da mão ({f.get('from', -1):.2f} studs) e chega na plaquinha ({f.get('to', -1):.2f}) sem pulo (maior passo {f.get('jump', -1):.2f}; {f.get('frames')} quadros)")
    row(near(f.get("late"), 0, 0.12) and f.get("long", 9) < 0.75, f"gruda na hora do servidor ({f.get('late', 9) * 1000:.0f} ms de diferença; {f.get('long', 0):.2f} s à vista)")
    row(f.get("small", 9) < f.get("full", 0) * 0.6 and near(f.get("big"), f.get("full", 0), 0.05), f"pequeno na mão ({f.get('small', 0):.2f}), do tamanho da plaquinha no fim ({f.get('big', 0):.2f} de {f.get('full', 0):.2f})")
    row(f.get("before") == "vazia" and str(f.get("after")).startswith("2 Pombo"), f"a plaquinha só muda quando ele gruda ({f.get('before')} > {f.get('after')})")
    row(3 < f.get("swing", 0) < 9 and f.get("back") is True, f"balança {f.get('swing', 0):.1f} graus no prego e volta exatamente ao lugar")
    row(f.get("arm", 0) > 30, f"o braço de quem joga se mexe ({f.get('arm', 0):.0f} graus)")
    row(f.get("camera") is True and f.get("trail") is True and f.get("left") is True and f.get("sounds") == "Throw Hit_TacoMadeira", f"a câmera não se mexe, o risco de luz aparece e nada sobra ({f.get('sounds')})")
    row(g("name") == "Zeca_Pipoca" and g("who") == "Zeca_Pipoca", f"o nome de quem roubou no cartão e no botão ({g('name')}, {g('who')})")
    row(g("picture") is ("--arte" in sys.argv), f"{'a imagem do cartão, com o ID dela' if '--arte' in sys.argv else 'sem as imagens, o desenho de peças de tela (nada de quadrado vazio)'}")
    z = g("zeca") or {}
    row(z.get("What") == "Stuck" and z.get("Marks") == 1 and z.get("Total") == doors, f"o recado do servidor: {z.get('Marks')} de {z.get('Total')}")
    row(re.fullmatch(rf"SUA MARCA: 1 DE {doors} PORTAS \| DONO DO BAIRRO: faltam 2 \+\$[\d.]+", g("mine") or ""), f"o aviso: {g('mine')} (largura {g('mineWide')})")
    row(re.fullmatch(rf"SUA MARCA: 2 DE {doors} PORTAS \| Só mais uma: Padaria \+\$[\d.]+", g("last") or ""), f"faltando uma, o aviso diz qual: {g('last')}")
    c = g("covered") or {}
    row(c.get("What") == "Covered" and c.get("Name") == "Bia_Relampago" and c.get("Shop") == "Pastelaria", "quem foi coberto fica sabendo por quem e onde")
    q = g("zone") or [None] * 3
    row(str(q[0]).startswith(f"VOCÊ É DONO DO BAIRRO! | SUA MARCA: 3 DE {doors} PORTAS +$") and q[1] == q[2] and q[1] > 0, f"a zona inteira: {q[0]} (entrou ${q[1]})")
    row(g("cover") == "Zeca_Pipoca COBRIU | sua marca na Padaria", f"cobriram: {g('cover')}")
    a = g("again") or [None, None]
    row(str(a[0]).startswith("VOCÊ É DONO DO BAIRRO!") and "$" not in str(a[0]) and a[1] == 0, f"no mesmo dia a festa volta, o dinheiro não ({a[0]}; ${a[1]})")
    w = g("sewer") or [None, None]
    row(w[0] is False and str(w[1]).startswith("2 "), "saiu longe da porta: o cartão só aparece")
    m = g("less") or [None] * 3
    row(m[0] is True and m[1] is True and str(m[2]).startswith("1 "), "menos movimento: sem voo nem balanço")
    d = g("model") or [None] * 4
    row(d[0] == 0 and near(d[1], -0.35, 0.01) and d[2] == 4 and str(d[3]).startswith("1 ") and g("modelGone") == 9, f"chegou o modelo: saem os blocos e o cartão fica na face lisa dele ({d})")
    row(g("modelSwing") == [True, True], "o modelo balança junto e volta ao lugar")
    row(g("tab") == [True] * 4, "o mural com as três placas")
    four = g("four") or []
    row(len(four) == 5 and all(f[1] and f[2] for f in four), f"o mural com as quatro placas cabe nos cinco tamanhos, em ordem e longe do X ({four})")
    row(g("cells") == ["USANDO", "USAR", "FALTAM 3", "FALTA 1", "FALTAM 41", f"SUA MARCA: 4 DE {doors} PORTAS", "Já vem com você"], f"os 12: {g('cells')}")
    t = g("strip") or [None] * 4
    row(t[3] is True and str(t[2]).startswith("+$"), f"a tira: {t[0]} / {t[1]} {t[2]}")
    n = g("line") or [None] * 6
    row(str(n[0]).startswith("Faltam 2 portas: +$") and n[1] in ("quiosque", "loja", "surf") and n[2:] == [1, 3, True, True], f"o papelzinho para a linha do próximo prêmio ({n})")
    k = g("locked") or [None] * 3
    row(k == [0, "Fuja da polícia 10 vezes", True], f"o que falta mostra o feito, sem pedir nada ({k})")
    u = g("pick") or [None] * 8
    row(u[:5] == ["Style Raio", "Raio", "USANDO", "USAR", "Raio"] and str(u[5]).startswith("1 Raio") and u[6] is True and u[7] == 1, f"o que é dela: usa na hora, e o da rua troca junto ({u})")
    row(g("kept") is True, "o State novo não refaz nada debaixo do dedo")
    legs = g("legs") or ["", ""]
    row("QUIOSQUE" in legs[0] and ("PADARIA" in legs[1] or "PASTELARIA" in legs[1]), f"quem corre pouco: a tira aponta a loja que falta na zona em que ela já pode roubar (quem corre, quem não: {legs})")
    row((g("route") or [None])[0] and g("closed") is True, f"a tira traça a rota ({(g('route') or [None])[0]}) e fecha o mural")
    v = g("avenue") or [None] * 7
    row(v[0] == 1 and v[1] is True and v[2] == v[3] and v[4] == "MARK_AVENUE_ALL Bia_Relampago" and v[5] == 1 and v[6] == doors, f"as {doors}: DONO DA AVENIDA, ${v[2]}, e o servidor inteiro sabe ({v[4]})")
    row(g("gold") is True and g("fallen") == [0], "a moldura fica dourada até alguém cobrir")
    row("VOCÊ É DONO DA AVENIDA!" in (g("avenueSaid") or ""), f"o aviso: {g('avenueSaid')}")
    row(g("diamond") is True, "o Diamante vem com ela")
    row(g("done") == [f"SUA MARCA: {doors} DE {doors} PORTAS", "A avenida é toda sua!"], f"o mural de quem tem tudo ({g('done')})")
    low = g("low") or [None] * 4
    row(low[0] is True and low[1] is True and low[2] is False and (low[3] or 0) > 10, f"gráficos leves: some mais cedo e voa sem risco de luz ({low})")
    cost = g("cost") or [999, 0]
    row(cost[0] < 60, f"montar os 12 desenhos: {cost[0]:.1f} ms, {cost[1]} objetos; abrir a aba: {g('openMs') or 0:.1f} ms")
    sliced, tight = screens_check.skin_fit({n: s for n, s in (result.get("shots") or {}).items() if not n.startswith("rua_")})
    row(sliced > 50 and not tight, f"as bordas do kit cabem em tudo ({sliced} imagens; apertadas: {tight[:6]})")
    errors = [q["text"][:220] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Cards|CardFX|PhonePanel|Models|FX)\]", q["text"])]
    row(not errors, f"nenhum erro no registro {errors[:5]}")
    return lines


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    info, over = game_check.sized([("cartao", script)])
    print("\n".join(info))
    if over:
        print("FALHOU o script passou do tamanho", over)
        return 1
    result = game_check.run_one("cartao", script, "240s")
    if result is None:
        return 1
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False)
    lines = check(result)
    for _, text in lines:
        print(text)
    bad = sum(1 for ok, _ in lines if not ok)
    print(f"{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
