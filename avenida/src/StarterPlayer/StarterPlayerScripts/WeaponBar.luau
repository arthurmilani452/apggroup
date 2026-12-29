--[[
	WeaponBar (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A barra das armas no nosso estilo, no lugar da barra cinza do Roblox: o cinto do ladrão, com uma alça por arma que a pessoa tem e o punho na
	frente. As guardadas ficam enfiadas no cinto, sem caixa nenhuma; a escolhida pula para fora, cresce, ganha a cor da arma e diz o nome dela, e a
	alça dela fica vazia. Quem só tem o punho não vê barra nenhuma. A fivela de cada alça é a pedra do minério da arma, e o fundo da escolhida tem a cor dele.
	Dez armas não cabem no cinto do celular: a seta do fim vira a página, e ela vira sozinha para a arma escolhida aparecer.
	No fim do cinto mora a bolsinha dos DECODIFICADORES: cada tipo que a pessoa tem espia para fora dela, com o número costurado na frente. Sem nenhum,
	ela some; muda o número, dá um pulinho. Fica à vista também com o malote nas costas e para quem só tem o punho.
	  • toque ou clique, teclas 1 a 9 e 0 (a décima) e, no controle, LB e RB; escolher de novo a que está na mão volta para o punho
	  • depois de cada golpe uma sombra desce da escolhida até dar para bater de novo; na pistola, as balas no canto e, sem bala, ele enche de novo
	  • some com o malote nas costas, no esconderijo, na gambiarra, no museu e em cima da esteira; nas cenas, some com a tela inteira
	  WeaponBar.Start(screenGui)
	  WeaponBar.Update(snapshot)    o State do servidor (os decodificadores)
	  WeaponBar.Struck(arma)        o golpe saiu (AttackInput)
	  WeaponBar.OnChange(função)    chama com a arma da mão, o visual raro dela (ou nil) e o degrau, agora e a cada troca (o botão de atacar do celular muda o desenho)
	Quem precisa do lugar ou das teclas liga o atributo HandsBusy do jogador (a esteira, o museu, a gambiarra).
	A ferramenta continua na mochila do Roblox: aqui só se pede ao Humanoid para pegar ou guardar. Quem dá e tira é o servidor.
]]

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local StarterGui = game:GetService("StarterGui")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local ArmRules = require(Shared:WaitForChild("ArmRules"))
local Config = require(Shared:WaitForChild("Config"))
local Formulas = require(Shared:WaitForChild("Formulas"))
local HudLayout = require(Shared:WaitForChild("HudLayout"))
local Locale = require(Shared:WaitForChild("Locale"))
local MenuRules = require(Shared:WaitForChild("MenuRules"))
local ShopView = require(Shared:WaitForChild("ShopView"))
local ArmPhoto = require(script.Parent:WaitForChild("ArmPhoto"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local WeaponBar = {}

local C = UI.Colors
local W = Config.UI.Weapons
local BELT = W.Belt
local POUCH = W.Pouch
local PICKED, STORED = { -7, 0.5, 0.5 }, { 0, 0.5, 0.4 } -- o desenho da arma: { giro, X, Y } da escolhida e de uma guardada sem lugar no Hang
local FIST = "Soco"
local ORDER = ShopView.Weapons() -- na ordem da loja, o punho na frente
local COLORS = Config.UI.Panel.Shop.CardColors
local KEYS: { [string]: number } = { One = 1, Two = 2, Three = 3, Four = 4, Five = 5, Six = 6, Seven = 7, Eight = 8, Nine = 9, Zero = 10 } -- (pelo nome da tecla)
local PADS: { [string]: number } = { ButtonL1 = -1, ButtonR1 = 1 }

type Slot = { Button: TextButton, Tile: Frame, Lit: Frame, Icon: ImageLabel, Loop: Frame, Heart: Frame, Gem: Frame, Shade: UIGradient, Fill: UIGradient, Ammo: TextLabel? }

local player = Players.LocalPlayer
local bar: Frame? = nil
local belt: Frame? = nil
local name: TextLabel? = nil
local slots: { [string]: Slot } = {}
local list: { string } = {} -- as armas que a pessoa tem, em ordem
local seen = "" -- as que estão no cinto agora
local spots = 0 -- quantos lugares ele tem (com o da seta)
local leaf: number? = nil -- a arma que a seta foi mostrar; nil = a página da escolhida
local tools: { [string]: Tool } = {}
local chosen = FIST
local dressed: string? = nil -- o visual raro da que está na mão
local graded = 0 -- e o degrau dela
local listeners: { (string, string?, number) -> () } = {}
local named = 0
local pouch: Frame? = nil -- a bolsinha dos decodificadores
local decoders: { MenuRules.Pocket } = {} -- os que a pessoa tem, do melhor para o comum
local drawn = "" -- o que está desenhado nela

local function wear(id: string): boolean
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not humanoid or character:GetAttribute("Knocked") == true then
		return false
	end
	local tool = tools[id]
	if tool and id ~= chosen then
		humanoid:EquipTool(tool)
	else
		humanoid:UnequipTools()
	end
	return true
end

local function pick(id: string)
	local host = bar
	if host and host.Visible and wear(id) then
		UISound.Play("UiEquip")
	end
end

---------------------------------------------------------------------
-- O desenho
---------------------------------------------------------------------

-- uma cortina que cobre de baixo até um corte reto; Offset.Y: 0.5 = nada, -0.5 = tudo
local CURTAIN = NumberSequence.new({
	NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.499, 1), NumberSequenceKeypoint.new(0.501, 0), NumberSequenceKeypoint.new(1, 0),
})
local OPEN, SHUT = 0.5, -0.5

local function curtain(host: Frame, label: string, color: Color3, alpha: number, z: number): UIGradient
	local cover = UI.create("Frame", { Name = label, Size = UDim2.fromScale(1, 1), BackgroundColor3 = color, BackgroundTransparency = alpha, Skin = false, ZIndex = z, Parent = host }, { UI.corner(W.Radius) })
	return UI.create("UIGradient", { Transparency = CURTAIN, Rotation = 90, Offset = Vector2.new(0, OPEN), Parent = cover })
end

local function run(shade: UIGradient, from: number, to: number, seconds: number)
	shade.Offset = Vector2.new(0, from)
	TweenService:Create(shade, TweenInfo.new(seconds, Enum.EasingStyle.Linear), { Offset = Vector2.new(0, to) }):Play()
end

-- o couro: tudo em quadros simples, com o contorno e a beirada das outras peças da tela
local function leather(props: { [string]: any }, color: string, radius: number): Frame
	props.BackgroundColor3, props.Skin = Color3.fromHex(color), false
	return UI.create("Frame", props, { UI.corner(radius), UI.border(C.Ink, BELT.Line), UI.lid() })
end

local function stitch(host: Instance, at: UDim2, k: number)
	UI.create("Frame", {
		Name = "Stitch", AnchorPoint = Vector2.new(0.5, 0), Position = at, Size = UDim2.fromOffset(BELT.StitchW * k, BELT.StitchH * k), BackgroundColor3 = Color3.fromHex(BELT.Stitch), Skin = false, Parent = host,
	}, { UI.corner(BELT.StitchH * k) })
end

-- a tira que passa por trás de todas, com um ponto de costura entre uma alça e outra
local function strap(count: number, size: number)
	local k = size / W.Slot
	if belt then
		belt:Destroy()
	end
	local host = leather({
		Name = "Belt", AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, -BELT.Side, 1, -BELT.Foot * k), Size = UDim2.new(1, BELT.Side * 2, 0, BELT.H * k), ZIndex = 0, Parent = bar,
	}, BELT.Color, BELT.Radius * k)
	for i = 1, count - 1 do
		stitch(host, UDim2.fromOffset(BELT.Side + i * (size + W.Gap) - W.Gap / 2, (BELT.H * 0.5 - BELT.StitchH) * k), k)
	end
	belt = host
end

-- a pedra do minério: a fivela da alça
local function setGem(slot: Slot, star: number)
	local tone = ShopView.Tone(star)
	slot.Gem.BackgroundColor3, slot.Heart.BackgroundColor3 = Color3.fromHex(tone[1]), Color3.fromHex(tone[1])
	local shine = slot.Gem:FindFirstChild("Shine")
	if shine then
		(shine :: Frame).BackgroundColor3 = Color3.fromHex(tone[2])
	end
end

local function build(id: string, order: number, size: number): Slot
	local button, text = UI.bare({ Name = id, Size = UDim2.fromOffset(size, size), AnchorPoint = Vector2.new(0, 1), Parent = bar }, "", function()
		pick(id)
	end)
	text.Visible = false
	button:SetAttribute("PressSound", "")
	local tile = UI.create("Frame", { Name = "Tile", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 1), Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Skin = false, ZIndex = 1, Parent = button })
	local k = size / W.Slot
	local loop = leather({ Name = "Loop", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 1), Size = UDim2.fromOffset(BELT.LoopW * k, BELT.LoopH * k), Parent = button }, BELT.Loop, BELT.LoopRadius * k)
	local gem = UI.create("Frame", {
		Name = "Gem", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.52), Size = UDim2.fromOffset(W.Gem * k, W.Gem * k), Rotation = 45, Skin = false, ZIndex = 2, Parent = loop,
	}, { UI.corner(3), UI.border(C.Ink, 2) })
	UI.create("Frame", { Name = "Shine", Size = UDim2.fromScale(0.5, 0.5), Skin = false, ZIndex = 2, Parent = gem }, { UI.corner(2) }) -- a face de cima
	-- a escolhida: a peça grossa de brinquedo com o miolo da cor do minério
	local lit = UI.create("Frame", { Name = "Lit", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Visible = false, ZIndex = 1, Parent = tile })
	Toy.Shadow(lit, 0.55, size * 0.1)
	local heart = UI.create("Frame", { Name = "Heart", Position = UDim2.fromScale(0.08, 0.08), Size = UDim2.fromScale(0.84, 0.84), Skin = false, ZIndex = 1, Parent = lit }, { UI.corner(W.Radius * 0.7), UI.lid() })
	Toy.Slice(lit, "Frame", "moldura", { ZIndex = 2 }, size * W.FrameScale, C.Action)
	local shade = curtain(tile, "Shade", C.Ink, 0.4, 5)
	local fill = curtain(tile, "Reload", C.Orange, 0.35, 3)
	local icon = Toy.Image(tile, "Icon", "", {
		AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(W.Icon, W.Icon), ScaleType = Enum.ScaleType.Fit, ZIndex = 4,
	})
	if UserInputService.KeyboardEnabled and not UserInputService.TouchEnabled then
		UI.label({ Name = "Key", Position = UDim2.fromOffset(-2, -5), Size = UDim2.fromOffset(W.KeyH, W.KeyH), Font = UI.TitleFont, TextColor3 = C.White, StrokeThickness = 3.5, Text = tostring(order % 10), ZIndex = 6, Parent = tile })
	end
	local ammo = nil
	if Config.Weapons[id].Magazine then
		ammo = UI.label({
			Name = "Ammo", AnchorPoint = Vector2.new(1, 1), Position = UDim2.new(1, 3, 1, 5), Size = UDim2.fromOffset(size * 0.6, W.KeyH + 4), Font = UI.TitleFont, StrokeThickness = 3.5, TextXAlignment = Enum.TextXAlignment.Right, Text = "", ZIndex = 6, Parent = tile,
		})
	end
	return { Button = button, Tile = tile, Lit = lit, Icon = icon, Loop = loop, Heart = heart, Gem = gem, Shade = shade, Fill = fill, Ammo = ammo }
