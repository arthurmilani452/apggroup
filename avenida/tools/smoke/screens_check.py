#!/usr/bin/env python3
"""
Confere o Ferro-Velho, o cartão da entrega, a rota, o celular e os outros painéis num servidor do Roblox de verdade.

    python3 avenida/tools/smoke/screens_check.py                 # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/screens_check.py --dump <a.json> # também grava a árvore das telas, para desenhar o estudo de composição
    python3 avenida/tools/smoke/screens_check.py --loja          # só a loja de Robux (é o loja_check.py: a vitrine, a prova, a roda, a oferta e a festa)
    python3 avenida/tools/smoke/screens_check.py --natal         # só a parte do Natal (as luzes, a placa, o aviso, a música e o cartão)

Os módulos são os de avenida/src. O que só existe na tela de um jogador (o jogador, teclas, controle, RenderStepped, o convite de compra ao
servidor) entra como dublê; o "toque" chama a função que o botão recebeu. Não exercitado: o dedo num botão, o som, o tamanho numa tela de
verdade e o desenho 3D. A partida de verdade continua sendo no Studio.
"""
import functools
import json
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import museum_check  # noqa: E402

CLIENT = os.path.join(game_check.SRC, "StarterPlayer", "StarterPlayerScripts")
MODULES = ("UISound", "Skin", "UIKit", "Toy", "Juice", "PanelKit", "LootTag", "PrizeWords", "ScreenTurn", "MissionBoard", "Missions", "ArmPhoto", "JunkShop", "ShineFX", "DeliveryCard", "HaulTag", "FriendPanel", "SettingsPanel", "FeedbackPanel", "MintPanel", "ShelfPanel", "RebirthPanel", "GuardPanel", "BasePanel",
           "Wayfinder", "RouteGuide", "CardArt", "CardFX", "CardPanel", "PhonePanel", "Hud", "NextPrize", "MenuPanel", "StorePanel", "PartyFX", "TutorialUI", "EscapeBar", "WeaponBar", "AttackInput", "MuseumScreen", "NightCard", "Natal", "NightLights", "Weather")
FAKES = ("Players", "GuiService", "UserInputService", "RunService", "ContextActionService", "ProximityPromptService", "StarterGui")
WEAPONS = ("Chinelo", "TacoMadeira", "PeDeCabra", "Estilingue", "TacoAluminio", "Pistola")


def swap(text, old, new, where):
    if text.count(old) != 1:
        raise SystemExit(f"o {where} não tem mais {old!r} uma vez só (atualize o screens_check.py)")
    return text.replace(old, new)


def icons_without_id():
    ids = game_check.read(os.path.join(game_check.SHARED, "AssetIds.luau"))
    art = os.path.join(os.path.dirname(game_check.SRC), "art")
    names = sorted(f[:-4] for folder in ("icons", "kit") for f in os.listdir(os.path.join(art, folder)) if f.endswith(".png"))
    return [n for n in names if f"\t{n} = " not in ids or f'\t{n} = "",' in ids]  # sem a linha, ou com ela ainda esperando o número


