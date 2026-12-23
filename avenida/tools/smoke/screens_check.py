#!/usr/bin/env python3
"""
Confere o Ferro-Velho, o cartão da entrega, a rota, o celular e os outros painéis num servidor do Roblox de verdade.

    python3 avenida/tools/smoke/screens_check.py                 # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/screens_check.py --dump <a.json> # também grava a árvore das telas, para desenhar o estudo de composição

Os módulos são os de avenida/src. O que só existe na tela de um jogador (o jogador, teclas, controle, RenderStepped, o convite de compra ao
servidor) entra como dublê; o "toque" chama a função que o botão recebeu. Não exercitado: o dedo num botão, o som, o tamanho numa tela de
verdade e o desenho 3D. A partida de verdade continua sendo no Studio.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import museum_check  # noqa: E402

CLIENT = os.path.join(game_check.SRC, "StarterPlayer", "StarterPlayerScripts")
MODULES = ("UISound", "Skin", "UIKit", "Juice", "PanelKit", "JunkShop", "DeliveryCard", "SettingsPanel", "FeedbackPanel", "BasePanel",
           "Wayfinder", "RouteGuide", "PhonePanel", "Hud", "TutorialUI", "EscapeBar", "MuseumScreen")
FAKES = ("Players", "GuiService", "UserInputService", "RunService", "ContextActionService", "ProximityPromptService")
WEAPONS = ("Chinelo", "TacoMadeira", "PeDeCabra", "Estilingue", "TacoAluminio", "Pistola")


def swap(text, old, new, where):
    if text.count(old) != 1:
        raise SystemExit(f"o {where} não tem mais {old!r} uma vez só (atualize o screens_check.py)")
    return text.replace(old, new)


def icons_without_id():
    ids = game_check.read(os.path.join(game_check.SHARED, "AssetIds.luau"))
    art = os.path.join(os.path.dirname(game_check.SRC), "art")
    names = sorted(f[:-4] for folder in ("icons", "kit") for f in os.listdir(os.path.join(art, folder)) if f.endswith(".png"))
    return [n for n in names if f"\t{n} = " not in ids]


def client_source(name):
    text = game_check.read(os.path.join(CLIENT, name + ".luau"))
    for service in FAKES:
        text = text.replace(f'game:GetService("{service}")', f"(_G.Tela.{service} :: any)")
    if name == "PanelKit":
        text = swap(text, 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Buy") :: RemoteFunction', "_G.Tela.Buy :: any", name)
    if name == "EscapeBar":
        text = swap(text, 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Escape", 20) :: any', "_G.Tela.Escape :: any", name)
    if name == "Hud":  # a zona do jogador vem do ZoneLight (luz do mapa): aqui, sempre o Deserto
        text = swap(text, 'require(script.Parent:WaitForChild("ZoneLight"))', "{ Current = function() return 3 end }", name)
    return text


def shared_sources():
    items = []
    for name, text in game_check.modules(game_check.SHARED):
        if name == "Locale":
            text = swap(text, "\nreturn Locale", "\nfunction Locale.Set(code)\n\tlang = code\nend\nreturn Locale", name)
        items.append((name, text))
    return items


def build_script():
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in ("Models", "Registry")]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in MODULES]),
        "local ICONS_WITHOUT_ID = { " + ", ".join(f'"{n}"' for n in icons_without_id()) + " }",
        "local WEAPONS = {" + ", ".join(f'"{w}"' for w in WEAPONS) + "}",
        museum_check.HEAD, BODY,
    ])


BODY = r"""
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
local player = {
	Character = body, UserId = 1,
	GetAttribute = function(_, k) return attributes:GetAttribute(k) end,
	SetAttribute = function(_, k, v) attributes:SetAttribute(k, v) end,
	GetAttributeChangedSignal = function(_, k) return attributes:GetAttributeChangedSignal(k) end,
	WaitForChild = function() return playerGui end,
}
local calls = {}
local answer = function() return true end
local escapes, escapeAnswer = {}, function() return true end
local step = signal()
local binds = {}
_G.Tela = {
	Players = { LocalPlayer = player },
	GuiService = { ReducedMotionEnabled = false, SelectedObject = nil, GetGuiInset = function() return Vector2.new(0, 58) end, IsTenFootInterface = function() return false end,
		GetPropertyChangedSignal = function() return signal() end },
	UserInputService = { TouchEnabled = true, KeyboardEnabled = false, MouseEnabled = false, GamepadEnabled = false, PreferredInput = Enum.PreferredInput.Touch, InputBegan = signal(), InputEnded = signal(), InputChanged = signal(),
		GetFocusedTextBox = function() return nil end, GetLastInputType = function() return Enum.UserInputType.Touch end, GetPropertyChangedSignal = function() return signal() end },
	RunService = { RenderStepped = step, Heartbeat = game:GetService("RunService").Heartbeat, IsClient = function() return true end, BindToRenderStep = function() end, UnbindFromRenderStep = function() end },
	ContextActionService = { BindActionAtPriority = function(_, name, fn) binds[name] = fn end, BindAction = function(_, name, fn) binds[name] = fn end, UnbindAction = function(_, name) binds[name] = nil end },
	ProximityPromptService = { PromptTriggered = signal() },
	Buy = { InvokeServer = function(_, kind, id) table.insert(calls, { kind, id }) return answer(kind, id) end },
	Escape = { InvokeServer = function(_, action) table.insert(escapes, action) return escapeAnswer(action) end },
}

