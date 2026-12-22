-- Uma vitrine por sessão de compra. Só a seleção atual monta um modelo.
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Config = require(Shared:WaitForChild("Config"))
local View = require(Shared:WaitForChild("ShopView"))
local Builder = require(Shared:WaitForChild("WeaponBuilder"))
local Input = game:GetService("UserInputService")
local Gui = game:GetService("GuiService")
local Tweens = game:GetService("TweenService")
local UISound = require(script.Parent.UISound)
local Locale = require(Shared:WaitForChild("Locale"))

local UI = require(script.Parent:WaitForChild("UIKit"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))

local C = UI.Colors
local P = Config.UI.Panel
local S = P.Shop

local JunkShop = {}

-- nomes dos arquivos de avenida/art/icons (chaves de AssetIds)
local WEAPON_ICON = {
	Soco = "soco",
	Chinelo = "chinelo",
	TacoMadeira = "taco_madeira",
	PeDeCabra = "pe_de_cabra",
	Estilingue = "estilingue",
	TacoAluminio = "taco_aluminio",
	Pistola = "pistola",
}
local PISTON_ICON = { Ferro = "pistao_ferro", Aco = "pistao_aco", Blindado = "pistao_blindado" }
local DECODER_ICON = { Comum = "decod_comum", Raro = "decod_raro", Epico = "decod_epico" }

local latest: any = nil
local state: any = nil
local first = true
local palette = Config.UI.Comic
local ink = Color3.fromHex(palette.Ink)
local panel = Color3.fromHex(palette.Panel)
local slot = Color3.fromHex(palette.Slot)
local paper = Color3.fromHex(palette.Paper)
local yellow = Color3.fromHex(palette.Action)
local green = Color3.fromHex(palette.Gain)
local number = Enum.Font.BuilderSansExtraBold
local title = Enum.Font.Bangers
local T = Locale.T
local categories = {
	{ kind = "Weapon", tab = "TAB_WEAPONS", defs = Config.Weapons, icons = WEAPON_ICON, order = "Index" },
	{ kind = "Piston", tab = "TAB_PISTONS", defs = Config.Pistons, icons = PISTON_ICON, order = "Points" },
	{ kind = "Decoder", tab = "TAB_DECODERS", defs = Config.Decoders, icons = DECODER_ICON, order = "Points" },
}

local function itemName(kind: string, id: string)
	if kind == "Weapon" then
		return T("WEAPON_" .. id)
	elseif kind == "Piston" then
		return T("HUD_PIS_" .. id)
	end
	return T("HUD_DEC_" .. id)
end

local function sortedIds(table_: { [string]: any }, key: string): { string }
	local ids = {}
	for id, def in table_ do
		if def.Enabled then
			table.insert(ids, id)
		end
	end
	table.sort(ids, function(a, b)
		return table_[a][key] < table_[b][key]
	end)
	return ids
end

-- ponto do balcão: guardado do prompt que abriu o painel; senão busca recursiva (o Attachment fica dentro do balcão)
local cachedPoint: Attachment? = nil
local warned = false

local function shopPoint(): Attachment?
	if cachedPoint and cachedPoint.Parent then
		return cachedPoint
	end
	local map = workspace:FindFirstChild("Map")
	local shop = map and map:FindFirstChild("JunkShop")
	local point = shop and shop:FindFirstChild("PromptPoint", true)
	if point and point:IsA("Attachment") then
		cachedPoint = point
		return point
	end
	return nil
end

-- sem o ponto do balcão não dá para medir a distância: não fecha sozinho (avisa uma vez)
local function nearShop(): boolean
	local point = shopPoint()
	local root = PanelKit.RootPart()
	if not point then
		if not warned then
			warned = true
			warn("[JunkShop] PromptPoint não encontrado: o painel não fecha por distância")
		end
		return true
	end
	if not root then
		return false
	end
	return (root.Position - point.WorldPosition).Magnitude <= Config.Economy.ShopRadius
end

local function block(parent, name, pos, size, color, layer)
	return UI.create("Frame", {
		Name = name, Position = pos, Size = size, BackgroundColor3 = color,
		BorderSizePixel = 0, ZIndex = layer or 4, Parent = parent,
	}, { UI.corner(12), UI.border(ink, 2) })
end