def client_source(name):
    text = game_check.read(os.path.join(CLIENT, name + ".luau"))
    for service in FAKES:
        text = text.replace(f'game:GetService("{service}")', f"(_G.Tela.{service} :: any)")
    if name == "PanelKit":
        text = swap(text, 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Buy") :: RemoteFunction', "_G.Tela.Buy :: any", name)
    if name == "EscapeBar":
        text = swap(text, 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Escape", 20) :: any', "_G.Tela.Escape :: any", name)
    if name == "StorePanel":
        text = swap(text, 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Store", 20) :: any', "_G.Tela.Store :: any", name)
        text = swap(text, 'game:GetService("MarketplaceService")', "(_G.Tela.MarketplaceService :: any)", name)
    if name == "StoreGift":  # o aviso do servidor: aqui, quem chama é o teste
        text = swap(text, 'ReplicatedStorage:WaitForChild("Remotes")', "(_G.Tela.Remotes :: any)", name)
    if name == "PartyFX":  # os foguetes e a pose: aqui só se conta onde estouram (o desenho deles é do anim_check)
        text = swap(text, 'require(script.Parent:WaitForChild("FX"))', "_G.Tela.FX", name)
        text = swap(text, 'require(script.Parent:WaitForChild("BodyAnim"))', "{ Play = function() return nil end }", name)
        text = swap(text, "local camera = Workspace.CurrentCamera\n	if not camera then", "local camera = { CFrame = CFrame.new(0, 10, 0) }\n	if not camera then", name)
    if name == "CardFX":  # o cartão do ladrão: aqui só a aba dele; a plaquinha e o arremesso são do cartao_check
        text = swap(text, 'require(script.Parent:WaitForChild("FX"))', "_G.Tela.FX", name)
        text = swap(text, 'require(script.Parent:WaitForChild("BodyAnim"))', "{ Play = function() return nil end }", name)
    if name == "Hud":  # a zona do jogador vem do ZoneLight (luz do mapa): aqui, sempre o Deserto
        text = swap(text, 'require(script.Parent:WaitForChild("ZoneLight"))', "{ Current = function() return 3 end }", name)
    if name == "MenuPanel":  # as cenas de filme são do anim_check: aqui, nenhuma na tela
        text = swap(text, 'require(script.Parent:WaitForChild("Cutscenes"))', "{ Busy = function() return false end }", name)
    if name == "AttackInput":  # aqui só interessa o botão redondo do celular
        text = swap(text, 'ReplicatedStorage:WaitForChild("Remotes")', "(_G.Tela.Remotes :: any)", name)
        text = swap(text, 'require(script.Parent:WaitForChild("BodyAnim"))', "{ Play = function() return nil end }", name)
    if name == "ScreenTurn":  # o alarme da base é da tela do jogador
        text = swap(text, 'require(script.Parent:WaitForChild("Alarm"))', "_G.Tela.Alarm", name)
    if name == "Missions":
        text = swap(text, 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Missions", 20) :: any', "_G.Tela.Missions :: any", name)
    if name == "Gifts":  # quem paga é o servidor; a cena do pombo é a do teste
        text = swap(text, 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Gifts", 20) :: any', "_G.Tela.Gifts :: any", name)
        text = swap(text, 'require(script.Parent:WaitForChild("GiftScene", 5))', "_G.Tela.GiftScene", name)
    if name == "GuardPanel":  # o nome e o visual do cachorro: aqui, o servidor do teste
        text = swap(text, 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("HomeGuards", 10) :: any', "_G.Tela.HomeGuards :: any", name)
    if name == "RebirthPanel":  # quem carimba é o servidor: aqui, o do teste
        text = swap(text, 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Rebirth", 20) :: any', "_G.Tela.Rebirth :: any", name)
    if name == "NightCard":  # quem paga é o servidor: aqui, o do teste
        text = swap(text, 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("NightVault", 20) :: any', "_G.Tela.NightVault :: any", name)
    if name == "Natal":  # a câmera é da tela do jogador; Eye conta quantas vezes o laço olhou
        text = swap(text, "Workspace.CurrentCamera", "_G.Tela.Eye()", name)
    if name == "Weather":  # a zona é a que o teste disser, e a câmera é parada
        text = swap(text, 'require(script.Parent:WaitForChild("ZoneLight"))', "{ Current = function() return _G.Tela.Zone end }", name)
        text = swap(text, "Workspace.CurrentCamera", "{ CFrame = CFrame.new(0, 10, 0) }", name)
    return text


def with_needs(names):
    """Os módulos pedidos e os que eles chamam (script.Parent:WaitForChild), para a lista de uma conferência não ficar para trás do jogo."""
    out = list(names)
    for name in out:  # a lista cresce enquanto anda: o que o recém-chegado chama também entra
        for need in re.findall(r'require\(script\.Parent:WaitForChild\("(\w+)"\)\)', client_source(name)):
            if need not in out and os.path.exists(os.path.join(CLIENT, need + ".luau")):
                out.append(need)
    return tuple(out)


def shared_sources():
    items = []
    for name, text in game_check.modules(game_check.SHARED):
        if name == "Locale":
            text = swap(text, "\nreturn Locale", "\nfunction Locale.Set(code)\n\tlang = code\nend\nreturn Locale", name)
        items.append((name, text))
    return items


def shared_used(*texts):
    """Só os módulos do Shared que estes textos chamam, e os que eles chamam: as conferências grandes precisam caber no limite do envio."""
    items, used, pending = dict(shared_sources()), set(), list(texts)
    while pending:
        text = pending.pop()
        for name in items:
            if name not in used and re.search(rf'(?:\("|Shared\.|Parent\.){name}\b', text):
                used.add(name)
                pending.append(items[name])
    return [(n, t) for n, t in shared_sources() if n in used]


def build_script(body=None):
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in ("Models", "Registry")]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in dict.fromkeys(("PanelBits", *MODULES))]),
        "local ICONS_WITHOUT_ID = { " + ", ".join(f'"{n}"' for n in icons_without_id()) + " }",
        "local WEAPONS = {" + ", ".join(f'"{w}"' for w in WEAPONS) + "}",
        'local NATAL_TEXT = game:GetService("HttpService"):JSONDecode(' + game_check.long_string(json.dumps(NATAL_TEXT, ensure_ascii=False)) + ")",
        museum_check.HEAD, PRELUDE, body or BODY,
    ])


# Os textos do Natal como estão no plano: valem só enquanto o Strings.luau não tem a chave (o test_natal_tela.py confere que são iguais)
NATAL_TEXT = {
    "pt": {
        "NATAL_READY": "PRESENTE DO DIA", "NATAL_WAIT": "VOLTE AMANHÃ", "NATAL_CALL": "O Ladrão Noel tem um presente para você na praça!",
        "NATAL_TITLE": "PRESENTE {n}", "NATAL_THANKS": "VALEU!", "NATAL_TOMORROW": "Amanhã: {what}", "NATAL_LAST": "Feliz Ano Novo!",
    },
    "en": {
        "NATAL_READY": "TODAY'S GIFT", "NATAL_WAIT": "COME BACK TOMORROW", "NATAL_CALL": "Robber Claus has a gift for you at the plaza!",
        "NATAL_TITLE": "GIFT {n}", "NATAL_THANKS": "THANKS!", "NATAL_TOMORROW": "Tomorrow: {what}", "NATAL_LAST": "Happy New Year!",
    },
}


# os dublês, o kit vestido, as ferramentas de achar e tocar, e a árvore da tela em JSON: a mesma base das duas corridas (BODY e NATAL)
PRELUDE = r"""
---------------------------------------------------------------------
-- dublês
---------------------------------------------------------------------
local function signal()
	local s = { list = {} }
	function s:Connect(fn)
		s.list[fn] = true
		return { Disconnect = function() s.list[fn] = nil end }
	end
	s.Once = s.Connect
	function s:Fire(...) for fn in table.clone(s.list) do fn(...) end end
	function s:Count() local n = 0 for _ in s.list do n += 1 end return n end
	return s
end
local playerGui = Instance.new("Folder")
playerGui.Name, playerGui.Parent = "FakePlayerGui", game:GetService("StarterGui")
local attributes = Instance.new("Folder")
local body = Instance.new("Model")
local root = Instance.new("Part")
root.Name, root.Anchored, root.CFrame, root.Parent = "HumanoidRootPart", true, CFrame.new(0, 5, 0), body
body.Parent = Workspace
local bag = Instance.new("Folder") -- a mochila
local player = {
	Character = body, UserId = 1, DisplayName = "Bia_Relampago",
	GetAttribute = function(_, k) return attributes:GetAttribute(k) end,
	SetAttribute = function(_, k, v) attributes:SetAttribute(k, v) end,
	GetAttributeChangedSignal = function(_, k) return attributes:GetAttributeChangedSignal(k) end,
	WaitForChild = function(_, name) return if name == "Backpack" then bag else playerGui end,
	FindFirstChild = function(_, name) return if name == "Backpack" then bag else playerGui end,
	FindFirstChildOfClass = function(_, class) return if class == "Backpack" then bag else nil end,
}
local calls = {}
local answer = function() return true end
local escapes, escapeAnswer = {}, function() return true end
local orders, orderAnswer = {}, function() return true end
local step = signal()
local binds = {}
_G.Tela = {
	Players = { LocalPlayer = player },
	GuiService = { ReducedMotionEnabled = false, SelectedObject = nil, GetGuiInset = function() return Vector2.new(0, 58) end, IsTenFootInterface = function() return false end,
		GetPropertyChangedSignal = function() return signal() end },
	UserInputService = { TouchEnabled = true, KeyboardEnabled = false, MouseEnabled = false, GamepadEnabled = false, PreferredInput = Enum.PreferredInput.Touch, InputBegan = signal(), TouchTapInWorld = signal(), InputEnded = signal(), InputChanged = signal(),
		GetFocusedTextBox = function() return nil end, GetLastInputType = function() return Enum.UserInputType.Touch end, GetPropertyChangedSignal = function() return signal() end },
	RunService = { RenderStepped = step, Heartbeat = game:GetService("RunService").Heartbeat, IsClient = function() return true end, BindToRenderStep = function() end, UnbindFromRenderStep = function() end },
	ContextActionService = { BindActionAtPriority = function(_, name, fn) binds[name] = fn end, BindAction = function(_, name, fn) binds[name] = fn end, UnbindAction = function(_, name) binds[name] = nil end },
	ProximityPromptService = { PromptTriggered = signal(), PromptButtonHoldBegan = signal(), PromptButtonHoldEnded = signal(), PromptShown = signal(), PromptHidden = signal() },
	StarterGui = { SetCoreGuiEnabled = function(_, kind, on) _G.Tela.RobloxBar = kind == Enum.CoreGuiType.Backpack and on end },
	Remotes = { WaitForChild = function() return { FireServer = function() end, OnClientEvent = signal() } end },
	Alarm = { On = false, IsActive = function() return _G.Tela.Alarm.On end },
	Eye = function() return nil end,
	Rockets = {},
	FX = { Play = function(name, at) if name == "Firework" then table.insert(_G.Tela.Rockets, at) end end, Sound = function() end },
	Zone = 0,
	Buy = { InvokeServer = function(_, kind, id) table.insert(calls, { kind, id }) return answer(kind, id) end },
	Store = { InvokeServer = function(_, action, id) table.insert(orders, action .. (if id then " " .. id else "")) return orderAnswer(action, id) end },
	-- o preço de verdade vem do Roblox: aqui o VIP está em promoção e o da festa ainda não respondeu
	MarketplaceService = { GetProductInfo = function(_, id) if id == 3 then error("sem resposta") end return { PriceInRobux = if id == 1 then 129 else 99 } end },
	Escape = { InvokeServer = function(_, action) table.insert(escapes, action) return escapeAnswer(action) end },
}

local Config = require(Shared.Config)
for name in table.clone(Config.Models) do
	if name ~= "Skate" and not table.find(WEAPONS, name) then Config.Models[name] = nil end -- o skate gira na LOJA
end
-- nada está à venda enquanto os itens não existem no Roblox: só neste teste, IDs de mentira
for i, key in { "Vip", "Skate", "Party" } do Config.Store.Items[key].Id = i end -- números de mentira (os de verdade não importam aqui)
Config.Store.Items.Private.On = true
require(GameFolder.Models).Init()
local Client = makeFolder(ReplicatedStorage, "ClientCheck", CLIENT_SOURCES)
local Locale = require(Shared.Locale)
local AssetIds = require(Shared.AssetIds)
-- ícone desenhado e ainda não enviado ao Roblox: só neste teste, um ID de mentira, para o estudo mostrar o desenho
for _, name in ICONS_WITHOUT_ID do AssetIds[name] = "estudo://" .. name end
local TextService = game:GetService("TextService")
local UIKit = require(Client.UIKit)
local view = Vector2.new(1280, 720)
UIKit.viewport = function() return view end
-- o "toque": a função que cada botão recebeu
local press = setmetatable({}, { __mode = "k" })
local realButton = UIKit.button
UIKit.button = function(props, text, fn)
	local b, t = realButton(props, text, fn)
	press[b] = fn
	return b, t
end
local kit = {}
do -- o kit: o botão já nasce vestido, sem esperar imagem nenhuma; as imagens que chegam depois (o balão de fala) não mudam o que já estava na tela
	local Skin = require(Client.Skin)
	local early = UIKit.button({ Size = UDim2.fromOffset(200, 60), BackgroundColor3 = UIKit.Colors.Buy, Parent = Instance.new("ScreenGui", playerGui) }, "Oi", function() end)
	local rim = early:FindFirstChildOfClass("UIStroke")
	local fill, foot = early:FindFirstChild("SkinFill"), early:FindFirstChild("SkinFoot")
	kit.dressed = fill ~= nil and foot ~= nil and early.BackgroundTransparency == 1 and rim.Transparency == 0
	Skin.Enable()
	-- toda camada do vestido que aparecer na tela ou no mundo daqui em diante: quanto ela passa do objeto dela (o disco do marco já ganhou uma de 666 px)
	kit.giants, kit.widest, kit.seen = {}, 0, 0
	local function measure(label)
		if (label:IsA("ImageLabel") or label:IsA("Frame")) and string.sub(label.Name, 1, 4) == "Skin" then
			local grow = math.max(label.Size.X.Offset, label.Size.Y.Offset)
			kit.seen += 1
			kit.widest = math.max(kit.widest, if label.Name == "SkinLight" then 0 else grow)
			if grow > 60 then table.insert(kit.giants, label.Parent:GetFullName() .. " " .. math.floor(grow)) end
		end
	end
	playerGui.DescendantAdded:Connect(measure)
	Workspace.DescendantAdded:Connect(measure)
	early.BackgroundColor3, rim.Color = UIKit.Colors.Red, UIKit.Colors.Gold
	task.wait(0.1)
	kit.follows = fill.UIGradient.Color.Keypoints[1].Value == (Skin.Pair(UIKit.Colors.Red)) and rim.Color == UIKit.Colors.Gold
	UIKit.fade(early, 0.4)
	kit.fades = math.abs(fill.BackgroundTransparency - 0.4) < 0.01 and early.BackgroundTransparency == 1
	early.Parent:Destroy()
end
local PanelKit = require(Client.PanelKit)
local toasts = {}
PanelKit.Init(playerGui, function(text) table.insert(toasts, text) end)
local JunkShop = require(Client.JunkShop)
local Card = require(Client.DeliveryCard)
local M = Config.UI.Motion

local map = Instance.new("Folder")
map.Name, map.Parent = "Map", Workspace
local shopModel = Instance.new("Model")
shopModel.Name, shopModel.Parent = "JunkShop", map
local counter = Instance.new("Part")
counter.Anchored, counter.CFrame, counter.Parent = true, CFrame.new(0, 5, -4), shopModel
local point = Instance.new("Attachment")
point.Name, point.Parent = "PromptPoint", counter
-- o lugar publicado já tem Map e Plots: saem da frente (só nesta sessão de teste)
for _, name in { "Map", "Plots" } do
	local old = Workspace:FindFirstChild(name)
	if old and old ~= map then old.Parent = nil end
end
local plots = Instance.new("Folder")
plots.Name, plots.Parent = "Plots", Workspace
local plot = Instance.new("Folder")
plot.Name, plot.Parent = "Plot1", plots
local bounds = Instance.new("Part")
bounds.Name, bounds.Anchored, bounds.Size, bounds.CFrame, bounds.Parent = "Bounds", true, Vector3.new(60, 40, 60), CFrame.new(0, 5, 0), plot

local function snapshot(over)
	local s = { Wallet = 8000, Vault = 1250, VaultCap = 20000, Income = 32, House = 2, Fence = 1, Farm = 3, Treadmill = { Tier = 1, Level = 4, Bar = 10 }, Stamina = 2,
		Pistons = { Ferro = 1 }, Decoders = { Comum = 3, Raro = 1 }, Parts = 14, Blueprints = {}, Weapons = { Soco = 1, Chinelo = 2, TacoMadeira = 1 },
		Escape = { Smoke = 2, Banana = 0, Skate = false }, Security = 3, ProtectedUntil = 0, ShieldLeft = 0, Cooldowns = {}, Tutorial = 6, PlotIndex = 1 }
	for k, v in over or {} do s[k] = v end
	return s
end

---------------------------------------------------------------------
-- a árvore da tela em JSON (o estudo de composição é desenhado fora daqui)
---------------------------------------------------------------------
local images = {}
for name, id in AssetIds do images[id] = name end
local dolls = setmetatable({}, { __mode = "k" }) -- ViewportFrame do Doll -> o que o boneco está fazendo
local function hex(c) return c:ToHex() end
local function u2(v) return { v.X.Scale, v.X.Offset, v.Y.Scale, v.Y.Offset } end
local function measure(o)
	local words, lines = {}, {}
	local function width(text) return TextService:GetTextSize(text, 100, o.Font, Vector2.new(1e5, 1e5)).X end
	local said = o.ContentText -- sem as marcas do RichText
	for word in string.gmatch(said, "%S+") do table.insert(words, { word, width(word) }) end
	return { whole = width(said), space = width("a a") - width("aa"), words = words }
end
-- a volta do servidor tem limite de tamanho: números com três casas, e o que está no valor de sempre não vai (quem desenha supõe o mesmo)
local USUAL = { bgT = 1, rot = 0, z = 1, order = 0, visible = true, clip = false, square = false, button = false, imageT = 0, wrap = false, fit = "Stretch" }
local function round(v)
	if type(v) == "number" then return math.floor(v * 1000 + 0.5) / 1000 end
	if type(v) == "table" then
		local small = {}
		for k, x in v do
			if USUAL[k] ~= x and not (k == "bg" and v.bgT == 1) and not (k == "children" and #x == 0) and not (k == "anchor" and x[1] == 0 and x[2] == 0) then small[k] = round(x) end
		end
		return small
	end
	return v
end
local function answer_(all) -- a resposta: as fotos passam do que o Open Cloud devolve (4 MB), então ela vai compactada
	local text = HttpService:JSONEncode(all)
	local packed, small = pcall(function()
		local Encoding = game:GetService("EncodingService")
		return buffer.tostring(Encoding:Base64Encode(Encoding:CompressBuffer(buffer.fromstring(text), Enum.CompressionAlgorithm.Zstd)))
	end)
	return if packed then "zstd:" .. small else text
end
local function dump(o)
	local n = { class = o.ClassName, name = o.Name, children = {} }
	if o:IsA("GuiObject") then
		n.pos, n.size, n.anchor = u2(o.Position), u2(o.Size), { o.AnchorPoint.X, o.AnchorPoint.Y }
		n.square = o.SizeConstraint == Enum.SizeConstraint.RelativeYY
		n.bg, n.bgT, n.rot, n.z, n.visible, n.order, n.clip = hex(o.BackgroundColor3), o.BackgroundTransparency, o.Rotation, o.ZIndex, o.Visible, o.LayoutOrder, o.ClipsDescendants
		n.button = press[o] ~= nil
		if o:IsA("TextLabel") or o:IsA("TextButton") or o:IsA("TextBox") then
			n.text, n.color, n.font, n.scaled, n.textSize = o.ContentText, hex(o.TextColor3), o.Font.Name, o.TextScaled, o.TextSize
			n.ax, n.ay, n.wrap = o.TextXAlignment.Name, o.TextYAlignment.Name, o.TextWrapped or o.TextScaled
			if o.Text ~= "" then n.m = measure(o) end
			if o.RichText and o.Text ~= o.ContentText then n.rich = o.Text end
			if o:IsA("TextBox") and o.Text == "" then n.hint = o.PlaceholderText end
		elseif o:IsA("ImageLabel") then
			n.image, n.imageT, n.imageC, n.fit = images[o.Image], o.ImageTransparency, hex(o.ImageColor3), o.ScaleType.Name
			if o.ScaleType == Enum.ScaleType.Slice then
				local c = o.SliceCenter
				n.slice = { c.Min.X, c.Min.Y, c.Max.X, c.Max.Y, o.SliceScale }
			elseif o.ImageRectSize.X > 0 then
				n.rect = { o.ImageRectOffset.X, o.ImageRectOffset.Y, o.ImageRectSize.X, o.ImageRectSize.Y }
			elseif o.ScaleType == Enum.ScaleType.Tile then
				n.tile = u2(o.TileSize)
			end
		elseif o:IsA("ScrollingFrame") then
			n.scroll = { o.CanvasPosition.X, o.CanvasPosition.Y }
		elseif dolls[o] then
			n.doll = dolls[o]
		elseif o:IsA("ViewportFrame") and o.CurrentCamera then
			-- o quadro se ajusta ao tamanho dele: a distância da câmera é refeita no desenho com a mesma conta (JunkShop.show3D)
			local model = o:FindFirstChildOfClass("Model")
			n.scene = { fov = o.CurrentCamera.FieldOfView, cam = { o.CurrentCamera.CFrame:GetComponents() }, weapon = model and model.Name, parts = {}, ambient = hex(o.Ambient) }
			for _, d in if model then model:GetDescendants() else {} do
				if d:IsA("BasePart") and d.Transparency < 1 then
					table.insert(n.scene.parts, { name = d.Name, mesh = d:IsA("MeshPart"), size = { d.Size.X, d.Size.Y, d.Size.Z }, cf = { d.CFrame:GetComponents() }, color = hex(d.Color) })
				end
			end
		end
	elseif o:IsA("UICorner") then n.r = { o.CornerRadius.Scale, o.CornerRadius.Offset }
	elseif o:IsA("UIStroke") then n.color, n.w, n.mode, n.on = hex(o.Color), o.Thickness, o.ApplyStrokeMode.Name, o.Enabled and o.Transparency < 1
	elseif o:IsA("UIScale") then n.scale = o.Scale
	elseif o:IsA("UIPadding") then n.padding = { o.PaddingLeft.Offset, o.PaddingTop.Offset, o.PaddingRight.Offset, o.PaddingBottom.Offset }
		if o.PaddingTop.Scale ~= 0 then n.level = o.PaddingTop.Scale end
	elseif o:IsA("UITextSizeConstraint") then n.max, n.min = o.MaxTextSize, o.MinTextSize
	elseif o:IsA("UIGradient") then
		n.rot, n.colors, n.alphas = o.Rotation, {}, {}
		if o.Offset ~= Vector2.zero then n.off = { o.Offset.X, o.Offset.Y } end
		for _, k in o.Color.Keypoints do table.insert(n.colors, { k.Time, hex(k.Value) }) end
		for _, k in o.Transparency.Keypoints do table.insert(n.alphas, { k.Time, k.Value }) end
	elseif o:IsA("UIAspectRatioConstraint") then n.ratio = o.AspectRatio
	elseif o:IsA("UIListLayout") then
		n.pad, n.dir, n.halign, n.valign = o.Padding.Offset, o.FillDirection.Name, o.HorizontalAlignment.Name, o.VerticalAlignment.Name
	end
	for _, c in o:GetChildren() do
		if c:IsA("GuiObject") or (c:IsA("UIComponent") and not (c:IsA("UIStroke") and (not c.Enabled or c.Transparency >= 1))) then table.insert(n.children, dump(c)) end
	end
	return n
end

local panels = playerGui.AvenidaPanels
out.shots = {}
local function shot(name) _G.Tela.At = "a foto " .. name out.shots[name] = { w = view.X, h = view.Y, lang = Locale.Language(), tree = round(dump(panels)) } end
local function find(name) return panels:FindFirstChild(name, true) end
local function tap(name) press[find(name)]() end
local function settle() task.wait(M.CloseTime + 0.12) end
"""

BODY = r"""
-- a corrida tem hora para acabar: se alguma espera nunca voltar, o resultado diz onde ela parou
local ok, err, finished = false, nil, false
_G.Tela.At = "o começo"
task.spawn(function() ok, err = pcall(function()
	Locale.Set("pt")
	JunkShop.Start()
	-- 1) a porta de aço, na primeira abertura
	_G.Tela.At = "a parte 1"
	JunkShop.Update(snapshot())
	_G.Tela.ProximityPromptService.PromptTriggered:Fire({ GetAttribute = function() return "PROMPT_JUNKSHOP" end, Parent = point }, player)
	r.opened = find("JunkShopScrim") ~= nil
	r.door = find("Steel") ~= nil and find("Skip") ~= nil
	task.wait(0.3)
	shot("porta")
	task.wait(Config.UI.Panel.Shop.DoorFirst)
	r.doorGone = find("Steel") == nil and find("Skip") == nil
	r.first = find("Title").Parent and find("Card").Title.Text
	r.rows = 0
	for _, c in find("Items"):GetChildren() do if c:IsA("TextButton") then r.rows += 1 end end
	r.viewports = 0
	for _, d in panels:GetDescendants() do if d:IsA("ViewportFrame") and d.Name ~= "Photo" then r.viewports += 1 end end -- (Photo: a foto parada das armas que ainda não têm desenho)
	r.spin = step:Count()
	-- o 3D é o modelo do Blender
	local mesh = find("Weapon") and find("Weapon"):FindFirstChildWhichIsA("MeshPart", true)
	r.mesh = mesh ~= nil
	task.wait(0.45)

	-- 2) o que falta, em números, e nada de chamar o servidor sem poder
	_G.Tela.At = "a parte 2"
	r.need = find("Primary"):FindFirstChildOfClass("TextLabel").Text
	r.needNote = find("Card").Left.Text
	tap("Primary")
	r.noCall = #calls == 0 and #toasts == 1
	-- 3) comprar: dez toques seguidos, uma compra
	_G.Tela.At = "a parte 3"
	JunkShop.Update(snapshot({ Wallet = 60000, Blueprints = { PeDeCabra = true } }))
	r.canBuy = { find("Primary"):FindFirstChildOfClass("TextLabel").Text, find("Card").Left.Text, find("Primary"):GetAttribute("State") }
	answer = function() task.wait(0.25) return true end
	for _ = 1, 10 do task.spawn(tap, "Primary") end
	r.busy = find("Primary"):FindFirstChildOfClass("TextLabel").Text
	task.wait(0.3)
	r.stamp = find("Stamp").Visible and find("Stamp").Text
	tap("Primary")
	r.once = #calls
	r.call = calls[1]
	JunkShop.Update(snapshot({ Wallet = 35000, Blueprints = { PeDeCabra = true }, Weapons = { Soco = 1, Chinelo = 2, TacoMadeira = 1, PeDeCabra = 1 } }))
	r.midCount = find("WalletChip").Value.Text
	task.wait(0.55)
	r.wallet = find("WalletChip").Value.Text
	r.star = find("Card").Left.Text
	r.owned = { find("PeDeCabra").Tag.Text.Text, find("PeDeCabra").Ore.Visible, find("PeDeCabra").Ready.Visible, find("Ladder").Visible }
	shot("comprou")
	-- o servidor recusa: o botão volta e nada de carimbo
	task.wait(M.BuyQuiet)
	answer = function() return false, "TOO_FAST" end
	find("Stamp").Visible = false
	JunkShop.Update(snapshot({ Wallet = 9e6, Parts = 900, Blueprints = { PeDeCabra = true } }))
	tap("Primary")
	r.refused = #calls == 2 and find("Stamp").Visible == false and find("Primary"):GetAttribute("Busy") == nil and find("Primary").Active == true
	-- 4) abas
	_G.Tela.At = "a parte 4"
	tap("Tab2") task.wait(0.4)
	r.piston = find("Card").Title.Text
	r.spinIcon = step:Count()
	tap("Tab3") tap("Epico") task.wait(0.05)
	r.decoder = find("Primary"):FindFirstChildOfClass("TextLabel").Text
	-- 4b) a aba da fuga: três linhas, quantos ele tem, e a compra
	_G.Tela.At = "a parte 4b"
	tap("Tab4") task.wait(0.1)
	r.escapeRows = 0
	for _, c in find("Items"):GetChildren() do if c:IsA("TextButton") then r.escapeRows += 1 end end
	r.escapeTab = find("Tab4"):FindFirstChild("Icon") ~= nil
	tap("Banana") task.wait(M.BuyQuiet)
	r.escapeName = find("Card").Title.Text
	r.escapeBuy = find("Primary"):FindFirstChildOfClass("TextLabel").Text
	answer = function() return true end
	tap("Primary")
	r.escapeCall = table.concat(calls[#calls], " ")
	-- 5) longe do balcão fecha; dez vezes abrir e fechar não deixa nada para trás
	_G.Tela.At = "a parte 5"
	root.CFrame = CFrame.new(500, 5, 0)
	task.wait(Config.UI.Panel.CheckEvery + 0.1)
	settle()
	r.far = find("JunkShopScrim") == nil
	root.CFrame = CFrame.new(0, 5, 0)
	for _ = 1, 10 do
		JunkShop.Open(snapshot())
		task.wait()
		JunkShop.Close()
	end
	JunkShop.Open(snapshot()) JunkShop.Open(snapshot())
	r.oneShell = 0
	for _, c in panels:GetChildren() do if c.Name == "JunkShopScrim" and c.Interactable then r.oneShell += 1 end end
	JunkShop.Close()
	settle()
	r.left = #panels:GetChildren()
	r.leftSpin = step:Count()
	r.leftBind = next(binds) == nil

	-- 6) menos movimento: sem porta, sem giro, sem molas
	_G.Tela.At = "a parte 6"
	player:SetAttribute("LessMotion", true)
	JunkShop.Open(snapshot())
	r.calm = find("Steel") == nil and step:Count() == 0 and find("Card"):FindFirstChildOfClass("UIScale") == nil
	JunkShop.Close()
	r.calmClose = #panels:GetChildren() == 0

	-- 7) as fotos: tudo parado (menos movimento) em cada tela
	_G.Tela.At = "a parte 7"
	local rich = snapshot({ Wallet = 18400, Parts = 14 })
	local S, hidden = Config.UI.Panel.Shop, {}
	for _, s in { { "pc", 1920, 1080, "pt" }, { "tablet", 1375, 1032, "pt" }, { "celular", 750, 381, "pt" }, { "celular_en", 750, 381, "en" }, { "empe", 390, 844, "pt" } } do
		view = Vector2.new(s[2], s[3])
		Locale.Set(s[4])
		JunkShop.Open(rich)
		tap("TacoAluminio")
		shot(s[1] .. "_armas")
		tap("Estilingue")
		shot(s[1] .. "_estilingue")
		-- as sete cabem na parede, sem rolar e sem passar por cima da coluna da escolhida
		local list = find("Items")
		for _, c in list:GetChildren() do
			if c.Position.X.Offset + c.Size.X.Offset > list.Size.X.Offset + 1 or c.Position.Y.Offset + c.Size.Y.Offset > list.Size.Y.Offset + 1 then table.insert(hidden, s[1] .. " " .. c.Name) end
		end
		if s[1] == "pc" then
			for _, id in WEAPONS do tap(id) shot("pc_" .. id) end
			tap("Soco") shot("pc_Soco")
		end
		if s[1] ~= "tablet" then
			tap("Tab2") tap("Aco") shot(s[1] .. "_pistoes")
			if s[1] == "empe" then r.narrowRow = find("Aco").Size.X.Offset end
			tap("Tab3") tap("Raro") shot(s[1] .. "_decod")
			tap("Tab4") tap("Smoke") shot(s[1] .. "_fuga_loja")
		end
		JunkShop.Close()
		require(Client.SettingsPanel).Open()
		shot(s[1] .. "_ajustes")
		PanelKit.CloseCurrent()
	end
	r.hidden = table.concat(hidden, " ")
	Locale.Set("pt")
	view = Vector2.new(1280, 720)
	require(Client.BasePanel).Open(rich)
	r.base = find("BasePanelScrim") ~= nil and find("Upgrade") ~= nil
	do -- um botão só sobe a base inteira: o que a janela tem de dizer sai do Config.Farm e do LevelBook, que mudam de preço
		local F, Levels = require(Shared.Formulas), require(Shared.LevelRules)
		local up, cost = Levels.Next(rich.Farm)
		r.baseCard = { find("Now").Plate.Level.Text, find("Next").Plate.Level.Text, find("News3").Text.Text, find("Price").Text, find("Upgrade"):GetAttribute("State") }
		r.baseWant = {
			Locale.T("BASE_LEVEL", { n = rich.Farm }), Locale.T("BASE_LEVEL_ORE", { n = up, ore = Locale.T("ORE_" .. Levels.Ore(up :: number).Id) }), "+" .. PanelKit.Money(F.FarmIncome(up :: number)) .. "/s", PanelKit.Money(cost :: number),
			if rich.Wallet >= (cost :: number) then "green" else "gray",
		}
	end
	r.baseVault = math.floor(find("Track").Room.Fill.Size.X.Scale * 1000 + 0.5)
	do -- a compra passa pelo mesmo caminho das outras; no último nível não há o que comprar; sem dinheiro, o botão diz quanto falta
		settle(Config.UI.Motion.BuyQuiet + 0.1)
		local before = #calls
		press[find("Upgrade")]()
		r.baseBuy = calls[before + 1] and tostring(calls[before + 1][1])
		require(Client.BasePanel).Update(snapshot({ Wallet = 10, Farm = require(Shared.LevelBook).Open }))
		r.baseTop = { find("Top").Visible, find("Upgrade").Visible, find("Next").Visible }
		require(Client.BasePanel).Update(rich)
	end
	shot("base")
	PanelKit.CloseCurrent()
	view = Vector2.new(750, 381)
	require(Client.BasePanel).Open(rich)
	shot("celular_base")
	PanelKit.CloseCurrent()
	view = Vector2.new(390, 844)
	require(Client.BasePanel).Open(rich)
	r.baseTall = { find("Shelf").Position.Y.Offset == find("Guards").Position.Y.Offset, find("Stairs").Position.Y.Offset > find("Hero").Size.Y.Offset }
	shot("empe_base")
	PanelKit.CloseCurrent()
	do -- a esteira fica do lado de fora do muro: perto dela a Base também abre; na praça lá longe, não, e quem vai embora vê fechar
		settle()
		local built, tread, belt = Instance.new("Model"), Instance.new("Model"), Instance.new("Part")
		built.Name, tread.Name, belt.Name = "Built", "Treadmill", "Belt"
		belt.Anchored, belt.Size, belt.CFrame = true, Vector3.new(9.2, 0.8, 4.8), CFrame.new(17, 1.1, 53) * CFrame.Angles(0, math.rad(80), 0)
		belt.Parent, tread.Parent, built.Parent = tread, built, plot
		local open = function() return find("BasePanelScrim") ~= nil end
		local home = root.CFrame
		local far = CFrame.new(17, 4.5, 53 + Config.PlotLook.Treadmill.Near.Radius + 3) -- na praça, longe dela
		root.CFrame = far
		local told = #toasts
		require(Client.BasePanel).Open(rich)
		r.stageFar = { open(), #toasts - told, toasts[#toasts] == Locale.T("GO_HOME") }
		root.CFrame = CFrame.new(17, 4.5, 53) -- correndo na lona
		require(Client.BasePanel).Open(rich)
		task.wait(Config.UI.Panel.CheckEvery * 2 + 0.1)
		r.stage = { open(), #toasts - told }
		root.CFrame = far
		task.wait(Config.UI.Panel.CheckEvery * 2 + M.CloseTime + 0.2)
		r.stageLeft = not open()
		root.CFrame = home
		built:Destroy()
	end
	for _, s in { { "opiniao", 1280, 720, "pt" }, { "celular_opiniao", 750, 381, "pt" }, { "empe_en_opiniao", 390, 844, "en" } } do
		view = Vector2.new(s[2], s[3])
		Locale.Set(s[4])
		require(Client.FeedbackPanel).Open()
		local faces, says = {}, {}
		if s[1] == "opiniao" then shot("opiniao_antes") end
		for i = 1, 5 do
			press[find("Star" .. i)]()
			table.insert(faces, images[find("Face").Image] or "?") table.insert(says, find("Hint").Text)
			if s[1] == "opiniao" and (i == 1 or i == 3) then shot("opiniao_" .. i) end
		end
		r.faces, r.says = r.faces or table.concat(faces, " "), r.says or says
		shot(s[1])
		PanelKit.CloseCurrent()
	end
	Locale.Set("pt")
	view = Vector2.new(1280, 720)

	-- 8) o interruptor "Menos movimento"
	_G.Tela.At = "a parte 8"
	require(Client.SettingsPanel).Open()
	local rows = {}
	for _, d in panels:GetDescendants() do if d:IsA("TextButton") and press[d] and d.Name ~= "CloseButton" and d.Name ~= "Feedback" then table.insert(rows, d) end end
	r.switches = #rows
	local asked = 0
	require(Client.SettingsPanel).OnFeedback = function() asked += 1 end
	press[find("Feedback")]()
	r.askFeedback = asked
	press[rows[#rows]]()
	r.switched = player:GetAttribute("LessMotion") == false and player:GetAttribute("LessMotionManual") == true
	PanelKit.CloseCurrent()
	settle()

	-- 9) o cartão da entrega
	_G.Tela.At = "a parte 9"
	local gui = Instance.new("ScreenGui")
	gui.Name, gui.Parent = "Avisos", playerGui
	local column = UIKit.create("Frame", { Name = "Toasts", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 150), Size = UDim2.fromOffset(440, 200), BackgroundTransparency = 1, Parent = gui },
		{ UIKit.create("UIListLayout", { Padding = UDim.new(0, 6), HorizontalAlignment = Enum.HorizontalAlignment.Center, SortOrder = Enum.SortOrder.LayoutOrder }) })
	local function cards() local n = 0 for _, c in column:GetChildren() do if c.Name == "Delivery" then n += 1 end end return n end
	local full = { amount = 12500, item = "TachoOuro", rarity = "Lendario", drops = { Decoders = { Comum = 1, Epico = 1 }, Pistons = { Ferro = 1 }, Parts = 3, Blueprints = { PeDeCabra = true } } }
	local money = function(n) return PanelKit.Full(n) end
	local D = Config.UI.Delivery
	task.spawn(Card.Show, column, 1, full, money)
	r.cardWaits = cards() == 0
	task.wait(D.Settle + 0.1)
	r.card = cards() == 1
	local card = column:FindFirstChild("Delivery")
	r.cardStart = card.Amount.Text
	r.prizeHidden = card.Prize1.Visible == false
	task.wait(D.Count + D.Step * 5 + 0.25)
	r.cardAmount, r.cardItem = card.Amount.Text, card.Tag.Item.Text
	r.prizes = {}
	for i = 1, 5 do table.insert(r.prizes, card["Prize" .. i].Visible and card["Prize" .. i].Text.Text .. " " .. card["Prize" .. i].Count.Text or "?") end
	-- outra entrega enquanto o cartão está na tela: troca, não empilha
	task.spawn(Card.Show, column, 2, { amount = 900, drops = {} }, money)
	task.wait(D.Settle + D.Count + 0.2)
	r.replaced = cards() == 1 and column.Delivery ~= card and column.Delivery.Amount.Text
	-- primeira entrega: espera a câmera
	task.spawn(Card.Show, column, 3, { amount = 50, drops = {} }, money)
	Card.HoldForOrbit()
	local cinema = Instance.new("Folder")
	cinema.Name, cinema.Parent = "AvenidaCinema", playerGui
	task.wait(D.OrbitGrace + 0.3)
	r.cinema = cards() == 0
	cinema:Destroy()
	task.wait(0.15)
	r.afterCinema = cards() == 1
	task.wait(D.Life + M.CloseTime + 0.15)
	r.gone = cards() == 0
	r.junk = pcall(Card.Show, column, 4, { amount = "x", drops = "y" }, money) and cards() == 1
	-- fotos do cartão, parado
	player:SetAttribute("LessMotion", true)
	for _, s in { { "pc_entrega", full, "pt" }, { "pc_entrega_malote", { amount = 1250, drops = { Decoders = { Comum = 1 }, Parts = 2, Blueprints = { Estilingue = true } } }, "pt" }, { "pc_entrega_simples", { amount = 320 }, "pt" }, { "en_entrega", full, "en" }, { "celular_entrega", full, "pt", 750, 381 },
		{ "pc_entrega_ouro", { amount = 75, item = "Coxinha", rarity = "Comum", shine = "Ouro", drops = {} }, "pt" }, { "celular_entrega_arco", { amount = 7200, item = "BoiaFlamingo", rarity = "Epico", shine = "ArcoIris", drops = {} }, "pt", 750, 381 },
		{ "en_entrega_arco", { amount = 7200, item = "BoiaFlamingo", rarity = "Epico", shine = "ArcoIris", drops = {} }, "en" } } do
		Locale.Set(s[3])
		view = Vector2.new(s[4] or 1280, s[5] or 720)
		local old = column:FindFirstChildOfClass("UIScale")
		if old then old:Destroy() end
		UIKit.autoScale(column)
		column.Position = UDim2.new(0.5, 0, 0, if s[4] then 118 else 150)
		Card.Show(column, 5, s[2], money)
		out.shots[s[1]] = { w = view.X, h = view.Y, lang = s[3], tree = round(dump(column)) }
	end

	-- 10) a rota: o cartão, as setas no chão e o marco
	_G.Tela.At = "a parte 10"
	player:SetAttribute("LessMotion", false)
	player:SetAttribute("LessMotionManual", true)
	Locale.Set("pt")
	view = Vector2.new(1280, 720)
	local Route, Phone, Hud = require(Client.RouteGuide), require(Client.PhonePanel), require(Client.Hud)
	local HeistBook = require(Shared.HeistBook)
	local shops = Workspace.Shops
	shops:SetAttribute("RoundEndsAt", Workspace:GetServerTimeNow() + 193)
	for _, h in HeistBook.List() do
		if not h.Big then shops[h.Id]:SetAttribute("Stock", 2) shops[h.Id]:SetAttribute("Closed", false) end
	end
	local anchors = Instance.new("Folder")
	anchors.Name, anchors.Parent = "Anchors", plot
	local spawn = Instance.new("Part")
	spawn.Name, spawn.Anchored, spawn.CFrame, spawn.Parent = "Spawn", true, CFrame.new(-160, 1, 0), anchors
	root.CFrame = CFrame.lookAt(Vector3.new(100, 4, 10), Vector3.new(200, 4, 10))
	if Workspace.CurrentCamera then Workspace.CurrentCamera.CFrame = root.CFrame end
	local heights, carried = {}, {}
	Route.OnCarry = function(b) table.insert(carried, b) end
	Route.Start(function(show, h) table.insert(heights, if show then h else 0) end)
	local screen = playerGui.AvenidaRoute
	local frame = screen.Route
	local function arrows()
		local n, fx = 0, Workspace:FindFirstChild("AvenidaRouteFX")
		for _, p in if fx then fx:GetChildren() else {} do if p:IsA("BasePart") and p.Transparency < 1 then n += 1 end end
		return n
	end
	local function pin() local fx = Workspace:FindFirstChild("AvenidaRouteFX") return fx and fx:FindFirstChild("Pin") end
	-- o cabeçalho tira o museu do lugar: aqui basta o pedestal dele, onde a rota chega
	local big, museum, pedestal = Instance.new("Folder"), Instance.new("Model"), Instance.new("Part")
	big.Name, museum.Name, pedestal.Name = "BigHeists", "MuseuSol", "Register"
	local sun = HeistBook.Find("MuseuSol").At
	pedestal.Anchored, pedestal.CFrame = true, CFrame.new(sun.X, 3, sun.Z)
	pedestal.Parent, museum.Parent, big.Parent = museum, big, Workspace
	-- as lojinhas: a pasta que o mapa novo traz, só com o caixa de cada uma
	local little = Workspace:FindFirstChild("SmallShops") or Instance.new("Folder")
	little:ClearAllChildren()
	little.Name, little.Parent = "SmallShops", Workspace
	for _, h in HeistBook.All() do
		if h.Small then
			local m, reg = Instance.new("Model"), Instance.new("Part")
			m.Name, reg.Name, reg.Anchored, reg.CFrame = h.Id, "Register", true, CFrame.new(h.At.X, 4, h.At.Z)
			m:SetAttribute("Stock", 2) m:SetAttribute("Closed", false)
			reg.Parent, m.Parent = m, little
		end
	end
	local fast = { Tier = 1, Level = 80, Bar = 0 } -- treinou: corre o que qualquer zona pede (Shared/SpeedGate); quem não treinou é conferido à parte, no celular
	local novice = { Tutorial = 5, Weapons = { Soco = 1, Chinelo = 1 }, Parts = 0, Treadmill = fast }
	Route.Update(snapshot(novice)) Phone.Update(snapshot(novice))
	Route.Mark("Posto")
	task.wait(0.2)
	r.routeTutorial = frame.Visible == false and arrows() == 0
	Route.Mark(nil)
	novice.Tutorial = 6
	Route.Update(snapshot(novice))
	task.wait(0.4)
	r.routeNext = Route.Marked()
	r.routeCard = frame.Visible and frame.Title.Text
	r.routeMeters = tonumber((string.gsub(frame.Meters.Text, " m", "")))
	r.routeArrows, r.routePin = arrows(), pin() ~= nil and pin().Enabled and pin().Adornee.Parent.Parent.Name
	local face = pin() and pin():FindFirstChild("Face")
	r.pinDisc = face ~= nil and face.BackgroundTransparency == 0 and face:FindFirstChildOfClass("UIStroke").Transparency == 0 and not face:FindFirstChild("SkinFill")
	r.routeNeedle = frame.Dish.Dial.Rotation
	-- as setas ficam na rua: nenhuma dentro de um prédio
	r.routeInside = 0
	for _, p in Workspace.AvenidaRouteFX:GetChildren() do
		if p:IsA("BasePart") and p.Transparency < 1 and math.abs(p.Position.Z) > Config.Route.Inside then r.routeInside += 1 end
	end
	player:SetAttribute("RouteOff", true) task.wait(0.15)
	r.routeOff = arrows() == 0 and pin().Enabled
	player:SetAttribute("RouteOff", nil)
	body:SetAttribute("Carrying", 1500) task.wait(0.2)
	r.carry = frame.Title.Text .. " / " .. frame.Caption.Text
	r.carryNoX = frame.Clear.Visible == false and carried[1] == true
	r.carryPin = pin().Adornee and pin().Adornee.Parent.Name
	player:SetAttribute("Chased", true) task.wait(0.15)
	r.chased = frame.Caption.Text
	player:SetAttribute("Chased", false)
	body:SetAttribute("Carrying", 0) task.wait(0.2)
	r.carryBack = Route.Marked() == "Quiosque" and frame.Title.Text == "QUIOSQUE" and carried[2] == false
	local door = shops.Quiosque.Register.Position
	root.CFrame = CFrame.new(door.X, 4, door.Z + 8) task.wait(0.25)
	r.arrived = frame.Title.Text
	task.wait(Config.Route.ArrivedHold + 0.2)
	r.arrivedGone = frame.Visible == false and Route.Marked() == nil and arrows() == 0
	r.heights = heights[#heights] == 0 and heights[1] == Config.Route.Card.H + Config.Route.Card.Gap

	-- 11) o celular
	_G.Tela.At = "a parte 11"
	root.CFrame = CFrame.lookAt(Vector3.new(100, 4, 10), Vector3.new(200, 4, 10))
	local taco = snapshot({ Weapons = { Soco = 1, Chinelo = 1, TacoMadeira = 1 }, Treadmill = fast })
	Route.Update(taco) Phone.Update(taco)
	Phone.Toggle() task.wait(0.5)
	local tiles = find("Tiles")
	r.tiles, r.heists = 0, #require(Shared.HeistBook).All()
	for _, c in tiles:GetChildren() do if c:IsA("TextButton") then r.tiles += 1 end end
	r.pick = {}
	for _, c in tiles:GetChildren() do
		if c:IsA("TextButton") and c.Tag.Visible then table.insert(r.pick, c.Name) end
	end
	-- o mapa no alto: tocar numa zona mostra os golpes dela. Cada um mora numa zona só e cabe inteiro na página, sem rolar
	r.zones = { counts = {}, twice = {}, out = {}, opened = tiles.Posto.Visible and not tiles.Base.Visible }
	local seen, page = {}, tiles.Parent.Size
	for zone = 0, Config.Map.ActiveZones do
		press[tiles.Map["Zone" .. zone]]() task.wait(0.4)
		local count = 0
		for _, c in tiles:GetChildren() do
			if c:IsA("TextButton") and c.Visible then
				count += 1
				if seen[c.Name] then table.insert(r.zones.twice, c.Name) end
				seen[c.Name] = true
				local x, y = c.Position.X.Offset, c.Position.Y.Offset
				if x < -1 or x + c.Size.X.Offset > page.X.Offset + 1 or y < tiles.Map.Size.Y.Offset or y + c.Size.Y.Offset > page.Y.Offset + 1 then table.insert(r.zones.out, c.Name) end
			end
		end
		table.insert(r.zones.counts, count)
	end
	press[tiles.Map.Zone1]() task.wait(0.4)
	r.have = { tiles.Posto.Shot.Weapon.Visible, tiles.Joalheria.Shot.Weapon.Visible, tiles.Joalheria.Shot.Weapon.Icon.Visible }
	local function act(name) return tiles[name].Act.Text.Text end
	r.act = act("Posto")
	shops.Eletronicos:SetAttribute("Stock", 0) shops.Eletronicos:SetAttribute("Closed", true)
	task.wait(Config.UI.Phone.Tick + 0.1)
	r.actClosed = act("Eletronicos")
	local before = #toasts
	press[tiles.Eletronicos]()
	r.closedTap = #toasts == before + 1 and Route.Marked() == nil and find("Tiles") ~= nil and toasts[#toasts]
	press[tiles.Posto]()
	r.tapMarks = Route.Marked()
	r.flies = playerGui:FindFirstChild("AvenidaRouteFly") ~= nil
	settle() task.wait(Config.Route.Fly)
	r.phoneClosed = panels:FindFirstChild("PhoneScrim") == nil and playerGui:FindFirstChild("AvenidaRouteFly") == nil
	Phone.Toggle() task.wait(0.4)
	tiles = find("Tiles")
	r.actStop = act("Posto") == Locale.T("PHONE_CANCEL") and tiles.Posto.Tag.Visible and tiles.Posto.Tag.TagText.Text -- a etiqueta diz que ela é a da vez; o botão agora para
	press[tiles.Posto]()
	r.tapStops = Route.Marked() == nil and act("Posto")
	Phone.Toggle()
	for _ = 1, 10 do Phone.Toggle() Phone.Toggle() end
	settle()
	r.phoneLeft = #panels:GetChildren()
	-- quem não treinou: a zona que ela ainda não corre para roubar diz quanto pede, e o toque ensina em vez de traçar; a primeira continua aberta
	do
		local Gate, calm = require(Shared.SpeedGate), snapshot({ Weapons = taco.Weapons, Treadmill = { Tier = 1, Level = 0, Bar = 0 } })
		Phone.Update(calm)
		Phone.Toggle() task.wait(0.4)
		tiles = find("Tiles")
		local said = #toasts
		r.slow = { act("Posto"), act("Pastelaria") == Locale.T("PHONE_GO") }
		press[tiles.Posto]()
		r.slow[3] = #toasts == said + 1 and toasts[#toasts] == Locale.T("ROB_SLOW", { now = Gate.Kmh(calm), need = Gate.Need("Posto") }) and Route.Marked() == nil and find("Tiles") ~= nil
		Phone.Toggle() settle()
		Phone.Update(taco)
	end
	-- uma lojinha: a rota chega no caixa dela, e sem estoque ela avisa e não traça
	Phone.Toggle() task.wait(0.3)
	press[find("Tiles").Brinquedos]()
	settle() task.wait(Config.Route.Fly)
	r.smallRoute = Route.Marked() == "Brinquedos" and pin() ~= nil and pin().Adornee ~= nil and pin().Adornee.Parent:IsDescendantOf(little) and frame.Title.Text
	r.smallInside = 0
	for _, p in Workspace.AvenidaRouteFX:GetChildren() do
		if p:IsA("BasePart") and p.Transparency < 1 and math.abs(p.Position.Z) > Config.Route.Inside
			and math.abs(p.Position.X - little.Brinquedos.Register.Position.X) > Config.SmallShop.DoorReach then r.smallInside += 1 end
	end
	Route.Mark(nil)
	little.Brinquedos:SetAttribute("Stock", 0) little.Brinquedos:SetAttribute("Closed", true)
	Phone.Toggle() task.wait(0.3)
	tiles = find("Tiles")
	r.smallClosed = act("Brinquedos")
	r.bigOpen = act("Posto")
	Phone.Toggle()
	little.Brinquedos:SetAttribute("Stock", 1) little.Brinquedos:SetAttribute("Closed", false)
	settle()
	-- preso no tutorial: explica em vez de traçar
	Route.Update(snapshot({ Tutorial = 2 }))
	Phone.Toggle() press[find("Tiles").Posto]()
	r.phoneTutorial = Route.Marked() == nil and toasts[#toasts]
	PanelKit.CloseCurrent()
	settle()

	-- as fotos, paradas
	player:SetAttribute("LessMotion", true)
	local hudGui = Instance.new("ScreenGui")
	hudGui.Name, hudGui.Parent = "AvenidaHud", playerGui
	local input = _G.Tela.UserInputService
	local function device(w, h, pc) -- a tela e as mãos da vez: só o computador não tem toque
		view = Vector2.new(w, h)
		input.TouchEnabled, input.KeyboardEnabled = not pc, pc == true
	end
	-- onde cada coisa cai na tela (todas moram direto nela): esquerda, cima, direita, baixo
	local function spot(o)
		local scale = o:FindFirstChildOfClass("UIScale")
		local k = if scale then scale.Scale else 1
		local w, h = o.Size.X.Offset * k, o.Size.Y.Offset * k
		local x, y = o.Position.X.Scale * view.X + o.Position.X.Offset - o.AnchorPoint.X * w, o.Position.Y.Scale * view.Y + o.Position.Y.Offset - o.AnchorPoint.Y * h
		return { math.floor(x), math.floor(y), math.ceil(x + w), math.ceil(y + h) }
	end
	device(1280, 720, true)
	for k, v in { MaxStamina = 100, Stamina = 100, BaseWalkSpeed = 31.2 } do body:SetAttribute(k, v) end
	player.CharacterAdded = signal()
	Hud.Mount(hudGui)
	Hud.Update(rich)
	r.hud = 0
	for _, c in hudGui.Left:GetChildren() do if c:IsA("TextButton") and c:FindFirstChild("Icon") then r.hud += 1 end end
	-- o canto de cima à direita: a loja grande da zona e a lojinha; no tutorial só a grande. O tempo, só quando alguma não está cheia
	player:SetAttribute("Tutorial", 6)
	task.wait(0.35)
	local clock = playerGui.AvenidaClock
	local stock = clock.Stock
	r.chip = { big = images[stock.Big.Icon.Image], small = stock.Small.Visible and images[stock.Small.Icon.Image], dots = stock.Big.Dots:GetAttribute("Left"), time = stock.Timer.Visible and stock.Timer.Text,
		inset = clock.ScreenInsets == Enum.ScreenInsets.TopbarSafeInsets, middle = hudGui:FindFirstChild("Stock") ~= nil }
	-- em cada tela: a folga até a beirada, onde começa, onde acaba e a largura (a faixa dos botões do Roblox tem UI.TOP_INSET de altura)
	r.chipFits = {}
	for _, v in { { "celular", 750, 381 }, { "iphone", 832, 440 }, { "empe", 390, 844 }, { "tablet", 1180, 820 }, { "pc", 1280, 720 }, { "tv", 1920, 1080 } } do
		device(v[2], v[3], v[1] == "pc" or v[1] == "tv")
		Hud.Place()
		local size = stock:FindFirstChildOfClass("UIScale").Scale
		r.chipFits[v[1]] = { -stock.Position.X.Offset, stock.Position.Y.Offset, stock.Position.Y.Offset + stock.Size.Y.Offset * size, stock.Size.X.Offset * size, UIKit.TOP_INSET }
	end
	device(1280, 720, true)
	Hud.Place()
	player:SetAttribute("Tutorial", 2)
	task.wait(0.35)
	r.chip.lesson = stock.Small.Visible == false and stock.Big.Visible
	player:SetAttribute("Tutorial", 6)
	-- um recado por vez: o carro-forte chegando toma o lugar das lojas, e as devolve
	Hud.Truck = function() return 45 end
	task.wait(0.35)
	r.chip.event = stock.Caption.Visible and stock.Timer.Text == "0:45" and not stock.Big.Visible and not stock.Small.Visible
	Hud.Truck = nil
	task.wait(0.35)
	r.chip.back = stock.Big.Visible and not stock.Caption.Visible
	-- as lojas cheias: o tempo não interessa
	local was = { shops.Posto:GetAttribute("Stock"), little.Brinquedos:GetAttribute("Stock") }
	shops.Posto:SetAttribute("Stock", 3) little.Brinquedos:SetAttribute("Stock", 2)
	task.wait(0.35)
	r.chip.full = stock.Big.Visible and not stock.Timer.Visible
	shops.Posto:SetAttribute("Stock", was[1]) little.Brinquedos:SetAttribute("Stock", was[2])
	local opened = {}
	for _, name in { "OnMenu", "OnStore" } do Hud[name] = function() table.insert(opened, name) end end
	for _, name in { "Menu", "Store" } do press[hudGui.Left[name]]() end
	r.hudPress = table.concat(opened, " ")
	-- o que tinha botão na tela mora no MENU: cada ladrilho abre a tela dele, com a janela já fora da frente. Sem a tela (aqui, a garagem), sem ladrilho
	local Menu = require(Client.MenuPanel)
	local TILES = { "Base", "Heists", "Gifts", "Missions", "Album", "Gang", "Friends", "Card", "Dance", "Settings" }
	local went = {}
	for _, name in TILES do Hud.On[name] = function() table.insert(went, name .. (if Menu.IsOpen() then "!" else "")) end end
	require(Client.NextPrize).Start({ Open = function() end, Close = Menu.Close })
	Menu.Start() Menu.Update(rich)
	r.menu = { icons = 0 }
	for _, v in { { "pc", 1280, 720 }, { "celular", 750, 381 } } do
		device(v[2], v[3], v[1] == "pc")
		Hud.Place()
		press[hudGui.Left.Menu]() task.wait(0.5)
		local window = find("Menu").Body
		if v[1] == "pc" then
			for _, name in TILES do if window[name]:FindFirstChild("Icon", true) then r.menu.icons += 1 end end
			r.menu.garage = window:FindFirstChild("Garage") ~= nil
			-- a mochila: os três decodificadores com o número, mesmo zero
			r.menu.bag = {}
			for _, id in { "Comum", "Raro", "Epico" } do
				local pocket = window:FindFirstChild(id, true)
				for _, d in if pocket then pocket:GetDescendants() else {} do if d:IsA("TextLabel") and string.match(d.Text, "^[xX]%d") then table.insert(r.menu.bag, d.Text) end end
			end
		end
		shot(v[1] .. "_menu")
		press[hudGui.Left.Menu]() settle()
		r.menu[v[1]] = not Menu.IsOpen() and panels:FindFirstChild("Menu", true) == nil -- o mesmo botão fecha
	end
	device(1280, 720, true)
	Hud.Place()
	for _, name in TILES do
		press[hudGui.Left.Menu]() task.wait(0.12)
		press[find("Menu").Body[name]]() settle()
	end
	r.menu.went = table.concat(went, " ")
	r.menu.left = #panels:GetChildren()
	-- a ficha das peças: escondida, menos um instante quando elas mudam (os decodificadores moram na bolsinha do cinto)
	local function tokens() return if hudGui.Right.Visible then hudGui.Right.Count.Text else "-" end
	r.tokens = { tokens() }
	Hud.Update(snapshot({ Wallet = 84200, Parts = 17, Decoders = { Comum = 3, Raro = 1 } }))
	table.insert(r.tokens, tokens())
	Hud.Update(rich)
	-- o fôlego: só quando gasta; cheio de novo, some
	r.breath = { hudGui.Stamina.Visible }
	body:SetAttribute("Stamina", 40)
	table.insert(r.breath, hudGui.Stamina.Visible)
	body:SetAttribute("Stamina", 100)
	task.wait(Config.UI.Hud.BreathStay + 0.2)
	table.insert(r.breath, hudGui.Stamina.Visible)

	-- a barra das armas: some com só o punho; com arma, um quadradinho por arma, o punho na frente
	local Arms = require(Client.WeaponBar)
	local hands = Instance.new("Humanoid")
	hands.Parent = body
	Arms.Start(hudGui)
	require(Client.AttackInput).Start(hudGui)
	task.wait(0.1)
	local rack = hudGui.WeaponBar
	r.arms = { robloxBar = _G.Tela.RobloxBar == false, alone = rack.Visible == false }
	local function arm(id, ammo)
		local tool = Instance.new("Tool")
		tool.Name = id
		tool:SetAttribute("WeaponId", id)
		if ammo then tool:SetAttribute("Ammo", ammo) end
		tool.Parent = bag
		return tool
	end
	local bat = arm("TacoMadeira")
	arm("Chinelo") arm("PeDeCabra") arm("Estilingue") arm("TacoAluminio")
	local gun = arm("Pistola", 6)
	arm("LancaRede") arm("EscopetaEspuma") arm("BazucaGrana")
	task.wait(0.2)
	local function row_() -- os quadradinhos, da esquerda para a direita
		local t = {}
		for _, c in rack:GetChildren() do if c:IsA("TextButton") then table.insert(t, c) end end
		table.sort(t, function(a, b) return a.Position.X.Offset < b.Position.X.Offset end)
		for i, c in t do t[i] = c.Name end
		return table.concat(t, " ")
	end
	r.arms.row, r.arms.shown = row_(), rack.Visible
	bat.Parent = body
	task.wait(0.35)
	r.arms.hand = rack.TacoMadeira.Tile.Lit.Visible and not rack.Soco.Tile.Lit.Visible and rack.TacoMadeira.Tile.Position.Y.Offset < 0 and hudGui.WeaponName.Visible and hudGui.WeaponName.Text
	r.arms.ammo = rack.Pistola.Tile.Ammo.Text
	Arms.Struck("TacoMadeira")
	task.wait(0.06)
	local shade = rack.TacoMadeira.Tile.Shade.UIGradient
	r.arms.shade = shade.Offset.Y < 0.45
	task.wait(Config.Weapons.TacoMadeira.Cooldown + 0.1)
	r.arms.ready = math.abs(shade.Offset.Y - 0.5) < 0.01
	gun:SetAttribute("Ammo", 0)
	task.wait(0.1)
	r.arms.reload = rack.Pistola.Tile.Reload.UIGradient.Offset.Y < 0.5
	gun:SetAttribute("Ammo", 6)
	-- a bolsinha no fim do cinto (o que era a ficha dos decodificadores): só os que ele tem, do melhor para o comum, sempre à vista, sem precisar de porta
	local function pouch_()
		local t = {}
		for _, id in { "Epico", "Raro", "Comum" } do
			local count = hudGui.Pouch.Visible and hudGui.Pouch:FindFirstChild(id .. "Count")
			if count and hudGui.Pouch:FindFirstChild(id) then table.insert(t, id .. " " .. count.Text) end
		end
		return if #t > 0 then table.concat(t, ", ") else "-"
	end
	r.pouch = { pouch_() }
	for _, own in { { Comum = 3, Raro = 1 }, { Comum = 2, Raro = 1 }, {}, { Comum = 3, Raro = 1 } } do
		Arms.Update(snapshot({ Decoders = own })) task.wait(0.1)
		table.insert(r.pouch, pouch_())
	end
	for _, case in { { body, "Carrying", 900 }, { body, "Hidden", true }, { player, "HandsBusy", true } } do -- com o malote ela fica: é na porta trancada que se precisa dela
		case[1]:SetAttribute(case[2], case[3]) task.wait(0.06)
		table.insert(r.pouch, pouch_())
		case[1]:SetAttribute(case[2], nil) task.wait(0.06)
	end
	-- some com o malote, no esconderijo e quando alguém precisa do lugar; e o dinheiro desce para o lugar dela
	r.arms.hides = {}
	for _, case in { { body, "Carrying", 900 }, { body, "Hidden", true }, { player, "HandsBusy", true } } do
		case[1]:SetAttribute(case[2], case[3])
		task.wait(0.06)
		local gone = not rack.Visible
		case[1]:SetAttribute(case[2], nil)
		task.wait(0.06)
		table.insert(r.arms.hides, gone and rack.Visible)
	end

	-- nada em cima de nada, em toda tela, com as armas, o fôlego e as fichas à mostra
	Route.Update(taco)
	local function face(x) -- olha pela avenida: +1 para os golpes, -1 de volta para a base
		root.CFrame = CFrame.lookAt(Vector3.new(100, 4, 10), Vector3.new(100 + 100 * x, 4, 10))
		if Workspace.CurrentCamera then Workspace.CurrentCamera.CFrame = root.CFrame end
	end
	local owned = rich -- o que ele tem na foto (a bolsinha)
	local function relayout() -- a tela mudou de tamanho: no jogo quem avisa é o AbsoluteSize do ScreenGui
		for _, o in { hudGui.Left, hudGui.Stats, hudGui.Stamina, hudGui.Right, rack } do UIKit.autoScale(o) end
		rack:Destroy() hudGui.WeaponName:Destroy() hudGui.Pouch:Destroy()
		local attack = hudGui:FindFirstChild("AttackButton")
		if attack then attack:Destroy() end
		Hud.Dock("Weapons", nil)
		Arms = nil
		local old = Client.WeaponBar
		local fresh = old:Clone()
		old.Parent, fresh.Parent = nil, Client
		local input_ = Client.AttackInput
		local again = input_:Clone()
		input_.Parent, again.Parent = nil, Client
		require(fresh).Start(hudGui)
		require(fresh).Update(owned)
		require(again).Start(hudGui)
		task.wait(0.12)
		rack = hudGui.WeaponBar
		Hud.Place()
	end
	local lesson: ScreenGui? = nil -- a pílula do tutorial, na foto que tem ela
	local function game_(name) -- o HUD e o cartão da rota juntos, como no jogo
		_G.Tela.At = "a foto " .. name
		device(view.X, view.Y, string.match(name, "^pc") ~= nil or string.match(name, "^tv") ~= nil)
		relayout()
		Route.SetTop(Hud.CenterTop())
		task.wait(0.35)
		r.spots = r.spots or {}
		local at = { w = view.X, h = view.Y }
		for _, o in { hudGui.Left, hudGui.Stats, hudGui.Stamina, hudGui.Right, rack, hudGui.Pouch, hudGui:FindFirstChild("AttackButton") or false, hudGui:FindFirstChild("EscapeBar") or false } :: { any } do
			if o and o.Visible then at[o.Name] = spot(o) end
		end
		r.spots[name] = at
		local tree = round(dump(hudGui))
		for _, extra in { screen, clock, lesson } do for _, c in round(dump(extra)).children do table.insert(tree.children, c) end end
		out.shots[name] = { w = view.X, h = view.Y, lang = Locale.Language(), tree = tree }
	end
	for _, s in { { "pc", 1280, 720, "pt" }, { "celular", 750, 381, "pt" }, { "celular_en", 750, 381, "en" }, { "empe", 390, 844, "pt" }, { "tablet", 1375, 1032, "pt" } } do
		device(s[2], s[3], s[1] == "pc")
		Locale.Set(s[4])
		Route.Mark("Posto") task.wait(0.15)
		Phone.Toggle()
		shot(s[1] .. "_golpes")
		Phone.Toggle()
		if s[1] ~= "celular_en" then
			game_(s[1] .. "_rota")
		end
		if s[1] ~= "celular_en" and s[1] ~= "tablet" then
			face(-1)
			body:SetAttribute("Stamina", 62)
			body:SetAttribute("Carrying", 1500) Hud.SetStockHidden(true) task.wait(0.1)
			player:SetAttribute("Chased", true)
			game_(s[1] .. "_fuga")
			player:SetAttribute("Chased", false)
			game_(s[1] .. "_malote")
			body:SetAttribute("Carrying", 0) Hud.SetStockHidden(false) face(1) task.wait(0.1)
			body:SetAttribute("Stamina", 100)
		end
	end
	-- o último minuto do carro-forte, em cada tela: o nome e o tempo inteiros, na mesma linha do canto (o desenho dele vem com o arquivo enviado)
	r.truck = {}
	for _, s in { { "iphone", 832, 440, "pt" }, { "iphone_en", 832, 440, "en" }, { "empe", 390, 844, "pt" }, { "tablet", 1375, 1032, "pt" }, { "pc", 1280, 720, "pt" } } do
		device(s[2], s[3], s[1] == "pc")
		Locale.Set(s[4])
		if s[1] == "iphone" then game_("iphone_rua") end
		Hud.Truck = function() return 48 end
		task.wait(0.35)
		if s[1] ~= "tablet" and s[1] ~= "iphone_en" then game_(s[1] .. "_forte") else Hud.Place() end
		local line = 0
		for _, part in { stock.Event, stock.Caption, stock.Timer } do if part.Visible then line += part.Size.X.Offset + Config.UI.Stock.Gap end end
		r.truck[s[1]] = { stock.Caption.Text, stock.Timer.Text, stock.Caption.Size.X.Offset - measure(stock.Caption).whole / 100 * Config.UI.Stock.TextH, line * stock:FindFirstChildOfClass("UIScale").Scale }
		Hud.Truck = nil
		task.wait(0.35)
		r.truck[s[1]][5] = stock.Caption.Visible
	end
	Locale.Set("pt")
	r.stockHidden = clock.Stock.Visible == true
	Route.Mark(nil)
	-- o primeiro roubo no celular: a pílula do tutorial no meio, o estoque no canto e o marco (no mundo) do tamanho de um botão
	device(832, 440) -- um celular grande deitado, já sem o recorte da câmera
	player:SetAttribute("Tutorial", 3)
	local Lesson = require(Client.TutorialUI)
	Lesson.Start(function() end)
	Lesson.SetTop(Hud.CenterTop())
	Route.Update(snapshot({ Tutorial = 3, Weapons = { Soco = 1 }, Parts = 0 }))
	Hud.Update(snapshot({ Tutorial = 3, Wallet = 0, Income = 2, Weapons = { Soco = 1 }, Parts = 0, Decoders = {} }))
	Lesson.Update(snapshot({ Tutorial = 3, Weapons = { Soco = 1 }, Parts = 0 }))
	lesson = playerGui.AvenidaTutorial
	local pack = bag:GetChildren() -- quem está começando só tem o punho
	bat.Parent = nil
	for _, tool in pack do tool.Parent = nil end
	owned = snapshot({ Decoders = {} })
	body:SetAttribute("Carrying", 60) -- no passo 3 o malote está nas costas: é ele que manda para casa (StartRules.Guide)
	game_("iphone_roubo")
	r.lessonPill = lesson.Pill.Visible and lesson.Pill:FindFirstChild("Text", true).Text
	body:SetAttribute("Carrying", 0)
	-- o começo de quem é novo (Config.Start): o número dourado com a palavra TURBO do lado, e a pílula das notas sozinha no meio
	r.start = { spots = {}, pills = {} }
	do
		local new = snapshot({ Tutorial = 3, Wallet = 0, Income = 2, Weapons = { Soco = 1 }, Parts = 0, Decoders = {} })
		local speed = hudGui.Stats.Speed
		local value, tag = speed.Value, speed.Turbo
		r.start.before = { tag.Visible, value.TextColor3 == UIKit.Colors.Gold }
		player:SetAttribute("Tutorial", 3) -- as notas aparecem na volta para casa, com o malote nas costas
		body:SetAttribute("Carrying", 60)
		body:SetAttribute("BaseWalkSpeed", Config.Start.Speed)
		player:SetAttribute("Turbo", true)
		Lesson.Notes = function() return true end
		r.start.fits = {}
		for _, s in { { "iphone_comeco", 832, 440, "pt" }, { "celular_comeco", 750, 381, "pt" }, { "celular_comeco_en", 750, 381, "en" }, { "empe_comeco", 390, 844, "pt" }, { "pc_comeco", 1280, 720, "pt" } } do
			device(s[2], s[3], s[1] == "pc_comeco")
			Locale.Set(s[4])
			UIKit.autoScale(lesson.Pill)
			Hud.Place()
			Lesson.SetTop(Hud.CenterTop())
			Route.Update(new) Hud.Update(new) Lesson.Update(new)
			task.wait(0.8) -- a base é procurada de tempos em tempos; achou, a pílula fala das notas
			game_(s[1])
			r.start.pills[s[1]] = lesson.Pill.Visible and lesson.Pill:FindFirstChild("Text", true).Text
			r.start.spots[s[1]] = { pill = spot(lesson.Pill), left = spot(hudGui.Left), clock = spot(stock), stats = spot(hudGui.Stats) }
			-- a largura das letras no maior tamanho que cabe na linha: o número acaba antes da palavra, e a palavra cabe no lugar dela
			table.insert(r.start.fits, { measure(value).whole / 100 * value.Size.Y.Offset, value.Size.X.Offset, measure(tag).whole / 100 * tag.Size.Y.Offset, tag.Size.X.Offset, tag.Position.X.Offset - value.Position.X.Offset })
		end
		Locale.Set("pt")
		r.start.on = { value.Text, tag.Visible, value.TextColor3 == UIKit.Colors.Gold, tag.Text }
		player:SetAttribute("Turbo", nil)
		body:SetAttribute("BaseWalkSpeed", Config.Treadmill.Base)
		task.wait(0.8) -- o número corre até o novo
		r.start.off = { value.Text, tag.Visible, value.TextColor3 == UIKit.Colors.Gold }
		body:SetAttribute("BaseWalkSpeed", 31.2)
		Lesson.Notes = nil
		body:SetAttribute("Carrying", 0)
	end
	lesson:Destroy()
	lesson = nil
	player:SetAttribute("Tutorial", 6)
	for _, tool in pack do tool.Parent = bag end
	bat.Parent = body
	owned = rich
	Hud.Update(rich)
	Route.Update(taco)

	-- 12) os botões da fuga
	_G.Tela.At = "a parte 12"
	local Bar = require(Client.EscapeBar)
	device(750, 381)
	Bar.Start(hudGui)
	local bar, leave = hudGui.EscapeBar, hudGui.EscapeLeave
	local keys = _G.Tela.UserInputService.InputBegan
	local function key(code) keys:Fire({ KeyCode = code, UserInputType = Enum.UserInputType.Keyboard }, false) end
	Bar.Update(snapshot({ Escape = { Smoke = 0, Banana = 0, Skate = false } }))
	r.barEmpty = bar.Visible == false
	Bar.Update(snapshot({ Escape = { Smoke = 2, Banana = 0, Skate = true } }))
	r.barOwned = bar.Visible and bar.Smoke.Visible and bar.Skate.Visible and bar.Banana.Visible == false
	r.barCount = bar.Smoke.Count.Text
	press[bar.Smoke]() key(Enum.KeyCode.B) key(Enum.KeyCode.G) key(Enum.KeyCode.DPadRight)
	r.barCalls = table.concat(escapes, " ")
	Bar.Update(snapshot({ Escape = { Smoke = 0, Banana = 3, Skate = true } }))
	r.barZero = bar.Smoke.Visible and bar.Smoke.Count.Text == "x0" and bar.Smoke.Icon.ImageColor3 == UIKit.Colors.Gray
	escapeAnswer = function() return false, "BANANA_LIMIT" end
	local told = #toasts
	press[bar.Banana]()
	r.barRefused = #toasts == told + 1 and toasts[#toasts]
	escapeAnswer = function() return true end
	Bar.Update(snapshot({ Escape = { Smoke = 3, Banana = 2, Skate = true } }))
	for _, s in { { "celular", 750, 381 }, { "celular_en", 750, 381 }, { "empe", 390, 844 }, { "tablet", 1375, 1032 }, { "pc", 1280, 720 } } do
		local pc = s[1] == "pc"
		device(s[2], s[3], pc)
		Locale.Set(if s[1] == "celular_en" then "en" else "pt")
		bar:Destroy() leave:Destroy()
		Bar.Start(hudGui)
		Bar.Update(snapshot({ Escape = { Smoke = 3, Banana = 2, Skate = true } }))
		bar, leave = hudGui.EscapeBar, hudGui.EscapeLeave
		game_(s[1] .. "_barra")
		if s[1] == "celular" or pc then
			attributes:SetAttribute("HidePlace", "Hideout_1") body:SetAttribute("Hidden", true) task.wait(0.4)
			if not pc then r.leaveShown = leave.Visible and not bar.Visible and leave:FindFirstChildOfClass("TextLabel").Text end
			game_(s[1] .. "_escondido")
			press[leave]()
			attributes:SetAttribute("HidePlace", nil) body:SetAttribute("Hidden", nil) task.wait(0.1)
			if not pc then r.leaveGone = not leave.Visible and bar.Visible and escapes[#escapes] end
		end
	end
	Locale.Set("pt")
	-- o letreiro do golpe, no PC e no celular
	for _, s in { { "assalto", 1280, 720 }, { "celular_assalto", 750, 381 } } do
		view = Vector2.new(s[2], s[3])
		local big = Instance.new("ScreenGui", playerGui)
		local tag = require(Client.LootTag).New(big, { Word = Locale.T("HEIST_TITLE"), Shop = "Pastelaria", Title = Locale.T("SHOP_Pastelaria"), Money = 60 })
		task.wait(0.9)
		out.shots[s[1]] = { w = view.X, h = view.Y, lang = "pt", tree = round(dump(big)) }
		local arm = tag.Frame.Arm
		r.tagSays = { arm.Word.Text, arm.Title.Text, arm.Money.Text, math.abs(arm.Rotation) < 0.1, arm.Word.TextFits and arm.Title.TextFits and arm.Money.TextFits }
		tag.Fade(0.1) task.wait(0.25)
		r.burst = arm.Tag.ImageTransparency > 0.95 and arm.Money.TextTransparency > 0.95 and tag.Frame.Bag.ImageTransparency > 0.95 and tag.Frame.AbsoluteSize.X < 0.45 * view.X
		big:Destroy()
		-- o desafio do Museu, com o mesmo kit
		local hall = Instance.new("ScreenGui", playerGui)
		local desk = require(Client.MuseumScreen).Build(hall, function() end)
		for i, key in { 2, 4, 1 } do desk.SetStep(i, 4, key) end
		task.wait(0.5)
		out.shots[string.gsub(s[1], "assalto", "museu")] = { w = view.X, h = view.Y, lang = "pt", tree = round(dump(hall)) }
		local held = require(Client.Skin).Count()
		r.museumKit = hall.Museum:FindFirstChild("Rim") ~= nil and hall.Museum.Key1:FindFirstChild("SkinFoot") ~= nil
		hall:Destroy()
		task.wait(0.1)
		r.kitLeft, r.kitHeld = require(Client.Skin).Count(), held
	end
end) finished = true end)
local limit = os.clock() + 200
while not finished and os.clock() < limit do task.wait(0.2) end
if not finished then err = "parou em " .. tostring(_G.Tela.At) end
r.seconds = math.floor(os.clock() - limit + 200)
r.err = if ok then false else tostring(err)
r.kit = kit
for _, name in { "AvenidaRouteFX", "AvenidaTutorialFX" } do local fx = Workspace:FindFirstChild(name) if fx then fx:Destroy() end end
playerGui:Destroy() body:Destroy() map:Destroy() plots:Destroy() Client:Destroy()
return answer_(out)
"""

# O Natal (StarterPlayerScripts/Natal), numa corrida à parte: --natal roda só esta
NATAL = r"""
local ok, err = pcall(function()
	Locale.Set("pt")
	local Natal, Rules = require(Client.Natal), require(Shared.NatalScreenRules)
	local Strings = require(Shared.Strings)
	for lang, words in NATAL_TEXT do for k, v in words do if Strings[lang][k] == nil then Strings[lang][k] = v end end end
	local now = function() return Workspace:GetServerTimeNow() end
	Config.Natal = { GiverAt = { 0, 1.3, 8.2 }, Until = now() + 10 * 86400, Weather = { Kind = "Neve", Rate = 45 } } -- os campos que a tela lê, com o fim longe
	-- a câmera do jogador, e quantas vezes o laço olhou para ela
	local eye, looks = { CFrame = CFrame.new(0, 10, 40) }, 0
	_G.Tela.Eye = function() looks += 1 return eye end
	local function look(x) eye.CFrame = CFrame.new(x, 10, 40) end
	-- primeiro sem as imagens e os sons novos: a tela tem de funcionar igual
	local art = { presente = AssetIds.presente, noel = AssetIds.noel }
	AssetIds.presente, AssetIds.noel, AssetIds.som_natal_presente, AssetIds.som_natal_caixinha = nil, nil, nil, nil

	-- a praça: a árvore dentro do chafariz
	local decor = Instance.new("Folder") decor.Name, decor.Parent = "PlazaDecor", map
	local fountain = Instance.new("Model") fountain.Name, fountain.Parent = "PlazaFountain", decor
	local lamps, painted = {}, 0
	local function lamp(parent, group, color)
		local p = Instance.new("Part")
		p.Name, p.Anchored, p.CanCollide, p.Color = `Luz{group}_{color}_Neon`, true, false, Color3.fromHex(color)
		p:GetPropertyChangedSignal("Color"):Connect(function() painted += 1 end)
		table.insert(lamps, { part = p, group = group, hex = string.lower(color) })
		p.Parent = parent
		return p
	end
	local tree = Instance.new("Model") tree.Name = "Model3D"
	for g, color in { "FF3B3B", "FFC83D", "3DA5FF" } do lamp(tree, g, color) end
	local leaf = Instance.new("Part") leaf.Name, leaf.Anchored, leaf.Color, leaf.Parent = "Folhas_1F7A3A", true, Color3.fromHex("1F7A3A"), tree
	tree.Parent = fountain
	local function bright() -- os grupos com todas as lâmpadas acesas, e se alguma acesa está fora do grupo
		local on, off = {}, {}
		for _, l in lamps do if l.part.Color:ToHex() == l.hex then on[l.group] = true else off[l.group] = true end end
		local list = ""
		for g = 1, 3 do if on[g] and not off[g] then list ..= g elseif on[g] then list ..= "?" end end
		return list
	end
	local function watch(seconds) -- { quais padrões apareceram, quantas pinturas, quantas olhadas }
		local seen, p0, l0 = {}, painted, looks
		local t0 = os.clock()
		while os.clock() - t0 < seconds do seen[bright()] = true task.wait(0.05) end
		local list = {}
		for k in seen do table.insert(list, k) end
		table.sort(list)
		return table.concat(list, " "), painted - p0, looks - l0
	end

	-- 1) sem o evento nada liga
	local gui = Instance.new("ScreenGui") gui.Name, gui.Parent = "AvenidaToasts", playerGui
	local column = UIKit.create("Frame", { Name = "Toasts", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 72), Size = UDim2.fromOffset(440, 200), BackgroundTransparency = 1, Parent = gui },
		{ UIKit.create("UIListLayout", { Padding = UDim.new(0, 6), HorizontalAlignment = Enum.HorizontalAlignment.Center, SortOrder = Enum.SortOrder.LayoutOrder }) })
	local order = 0
	local client = function() return Workspace:FindFirstChild("NatalClient") end
	player:SetAttribute("Tutorial", 2) -- o aviso espera o tutorial (a conferência dele vem depois)
	Workspace:SetAttribute("Natal", nil)
	Natal.SetSnapshot(snapshot({ Natal = { Count = 0, Ready = true } }))
	task.spawn(Natal.Start, { Host = column, Order = function() order += 1 return order end })
	task.wait(0.6)
	r.off = client() == nil and looks == 0 and painted == 0 and bright() == "123"

	-- 2) as luzes
	Workspace:SetAttribute("Natal", true)
	task.wait(0.3)
	r.lampsNear = { watch(2.4) }
	r.leaf = leaf.Color:ToHex() == "1f7a3a"
	-- a cena e os varais chegam depois, peça por peça; uma lâmpada apagada que sai e volta não esquece a cor dela
	local scene = Instance.new("Folder") scene.Name, scene.Parent = "Natal", map
	local wire = Instance.new("Model") wire.Name, wire.Parent = "Varal", scene
	task.wait(0.1)
	for g, color in { "7CFF5B", "FF7AC8", "FFF4D6" } do lamp(wire, g, color) end
	local out1 = lamps[1].part
	while bright() == "1" do task.wait(0.05) end
	out1.Parent = nil task.wait(0.05) out1.Parent = tree
	r.lampsLate = watch(2)
	look(500) task.wait(0.4)
	r.lampsFar = { watch(3) }
	look(0) task.wait(1.2)
	player:SetAttribute("LessMotion", true) task.wait(0.4)
	r.lampsCalm = { watch(1.5) }
	player:SetAttribute("LessMotion", false)

	-- 3) a placa
	local sign = client():FindFirstChild("NatalSign", true)
	local function words() return if sign.Enabled then sign.Plate.Title.Text .. (if sign.Plate.Left.Visible then " / " .. sign.Plate.Left.Text else "") else "" end
	task.wait(0.3)
	local function signAt() return { math.round(sign.Adornee.Position.X * 10) / 10, math.round(sign.Adornee.Position.Z * 10) / 10 } end
	r.signAt = signAt()
	r.signReady = words()
	r.signDrawn = sign.Gift:IsA("Frame") and #sign.Gift:GetChildren() >= 7 and sign.Gift.Visible
	local function swings() local a = sign.Gift.Rotation task.wait(0.25) return math.abs(sign.Gift.Rotation - a) > 1 end
	r.signSwings = swings()
	look(400) task.wait(1.3) r.signFar = not swings()
	look(0) task.wait(1.2)
	player:SetAttribute("LessMotion", true) task.wait(0.3) r.signCalm = not swings() and sign.Gift.Rotation == 0
	player:SetAttribute("LessMotion", false)
	-- o Ladrão Noel chega: a placa vai para cima dele
	local thief = Instance.new("Model") thief.Name = "LadraoNoel" thief:SetAttribute("Model3D", "LadraoNoel")
	thief.Parent = scene
	local foot = Instance.new("Part") foot.Name, foot.Anchored, foot.CFrame, foot.Parent = "Anchor", true, CFrame.new(3, 1.3, 9), thief
	task.wait(0.3)
	r.signMoved = signAt()
	Natal.SetSnapshot(snapshot({ Natal = { Count = 1, Ready = false, NextAt = now() + 5 * 3600 + 12 * 60 + 30 } })) task.wait(0.3)
	r.signWait = words()
	r.signWaitArt = sign.Gift.Visible == false
	Natal.SetSnapshot(snapshot({ Natal = { Count = 1, Ready = false, NextAt = now() + 1.5 } })) task.wait(0.3)
	r.signSoon = words() task.wait(1.6) r.signMidnight = words()
	Natal.SetSnapshot(snapshot({ Natal = { Count = 15, Ready = false } })) task.wait(0.3)
	r.signLast = words()
	Natal.SetSnapshot(snapshot()) task.wait(0.3)
	r.signNone = words()

	-- 4) o aviso: uma vez, e só quando a tela está livre
	local function notices() local n = 0 for _, c in column:GetChildren() do if c.Name == "NatalCall" then n += 1 end end return n end
	Natal.SetSnapshot(snapshot({ Natal = { Count = 0, Ready = true } })) task.wait(0.5)
	r.callTutorial = notices()
	local title = Instance.new("ScreenGui") title.Name, title.Parent = "AvenidaTitle", playerGui
	player:SetAttribute("Tutorial", 6) task.wait(0.5)
	r.callTitle = notices()
	title:Destroy()
	require(Client.SettingsPanel).Open() task.wait(0.5)
	r.callPanel = notices()
	PanelKit.CloseCurrent() settle() task.wait(0.4)
	r.call = notices() == 1 and column.NatalCall:FindFirstChild("Text").Text
	r.callOrder = column:FindFirstChild("NatalCall") and column.NatalCall.LayoutOrder
	task.wait(7.4)
	r.callGone = notices()

	-- 5) a caixinha de música: sem o ID, silêncio; com ele, toca perto, para longe, e obedece ao botão do som de fundo
	local music = function() return client():FindFirstChild("NatalMusic", true) end
	r.musicNone = music() == nil
	AssetIds.som_natal_caixinha = AssetIds.som_bairro
	local F = Config.Ambience.Fade + 0.4
	task.wait(F)
	local box = music()
	local function level() return math.floor(box.Volume * 100 + 0.5) / 100 end
	r.music = { level(), box.Playing, box.Looped, box.RollOffMaxDistance, box.Parent.Position.Magnitude < 20 }
	player:SetAttribute("AmbienceOff", true) task.wait(F) r.musicOff = { level(), box.Playing }
	player:SetAttribute("AmbienceOff", false) task.wait(F) r.musicBack = { level(), box.Playing }
	look(150) task.wait(F + 1) r.musicFar = { level(), box.Playing }
	look(0)

	-- 6) o cartão
	local gift = { number = 1, day = 20810, items = { { kind = "Money", amount = 5760 }, { kind = "Smoke", amount = 1 }, { kind = "Banana", amount = 1 } }, next = { { kind = "Money", amount = 5760 }, { kind = "Decoder", amount = 1, id = "Comum" } } }
	local waits = {}
	for _, w in { "Chased", "Carrying", "Hidden", "Alarm", "Holding", "Museum", "Panel" } do
		if w == "Chased" then player:SetAttribute("Chased", true)
		elseif w == "Carrying" then body:SetAttribute("Carrying", 900)
		elseif w == "Hidden" then body:SetAttribute("Hidden", true)
		elseif w == "Alarm" then _G.Tela.Alarm.On = true
		elseif w == "Holding" then _G.Tela.ProximityPromptService.PromptButtonHoldBegan:Fire(nil, player)
		elseif w == "Museum" then local g = Instance.new("ScreenGui") g.Name, g.Parent = "AvenidaMuseum", playerGui
		else require(Client.SettingsPanel).Open() end
		if w == "Chased" then task.spawn(Natal.Gift, gift) end
		task.wait(0.6)
		if find("NatalGift") then table.insert(waits, w) end
		-- a trava seguinte entra antes de esta sair: o cartão nunca acha um buraco
		local after = ({ Chased = "Carrying", Carrying = "Hidden", Hidden = "Alarm", Alarm = "Holding", Holding = "Museum", Museum = "Panel" })[w]
		if after == "Carrying" then body:SetAttribute("Carrying", 900) elseif after == "Hidden" then body:SetAttribute("Hidden", true) elseif after == "Alarm" then _G.Tela.Alarm.On = true
		elseif after == "Holding" then _G.Tela.ProximityPromptService.PromptButtonHoldBegan:Fire(nil, player)
		elseif after == "Museum" then local g = Instance.new("ScreenGui") g.Name, g.Parent = "AvenidaMuseum", playerGui
		elseif after == "Panel" then require(Client.SettingsPanel).Open() end
		if w == "Chased" then player:SetAttribute("Chased", false)
		elseif w == "Carrying" then body:SetAttribute("Carrying", 0)
		elseif w == "Hidden" then body:SetAttribute("Hidden", nil)
		elseif w == "Alarm" then _G.Tela.Alarm.On = false
		elseif w == "Holding" then _G.Tela.ProximityPromptService.PromptTriggered:Fire(nil, player)
		elseif w == "Museum" then for _, g in playerGui:GetChildren() do if g.Name == "AvenidaMuseum" then g:Destroy() end end
		else PanelKit.CloseCurrent() end
	end
	r.cardWaits = table.concat(waits, " ")
	settle() task.wait(0.35)
	local function stage() return find("Stage") end
	r.cardTitle = find("NatalGift") and find("TitlePlate").Title.Text
	r.boxFirst = stage() ~= nil and stage():FindFirstChild("Gift") ~= nil and find("Primary") == nil and stage():FindFirstChild("Money") == nil
	task.wait(0.3)
	r.boxShakes = stage().Gift.Rotation ~= 0 and stage().Gift.Size.X.Offset > 216
	local late = os.clock() + 2
	while not stage():FindFirstChild("Burst") and os.clock() < late do task.wait() end
	r.burst = stage():FindFirstChild("Burst") ~= nil
	r.confetti = 0
	for _, c in panels:GetChildren() do if c:IsA("Frame") and c.ZIndex == 50 then r.confetti += 1 end end
	task.wait(1.6)
	local function tiles() -- { "Money +$5.760", "Smoke x1 Bomba de fumaça", ... }, da esquerda para a direita
		local list = {}
		for _, c in stage():GetChildren() do if c:FindFirstChild("Amount") then table.insert(list, c) end end
		table.sort(list, function(a, b) return a.Position.X.Offset < b.Position.X.Offset end)
		for i, c in list do list[i] = (if c.Visible then "" else "(escondido) ") .. c.Name .. " " .. c.Amount.Text .. (if c:FindFirstChild("Item") then " " .. c.Item.Text else "") end
		return table.concat(list, " | ")
	end
	r.tiles = tiles()
	local function tomorrow() -- "Amanhã: [Money] $5.760 [Decoder] x1"
		local list, words = find("Tomorrow").Row:GetChildren(), {}
		table.sort(list, function(a, b) return (if a:IsA("GuiObject") then a.Position.X.Offset else 0) < (if b:IsA("GuiObject") then b.Position.X.Offset else 0) end)
		for _, c in list do if c:IsA("ImageLabel") and string.sub(c.Name, 1, 4) ~= "Skin" then table.insert(words, "[" .. c.Name .. "]") elseif c:IsA("TextLabel") then table.insert(words, c.Text) end end
		return table.concat(words, " ")
	end
	r.tomorrow = tomorrow()
	r.thanks = find("Primary"):FindFirstChildOfClass("TextLabel").Text
	r.boxGone = stage():FindFirstChild("Gift") == nil and stage():FindFirstChild("Burst") == nil
	r.bulbs = 0
	for _, c in find("NatalGift").Body.Rail:GetChildren() do if c.Name == "Bulb" then r.bulbs += 1 end end
	tap("Primary") settle()
	r.closed = find("NatalGift") == nil and binds.AvenidaNatalThanks == nil
	-- fechou antes de a caixa abrir: um aviso diz o que veio
	local told = #toasts
	task.spawn(Natal.Gift, gift) task.wait(0.4)
	PanelKit.CloseCurrent() settle() task.wait(1)
	r.early = #toasts == told + 1 and toasts[#toasts]
	-- menos movimento: abre de uma vez; no controle o VALEU! nasce escolhido, e o Enter fecha
	player:SetAttribute("LessMotion", true)
	_G.Tela.UserInputService.PreferredInput = Enum.PreferredInput.Gamepad
	told = #toasts
	Natal.Gift(gift)
	r.calm = stage():FindFirstChild("Gift") == nil and tiles()
	r.focus = _G.Tela.GuiService.SelectedObject == find("Primary")
	_G.Tela.UserInputService.PreferredInput = Enum.PreferredInput.Touch
	binds.AvenidaNatalThanks("x", Enum.UserInputState.Begin)
	r.enter = find("NatalGift") == nil and #toasts == told
	-- avisos tortos não quebram nada
	r.junk = pcall(function()
		Natal.Gift(nil) Natal.Gift("x") Natal.Gift({}) Natal.Gift({ number = "x", items = { 1, { kind = "Xis", amount = 2 }, { kind = "Money", amount = "9" } }, next = "z" })
	end) and find("NatalGift") ~= nil and tiles() == ""
	PanelKit.CloseCurrent() settle()

	-- 6b) a neve: o que cai em cada zona (0 = praça), sem o evento, com ele e com gráficos baixos; um efeito por vez
	local Weather = require(Client.Weather)
	local function falling()
		local list, sky = {}, Workspace:FindFirstChild("WeatherClient")
		for _, e in if sky then sky.WeatherFollower:GetChildren() else {} do if e.Enabled then table.insert(list, e.Name .. " " .. e.Rate) end end
		return if #list > 0 then table.concat(list, "+") else "-"
	end
	local function tour()
		local rows = {}
		for zone = 0, #Config.Zones do
			_G.Tela.Zone = zone
			step:Fire(Config.Lighting.ZoneCheck + 0.1)
			rows[zone + 1] = falling()
		end
		return rows
	end
	Workspace:SetAttribute("Natal", false)
	Weather.Start()
	r.sky = tour()
	Workspace:SetAttribute("Natal", true) task.wait(0.1)
	r.skyNatal = tour()
	player:SetAttribute("LowGfx", true) task.wait(0.1)
	r.skyLow = tour()
	player:SetAttribute("LowGfx", false)
	_G.Tela.Zone = 0 step:Fire(1) -- parado na praça, o evento acaba: a neve para na hora
	Workspace:SetAttribute("Natal", false) task.wait(0.1)
	r.skyOver = falling()
	r.zones = {}
	for i, z in Config.Zones do r.zones[i] = z.Name end
	Workspace:SetAttribute("Natal", true) task.wait(0.4)

	-- 7) o evento acaba com o jogador na praça: tudo sai e as lâmpadas ficam acesas; e volta se o servidor ligar de novo
	Workspace:SetAttribute("Natal", false) task.wait(0.5)
	local l0 = looks
	task.wait(1.2)
	r.over = client() == nil and bright() == "123" and looks == l0
	-- com as imagens: o presente e o Ladrão Noel do kit no lugar dos desenhados
	AssetIds.presente, AssetIds.noel = "estudo://presente", "estudo://noel"
	images["estudo://presente"], images["estudo://noel"] = "presente", "noel"
	Workspace:SetAttribute("Natal", true) task.wait(0.4)
	sign = client() and client():FindFirstChild("NatalSign", true)
	r.again = sign ~= nil and sign.Gift:IsA("ImageLabel")
	order += 1
	r.withArt = Natal.Notice(column, order).Gift:IsA("ImageLabel")
	column.NatalCall:Destroy()
	if not art.presente then AssetIds.presente, AssetIds.noel = nil, nil end -- nas fotos, o que o jogo tem hoje
	Workspace:SetAttribute("Natal", false) task.wait(0.4)
	Workspace:SetAttribute("Natal", true) task.wait(0.4)
	sign = client():FindFirstChild("NatalSign", true)

	-- as fotos, paradas
	local money = { kind = "Money", amount = 5760 }
	local gifts = {
		{ "cartao", gift },
		{ "cartao3", { number = 3, items = { money, { kind = "Parts", amount = 10 } }, next = { money, { kind = "Smoke", amount = 2 } } } },
		{ "cartao5", { number = 5, items = { { kind = "Money", amount = 1254300 }, { kind = "Decoder", amount = 1, id = "Raro" } }, next = { money, { kind = "Smoke", amount = 1 }, { kind = "Banana", amount = 1 } } } },
		{ "cartao_fim", { number = 14, items = { money, { kind = "Smoke", amount = 2 } } } },
	}
	local views = { { "pc", 1280, 720, "pt" }, { "pc_en", 1280, 720, "en" }, { "celular", 750, 381, "pt" }, { "celular_en", 750, 381, "en" }, { "empe", 390, 844, "pt" }, { "empe_en", 390, 844, "en" }, { "tablet", 1375, 1032, "pt" } }
	for _, s in views do
		view = Vector2.new(s[2], s[3])
		Locale.Set(s[4])
		player:SetAttribute("LessMotion", true)
		for _, g in gifts do
			if (g[1] ~= "cartao3" and g[1] ~= "cartao_fim") or s[4] == "pt" and s[1] ~= "tablet" then
				Natal.Gift(g[2])
				shot(s[1] .. "_" .. g[1])
				PanelKit.CloseCurrent()
			end
		end
		-- a caixa fechada, tremendo
		if s[4] == "pt" and s[1] ~= "tablet" then
			player:SetAttribute("LessMotion", false)
			task.spawn(Natal.Gift, gift) task.wait(0.62)
			shot(s[1] .. "_caixa")
			PanelKit.CloseCurrent() settle()
			player:SetAttribute("LessMotion", true)
		end
		-- o aviso, na coluna dos avisos
		local old = column:FindFirstChildOfClass("UIScale")
		if old then old:Destroy() end
		UIKit.autoScale(column)
		order += 1
		local note = Natal.Notice(column, order)
		out.shots[s[1] .. "_aviso"] = { w = view.X, h = view.Y, lang = s[4], tree = round(dump(gui)) }
		note:Destroy()
		-- a placa, do tamanho que ela tem a 14, 40 e 100 studs (campo de visão de 70 graus); em pé, uma linha por estado, sem a do meio
		if s[1] ~= "tablet" then
			player:SetAttribute("LessMotion", false)
			local wall = Instance.new("ScreenGui") wall.Parent = playerGui
			for i, state in { { Ready = true }, { NextAt = now() + 5 * 3600 + 12 * 60 + 30 }, {} } do
				Natal.SetSnapshot(snapshot({ Natal = { Count = 1, Ready = state.Ready == true, NextAt = state.NextAt } }))
				task.wait(0.35)
				local tall = view.Y > view.X
				for j, d in if tall then { 14, 100 } else { 14, 40, 100 } do
					local at = if tall then (if j == 1 then UDim2.fromScale(0.5, i / 4) else UDim2.fromScale((i - 0.5) / 3, 0.93)) else UDim2.fromScale((i - 0.5) / 3, ({ 0.3, 0.68, 0.9 })[j])
					local px = view.Y / (2 * d * math.tan(math.rad(35)))
					local size = sign.Size
					local frame = UIKit.create("Frame", { Name = "Placa", AnchorPoint = Vector2.new(0.5, 0.5), Position = at, BackgroundTransparency = 1, Skin = false,
						Size = UDim2.fromOffset(size.X.Scale * px + size.X.Offset, size.Y.Scale * px + size.Y.Offset), Parent = wall })
					for _, c in sign:GetChildren() do c:Clone().Parent = frame end
				end
			end
			out.shots[s[1] .. "_placa"] = { w = view.X, h = view.Y, lang = s[4], tree = round(dump(wall)) }
			wall:Destroy()
		end
	end
	Workspace:SetAttribute("Natal", nil)
end)
r.err = if ok then false else tostring(err)
playerGui:Destroy() body:Destroy() map:Destroy() plots:Destroy() Client:Destroy()
return answer_(out)
"""


@functools.lru_cache(None)
def art_size(name):
    """Largura e altura do PNG, lidas do cabeçalho dele."""
    for folder in ("kit", "icons"):
        path = os.path.join(os.path.dirname(game_check.SRC), "art", folder, name + ".png")
        if os.path.exists(path):
            with open(path, "rb") as f:
                return struct.unpack(">II", f.read(24)[16:24])
    raise FileNotFoundError(name)


def skin_fit(shots):
    """As peças do kit que apareceram: as desenhadas (canto redondo e contorno de 3 ou mais, como todo botão e cartão) e as imagens cortadas em nove. A borda
    tem de caber no objeto (onde o tamanho dele é em pixels): a peça nunca é mais fina que o contorno, e a soma das bordas da imagem não passa dela."""
    count, tight = 0, []

    def walk(node, name):
        nonlocal count
        for child in node.get("children") or []:
            if child.get("visible") is False:  # escondido (a barra vazia): ninguém vê
                continue
            inside = child.get("children") or []
            edge = max([k["w"] for k in inside if k.get("class") == "UIStroke" and k.get("mode") == "Border"] or [0])
            if edge >= 3 and any(k.get("class") == "UICorner" for k in inside):
                count += 1
                for axis in (0, 2):
                    if child["size"][axis] == 0 and child["size"][axis + 1] < edge:
                        tight.append(f"{name}/{node.get('name')}/{child.get('name')}")
            if child.get("slice"):
                count += 1
                left, top, right, bottom, scale = child["slice"]
                kind = child["image"]
                if kind == "toy_sombra":  # a sombra é um borrão: numa placa baixinha (a pílula, os avisos) o Roblox encolhe os cantos dela e não aparece
                    continue
                w, h = art_size(kind)
                size, mine = node["size"], child["size"]
                for axis, borders in ((0, left + w - right), (2, top + h - bottom)):
                    if size[axis] == 0 and size[axis + 1] * mine[axis] + mine[axis + 1] < borders * scale - 0.5:
                        tight.append(f"{name}/{node.get('name')} {kind}")
            walk(child, name)

    for name, shot in shots.items():
        walk(shot["tree"], name)
    return count, tight


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    r = result["r"]
    get = r.get
    row(not get("err"), f"as telas montam sem erro {get('err') or ''}")
    kit = get("kit") or {}
    row(kit.get("dressed") is True, "o botão nasce vestido no estilo do kit, sem esperar imagem")
    row(kit.get("follows") is True and kit.get("fades") is True, "a cor do fundo e do contorno pinta o vestido, e a transparência também")
    giants = kit.get("giants") or []
    row((kit.get("seen") or 0) > 300 and (kit.get("widest") or 0) <= 60 and not giants, f"nenhuma camada do kit passa do objeto dela ({kit.get('seen')} medidas; a maior passa {kit.get('widest')} px; gigantes: {giants[:4]})")
    row(get("pinDisc") is True, "o marco em cima do alvo continua um disco pequeno, sem moldura de cartão")
    row(get("museumKit") is True, "a tela do Museu usa o mesmo kit")
    row((get("kitLeft") or 999) < (get("kitHeld") or 0) and (get("kitLeft") or 999) < 60, f"tela destruída sai da lista do kit ({get('kitHeld')} para {get('kitLeft')})")
    row(get("burst") is True and get("tagSays") == ["ASSALTO!", "Pastelaria", "$60", True, True], f"o aviso do roubo: pequeno, com o nome e o valor inteiros na etiqueta, e some inteiro ({get('tagSays')})")
    sliced, tight = skin_fit(result.get("shots") or {})
    row(sliced > 300 and not tight, f"as bordas do kit cabem em todos os botões e cartões ({sliced} imagens; apertadas: {tight[:6]})")
    row(get("opened") is True and get("door") is True and get("doorGone") is True, "o balcão abre a loja, a porta de aço cobre e sai sozinha")
    row(get("rows") == 10 and get("first") == "PÉ DE CABRA", f"dez armas na lista; abre na primeira que falta ({get('first')})")
    row(get("viewports") == 1 and get("mesh") is True and get("spin") == 1, "um modelo 3D só, o do Blender, girando")
    row(get("need") == "$25.000" and get("needNote") == "FALTAM $17.000 + PLANTA", f"o botão é o preço e a linha de cima diz quanto falta e que falta a Planta ({get('need')} / {get('needNote')})")
    row(get("noCall") is True, "sem dinheiro não chama o servidor: avisa o motivo")
    row(get("canBuy") == ["$25.000", "COMPRAR", "green"] and get("busy") == "Comprando…", f"dá para comprar; esperando o servidor o botão avisa ({get('canBuy')} / {get('busy')})")
    row(get("once") == 1 and get("call") == ["Weapon", "PeDeCabra"], f"onze toques seguidos, uma compra ({get('once')}, {get('call')})")
    row(get("stamp") == "É SEU!" and get("wallet") == "$35.000" and get("midCount") != "$35.000", f"carimbo, e o dinheiro conta até o novo valor ({get('stamp')}, {get('midCount')} até {get('wallet')})")
    row(get("owned") == ["SEU", True, True, True] and get("star") == "SUBIR PARA PEDRA", f"a arma vira sua na lista, com o disco do minério, e o botão passa a falar do próximo ({get('owned')} / {get('star')})")
    row(get("refused") is True, "compra recusada: sem carimbo, e o botão volta a funcionar")
    row(get("piston") == "PISTÃO FERRO" and get("spinIcon") == 0 and get("decoder") == "SÓ NO ASSALTO", f"abas trocam o conteúdo e param o giro do 3D ({get('piston')}, {get('decoder')})")
    row(get("far") is True, "longe do balcão a loja fecha")
    row(get("oneShell") == 1 and get("left") == 0 and get("leftSpin") == 0 and get("leftBind") is True, f"doze aberturas: uma janela por vez e nada sobra ({get('left')} telas, {get('leftSpin')} giros)")
    row(get("calm") is True and get("calmClose") is True, "menos movimento: sem porta, sem giro, sem molas, e fecha na hora")
    row(get("hidden") == "", f"a arma escolhida aparece na lista, em pé e deitado (escondida em: {get('hidden') or 'nenhum'})")
    row(get("base") is True and get("narrowRow") == 202, f"a Base abre com o topo novo; com o celular em pé os ganchos ficam três por linha em todas as abas ({get('narrowRow')})")
    row(get("baseCard") and get("baseCard") == get("baseWant") and get("baseVault") == 63,
        f"a Base: o nível de hoje, o próximo, quanto a máquina passa a render e o preço (verde só se dá para comprar) ({get('baseCard')}, cofre {get('baseVault')})")
    row(get("baseBuy") == "Level" and get("baseTop") == [True, False, False] and get("baseTall") == [True, True],
        f"um botão compra o nível inteiro; no último que está aberto ele sai; em pé, os botões do lado viram uma fileira ({get('baseBuy')}, {get('baseTop')}, {get('baseTall')})")
    row(get("stageFar") == [False, 1, True] and get("stage") == [True, 1] and get("stageLeft") is True,
        f"a Base abre também perto da esteira, do lado de fora do muro, e fecha para quem vai embora; na praça lá longe ela manda ir à base ({get('stageFar')}, {get('stage')}, {get('stageLeft')})")
    row(get("faces") == "cara_1 cara_2 cara_3 cara_3 cara_4" and len(set(get("says") or [])) == 5, f"na Opinião o ladrãozinho muda de cara e de fala em cada nota ({get('faces')})")
    row(get("switches") == 4 and get("switched") is True and get("askFeedback") == 1, f"Ajustes tem as quatro chaves, a do movimento funciona, e o botão da opinião mora embaixo ({get('switches')}, {get('askFeedback')})")
    row(get("cardWaits") is True and get("card") is True and get("cardStart") != "+$12.500" and get("prizeHidden") is True, f"a entrega vira um cartão e o número começa de baixo ({get('cardStart')})")
    row(get("cardAmount") == "+$12.500" and get("cardItem") == "Tacho de ouro" and get("prizes") == ["Comum x1", "Épico x1", "Ferro x1", "Peças x3", "Pé de Cabra x1"],
        f"o número chega no valor e os cinco prêmios aparecem ({get('cardAmount')}, {get('prizes')})")
    row(get("replaced") == "+$900", f"outra entrega troca o cartão, não empilha ({get('replaced')})")
    row(get("cinema") is True and get("afterCinema") is True, "na primeira entrega o cartão espera a câmera acabar")
    row(get("gone") is True and get("junk") is True, "some sozinho, e aviso torto não quebra")
    row(get("routeTutorial") is True, "no tutorial a rota não aparece (as setas dele mandam)")
    row(get("routeNext") == "Quiosque" and get("routeCard") == "QUIOSQUE", f"acabou o tutorial: a rota já aponta a loja seguinte ({get('routeNext')} / {get('routeCard')})")
    row(100 <= (get("routeMeters") or 0) <= 125 and (get("routeArrows") or 0) >= 16 and get("routePin") == "Quiosque" and get("routeInside") == 0,
        f"cartão com os metros, setas na rua e o marco na loja ({get('routeMeters')} m, {get('routeArrows')} peças, {get('routePin')}, {get('routeInside')} dentro de prédio)")
    row(abs(get("routeNeedle") or 99) < 30, f"olhando para a loja, a agulha aponta para a frente ({get('routeNeedle')} graus)")
    row(get("routeOff") is True, "Setas do caminho desligadas: some o chão, fica o marco")
    row(get("carry") == "LEVE À BASE! / Malote de $1.500" and get("carryNoX") is True and get("carryPin") == "Spawn", f"com o malote, só a base, sem X ({get('carry')}, {get('carryPin')})")
    row(get("chased") == "Polícia atrás de você!" and get("carryBack") is True, f"a polícia avisa no cartão, e sem o malote volta a rota escolhida ({get('chased')})")
    row(get("arrived") == "CHEGOU!" and get("arrivedGone") is True and get("heights") is True, f"perto do caixa: chegou, e o cartão sai sozinho ({get('arrived')})")
    row(get("heists") >= 18 and get("tiles") == get("heists") + 2 and get("pick") == ["Posto"] and get("have") == [False, True, True], f"os Golpes têm um quadro por golpe do jogo e dois atalhos, com uma sugestão, e a arma ideal só aparece onde falta ({get('heists')} golpes, {get('tiles')} quadros, {get('pick')}, {get('have')})")
    zones = get("zones") or {}
    row(len(zones.get("counts") or []) == 7 and sum(zones["counts"]) == get("tiles") and min(zones["counts"]) >= 1 and not zones.get("twice") and not zones.get("out") and zones.get("opened") is True,
        f"o mapa abre na zona da sugestão; cada golpe mora numa zona só e cabe inteiro, sem rolar ({zones})")
    row(get("smallRoute") == "BRINQUEDOS" and get("smallInside") == 0 and re.fullmatch(r"FECHADA \d:\d\d", get("smallClosed") or "") is not None and get("bigOpen") == "TRAÇAR ROTA",
        f"a rota chega no caixa da lojinha pela rua; esgotada, ela fecha e a grande da zona não ({get('smallRoute')}, {get('smallInside')} dentro de prédio, {get('smallClosed')} / {get('bigOpen')})")
    c = get("chip") or {}
    row(c.get("big") == "posto" and c.get("small") == "brinquedos" and c.get("lesson") is True and c.get("dots") == 2 and re.fullmatch(r"\d:\d\d", c.get("time") or "") is not None,
        f"o relógio das lojas mostra o tempo, a loja grande da zona e a lojinha; no tutorial só a grande ({c})")
    row(c.get("event") is True and c.get("back") is True and c.get("full") is True,
        f"o carro-forte toma o lugar das lojas no canto e depois devolve; com as duas cheias, nada de tempo ({c.get('event')}, {c.get('back')}, {c.get('full')})")
    truck = get("truck") or {}
    row(len(truck) == 5 and all(q[0] == ("CASH TRUCK" if n.endswith("_en") else "CARRO-FORTE") and q[1] == "0:48" and q[2] >= 0 and q[3] <= 190 * (1 if n == "empe" else 2.3) and q[4] is False for n, q in truck.items()),
        f"no último minuto o carro-forte aparece inteiro no canto, em toda tela, e depois sai ({truck})")
    fits = get("chipFits") or {}
    row(len(fits) == 6 and c.get("inset") is True and c.get("middle") is False and all(q[0] == 10 and q[1] >= 0 and q[2] <= q[4] + 1 and q[3] <= 190 * (1 if n == "empe" else 2.3) for n, q in fits.items()),
        f"o relógio fica no canto de cima à direita, dentro da faixa dos botões do Roblox, em toda tela ({fits})")
    row("casa" in (get("lessonPill") or ""), f"no primeiro roubo a pílula do tutorial fica sozinha no meio ({get('lessonPill')})")
    st = get("start") or {}
    row(st.get("before") == [False, False] and st.get("on") == ["147", True, True, "TURBO"] and st.get("off") == ["80", False, False],
        f"quem é novo vê a velocidade dourada, em km/h, com a palavra TURBO do lado, só enquanto ela dura ({st.get('before')}, {st.get('on')}, {st.get('off')})")
    words = st.get("fits") or []
    row(len(words) == 5 and all(0 < q[0] <= min(q[1], q[4] - 4) and 0 < q[2] <= q[3] for q in words),
        f"o número acaba antes da palavra e ela cabe no lugar dela, em toda tela ({words})")
    pills = st.get("pills") or {}
    row(len(pills) == 5 and all(t == ("2/3  Follow the cash home!" if n.endswith("_en") else "2/3  Siga as notas até a base!") for n, t in pills.items()),
        f"com as notas no chão a pílula manda seguir as notas ({pills})")
    apart = lambda a, b: a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1]
    spots = st.get("spots") or {}
    row(len(spots) == 5 and all(q["pill"][0] >= 0 and q["pill"][2] <= {"iphone_comeco": 832, "empe_comeco": 390, "pc_comeco": 1280}.get(n, 750)
        and all(apart(q["pill"], q[k]) for k in ("left", "clock", "stats")) for n, q in spots.items()),
        f"a pílula das notas não encosta nos botões, no dinheiro nem no relógio, em toda tela ({spots})")
    row(get("act") == "TRAÇAR ROTA" and re.fullmatch(r"FECHADA \d:\d\d", get("actClosed") or "") is not None and "fechada" in (get("closedTap") or ""), f"loja fechada diz quando volta e não traça rota ({get('actClosed')} / {get('closedTap')})")
    row(get("tapMarks") == "Posto" and get("flies") is True and get("phoneClosed") is True, "tocar traça a rota, o desenho voa e o celular fecha")
    row(get("actStop") == "INDO!" and get("tapStops") == "TRAÇAR ROTA", f"tocar de novo para a rota ({get('actStop')} / {get('tapStops')})")
    row(get("slow") == ["120 KM/H", True, True], f"quem corre pouco vê quanto a zona pede, e o toque ensina em vez de traçar a rota; a primeira zona é livre ({get('slow')})")
    row(get("phoneLeft") == 0 and "tutorial" in (get("phoneTutorial") or ""), f"vinte e poucas aberturas e nada sobra; no tutorial ele explica ({get('phoneTutorial')})")
    row(get("hud") == 2 and get("hudPress") == "OnMenu OnStore" and get("stockHidden") is True, f"só dois botões na tela, MENU e LOJA, com desenho, e abrem o que dizem ({get('hud')}, {get('hudPress')})")
    menu = get("menu") or {}
    tiles = "Base Heists Gifts Missions Album Gang Friends Card Dance Settings"
    row(menu.get("went") == tiles and menu.get("icons") == 10 and menu.get("garage") is False and menu.get("left") == 0,
        f"o que tinha botão na tela mora no MENU: cada ladrilho tem desenho e abre a tela dele, com a janela já fora da frente; sem a garagem, sem o ladrilho ({menu})")
    row(menu.get("pc") is True and menu.get("celular") is True, "o MENU abre e fecha no mesmo botão, no computador e no celular")
    row([t.lower() for t in menu.get("bag") or []] == ["x3", "x1", "x0"], f"a mochila do MENU mostra os três decodificadores com o número, mesmo zero ({menu.get('bag')})")
    row(get("pouch") == ["-", "Raro x1, Comum x3", "Raro x1, Comum x2", "-", "Raro x1, Comum x3", "Raro x1, Comum x3", "-", "-"],
        f"a bolsinha do cinto mostra sempre os decodificadores que ele tem, do melhor para o comum; sem nenhum, some; com o malote fica, escondido ou com as mãos ocupadas sai ({get('pouch')})")
    row(get("tokens") == ["-", "17"], f"a ficha das peças fica escondida e só aparece um instante quando elas mudam ({get('tokens')})")
    row(get("breath") == [False, True, False], f"o fôlego só aparece quando gasta, e some cheio ({get('breath')})")
    arms = get("arms") or {}
    row(arms.get("robloxBar") is True and arms.get("alone") is True and arms.get("shown") is True and arms.get("row") == "Soco Chinelo TacoMadeira PeDeCabra Estilingue TacoAluminio Pistola LancaRede EscopetaEspuma BazucaGrana",
        f"a barra das armas é nossa (a do Roblox sai), some com só o punho e mostra uma por arma, na ordem da loja ({arms})")
    row(arms.get("hand") == "TACO DE MADEIRA" and arms.get("ammo") == "6", f"a arma na mão sobe, acende e diz o nome; a pistola mostra as balas ({arms.get('hand')}, {arms.get('ammo')})")
    row(arms.get("shade") is True and arms.get("ready") is True and arms.get("reload") is True, "bateu: o quadradinho escurece e clareia até dar para bater de novo; sem bala, a barrinha da recarga")
    row(arms.get("hides") == [True, True, True], f"com o malote, no esconderijo ou com as mãos ocupadas a barra sai, e depois volta ({arms.get('hides')})")
    # nada em cima de nada, nem fora da tela, nem em cima do direcional e do pulo do Roblox
    def hands(w, h):
        if min(w, h) <= 500:
            return {"direcional": [29, h - 93, 103, h - 19], "pulo": [w - 95, h - 90, w - 25, h - 20]}
        return {"direcional": [58, h - 186, 206, h - 38], "pulo": [w - 170, h - 210, w - 50, h - 90]}
    seen, clash = get("spots") or {}, []
    for n, q in seen.items():
        w, h, things = q["w"], q["h"], {k: v for k, v in q.items() if k not in ("w", "h")}
        clash += [f"{n}: {k} fora da tela {v}" for k, v in things.items() if v[0] < 0 or v[1] < 0 or v[2] > w or v[3] > h]
        if not n.startswith(("pc", "tv")):
            things.update(hands(w, h))
        names = sorted(things)
        clash += [f"{n}: {a} em cima de {b}" for i, a in enumerate(names) for b in names[i + 1:] if not apart(things[a], things[b]) and {a, b} != {"direcional", "pulo"}]
    row(len(seen) >= 18 and not clash, f"nada em cima de nada em {len(seen)} fotos, com as armas, a fuga, o direcional e o pulo do Roblox ({clash[:8]})")
    low = {n: q["Stats"][0] <= 14 and q["Stats"][1] >= q["h"] * 0.6 for n, q in seen.items() if "Stats" in q}
    row(len(low) >= 18 and all(low.values()), f"o dinheiro e a velocidade ficam no canto de baixo à esquerda em toda tela ({[n for n, ok in low.items() if not ok]})")
    wide = {n: q["Left"][3] - q["Left"][1] < q["Left"][2] - q["Left"][0] and q["Left"][0] <= 14 for n, q in seen.items() if "Left" in q}
    row(len(wide) >= 12 and all(wide.values()), f"os dois botões ficam um do lado do outro, na lateral ({[n for n, ok in wide.items() if not ok]})")
    row(get("escapeRows") == 3 and get("escapeName") == "CASCA DE BANANA" and get("escapeCall") == "Escape Banana", f"a aba {get('escapeTab')} tem três itens e compra pelo mesmo caminho ({get('escapeRows')}, {get('escapeName')}, {get('escapeBuy')}, {get('escapeCall')})")
    row(get("barEmpty") is True and get("barOwned") is True and get("barCount") == "x2", f"a barra da fuga só mostra o que ele tem ({get('barCount')})")
    row(get("barCalls") == "Smoke Skate Smoke", f"toque, tecla e controle pedem ao servidor; o que ele não tem não pede ({get('barCalls')})")
    row(get("barZero") is True and "2 cascas" in (get("barRefused") or ""), f"o que acabou fica apagado com o 0, e a recusa vira aviso ({get('barRefused')})")
    row(re.fullmatch(r"Sair \(\d+\)", get("leaveShown") or "") is not None and get("leaveGone") == "Leave", f"escondido, um botão só: Sair com os segundos ({get('leaveShown')})")
    errors = output_errors(result)
    row(not errors, f"o Output fica sem erro nem aviso {errors}")
    return lines, bad


def output_errors(result):
    found = [q for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(JunkShop|StorePanel|PartyFX|Models|ClientMain|PanelKit|Hud|RouteGuide|TutorialUI|PhonePanel|EscapeBar|Natal|Missions|MissionBoard)", q["text"])]
    return [q["text"][:200] for q in found[:4]]


def check_natal(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + "Natal: " + text)

    r = result["r"]
    get = r.get

    def pair(key):  # (o que se viu, quantas pinturas, quantas olhadas do laço)
        seen, painted, looks = (get(key) or [None, 99, 99])[:3]
        return seen, painted, looks

    row(not get("err"), f"tudo monta sem erro {get('err') or ''}")
    row(get("off") is True, "sem o evento nada liga: nem pasta, nem laço, nem pintura")
    seen, painted, looks = pair("lampsNear")
    row(seen == "1 2 3" and 6 <= painted <= 12 and looks <= 14 and get("leaf") is True,
        f"perto da árvore um grupo aceso por vez, nos três ({seen}); em 2,4 s, {painted} pinturas e {looks} voltas do laço; só as lâmpadas mudam")
    row(get("lampsLate") == "1 2 3", f"os varais que chegam depois entram na mesma roda, e a lâmpada que sai e volta não perde a cor ({get('lampsLate')})")
    seen, painted, looks = pair("lampsFar")
    row(seen == "123" and painted <= 6 and looks <= 4, f"a 500 studs ficam todas acesas e paradas: em 3 s, {painted} pinturas e {looks} voltas ({seen})")
    seen, painted, _ = pair("lampsCalm")
    row(seen == "123" and painted == 0, f"menos movimento: todas acesas, paradas ({seen}, {painted} pinturas)")
    row(get("signReady") == "PRESENTE DO DIA" and get("signDrawn") is True and get("signSwings") is True and get("signAt") == [0, 8.2],
        f"a placa diz que tem presente, e ele balança ({get('signReady')}, em {get('signAt')})")
    row(get("signFar") is True and get("signCalm") is True, "longe, ou com menos movimento, o presente da placa para")
    row(get("signMoved") == [3, 9], f"quando o Ladrão Noel chega a placa vai para cima dele ({get('signMoved')})")
    row(get("signWait") == "VOLTE AMANHÃ / 5h 12min" and get("signWaitArt") is True and re.fullmatch(r"VOLTE AMANHÃ / 0:0[12]", get("signSoon") or "") is not None and get("signMidnight") == "PRESENTE DO DIA",
        f"já pegou: o tempo que falta; na virada do dia ela muda sozinha ({get('signWait')}, {get('signSoon')}, {get('signMidnight')})")
    row(get("signLast") == "Feliz Ano Novo!" and get("signNone") == "", f"no último presente, a despedida; sem o Natal no State, sem placa ({get('signLast')})")
    row(get("callTutorial") == 0 and get("callTitle") == 0 and get("callPanel") == 0 and get("call") == NATAL_TEXT["pt"]["NATAL_CALL"] and get("callOrder") == 1 and get("callGone") == 0,
        f"o aviso espera o tutorial, a tela de título e os painéis, aparece uma vez e sai sozinho ({get('call')})")
    row(get("musicNone") is True, "sem o ID do som, silêncio e nenhum erro")
    row(get("music") == [0.3, True, True, 70, True] and get("musicOff") == [0, False] and get("musicBack") == [0.3, True] and get("musicFar") == [0, False],
        f"a caixinha toca na árvore, some a 70 studs, para longe e obedece ao Som de fundo ({get('music')}, {get('musicOff')}, {get('musicBack')}, {get('musicFar')})")
    row(get("cardWaits") == "", f"o cartão espera fuga, malote, esconderijo, alarme, botão segurado, Museu e painel aberto (furou: {get('cardWaits') or 'nenhum'})")
    row(get("cardTitle") == "PRESENTE 1" and get("boxFirst") is True and get("boxShakes") is True, f"primeiro a caixa fechada, tremendo ({get('cardTitle')})")
    row((get("confetti") or 0) >= 40 and get("burst") is True and get("boxGone") is True and get("bulbs") == 11, f"abre com estouro e confete ({get('confetti')} papéis, {get('bulbs')} lampadinhas)")
    row(get("tiles") == "Money +$5.760 | Smoke x1 Bomba de fumaça | Banana x1 Casca de banana" and get("tomorrow") == "Amanhã: [Money] $5.760 [Decoder] x1" and get("thanks") == "VALEU!",
        f"mostra o que veio e o de amanhã ({get('tiles')} / {get('tomorrow')})")
    row(get("closed") is True and get("early") == "$5.760 + Bomba de fumaça + Casca de banana", f"VALEU! fecha; fechado antes de abrir a caixa, um aviso diz o que veio ({get('early')})")
    row(get("calm") == get("tiles") and get("focus") is True and get("enter") is True, "menos movimento: abre de uma vez; no controle o VALEU! nasce escolhido e o Enter fecha")
    row(get("junk") is True, "presente torto não quebra")
    zones, sky, snow, low = ["praça", *(get("zones") or [])], get("sky") or [], get("skyNatal") or [], get("skyLow") or []
    want = {"Montanha Nevada": "Neve 60", "Vulcao": "Cinzas 36"}
    # (o Deserto não tem mais poeira no ar: o dono pediu para tirar a tempestade de areia)
    row(len(zones) == 9 and sky[:4] == ["-", sky[1], "-", "-"] and sky[1].startswith("Folhas") and "Poeira" not in " ".join(sky) and snow == [want.get(z, "Neve 45") for z in zones],
        "neva na praça e em todas as zonas, no lugar das folhas; o Deserto fica sem poeira; a Montanha e o Vulcão ficam com o deles (" + ", ".join(f"{z}: {a} > {b}" for z, a, b in zip(zones, sky, snow)) + ")")
    row(low[:1] == ["Neve 22.5"] and get("skyOver") == "-", f"com gráficos baixos, metade ({low[:1]}); o evento acaba e a neve da praça para")
    row(get("over") is True and get("again") is True and get("withArt") is True, "o evento acaba e tudo sai (lâmpadas acesas, laço parado); volta se ligar de novo, com os ícones novos")
    sliced, tight = skin_fit(result.get("shots") or {})
    row(sliced > 100 and not tight, f"as bordas do kit cabem nos cartões e botões ({sliced} imagens; apertadas: {tight[:6]})")
    errors = output_errors(result)
    row(not errors, f"o Output fica sem erro nem aviso {errors}")
    return lines, bad


def main():
    if "--loja" in sys.argv:
        import loja_check
        return loja_check.main()
    only = NATAL if "--natal" in sys.argv else None
    first = "--telas" in sys.argv  # só a primeira parte: as telas do dia a dia
    script = build_script(only)
    if "--script" in sys.argv:
        print(script)
        return 0
    result = {"shots": {}}
    lines, bad = [], 0
    for name, body, judge in (("das telas", None, check), ("do Natal", NATAL, check_natal)):
        if (only and body is not only) or (first and body):
            continue
        one = game_check.run_one(name, build_script(body), "180s")
        if one is None:
            return 1
        more, worse = judge(one)
        lines, bad = lines + more, bad + worse
        result = {**one, **result, "shots": {**(result["shots"] or {}), **(one["shots"] or {})}}
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False)
    if only or first:
        print("\n".join(lines))
        print(f"\n{len(lines) - bad} ok, {bad} falharam")
        return 1 if bad else 0
    import anim_check  # as animações, os efeitos da fuga e as cenas: uma corrida à parte (precisa de um boneco de verdade)
    import loja_check  # a loja de Robux: também
    for part in (anim_check, loja_check):
        more, worse = part.run()
        lines, bad = lines + more, bad + worse
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