local Config = require(Shared.Config)
for name in table.clone(Config.Models) do
	if not table.find(WEAPONS, name) then Config.Models[name] = nil end
end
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
do -- o kit: sem as imagens fica o desenho antigo inteiro; quando elas chegam, o que já estava na tela é vestido (no servidor não dá para baixar: liga na mão)
	local Skin = require(Client.Skin)
	local early = UIKit.button({ Size = UDim2.fromOffset(200, 60), BackgroundColor3 = UIKit.Colors.Buy, Parent = Instance.new("ScreenGui", playerGui) }, "Oi", function() end)
	local rim = early:FindFirstChildOfClass("UIStroke")
	kit.plain = early.BackgroundTransparency == 0 and rim.Transparency == 0 and not early:FindFirstChild("SkinRing")
	Skin.Enable()
	local ring, fillImage, foot = early:FindFirstChild("SkinRing"), early:FindFirstChild("SkinFill"), early:FindFirstChild("SkinFoot")
	kit.dressed = ring ~= nil and fillImage ~= nil and foot ~= nil and early.BackgroundTransparency == 1 and rim.Transparency == 1
	early.BackgroundColor3, rim.Color = UIKit.Colors.Red, UIKit.Colors.Gold
	task.wait(0.1)
	kit.follows = fillImage.ImageColor3 == UIKit.Colors.Red and ring.ImageColor3 == UIKit.Colors.Gold
	UIKit.fade(early, 0.4)
	kit.fades = math.abs(fillImage.ImageTransparency - 0.4) < 0.01 and early.BackgroundTransparency == 1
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
local function hex(c) return c:ToHex() end
local function u2(v) return { v.X.Scale, v.X.Offset, v.Y.Scale, v.Y.Offset } end
local function measure(o)
	local words, lines = {}, {}
	local function width(text) return TextService:GetTextSize(text, 100, o.Font, Vector2.new(1e5, 1e5)).X end
	for word in string.gmatch(o.Text, "%S+") do table.insert(words, { word, width(word) }) end
	return { whole = width(o.Text), space = width("a a") - width("aa"), words = words }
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
local function dump(o)
	local n = { class = o.ClassName, name = o.Name, children = {} }
	if o:IsA("GuiObject") then
		n.pos, n.size, n.anchor = u2(o.Position), u2(o.Size), { o.AnchorPoint.X, o.AnchorPoint.Y }
		n.square = o.SizeConstraint == Enum.SizeConstraint.RelativeYY
		n.bg, n.bgT, n.rot, n.z, n.visible, n.order, n.clip = hex(o.BackgroundColor3), o.BackgroundTransparency, o.Rotation, o.ZIndex, o.Visible, o.LayoutOrder, o.ClipsDescendants
		n.button = press[o] ~= nil
		if o:IsA("TextLabel") or o:IsA("TextButton") or o:IsA("TextBox") then
			n.text, n.color, n.font, n.scaled, n.textSize = o.Text, hex(o.TextColor3), o.Font.Name, o.TextScaled, o.TextSize
			n.ax, n.ay, n.wrap = o.TextXAlignment.Name, o.TextYAlignment.Name, o.TextWrapped or o.TextScaled
			if o.Text ~= "" then n.m = measure(o) end
			if o:IsA("TextBox") and o.Text == "" then n.hint = o.PlaceholderText end
		elseif o:IsA("ImageLabel") then
			n.image, n.imageT, n.imageC, n.fit = images[o.Image], o.ImageTransparency, hex(o.ImageColor3), o.ScaleType.Name
			if o.ScaleType == Enum.ScaleType.Slice then
				local c = o.SliceCenter
				n.slice = { c.Min.X, c.Min.Y, c.Max.X, c.Max.Y, o.SliceScale }
			elseif o.ScaleType == Enum.ScaleType.Tile then
				n.tile = u2(o.TileSize)
			end
		elseif o:IsA("ScrollingFrame") then
			n.scroll = { o.CanvasPosition.X, o.CanvasPosition.Y }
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
	elseif o:IsA("UITextSizeConstraint") then n.max, n.min = o.MaxTextSize, o.MinTextSize
	elseif o:IsA("UIGradient") then
		n.rot, n.colors, n.alphas = o.Rotation, {}, {}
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
local function shot(name) out.shots[name] = { w = view.X, h = view.Y, lang = Locale.Language(), tree = round(dump(panels)) } end
local function find(name) return panels:FindFirstChild(name, true) end
local function tap(name) press[find(name)]() end
local function settle() task.wait(M.CloseTime + 0.12) end