local function label(parent, name, pos, size, text, color, font, maxSize)
	local item = UI.create("TextLabel", {
		Name = name, Position = pos, Size = size, Text = text, TextScaled = true,
		TextColor3 = color, BackgroundTransparency = 1, Font = font or number,
		ZIndex = 7, Parent = parent,
	}, { UI.create("UITextSizeConstraint", { MinTextSize = 12, MaxTextSize = maxSize or 24 }) })
	return item
end

local function button(parent, name, pos, size, text, fn)
	local b, caption = UI.button({
		Name = name, Position = pos, Size = size, BackgroundColor3 = slot, Parent = parent, ZIndex = 5,
	}, text, fn)
	b:FindFirstChildOfClass("UIGradient"):Destroy()
	caption:FindFirstChildOfClass("UIStroke"):Destroy()
	caption.Font = number
	caption.TextColor3 = paper
	UI.create("UITextSizeConstraint", { MinTextSize = 12, MaxTextSize = 24, Parent = caption })
	return b, caption
end

local function equipped()
	local character = Players.LocalPlayer.Character
	local tool = character and character:FindFirstChildOfClass("Tool")
	local id = tool and tool:GetAttribute("WeaponId")
	return if id and Config.Weapons[id] then id else "Soco"
end

local function showModel(s)
	if s.preview then
		s.preview:Destroy()
	end
	local area = s.stage
	local def, id = categories[s.tab], s.id
	local rotate = s.tab == 1 and id ~= "Soco"
	s.spin.Visible = rotate
	local item
	if not rotate then
		item = UI.icon({
			Name = "ItemIcon", Size = UDim2.fromScale(0.82, 0.86), ZIndex = 6, Parent = area,
		}, AssetIds[def.icons[id]], itemName(def.kind, id))
	else
		item = UI.create("ViewportFrame", {
			Name = "Weapon", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1,
			Ambient = Color3.fromRGB(184, 183, 204), LightColor = paper,
			LightDirection = Vector3.new(-0.5, -0.9, -1), Active = true, ZIndex = 6, Parent = area,
		})
		local camera = UI.create("Camera", { FieldOfView = 32, Parent = item })
		item.CurrentCamera = camera
		local model = Builder.Weapon(id)
		model.Parent = item
		local center, size = model:GetBoundingBox()
		local anchor = center:ToObjectSpace(model:GetPivot())
		local axis = if size.Y > size.X and size.Y > size.Z then CFrame.Angles(0, 0, -math.pi / 2)
			elseif size.Z > size.X then CFrame.Angles(0, math.pi / 2, 0) else CFrame.identity
		local yaw = 0.24
		local function render()
			local px = item.AbsoluteSize
			local aspect = math.clamp(px.X / math.max(1, px.Y), 0.5, 1.55)
			local distance = size.Magnitude * (0.51 / (math.tan(math.rad(16)) * aspect) + 0.1)
			camera.CFrame = CFrame.new(0, 0, distance)
			model:PivotTo(CFrame.Angles(-0.28, yaw, 0.44) * axis * anchor)
		end
		render()
		item:GetPropertyChangedSignal("AbsoluteSize"):Connect(render)
		local drag, startX, startYaw
		item.InputBegan:Connect(function(event)
			if event.UserInputType == Enum.UserInputType.MouseButton1 or event.UserInputType == Enum.UserInputType.Touch then
				drag, startX, startYaw = event, event.Position.X, yaw
			end
		end)
		item.InputChanged:Connect(function(event)
			if drag and (event == drag or event.UserInputType == Enum.UserInputType.MouseMovement) then
				yaw = startYaw + (event.Position.X - startX) * 0.025
				render()
			end
		end)
		item.InputEnded:Connect(function(event)
			if event == drag or event.UserInputType == Enum.UserInputType.MouseButton1 then
				drag = nil
			end
		end)
	end
	s.preview = item
	item.AnchorPoint = Vector2.new(0.5, 0.5)
	local goal = UDim2.fromScale(0.5, 0.5)
	if UI.reduced() or s.intro then
		item.Position = goal
	else
		item.Position = UDim2.fromScale(0.5, -0.55)
		Tweens:Create(item, TweenInfo.new(S.Drop, Enum.EasingStyle.Back), { Position = goal }):Play()
	end
end