end

-- guardada: enfiada na alça. Na mão: pula do cinto, cresce e acende, e a alça fica vazia atrás dela
local function dress(id: string, slot: Slot, now: boolean)
	local on = id == chosen
	if on and not now and not slot.Lit.Visible then
		UI.pulse(slot.Loop, 0.2)
	end
	slot.Lit.Visible = on
	for _, cover in { slot.Shade, slot.Fill } do
		(cover.Parent :: Frame).Visible = on
	end
	slot.Loop.ZIndex = if on then 0 else 2
	slot.Button.ZIndex = if on then 3 else 1
	local info = TweenInfo.new(if now or UI.lessMotion() then 0 else W.Time, Enum.EasingStyle.Back, Enum.EasingDirection.Out)
	TweenService:Create(slot.Tile, info, { Position = UDim2.new(0.5, 0, 1, if on then -W.Rise else 0), Size = UDim2.fromScale(if on then W.Grow else 1, if on then W.Grow else 1) }):Play()
	local size, hang = if on then W.PickIcon else W.Icon, if on then PICKED else W.Hang[id] or STORED
	TweenService:Create(slot.Icon, info, { Rotation = hang[1], Position = UDim2.fromScale(hang[2], hang[3]), Size = UDim2.fromScale(size, size) }):Play()