local ok, err = pcall(function()
	Locale.Set("pt")
	JunkShop.Start()
	-- 1) a porta de aço, na primeira abertura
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
	for _, d in panels:GetDescendants() do if d:IsA("ViewportFrame") then r.viewports += 1 end end
	r.spin = step:Count()
	-- o 3D é o modelo do Blender
	local mesh = find("Weapon") and find("Weapon"):FindFirstChildWhichIsA("MeshPart", true)
	r.mesh = mesh ~= nil
	task.wait(0.45)

	-- 2) o que falta, em números, e nada de chamar o servidor sem poder
	r.need = find("Primary"):FindFirstChildOfClass("TextLabel").Text
	r.needNote = find("Left").Text
	tap("Primary")
	r.noCall = #calls == 0 and #toasts == 1
	-- 3) comprar: dez toques seguidos, uma compra
	JunkShop.Update(snapshot({ Wallet = 60000, Blueprints = { PeDeCabra = true } }))
	r.canBuy = find("Primary"):FindFirstChildOfClass("TextLabel").Text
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
	r.star = find("Primary"):FindFirstChildOfClass("TextLabel").Text
	r.owned = find("PeDeCabra").Note.Text
	shot("comprou")
	-- o servidor recusa: o botão volta e nada de carimbo
	task.wait(M.BuyQuiet)
	answer = function() return false, "TOO_FAST" end
	find("Stamp").Visible = false
	JunkShop.Update(snapshot({ Wallet = 9e6, Parts = 900, Blueprints = { PeDeCabra = true } }))
	tap("Primary")
	r.refused = #calls == 2 and find("Stamp").Visible == false and find("Primary"):GetAttribute("Busy") == nil and find("Primary").Active == true
	-- 4) abas
	tap("Tab2") task.wait(0.4)
	r.piston = find("Card").Title.Text
	r.spinIcon = step:Count()
	tap("Tab3") tap("Epico") task.wait(0.05)
	r.decoder = find("Primary"):FindFirstChildOfClass("TextLabel").Text
	-- 4b) a aba da fuga: três linhas, quantos ele tem, e a compra
	tap("Tab4") task.wait(0.1)
	r.escapeRows = 0
	for _, c in find("Items"):GetChildren() do if c:IsA("TextButton") then r.escapeRows += 1 end end
	r.escapeTab = find("Tab4"):FindFirstChildWhichIsA("TextLabel", true).Text
	tap("Banana") task.wait(M.BuyQuiet)
	r.escapeName = find("Card").Title.Text
	r.escapeBuy = find("Primary"):FindFirstChildOfClass("TextLabel").Text
	answer = function() return true end
	tap("Primary")
	r.escapeCall = table.concat(calls[#calls], " ")
	-- 5) longe do balcão fecha; dez vezes abrir e fechar não deixa nada para trás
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
	player:SetAttribute("LessMotion", true)
	JunkShop.Open(snapshot())
	r.calm = find("Steel") == nil and step:Count() == 0 and find("Card"):FindFirstChildOfClass("UIScale") == nil
	JunkShop.Close()
	r.calmClose = #panels:GetChildren() == 0

	-- 7) as fotos: tudo parado (menos movimento) em cada tela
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
		-- a escolhida fica dentro da janela da lista (em pixels da tela): em pé cabem duas, deitado cinco
		local place, list = table.find(require(Shared.ShopView).Weapons(), "Estilingue"), find("Items")
		local tall = s[1] == "empe"
		local step = (if tall then S.NarrowRowW else S.RowH) + S.RowGap
		local at = (place - 1) * step - (if tall then list.CanvasPosition.X else list.CanvasPosition.Y) / UIKit.currentScale()
		if at < -0.5 or at > (if tall then 1 else 4) * step + 0.5 then table.insert(hidden, s[1]) end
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
	shot("base")
	PanelKit.CloseCurrent()
	view = Vector2.new(750, 381)
	require(Client.BasePanel).Open(rich)
	shot("celular_base")
	PanelKit.CloseCurrent()
	view = Vector2.new(1280, 720)
	require(Client.FeedbackPanel).Open()
	shot("opiniao")
	PanelKit.CloseCurrent()

	-- 8) o interruptor "Menos movimento"
	require(Client.SettingsPanel).Open()
	local rows = {}
	for _, d in panels:GetDescendants() do if d:IsA("TextButton") and press[d] and d.Name ~= "CloseButton" then table.insert(rows, d) end end
	r.switches = #rows
	press[rows[#rows]]()
	r.switched = player:GetAttribute("LessMotion") == false and player:GetAttribute("LessMotionManual") == true
	PanelKit.CloseCurrent()
	settle()

	-- 9) o cartão da entrega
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
	r.cardAmount, r.cardItem = card.Amount.Text, card.Item.Text
	r.prizes = {}
	for i = 1, 5 do table.insert(r.prizes, card["Prize" .. i].Visible and card["Prize" .. i].Text.Text or "?") end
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
	for _, s in { { "pc_entrega", full, "pt" }, { "pc_entrega_malote", { amount = 1250, drops = { Decoders = { Comum = 1 }, Parts = 2, Blueprints = { Estilingue = true } } }, "pt" }, { "pc_entrega_simples", { amount = 320 }, "pt" }, { "en_entrega", full, "en" }, { "celular_entrega", full, "pt", 750, 381 } } do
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
	pedestal.Anchored, pedestal.CFrame = true, CFrame.new(560, 3, -41)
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
	local novice = { Tutorial = 5, Weapons = { Soco = 1, Chinelo = 1 }, Parts = 0 }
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
	r.routeNeedle = frame.Dial.Rotation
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
	r.carryBack = Route.Marked() == "Quiosque" and frame.Title.Text == "Quiosque" and carried[2] == false
	local door = shops.Quiosque.Register.Position
	root.CFrame = CFrame.new(door.X, 4, door.Z + 8) task.wait(0.25)
	r.arrived = frame.Title.Text
	task.wait(Config.Route.ArrivedHold + 0.2)
	r.arrivedGone = frame.Visible == false and Route.Marked() == nil and arrows() == 0
	r.heights = heights[#heights] == 0 and heights[1] == Config.Route.Card.H + Config.Route.Card.Gap

	-- 11) o celular
	root.CFrame = CFrame.lookAt(Vector3.new(100, 4, 10), Vector3.new(200, 4, 10))
	local taco = snapshot({ Weapons = { Soco = 1, Chinelo = 1, TacoMadeira = 1 } })
	Route.Update(taco) Phone.Update(taco)
	Phone.Toggle() task.wait(0.5)
	local tiles = find("Tiles")
	r.tiles = 0
	for _, c in tiles:GetChildren() do if c:IsA("TextButton") then r.tiles += 1 end end
	r.pick, r.quick = {}, {}
	for _, c in tiles:GetChildren() do
		if c:IsA("TextButton") and c.Tag.Visible then table.insert(if c.Tag.TagText.Text == Locale.T("PHONE_QUICK") then r.quick else r.pick, c.Name) end
	end
	table.sort(r.quick)
	-- a lista é maior que a tela e rola até o último quadro
	local floor = 0
	for _, c in tiles:GetChildren() do if c:IsA("TextButton") then floor = math.max(floor, c.AbsolutePosition.Y + c.AbsoluteSize.Y) end end
	r.scrolls = tiles:IsA("ScrollingFrame") and tiles.ScrollingEnabled and tiles.AutomaticCanvasSize == Enum.AutomaticSize.Y
	r.scrollNeeds = floor > tiles.AbsolutePosition.Y + tiles.AbsoluteSize.Y
	r.have = tiles.Posto.Weapon.Text .. " " .. tiles.Joalheria.Weapon.Text
	local function act(name) return tiles[name]:FindFirstChild("TextLabel").Text end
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
	r.actStop = act("Posto")
	press[tiles.Posto]()
	r.tapStops = Route.Marked() == nil and act("Posto")
	Phone.Toggle()
	for _ = 1, 10 do Phone.Toggle() Phone.Toggle() end
	settle()
	r.phoneLeft = #panels:GetChildren()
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
	for k, v in { MaxStamina = 100, Stamina = 82 } do body:SetAttribute(k, v) end
	player.CharacterAdded = signal()
	Hud.Mount(hudGui)
	Hud.Update(rich)
	r.hud = 0
	for _, c in hudGui.Left:GetChildren() do if c:IsA("TextButton") and c:FindFirstChild("Icon") and c.Icon:IsA("ImageLabel") then r.hud += 1 end end
	-- o chip do estoque: a loja grande na linha de sempre, a lojinha da zona na linha de baixo, e no tutorial só a grande
	player:SetAttribute("Tutorial", 6)
	task.wait(0.35)
	local stock = hudGui.Stock
	r.chip = { big = stock.ShopName.Text, bigY = stock.ShopName.Position.Y.Offset, small = stock:FindFirstChild("SmallName") and stock.SmallName.Text,
		dots = stock:FindFirstChild("SmallDots") and stock.SmallDots.Text, h = stock.Size.Y.Offset }
	player:SetAttribute("Tutorial", 2)
	task.wait(0.35)
	r.chip.lesson = stock.SmallName.Visible == false and stock.Size.Y.Offset
	player:SetAttribute("Tutorial", 6)
	local opened = {}
	for _, name in { "OnBase", "OnPhone", "OnSettings", "OnFeedback" } do Hud[name] = function() table.insert(opened, name) end end
	for _, name in { "Base", "Phone", "Settings", "Feedback" } do press[hudGui.Left[name]]() end
	r.hudPress = table.concat(opened, " ")
	Route.Update(taco)
	local function face(x) -- olha pela avenida: +1 para os golpes, -1 de volta para a base
		root.CFrame = CFrame.lookAt(Vector3.new(100, 4, 10), Vector3.new(100 + 100 * x, 4, 10))
		if Workspace.CurrentCamera then Workspace.CurrentCamera.CFrame = root.CFrame end
	end
	local function game_(name) -- o HUD e o cartão da rota juntos, como no jogo
		UIKit.autoScale(hudGui.Left) -- a escala da tela da vez
		Hud.PlaceCounters()
		r.counters = r.counters or {}
		r.counters[name] = { hudGui.Right.AnchorPoint.X, hudGui.Right.Position.X.Scale, hudGui.Right.Position.X.Offset, hudGui.Right.Position.Y.Offset }
		local top = Hud.CenterTop()
		Route.SetTop(top)
		Hud.SetStockTop(top + (if frame.Visible then (Config.Route.Card.H + Config.Route.Card.Gap) * UIKit.currentScale() else 0))
		task.wait(0.3)
		local tree, extra = round(dump(hudGui)), round(dump(screen))
		for _, c in extra.children do table.insert(tree.children, c) end
		out.shots[name] = { w = view.X, h = view.Y, lang = Locale.Language(), tree = tree }
	end
	for _, s in { { "pc", 1280, 720, "pt" }, { "celular", 750, 381, "pt" }, { "celular_en", 750, 381, "en" }, { "empe", 390, 844, "pt" }, { "tablet", 1375, 1032, "pt" } } do
		view = Vector2.new(s[2], s[3])
		Locale.Set(s[4])
		Route.Mark("Posto") task.wait(0.15)
		Phone.Toggle()
		shot(s[1] .. "_golpes")
		Phone.Toggle()
		if s[1] ~= "celular_en" and s[1] ~= "tablet" then
			game_(s[1] .. "_rota")
			face(-1)
			body:SetAttribute("Carrying", 1500) Hud.SetStockHidden(true) task.wait(0.1)
			player:SetAttribute("Chased", true)
			game_(s[1] .. "_fuga")
			player:SetAttribute("Chased", false)
			game_(s[1] .. "_malote")
			body:SetAttribute("Carrying", 0) Hud.SetStockHidden(false) face(1) task.wait(0.1)
		end
	end
	Locale.Set("pt")
	r.stockHidden = hudGui.Stock.Visible == true
	Route.Mark(nil)

	-- 12) os botões da fuga
	local Bar = require(Client.EscapeBar)
	view = Vector2.new(750, 381)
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
	r.barZero = bar.Smoke.Visible and bar.Smoke.Count.Text == "x0" and bar.Smoke.BackgroundColor3 == UIKit.Colors.Gray
	escapeAnswer = function() return false, "BANANA_LIMIT" end
	local told = #toasts
	press[bar.Banana]()
	r.barRefused = #toasts == told + 1 and toasts[#toasts]
	escapeAnswer = function() return true end
	Bar.Update(snapshot({ Escape = { Smoke = 3, Banana = 2, Skate = true } }))
	r.barFits = {}
	for _, s in { { "celular", 750, 381 }, { "celular_en", 750, 381 }, { "empe", 390, 844 }, { "tablet", 1375, 1032 }, { "pc", 1280, 720 } } do
		view = Vector2.new(s[2], s[3])
		Locale.Set(if s[1] == "celular_en" then "en" else "pt")
		local pc = s[1] == "pc"
		_G.Tela.UserInputService.TouchEnabled, _G.Tela.UserInputService.KeyboardEnabled = not pc, pc
		bar:Destroy() leave:Destroy()
		Bar.Start(hudGui)
		Bar.Update(snapshot({ Escape = { Smoke = 3, Banana = 2, Skate = true } }))
		bar, leave = hudGui.EscapeBar, hudGui.EscapeLeave
		-- nada por cima do pulo do Roblox (70 px até 500 px de tela, 120 px depois) nem do ATACAR
		local scale = bar:FindFirstChildOfClass("UIScale").Scale
		local right, bottom = -bar.Position.X.Offset, -bar.Position.Y.Offset
		local w, h = bar.Size.X.Offset * scale, bar.Size.Y.Offset * scale
		if not pc then
			local small = math.min(s[2], s[3]) <= 500
			local jumpLeft, jumpTopAt = if small then 95 else 170, if small then 90 else 210
			local clear = bottom >= jumpTopAt or right >= jumpLeft
			local attack = bottom + h <= Config.UI.Attack.BottomInset or right >= Config.UI.Attack.RightInset + Config.UI.Attack.W * UIKit.currentScale() * Config.UI.Attack.ScaleMul
			table.insert(r.barFits, s[1] .. (if clear and attack and h / 1 >= 44 and right + w < s[2] then "" else "!"))
		end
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
		local H = Config.HeistTitle
		local title, fade = UIKit.burst(big, "HeistTitle", Locale.T("HEIST_TITLE"), H.Size, H.Y)
		task.wait(0.6)
		out.shots[s[1]] = { w = view.X, h = view.Y, lang = "pt", tree = round(dump(big)) }
		fade(0.1) task.wait(0.25)
		r.burst = title.Text.TextTransparency > 0.95 and title.Burst.ImageTransparency > 0.95
		big:Destroy()
		-- o desafio do Museu, com o mesmo kit
		local hall = Instance.new("ScreenGui", playerGui)
		local desk = require(Client.MuseumScreen).Build(hall, function() end)
		for i, key in { 2, 4, 1 } do desk.SetStep(i, 4, key) end
		task.wait(0.5)
		out.shots[string.gsub(s[1], "assalto", "museu")] = { w = view.X, h = view.Y, lang = "pt", tree = round(dump(hall)) }
		local held = require(Client.Skin).Count()
		r.museumKit = hall.Museum:FindFirstChild("SkinRing") ~= nil and hall.Museum.Key1:FindFirstChild("SkinFoot") ~= nil
		hall:Destroy()
		task.wait(0.1)
		r.kitLeft, r.kitHeld = require(Client.Skin).Count(), held
	end