local function showStats(s, id)
	local using = equipped()
	local before = View.Stats(latest, using, false)
	local after = View.Stats(latest, id, true)
	s.versus.Text = T("SHOP_AGAINST", { name = T("WEAPON_" .. using) })
	for i, row in s.rows do
		local delta = View.Delta(i, before[i], after[i])
		local color = if delta > 0 then green elseif delta < 0 then C.Orange else paper
		row.value.TextColor3 = color
		row.value.Text = string.format("%g → %g", before[i], after[i]) .. (if i == 3 then " s" else "")
		local max = math.max(before[i], after[i], 0.01)
		row.fill.Size = UDim2.fromScale(after[i] / max, 1)
		row.fill.BackgroundColor3 = color
		row.mark.Position = UDim2.fromScale(before[i] / max, 0)
	end
end

local function refresh()
	local s = state
	if not s or not s.id or not latest then
		return
	end
	local def, id = categories[s.tab], s.id
	local weapon = s.tab == 1
	local action = View.Action(latest, def.kind, id)
	s.wallet.Text = "$" .. PanelKit.Full(latest.Wallet)
	s.parts.Text = T("SHOP_COST_PARTS", { n = PanelKit.Full(latest.Parts) })
	s.name.Text = itemName(def.kind, id)
	s.stats.Visible = weapon
	s.points.Visible = not weapon
	if weapon then
		local stars = latest.Weapons[id] or 0
		s.quote.Text = T("SHOP_MECH_" .. id)
		s.rating.Text = string.rep("★", stars) .. string.rep("☆", Config.Stars.MaxTest - stars)
		showStats(s, id)
	else
		local counts = (if s.tab == 2 then latest.Pistons else latest.Decoders) or {}
		s.quote.Text = T("SHOP_HAVE", { n = counts[id] or 0 })
		s.rating.Text = T(def.tab)
		s.points.Text = T(if s.tab == 2 then "SHOP_POINTS" else "SHOP_DEC_POINTS", { n = def.defs[id].Points })
	end
	s.cost.Text = if action.Money > 0 then "$" .. PanelKit.Full(action.Money) else ""
	s.note.Text = if action.Plan then T(action.Plan) elseif action.Parts > 0 then T("SHOP_COST_PARTS", { n = action.Parts }) else ""
	s.note.TextColor3 = if action.Plan == "SHOP_PLAN_OK" then green else paper
	local text = T(action.Key, { n = PanelKit.Full(action.Missing) })
	PanelKit.Style(s.buy, s.caption, if action.Enabled then "green" else "gray", text)
	s.buy.BackgroundColor3 = if action.Enabled then yellow else C.Gray
	s.caption.TextColor3 = if action.Enabled then ink else C.White
end

local function choose(s, id)
	if s.id == id then
		return
	end
	s.stamp.Visible = false
	s.id = id
	for key, entry in s.entries do
		local selected = key == id
		entry.button.BackgroundColor3 = if selected then yellow else slot
		entry.text.TextColor3 = if selected then ink else paper
	end
	s.buy.NextSelectionLeft = s.entries[id].button
	showModel(s)
	refresh()
end

-- No telefone em pé, a seleção vira uma faixa horizontal acima da vitrine.
local function layout(s)
	local catalog = s.list.Parent
	local narrow = catalog.AbsoluteSize.X < 580
	local hero, details = catalog.Showcase, catalog.Compare
	s.list.ScrollingDirection = if narrow then Enum.ScrollingDirection.X else Enum.ScrollingDirection.Y
	s.list.AutomaticCanvasSize = if narrow then Enum.AutomaticSize.X else Enum.AutomaticSize.Y
	s.list.Size = if narrow then UDim2.new(1, 0, 0, 62) else UDim2.fromScale(0.27, 1)
	for _, entry in s.entries do
		local i = entry.index - 1
		entry.button.Position = if narrow then UDim2.fromOffset(4 + i * 174, 4) else UDim2.fromOffset(4, 4 + i * 56)
		entry.button.Size = if narrow then UDim2.fromOffset(165, 48) else UDim2.new(1, -18, 0, 48)
	end
	hero.Position = if narrow then UDim2.fromOffset(0, 66) else UDim2.fromScale(0.27, 0)
	hero.Size = if narrow then UDim2.new(1, 0, 0.5, -43) else UDim2.new(0.39, -10, 1, 0)
	details.Position = if narrow then UDim2.new(0, 0, 0.5, 31) else UDim2.fromScale(0.66, 0)
	details.Size = if narrow then UDim2.new(1, 0, 0.5, -31) else UDim2.fromScale(0.34, 1)
	local header = s.Shell.Header
	for _, obj in header:GetChildren() do
		if obj.Name == "Stripe" then
			obj.Visible = not narrow
		end
	end
	header.Title.Position = if narrow then UDim2.fromOffset(10, 8) else UDim2.new(0.19, 0, 0, 8)
	header.Title.Size = UDim2.new(if narrow then 0.42 else 0.29, -8, 1, -16)
	s.wallet.Position = if narrow then UDim2.fromScale(0.42, 0.18) else UDim2.fromScale(0.48, 0.18)
	s.parts.Position = if narrow then UDim2.fromScale(0.63, 0.18) else UDim2.fromScale(0.69, 0.18)