end

local function refreshAmmo()
	for id, slot in slots do
		local label, tool = slot.Ammo, tools[id]
		if label then
			local ammo = tool and tonumber(tool:GetAttribute("Ammo"))
			label.Text = if ammo then tostring(math.floor(ammo)) else ""
			label.TextColor3 = if ammo and ammo <= 2 then C.Orange else C.White
		end
	end
end

-- o que sai de trás: o fundo de couro, cada decodificador espiando e a frente da bolsa, costurada, com o número
local function sew(host: Frame, kinds: number, size: number, wide: number)
	local k = size / W.Slot
	leather({ Name = "Back", Position = UDim2.fromScale(0, POUCH.Back), Size = UDim2.fromScale(1, 1 - POUCH.Back), ZIndex = 1, Parent = host }, BELT.Color, BELT.LoopRadius * 1.6 * k)
	local front = leather({ Name = "Front", Position = UDim2.fromScale(0, POUCH.Front), Size = UDim2.fromScale(1, 1 - POUCH.Front), ZIndex = 3, Parent = host }, BELT.Loop, BELT.LoopRadius * 1.6 * k)
	local step = (BELT.StitchW + 4) * k -- a costura da boca
	local dots = math.floor((wide - 10 * k) / step)
	for i = 1, dots do
		stitch(front, UDim2.new(0.5, (i - (dots + 1) / 2) * step, 0, BELT.StitchH * 1.4 * k), k)
	end
	for i = 1, kinds do
		local one = decoders[i]
		local x = (i - 0.5) / kinds
		UI.icon({
			Name = one.Id, AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(x, -POUCH.Out), Size = UDim2.fromOffset(size * POUCH.Art, size * POUCH.Art), Rotation = if i % 2 == 1 then -4 else 5, ZIndex = 2, Parent = host,
		}, MenuRules.Picture({ "mi_" .. one.Icon, one.Icon }), string.sub(Locale.T("HUD_DEC_" .. one.Id), 1, 1))
		UI.label({
			Name = one.Id .. "Count", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(x, 0, 1, -size * 0.01), Size = UDim2.fromOffset(wide / kinds, size * POUCH.Num), Font = UI.TitleFont, StrokeThickness = 3.5,
			Text = "x" .. (if one.Count > 99 then "99" else tostring(one.Count)), ZIndex = 5, Parent = host,
		})
	end