end)
r.err = if ok then false else tostring(err)
r.kit = kit
for _, name in { "AvenidaRouteFX", "AvenidaTutorialFX" } do local fx = Workspace:FindFirstChild(name) if fx then fx:Destroy() end end
playerGui:Destroy() body:Destroy() map:Destroy() plots:Destroy() Client:Destroy()
return HttpService:JSONEncode(out)
"""


def skin_fit(shots):
    """As imagens cortadas em nove: a soma das bordas que não esticam tem de caber no objeto (onde o tamanho dele é em pixels)."""
    count, tight = 0, []

    def walk(node, name):
        nonlocal count
        for child in node.get("children") or []:
            if child.get("slice"):
                count += 1
                left, top, right, bottom, scale = child["slice"]
                kind = child["image"].replace("kit_", "")
                w, h = {"balao": (208, 168), "balao_aro": (208, 168), "painel_aro": (288, 288)}.get(kind, (176, 144))
                size, mine = node["size"], child["size"]
                for axis, borders in ((0, left + w - right), (2, top + h - bottom)):
                    if size[axis] == 0 and size[axis + 1] * mine[axis] + mine[axis + 1] < borders * scale - 0.01:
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
    row(kit.get("plain") is True and kit.get("dressed") is True, "sem as imagens do kit fica o desenho antigo; quando elas chegam, o que já estava na tela é vestido")
    row(kit.get("follows") is True and kit.get("fades") is True, "a cor do fundo e do contorno pinta as imagens do kit, e a transparência também")
    row(get("museumKit") is True, "a tela do Museu usa o mesmo kit")
    row((get("kitLeft") or 999) < (get("kitHeld") or 0) and (get("kitLeft") or 999) < 60, f"tela destruída sai da lista do kit ({get('kitHeld')} para {get('kitLeft')})")
    row(get("burst") is True, "o letreiro do ASSALTO! tem o estouro de quadrinho atrás e some inteiro")
    sliced, tight = skin_fit(result.get("shots") or {})
    row(sliced > 300 and not tight, f"as bordas do kit cabem em todos os botões e cartões ({sliced} imagens; apertadas: {tight[:6]})")
    row(get("opened") is True and get("door") is True and get("doorGone") is True, "o balcão abre a loja, a porta de aço cobre e sai sozinha")
    row(get("rows") == 7 and get("first") == "Pé de Cabra", f"sete armas na lista; abre na primeira que falta ({get('first')})")
    row(get("viewports") == 1 and get("mesh") is True and get("spin") == 1, "um modelo 3D só, o do Blender, girando")
    row(re.fullmatch(r"Faltam \$17\.000", get("need") or "") is not None and get("needNote"), f"o botão diz quanto falta e a linha ao lado fala da Planta ({get('need')} / {get('needNote')})")
    row(get("noCall") is True, "sem dinheiro não chama o servidor: avisa o motivo")
    row(get("canBuy") == "COMPRAR" and get("busy") == "Comprando…", f"dá para comprar; esperando o servidor o botão avisa ({get('canBuy')} / {get('busy')})")
    row(get("once") == 1 and get("call") == ["Weapon", "PeDeCabra"], f"onze toques seguidos, uma compra ({get('once')}, {get('call')})")
    row(get("stamp") == "É SEU!" and get("wallet") == "$35.000" and get("midCount") != "$35.000", f"carimbo, e o dinheiro conta até o novo valor ({get('stamp')}, {get('midCount')} até {get('wallet')})")
    row("★" in (get("owned") or "") and get("star") == "SUBIR ESTRELA", f"a arma vira sua na lista e o botão passa a falar da estrela ({get('owned')} / {get('star')})")
    row(get("refused") is True, "compra recusada: sem carimbo, e o botão volta a funcionar")
    row(get("piston") == "Pistão Ferro" and get("spinIcon") == 0 and get("decoder") == "Só no assalto", f"abas trocam o conteúdo e param o giro do 3D ({get('piston')}, {get('decoder')})")
    row(get("far") is True, "longe do balcão a loja fecha")
    row(get("oneShell") == 1 and get("left") == 0 and get("leftSpin") == 0 and get("leftBind") is True, f"doze aberturas: uma janela por vez e nada sobra ({get('left')} telas, {get('leftSpin')} giros)")
    row(get("calm") is True and get("calmClose") is True, "menos movimento: sem porta, sem giro, sem molas, e fecha na hora")
    row(get("hidden") == "", f"a arma escolhida aparece na lista, em pé e deitado (escondida em: {get('hidden') or 'nenhum'})")
    row(get("base") is True and get("narrowRow") == 280, f"a Base abre com o topo novo; com o celular em pé a lista vira faixa em todas as abas ({get('narrowRow')})")
    row(get("switches") == 4 and get("switched") is True, "Ajustes tem as quatro chaves e a do movimento funciona")
    row(get("cardWaits") is True and get("card") is True and get("cardStart") != "+$12.500" and get("prizeHidden") is True, f"a entrega vira um cartão e o número começa de baixo ({get('cardStart')})")
    row(get("cardAmount") == "+$12.500" and get("cardItem") == "Tacho de ouro" and "?" not in (get("prizes") or ["?"]) and len(get("prizes") or []) == 5,
        f"o número chega no valor e os cinco prêmios aparecem ({get('cardAmount')}, {get('prizes')})")
    row(get("replaced") == "+$900", f"outra entrega troca o cartão, não empilha ({get('replaced')})")
    row(get("cinema") is True and get("afterCinema") is True, "na primeira entrega o cartão espera a câmera acabar")
    row(get("gone") is True and get("junk") is True, "some sozinho, e aviso torto não quebra")
    row(get("routeTutorial") is True, "no tutorial a rota não aparece (as setas dele mandam)")
    row(get("routeNext") == "Quiosque" and get("routeCard") == "Quiosque", f"acabou o tutorial: a rota já aponta a loja seguinte ({get('routeNext')} / {get('routeCard')})")
    row(80 <= (get("routeMeters") or 0) <= 100 and (get("routeArrows") or 0) >= 16 and get("routePin") == "Quiosque" and get("routeInside") == 0,
        f"cartão com os metros, setas na rua e o marco na loja ({get('routeMeters')} m, {get('routeArrows')} peças, {get('routePin')}, {get('routeInside')} dentro de prédio)")
    row(abs(get("routeNeedle") or 99) < 30, f"olhando para a loja, a agulha aponta para a frente ({get('routeNeedle')} graus)")
    row(get("routeOff") is True, "Setas do caminho desligadas: some o chão, fica o marco")
    row(get("carry") == "Leve à base! / Malote de $1.500" and get("carryNoX") is True and get("carryPin") == "Spawn", f"com o malote, só a base, sem X ({get('carry')}, {get('carryPin')})")
    row(get("chased") == "Polícia atrás de você!" and get("carryBack") is True, f"a polícia avisa no cartão, e sem o malote volta a rota escolhida ({get('chased')})")
    row(get("arrived") == "Chegou!" and get("arrivedGone") is True and get("heights") is True, f"perto do caixa: chegou, e o cartão sai sozinho ({get('arrived')})")
    row(get("tiles") == 13 and get("pick") == ["Posto"] and get("have") == "OK Ideal", f"o celular tem onze golpes e dois atalhos, com uma sugestão ({get('tiles')}, {get('pick')}, {get('have')})")
    row(get("quick") == ["Arcade", "Brinquedos", "Padaria", "Relojoaria", "Sorveteria"] and get("scrolls") is True and get("scrollNeeds") is True,
        f"as cinco lojinhas têm a etiqueta de golpe rápido e a lista rola ({get('quick')}, {get('scrolls')}, passa da tela {get('scrollNeeds')})")
    row(get("smallRoute") == "Loja de brinquedos" and get("smallInside") == 0 and re.fullmatch(r"FECHADA \d:\d\d", get("smallClosed") or "") is not None and get("bigOpen") == "TRAÇAR ROTA",
        f"a rota chega no caixa da lojinha pela rua; esgotada, ela fecha e a grande da zona não ({get('smallRoute')}, {get('smallInside')} dentro de prédio, {get('smallClosed')} / {get('bigOpen')})")
    c = get("chip") or {}
    row(c.get("big") == "Posto" and c.get("bigY") == 34 and c.get("small") == "Loja de brinquedos" and c.get("h") == 94 and c.get("lesson") == 68,
        f"o chip do estoque mostra a loja grande no lugar de sempre e a lojinha embaixo; no tutorial só a grande ({c})")
    row(get("act") == "TRAÇAR ROTA" and re.fullmatch(r"FECHADA \d:\d\d", get("actClosed") or "") is not None and "fechada" in (get("closedTap") or ""), f"loja fechada diz quando volta e não traça rota ({get('actClosed')} / {get('closedTap')})")
    row(get("tapMarks") == "Posto" and get("flies") is True and get("phoneClosed") is True, "tocar traça a rota, o desenho voa e o celular fecha")
    row(get("actStop") == "PARAR ROTA" and get("tapStops") == "TRAÇAR ROTA", f"tocar de novo para a rota ({get('actStop')} / {get('tapStops')})")
    row(get("phoneLeft") == 0 and "tutorial" in (get("phoneTutorial") or ""), f"vinte e poucas aberturas e nada sobra; no tutorial ele explica ({get('phoneTutorial')})")
    row(get("hud") == 4 and get("hudPress") == "OnBase OnPhone OnSettings OnFeedback" and get("stockHidden") is True, f"os quatro botões do canto têm desenho e abrem o que dizem ({get('hud')}, {get('hudPress')})")
    row(get("escapeRows") == 3 and get("escapeName") == "Casca de banana" and get("escapeCall") == "Escape Banana", f"a aba {get('escapeTab')} tem três itens e compra pelo mesmo caminho ({get('escapeRows')}, {get('escapeName')}, {get('escapeBuy')}, {get('escapeCall')})")
    row(get("barEmpty") is True and get("barOwned") is True and get("barCount") == "x2", f"a barra da fuga só mostra o que ele tem ({get('barCount')})")
    row(get("barCalls") == "Smoke Skate Smoke", f"toque, tecla e controle pedem ao servidor; o que ele não tem não pede ({get('barCalls')})")
    row(get("barZero") is True and "2 cascas" in (get("barRefused") or ""), f"o que acabou fica apagado com o 0, e a recusa vira aviso ({get('barRefused')})")
    row(get("barFits") == ["celular", "celular_en", "empe", "tablet"], f"a barra não cobre o pulo nem o ATACAR ({get('barFits')})")
    row(re.fullmatch(r"Sair \(\d+\)", get("leaveShown") or "") is not None and get("leaveGone") == "Leave", f"escondido, um botão só: Sair com os segundos ({get('leaveShown')})")
    spots = get("counters") or {}
    row(spots.get("pc_rota") == [0, 0, 8, 334] and all((spots.get(k) or [0] * 4)[:3] == [1, 1, -8] for k in ("celular_rota", "empe_rota")),
        f"o canto de cima à direita fica para a lista de jogadores do Roblox: lá os contadores vão para baixo dos botões; no celular, onde ela começa escondida, ficam na direita ({spots.get('pc_rota')}, {spots.get('celular_rota')})")
    errors = [q for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(JunkShop|Models|ClientMain|PanelKit|Hud|RouteGuide|TutorialUI|PhonePanel|EscapeBar)", q["text"])]
    row(not errors, f"o Output fica sem erro nem aviso {[q['text'][:200] for q in errors[:4]]}")
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("das telas", script, "120s")
    if result is None:
        return 1
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False)
    lines, bad = check(result)
    import anim_check  # as animações, os efeitos da fuga e as cenas: uma corrida à parte (precisa de um boneco de verdade)
    more, worse = anim_check.run()
    lines, bad = lines + more, bad + worse
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