end

local function selectTab(s, index)
	if s.tab == index then
		return
	end
	s.tab, s.id = index, nil
	for i, tab in s.tabs do
		tab.button.BackgroundColor3 = if i == index then yellow else slot
		tab.text.TextColor3 = if i == index then ink else paper
	end
	for _, entry in s.entries do
		entry.button:Destroy()
	end
	s.entries = {}
	local def = categories[index]
	local ids = sortedIds(def.defs, def.order)
	local prev = s.tabs[index].button
	for i, id in ids do
		local b, caption = button(s.list, id, UDim2.fromOffset(4, 4 + (i - 1) * 56), UDim2.new(1, -18, 0, 48), itemName(def.kind, id), function()
			choose(s, id)
		end)
		b:SetAttribute("PressSound", "UiEquip")
		b.NextSelectionRight = s.buy
		b.NextSelectionUp = prev
		prev.NextSelectionDown = b
		prev = b
		caption.Position = UDim2.fromOffset(48, 2)
		caption.Size = UDim2.new(1, -54, 1, -4)
		caption.TextXAlignment = Enum.TextXAlignment.Left
		caption.TextWrapped = true
		UI.icon({
			Name = "Icon", Position = UDim2.fromOffset(5, 5), Size = UDim2.fromOffset(38, 38), Parent = b, ZIndex = 6,
		}, AssetIds[def.icons[id]], "")
		s.entries[id] = { button = b, text = caption, index = i }
	end
	layout(s)
	s.list.CanvasPosition = Vector2.zero
	s.buy.NextSelectionUp = s.tabs[index].button
	choose(s, if index == 1 then "Chinelo" else ids[1])
end
local function buildShowcase(s, host)
	local hero = block(host, "Showcase", UDim2.fromScale(0.27, 0), UDim2.new(0.39, -10, 1, 0), yellow)
	hero.ClipsDescendants = true
	UI.create("UIGradient", {
		Color = ColorSequence.new(Color3.new(1, 1, 1), Color3.fromRGB(255, 134, 60)),
		Rotation = 80, Parent = hero,
	})
	for i = 1, 12 do
		UI.create("Frame", {
			Name = "Ray", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5),
			Size = UDim2.fromScale(2, 0.028), Rotation = i * 15, BackgroundColor3 = paper,
			BorderSizePixel = 0, BackgroundTransparency = 0.63, Parent = hero, ZIndex = 4,
		})
	end
	s.name = label(hero, "ItemName", UDim2.fromOffset(7, 4), UDim2.new(1, -14, 0.16, 0), "", ink, title, 42)
	s.rating = label(hero, "Stars", UDim2.fromScale(0, 0.18), UDim2.fromScale(1, 0.09), "", ink)
	-- Consome o fim do arrasto aqui para não acionar o botão de fundo do painel.
	s.stage = UI.create("TextButton", {
		Text = "", Selectable = false, AutoButtonColor = false,
		Name = "Stage", Position = UDim2.fromScale(0, 0.25), Size = UDim2.fromScale(1, 0.52),
		BackgroundTransparency = 1, ZIndex = 5, Parent = hero,
	})
	s.spin = label(hero, "Spin", UDim2.fromScale(0, 0.74), UDim2.fromScale(1, 0.075), T("SHOP_SWIPE"), ink, number, 15)
	local strip = block(hero, "Mechanic", UDim2.new(0, 6, 0.83, 0), UDim2.new(1, -12, 0.17, -6), ink, 6)
	s.quote = label(strip, "Quote", UDim2.fromOffset(5, 0), UDim2.new(1, -10, 1, 0), "", paper, number, 18)
	s.quote.TextWrapped = true
	s.stamp = block(hero, "Owned", UDim2.fromScale(0.16, 0.4), UDim2.fromScale(0.68, 0.26), green, 10)
	s.stamp.Rotation = -10
	s.stamp.Visible = false
	label(s.stamp, "Stamp", UDim2.fromOffset(4, 3), UDim2.new(1, -8, 1, -6), T("SHOP_STAMP"), ink, title, 52)