end

local function place()
	local host = bar
	if not host then
		return
	end
	local touch, scale = UserInputService.TouchEnabled, UI.currentScale()
	local size = HudLayout.Slot(touch, scale)
	local arms, bag = if host.Visible then #list else 0, pouch
	local wide, room = HudLayout.Belt(Hud.Screen(Vector2.zero), if arms > 0 then spots else 0, if bag and bag.Visible then #decoders else 0)
	local tall = Vector2.new(wide, size + W.Rise)
	local at = HudLayout.Of(Hud.Screen(tall, room))
	host.Position, host.Size = UDim2.fromOffset(at.Dock.X, at.Dock.Y), UDim2.fromOffset(HudLayout.DockWidth(spots, touch, scale), tall.Y)
	Hud.Dock("Weapons", if arms > 0 or (room and not room.Up) then tall else nil, room)
	if bag and room then
		bag.Position, bag.Size = UDim2.fromOffset(at.Pouch.X + at.Pouch.W / 2, at.Pouch.Y + at.Pouch.H / 2), UDim2.fromOffset(room.W, size)
		local look = room.Kinds .. "/" .. room.W .. "/" .. size
		for _, one in decoders do
			look ..= " " .. one.Id .. one.Count
		end
		if look ~= drawn then
			drawn = look
			for _, old in bag:GetChildren() do
				if old:IsA("GuiObject") then
					old:Destroy()
				end
			end
			sew(bag, room.Kinds, size, room.W)
		end
	end
end

-- o visual raro da ferramenta (Game/RareArms), ou nil
local function lookOf(id: string): string?
	local tool = tools[id]
	local look = if tool then tool:GetAttribute("Look") else nil
	return if type(look) == "string" then look else nil
end

-- o degrau da arma: o do Soco fica no boneco (não é ferramenta)
local function starOf(id: string): number
	local tool, character = tools[id], player.Character
	local star = if tool then tool:GetAttribute("Star") elseif id == FIST and character then character:GetAttribute("Fist") else nil
	return math.clamp(tonumber(star) or 1, 1, Formulas.Stars())
end

local function sayName(id: string)
	local label = name
	if not label then
		return
	end
	named += 1
	local mine = named
	local look, star = ArmRules.Def(lookOf(id)), starOf(id)
	label.Text = UI.upper(Locale.T(if look then "ARM_" .. look.Id else "WEAPON_" .. id) .. (if star > 1 then " · " .. Locale.T("ORE_" .. Formulas.StarOre(star).Id) else ""))
	label.TextColor3 = if look then Color3.fromRGB(table.unpack(Config.Loot.Glow[look.Rarity])) else Color3.fromHex(COLORS[id] or "#FF9A2E")
	label.Position = UDim2.fromOffset(Hud.Screen().W / 2, Hud.Ledge() - 2)
	label.Visible = true
	UI.popIn(label)
	task.delay(W.NameStay, function()
		if named == mine then
			label.Visible = false
		end
	end)
end

---------------------------------------------------------------------
-- O que ele tem e o que está na mão
---------------------------------------------------------------------

local function show()
	local host = bar
	if not host then
		return
	end
	local character = player.Character
	local busy = player:GetAttribute("HandsBusy") == true
		or character == nil
		or character:GetAttribute("Hidden") == true
	local on = #list > 1 and not busy and (tonumber((character :: Model):GetAttribute("Carrying")) or 0) <= 0
	local bag = pouch :: Frame
	local held = #decoders > 0 and not busy -- com o malote ela fica: é na porta trancada que se precisa dela
	if on ~= host.Visible or held ~= bag.Visible then
		for frame, now in { [host] = on, [bag] = held } do
			if now and not frame.Visible then
				UI.popIn(frame)
			end
			frame.Visible = now
		end
		if not on and name then
			name.Visible = false
		end
		place()
	end
end

-- a seta do fim do cinto: vira a página (na última, volta para a primeira)
local more: TextButton? = nil
local function turnButton(size: number, back: boolean, turn: () -> ()): TextButton
	local button, text = UI.bare({ Name = "More", Size = UDim2.fromOffset(size, size), Position = UDim2.fromScale(1, 1), AnchorPoint = Vector2.new(1, 1), Parent = bar }, "", turn)
	text.Visible = false
	Toy.Image(button, "Arrow", "mi_seta", { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.74, 0.74), Rotation = if back then 180 else 0, ScaleType = Enum.ScaleType.Fit, ZIndex = 4 })
	return button