end

local function buildDetails(s, host)
	local right = block(host, "Compare", UDim2.fromScale(0.66, 0), UDim2.fromScale(0.34, 1), slot)
	local top = UDim2.new(1, -20, 1, -109)
	s.points = label(right, "Points", UDim2.fromOffset(10, 5), top, "", paper, title, 34)
	s.points.TextWrapped = true
	s.stats = UI.create("Frame", {
		Name = "Stats", Position = UDim2.fromOffset(10, 5), Size = top,
		BackgroundTransparency = 1, Parent = right, ZIndex = 5,
	})
	s.versus = label(s.stats, "Against", UDim2.fromScale(0, 0), UDim2.fromScale(1, 0.17), "", yellow)
	for i, key in { "SHOP_DAMAGE", "SHOP_REACH", "SHOP_WAIT" } do
		local y = 0.18 + (i - 1) * 0.27
		local name = label(s.stats, key, UDim2.fromScale(0, y), UDim2.fromScale(0.43, 0.18), T(key), paper, number, 19)
		name.TextXAlignment = Enum.TextXAlignment.Left
		local value = label(s.stats, "Value", UDim2.fromScale(0.44, y), UDim2.fromScale(0.56, 0.18), "", paper, number, 21)
		value.TextXAlignment = Enum.TextXAlignment.Right
		local track = UI.create("Frame", {
			Name = "Track", Position = UDim2.fromScale(0, y + 0.19), Size = UDim2.fromScale(1, 0.048),
			BackgroundColor3 = ink, BorderSizePixel = 0, ZIndex = 6, Parent = s.stats,
		})
		local fill = UI.create("Frame", { Name = "Bar", BorderSizePixel = 0, Parent = track })
		local mark = UI.create("Frame", {
			Name = "Current", Size = UDim2.new(0, 3, 1, 0), AnchorPoint = Vector2.new(1, 0),
			BorderSizePixel = 0, BackgroundColor3 = ink, ZIndex = 3, Parent = track,
		})
		s.rows[i] = { value = value, fill = fill, mark = mark }
	end
	s.cost = label(right, "Cost", UDim2.new(0, 8, 1, -102), UDim2.new(1, -16, 0, 25), "", yellow)
	s.note = label(right, "Requirement", UDim2.new(0, 8, 1, -79), UDim2.new(1, -16, 0, 18), "", paper, number, 16)
	s.buy, s.caption = button(right, "Primary", UDim2.new(0, 9, 1, -56), UDim2.new(1, -18, 0, 47), "", function()
		local id, tab = s.id, s.tab
		local action = View.Action(latest, categories[tab].kind, id)
		if action.Enabled and PanelKit.Buy(s.buy, action.Kind, id, latest) and state == s and s.id == id and s.tab == tab then
			refresh()
			s.stamp.Visible = true
			UI.popIn(s.stamp)
			task.delay(0.8, function()
				if state == s then
					s.stamp.Visible = false
				end
			end)
		end
	end)
end

local function shutter(s)
	local shell = s.Shell
	local scrim = shell.Panel.Parent
	local duration = if first then S.First else S.Again
	first = false
	local cover = UI.create("TextButton", {
		Name = "Skip", Text = "", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1,
		AutoButtonColor = false, Selectable = false, ZIndex = 20, Parent = scrim,
	})
	local door = block(cover, "Steel", UDim2.fromScale(0, 0), UDim2.fromScale(1, 1), panel)
	for i = 0, 9 do
		local slat = UI.create("Frame", {
			Name = "Slat", Position = UDim2.fromScale(0, i / 10), Size = UDim2.new(1, 0, 0.1, -3),
			BorderSizePixel = 0, BackgroundColor3 = slot, Parent = door,
		}, { UI.shine() })
		if i == 9 then
			slat.BackgroundColor3 = yellow
		end
	end
	local sign = block(door, "Sign", UDim2.fromScale(0.29, 0.37), UDim2.fromScale(0.42, 0.24), yellow)
	sign.Rotation = -4
	label(sign, "Title", UDim2.fromScale(0.03, 0.03), UDim2.fromScale(0.94, 0.94), T("SHOP_TITLE"), ink, title, 80)
	local function reveal()
		if state ~= s or not s.intro then
			return
		end
		s.intro = false
		cover:Destroy()
		shell.Panel.Interactable = true
		if Input.PreferredInput == Enum.PreferredInput.Gamepad or Gui:IsTenFootInterface() then
			Gui.SelectedObject = s.buy
		end
	end
	shell.Panel.Interactable = false
	cover.Activated:Connect(reveal)
	UISound.Play("ShutterUp")
	if UI.reduced() then
		reveal()
		return
	end
	local beat = if duration == S.First then 0.14 else 0
	door.Position = UDim2.fromScale(0, -0.05)
	Tweens:Create(door, TweenInfo.new(beat, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Position = UDim2.new() }):Play()
	task.delay(beat, function()
		if state ~= s or not s.intro then
			return
		end
		local up = Tweens:Create(door, TweenInfo.new(duration - beat, Enum.EasingStyle.Quart, Enum.EasingDirection.InOut), {
			Position = UDim2.fromScale(0, -1.03),
		})
		up.Completed:Once(reveal)
		up:Play()
	end)
end

function JunkShop.Close()
	if state then
		state.Shell.Close()
	end
end

function JunkShop.Update(snapshot: any)
	latest = snapshot
	if state then
		refresh()
	end
end

function JunkShop.Open(snapshot: any)
	if type(snapshot) ~= "table" then
		return
	end
	latest = snapshot
	local s = { entries = {}, tabs = {}, rows = {}, intro = true }
	local shell = PanelKit.Shell({
		Name = "JunkShop", Width = S.W, Height = S.H, Native = true,
		Title = T("SHOP_TITLE"), HeaderColor = slot,
		OnClose = function()
			if state == s then
				state = nil
			end
		end,
	})
	s.Shell = shell
	state = s
	shell.Panel.BackgroundColor3 = panel
	local header = shell.Header
	header.CloseButton.BackgroundColor3 = Color3.fromHex(palette.Danger)
	for i = 1, 4 do
		UI.create("Frame", {
			Name = "Stripe", Position = UDim2.new(0.034 * i, 0, 0.2, 0), Size = UDim2.fromScale(0.018, 0.6),
			Rotation = 22, BackgroundColor3 = yellow, BackgroundTransparency = 0.82 - 0.17 * i,
			BorderSizePixel = 0, ZIndex = 4, Parent = header,
		})
	end
	header.Title.Font = title
	header.Title.TextColor3 = yellow
	header.Title.Size = UDim2.new(0.29, -8, 1, -16)
	header.Title.Position = UDim2.new(0.19, 0, 0, 8)
	s.wallet = label(header, "Wallet", UDim2.fromScale(0.48, 0.18), UDim2.fromScale(0.21, 0.64), "", green)
	s.parts = label(header, "Parts", UDim2.fromScale(0.69, 0.18), UDim2.fromScale(0.2, 0.64), "", paper)

	local body = shell.Body
	for i, def in categories do
		local b, caption = button(body, "Tab" .. i, UDim2.new((i - 1) / 3, 3, 0, 0), UDim2.new(1 / 3, -8, 0, S.TabH), T(def.tab), function()
			selectTab(s, i)
		end)
		b:SetAttribute("PressSound", "UiTab")
		s.tabs[i] = { button = b, text = caption }
	end
	local offset = S.TabH + S.TabGap
	local host = UI.create("Frame", {
		Name = "Catalog", Position = UDim2.fromOffset(0, offset), Size = UDim2.new(1, 0, 1, -offset),
		BackgroundTransparency = 1, Parent = body, ZIndex = 4,
	})
	s.list = PanelKit.Scroller({ Name = "Items", Size = UDim2.fromScale(0.27, 1), Parent = host, ZIndex = 4 })
	buildShowcase(s, host)
	buildDetails(s, host)
	host:GetPropertyChangedSignal("AbsoluteSize"):Connect(function()
		if state == s then
			layout(s)
		end
	end)
	selectTab(s, 1)
	shutter(s)
	task.spawn(function()
		while state == s do
			task.wait(P.CheckEvery)
			if state == s and not nearShop() then
				shell.Close()
			end
		end
	end)
end

function JunkShop.Start(onTriggered: (() -> ())?)
	local me = Players.LocalPlayer
	ProximityPromptService.PromptTriggered:Connect(function(prompt: ProximityPrompt, who: Player)
		if who ~= me or prompt:GetAttribute("ObjectKey") ~= "PROMPT_JUNKSHOP" then
			return
		end
		local parent = prompt.Parent
		if parent and parent:IsA("Attachment") then
			cachedPoint = parent
		end
		if onTriggered then
			onTriggered()
		else
			JunkShop.Open(latest)
		end
	end)
end

return JunkShop