end

local refresh: () -> ()
refresh = function()
	local host = bar
	if not host then
		return
	end
	table.clear(tools)
	local character, backpack = player.Character, player:FindFirstChildOfClass("Backpack")
	local hand = FIST
	for _, holder in { backpack or false, character or false } :: { any } do
		for _, tool in if holder then holder:GetChildren() else {} do
			local id = tool:IsA("Tool") and tool:GetAttribute("WeaponId")
			if type(id) == "string" and Config.Weapons[id] then
				tools[id] = tool
				hand = if holder == character then id else hand
			end
		end
	end
	local now = {}
	for _, id in ORDER do
		if id == FIST or tools[id] then
			table.insert(now, id)
		end
	end
	local look, star = lookOf(hand), starOf(hand)
	local swapped = hand ~= chosen or look ~= dressed or star ~= graded
	if hand ~= chosen then
		leaf = nil -- trocou de arma: o cinto vira para ela
	end
	local first, last, paged = HudLayout.Page(Hud.Screen(Vector2.zero), #now, leaf or table.find(now, hand) or 1)
	local key = table.concat(now, " ", first, last)
	local changed = key ~= seen or #now ~= #list
	list = now
	if changed then
		for _, slot in slots do
			slot.Button:Destroy()
		end
		table.clear(slots)
		seen, spots = key, last - first + (if paged then 2 else 1)
		local touch, scale = UserInputService.TouchEnabled, UI.currentScale()
		local size = HudLayout.Slot(touch, scale)
		strap(spots, size)
		for i = first, last do
			local slot = build(list[i], i, size)
			slot.Button.Position = UDim2.new(0, (i - first) * (size + W.Gap), 1, 0)
			slots[list[i]] = slot
		end
		if more then
			more:Destroy()
			more = nil
		end
		if paged then
			more = turnButton(size, last == #list, function()
				leaf = if last == #list then 1 else last + 1
				refresh()
			end)
		end
	end
	chosen, dressed, graded = hand, look, star
	for id, slot in slots do
		local grade = starOf(id)
		ArmPhoto.Set(slot.Icon, id, grade, lookOf(id))
		setGem(slot, grade)
		dress(id, slot, changed)
	end
	refreshAmmo()
	show()
	if changed then
		place()
	end
	if swapped then
		if host.Visible then
			sayName(hand)
		end
		for _, listener in listeners do
			listener(hand, look, star)
		end
	end
end

local queued = false
local function later() -- trocar de arma tira uma da mão e põe outra: olha uma vez só, no fim
	if not queued then
		queued = true
		task.defer(function()
			queued = false
			refresh()
		end)
	end
end

local function watchTool(tool: Instance)
	if tool:IsA("Tool") and not tool:GetAttribute("BarWatched") then
		tool:SetAttribute("BarWatched", true)
		tool:GetAttributeChangedSignal("Ammo"):Connect(function()
			refreshAmmo()
			local id = tool:GetAttribute("WeaponId")
			local slot, def = slots[id :: any], Config.Weapons[id :: any]
			if slot and def and def.Reload and tool:GetAttribute("Ammo") == 0 then
				local reload = Formulas.WeaponReload(id :: any, starOf(id :: any))
				run(slot.Fill, OPEN, SHUT, reload) -- sem bala: a cor sobe enquanto recarrega
				task.delay(reload, function()
					slot.Fill.Offset = Vector2.new(0, OPEN)
				end)
			end
		end)
	end
end

local function watch(holder: Instance)
	for _, child in holder:GetChildren() do
		watchTool(child)
	end
	holder.ChildAdded:Connect(function(child)
		watchTool(child)
		later()
	end)
	holder.ChildRemoved:Connect(later)
end

local function onCharacter(character: Model)
	watch(character)
	for _, attribute in { "Carrying", "Hidden" } do
		character:GetAttributeChangedSignal(attribute):Connect(show)
	end
	character:GetAttributeChangedSignal("Fist"):Connect(later) -- o Soco subiu de degrau
	local backpack = player:WaitForChild("Backpack", 10)
	if backpack then
		watch(backpack)
	end
	refresh()
end

---------------------------------------------------------------------
-- Entradas
---------------------------------------------------------------------

function WeaponBar.Struck(id: string)
	local slot, def = slots[id], Config.Weapons[id]
	if slot and def then
		run(slot.Shade, SHUT, OPEN, Formulas.WeaponWait(id, starOf(id)))
		UI.pulse(slot.Button, 0.08)
	end
end

function WeaponBar.Update(snapshot: any)
	local before = 0
	for _, one in decoders do
		before += one.Count
	end
	local had = decoders
	decoders = MenuRules.Decoders(snapshot)
	local now, same = 0, #had == #decoders
	for i, one in decoders do
		now += one.Count
		same = same and had[i].Id == one.Id and had[i].Count == one.Count
	end
	if same then
		return
	end
	show()
	place()
	if pouch and pouch.Visible and now ~= before then
		UI.pulse(pouch, POUCH.Hop)
	end
end

function WeaponBar.OnChange(listener: (string, string?, number) -> ())
	table.insert(listeners, listener)
	listener(chosen, dressed, math.max(1, graded))
end

function WeaponBar.Start(gui: ScreenGui)
	-- a barra cinza do Roblox sai: as teclas dos números passam a ser daqui
	task.spawn(function()
		while not pcall(function()
			StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.Backpack, false)
		end) do
			task.wait(0.5)
		end
	end)
	bar = UI.create("Frame", { Name = "WeaponBar", BackgroundTransparency = 1, Visible = false, Parent = gui })
	UI.autoScale(bar :: Frame)
	pouch = UI.create("Frame", { Name = "Pouch", AnchorPoint = Vector2.new(0.5, 0.5), BackgroundTransparency = 1, Visible = false, ZIndex = 2, Parent = gui })
	UI.autoScale(pouch :: Frame)
	name = UI.label({ Name = "WeaponName", AnchorPoint = Vector2.new(0.5, 1), Size = UDim2.fromOffset(420, W.NameH), Font = UI.TitleFont, StrokeThickness = 3.5, Text = "", Visible = false, ZIndex = 3, Parent = gui })
	UI.autoScale(name :: TextLabel)
	player:GetAttributeChangedSignal("HandsBusy"):Connect(show)
	player.CharacterAdded:Connect(onCharacter)
	if player.Character then
		task.spawn(onCharacter, player.Character)
	end
	-- outra tela, outro tamanho de quadradinho (no toque ele tem um mínimo): monta de novo
	gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(function()
		seen = ""
		refresh()
	end)
	UserInputService.InputBegan:Connect(function(input: InputObject, taken: boolean)
		if taken or not (bar and bar.Visible) or UserInputService:GetFocusedTextBox() ~= nil then
			return
		end
		local number, step = KEYS[input.KeyCode.Name], PADS[input.KeyCode.Name]
		if number and list[number] then
			pick(list[number])
		elseif step and GuiService.SelectedObject == nil then
			local at = table.find(list, chosen) or 1
			local id = list[(at - 1 + step) % #list + 1]
			if id ~= chosen then
				pick(id)
			end
		end
	end)
end

return WeaponBar
