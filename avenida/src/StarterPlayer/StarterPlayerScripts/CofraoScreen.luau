--[[
	CofraoScreen (ModuleScript em StarterPlayer > StarterPlayerScripts): só o desenho da placa do Banco Cofrão. Quem decide quando ela aparece, o que
	mostra e o que vai ao servidor é o CofraoGame. É uma placa só, sempre no mesmo lugar (o pé da tela, em cima das armas), com uma contagem por vez:
	  "Drill"  a furadeira: quantos segundos faltam para a porta abrir, quantos estão ajudando, o mostrador do calor e o botão ESFRIAR
	  "Clock"  o cofre aberto: os segundos até a porta fechar, quanto já está no malote e as pilhas que faltam. Para quem não pode levar nada, no lugar
	           do malote, o que falta: a arma do golpe ou o tutorial
	  "Rest"   descansando: BANCO ABRE EM 4:32
	  • CofraoScreen.Build(parent, onCool) -> a placa:
	      Views                                     os três quadros, pelo nome
	      Show(which?)                              troca o que se vê (nil = nada); Which() diz qual está na tela
	      Place(tela, pe)                           a tela (Hud.Screen) e onde fica o pé da placa, em pixels; o HudLayout.Plate acha o lugar
	      Drill(left, progress, heat, crew, boil)   o estado da furadeira
	      Clock(left, seconds, mask, barred?)       o relógio do cofre; barred = a chave do aviso de quem não pode (o atributo CofraoBarred)
	      Rest(left)                                quanto falta para o banco abrir
	      Press(ok)                                 o ESFRIAR apertado: valeu ou não
	      Keys(kind)                                "keyboard" (E), "gamepad" (X) ou "touch" (sem legenda)
	  Pode chamar tudo a cada quadro: só o que mudou é redesenhado.
	Tamanhos em Config.CofraoLook, na tela de referência (1280 x 720): o UIKit.autoScale ajusta ao celular.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Config = require(Shared:WaitForChild("Config"))
local CofraoRules = require(Shared:WaitForChild("CofraoRules"))
local Format = require(Shared:WaitForChild("Format"))
local HudLayout = require(Shared:WaitForChild("HudLayout"))
local LevelRules = require(Shared:WaitForChild("LevelRules"))
local Locale = require(Shared:WaitForChild("Locale"))
local NoteRules = require(Shared:WaitForChild("NoteRules"))
local ShopView = require(Shared:WaitForChild("ShopView"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local CofraoScreen = {}

local L = Config.CofraoLook
local P = L.Plate
local C = UI.Colors
local MIDDLE = Vector2.new(0.5, 0.5)
local ARROWS = 1.4 -- setas por segundo na barra, com uma pessoa furando
local PILES = { Nota = C.Green, Moeda = C.Gold, Ouro = C.Orange } -- a cor de cada pilha nas pastilhas

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

local function comma(n: number): string
	return Format.Number(n, if n % 1 == 0 then 0 else 1, "", if Locale.Language() == "pt" then "," else ".")
end

---------------------------------------------------------------------
-- As peças
---------------------------------------------------------------------

-- uma peça lisa e redonda: o centro (x, y) e o tamanho, em partes do quadro
local function blob(parent: Instance, name: string, x: number, y: number, w: number, h: number, color: Color3, z: number, turn: number?): Frame
	return UI.create("Frame", {
		Name = name, AnchorPoint = MIDDLE, Position = UDim2.fromScale(x, y), Size = UDim2.fromScale(w, h), BackgroundColor3 = color, BorderSizePixel = 0, Rotation = turn or 0, ZIndex = z, Skin = false, Parent = parent,
	}, { UI.create("UICorner", { CornerRadius = UDim.new(0.5, 0) }) })
end

-- a gota: um disco com um bico. De pé e laranja, é o fogo do mostrador; azul, a água do botão
local function drop(parent: Instance, name: string, at: UDim2, size: number, color: Color3, inner: Color3, z: number): Frame
	local holder = UI.create("Frame", { Name = name, AnchorPoint = MIDDLE, Position = at, Size = UDim2.fromOffset(size, size), BackgroundTransparency = 1, ZIndex = z, Parent = parent })
	for i, one in { { 1.16, C.Ink }, { 1, color }, { 0.52, inner } } do
		local k, tint = one[1] :: number, one[2] :: Color3
		local y = 0.62 + (1 - k) * 0.12
		blob(holder, "Round" .. i, 0.5, y, 0.7 * k, 0.7 * k, tint, z)
		local tip = blob(holder, "Tip" .. i, 0.5, y - 0.2 * k, 0.5 * k, 0.5 * k, tint, z, 45);
		(tip:FindFirstChildOfClass("UICorner") :: UICorner).CornerRadius = UDim.new(0.14, 0)
	end
	return holder
end

-- uma pessoa da turma: a cabeça e os ombros
local function person(parent: Instance, i: number, x: number, y: number, size: number): { Frame }
	local holder = UI.create("Frame", { Name = "Crew" .. i, Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(size, size * 1.3), BackgroundTransparency = 1, Parent = parent })
	return { blob(holder, "Head", 0.5, 0.27, 0.62, 0.48, C.Off, 2), blob(holder, "Body", 0.5, 0.78, 1, 0.44, C.Off, 2) }
end

-- o mostrador: o prato escuro de aro branco e `count` pastilhas em volta, da volta `from` até `to` (graus, 0 = em cima)
local function dish(parent: Instance, count: number, from: number, to: number): (Frame, { Frame })
	local size = P.Dial
	local dial = UI.create("Frame", { Name = "Dial", AnchorPoint = MIDDLE, Position = UDim2.new(0, size * 0.44, 0.5, 0), Size = UDim2.fromOffset(size, size), BackgroundTransparency = 1, ZIndex = 3, Parent = parent })
	Toy.Image(dial, "Case", "toy_botao", { AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1.04, 1.04), ZIndex = 3 })
	local pips = {}
	for i = 1, count do
		local turn = from + (to - from) * (i - 1) / (count - 1)
		local a = math.rad(turn)
		pips[i] = blob(dial, "Pip" .. i, 0.5 + 0.31 * math.sin(a), 0.5 - 0.31 * math.cos(a), 0.088, 0.13, C.Off, 4, turn)
	end
	return dial, pips
end

local function plate(parent: Instance, name: string, w: number, h: number, color: Color3, scale: number): (Frame, (Color3) -> ())
	local view = UI.create("Frame", {
		Name = name, AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 1), Size = UDim2.fromOffset(w, h), Active = true, Visible = false, Parent = parent, -- Active: o toque na placa não vira toque no mundo
	})
	local rim = Toy.Plate(view, color, scale)
	UI.autoScale(view)
	return view, rim
end

---------------------------------------------------------------------
-- A placa
---------------------------------------------------------------------

function CofraoScreen.Build(parent: Instance, onCool: () -> ()): any
	local handle: any = { Views = {} }
	local which: string? = nil
	local zones = { Green = rgb(P.Zones.Green), Yellow = rgb(P.Zones.Yellow), Red = rgb(P.Zones.Red) }
	local seen: { [string]: any } = {} -- o que já está desenhado
	local function changed(key: string, value: any): boolean
		if seen[key] == value then
			return false
		end
		seen[key] = value
		return true
	end

	-- a furadeira
	local drill, drillRim = plate(parent, "Drill", P.W, P.H, zones.Green, 0.8)
	local dial, pips = dish(drill, P.Pips, -L.Drill.Sweep / 2, L.Drill.Sweep / 2)
	local fire = drop(dial, "Fire", UDim2.fromScale(0.5, 0.77), P.Dial * 0.17, C.Orange, C.Action, 4)
	local arm = UI.create("Frame", { Name = "Arm", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 5, Parent = dial })
	blob(arm, "Edge", 0.5, 0.38, 0.098, 0.3, C.Ink, 5)
	blob(arm, "Needle", 0.5, 0.38, 0.056, 0.26, C.White, 6)
	Toy.Image(dial, "Hub", "toy_pino", { AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.2, 0.2), ZIndex = 7 })
	local x0, x1 = P.Dial * 0.94 + 10, P.W - P.Button.W - 26
	local time = UI.label({
		Name = "Left", Position = UDim2.fromOffset(x0, 4), Size = UDim2.fromOffset(104, 50), Text = "", Font = UI.TitleFont, TextColor3 = C.White, TextXAlignment = Enum.TextXAlignment.Left, StrokeThickness = 4, ZIndex = 3, Parent = drill,
	})
	local crew = {}
	local room = 1 + math.floor((Config.Cofrao.Drill.Most - 1) / Config.Cofrao.Drill.Helper + 1e-6) -- quantos ainda apressam a furadeira
	for i = 1, room do
		crew[i] = person(drill, i, x1 - (room - i + 1) * 21, 17, 18)
	end
	local _, fill, belt = Toy.Bar(drill, { Name = "Bar", Position = UDim2.fromOffset(x0 - 6, 52), Size = UDim2.fromOffset(x1 - x0 + 12, 41), ZIndex = 2 }, zones.Green, C.Ink, true)
	local word = UI.label({ Name = "Word", AnchorPoint = MIDDLE, Position = UDim2.fromOffset((x0 + x1) / 2, 71.5), Size = UDim2.fromOffset(x1 - x0 - 18, 24), Text = "", TextColor3 = C.White, StrokeThickness = 2.5, ZIndex = 7, Parent = drill })
	local cool, coolText = UI.button({
		Name = "Cool", AnchorPoint = MIDDLE, Position = UDim2.new(1, -P.Button.W / 2 - 13, 0.5, 0), Size = UDim2.fromOffset(P.Button.W, P.Button.H), BackgroundColor3 = C.Off, Selectable = false, ZIndex = 3, Parent = drill,
	}, UI.upper(Locale.T("COFRAO_COOL")), onCool)
	coolText.Position, coolText.Size = UDim2.new(0, 8, 0, 36), UDim2.new(1, -16, 0, 35)
	local water = drop(cool, "Water", UDim2.new(0.5, 0, 0, 21), 31, C.White, rgb(P.Cool), 4)
	local chip: Frame? = nil

	-- o relógio do cofre
	local clock, clockRim = plate(parent, "Clock", P.Slim, P.H, C.Action, 0.8)
	local seconds = Config.Cofrao.Open
	local face, marks = dish(clock, seconds, 180 / seconds, 360 - 180 / seconds)
	local count = UI.label({ Name = "Left", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.5, 0.42), Text = "", Font = UI.TitleFont, TextColor3 = C.White, StrokeThickness = 4, ZIndex = 6, Parent = face })
	local wide = P.Slim - x0 - 18
	local title = UI.label({ Name = "Title", Position = UDim2.fromOffset(x0, 7), Size = UDim2.fromOffset(wide, 26), Text = "", TextColor3 = C.Ink, StrokeThickness = 0, Parent = clock })
	local bag = Toy.Image(clock, "Bag", "kit_i_malote", { Position = UDim2.fromOffset(x0 + 8, 32), Size = UDim2.fromOffset(43, 43), ScaleType = Enum.ScaleType.Fit, ZIndex = 2 })
	local sum = UI.label({
		Name = "Sum", Position = UDim2.fromOffset(x0 + 56, 32), Size = UDim2.fromOffset(wide - 60, 42), Text = "", Font = UI.TitleFont, TextColor3 = C.Gain, TextXAlignment = Enum.TextXAlignment.Left, StrokeThickness = 4, ZIndex = 2, Parent = clock,
	})
	local dots = {}
	local pitch = wide / #CofraoRules.Points
	for i = 1, #CofraoRules.Points do
		local dot = blob(clock, "Pile" .. i, 0, 0, 0, 0, C.Off, 2)
		dot.Position, dot.Size = UDim2.fromOffset(x0 + (i - 0.5) * pitch, 83), UDim2.fromOffset(pitch - 4, 11)
		dots[i] = dot
	end
	-- no lugar do malote, para quem não pode levar nada
	local needIcon = Toy.Image(clock, "NeedIcon", "kit_i_cadeado", { Position = UDim2.fromOffset(x0 + 2, 33), Size = UDim2.fromOffset(54, 54), ScaleType = Enum.ScaleType.Fit, Visible = false, ZIndex = 2 })
	local need = UI.label({
		Name = "Need", Position = UDim2.fromOffset(x0 + 62, 35), Size = UDim2.fromOffset(wide - 64, 50), Text = "", TextColor3 = C.Danger, StrokeThickness = 0, TextWrapped = true,
		TextXAlignment = Enum.TextXAlignment.Left, Visible = false, ZIndex = 2, Parent = clock,
	})

	-- descansando
	local rest = plate(parent, "Rest", L.Rest.W, L.Rest.H, C.Action, 0.5)
	Toy.Image(rest, "Icon", "cofre", { AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, 10, 0.5, -2), Size = UDim2.fromOffset(56, 56), ScaleType = Enum.ScaleType.Fit, ZIndex = 2 })
	UI.label({
		Name = "Title", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, 72, 0.5, 0), Size = UDim2.new(1, -72 - 118, 0, 27), Text = UI.upper(Locale.T("COFRAO_SIGN")), TextColor3 = C.Ink, StrokeThickness = 0,
		TextXAlignment = Enum.TextXAlignment.Left, Parent = rest,
	})
	local wait = UI.label({
		Name = "Left", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -16, 0.5, 0), Size = UDim2.fromOffset(96, 40), Text = "", Font = UI.TitleFont, TextColor3 = C.Action, StrokeThickness = 4, ZIndex = 2, Parent = rest,
	})

	handle.Views = { Drill = drill, Clock = clock, Rest = rest }

	function handle.Show(name: string?)
		if which == name then
			return
		end
		which = name
		for key, view in handle.Views do
			view.Visible = key == name
		end
		local view = name and handle.Views[name]
		if view and not UI.lessMotion() then
			UI.popIn(view)
		end
	end

	function handle.Which(): string?
		return which
	end

	local sizes = { Drill = { P.W, P.H }, Clock = { P.Slim, P.H }, Rest = { L.Rest.W, L.Rest.H } }
	function handle.Place(screen: HudLayout.Screen, foot: number)
		for name, size in sizes do
			local view = handle.Views[name]
			local x, mul = HudLayout.Plate(screen, foot, size[1], size[2])
			view.Position = UDim2.fromOffset(math.floor(x + 0.5), math.floor(foot + 0.5))
			if changed("Mul" .. name, mul) then
				UI.autoScale(view, mul)
			end
		end
	end

	local beat = 0 -- a última batida do botão
	local ran, drawn = 0, 0 -- quanto as setas da barra já andaram, em setas; e quando foi o último quadro
	function handle.Drill(left: number, progress: number, heat: number, crewNow: number, boil: boolean)
		local zone = if boil then "Red" else CofraoRules.Zone(heat)
		local calm = UI.lessMotion()
		if changed("Left", math.ceil(left)) then
			time.Text = Locale.T("COFRAO_LEFT", { n = math.max(math.ceil(left), 0) })
			if not calm and left <= P.Hurry then
				UI.pulse(time, 0.25)
			end
		end
		fill(progress, if boil then zones.Red else zones.Green)
		arm.Rotation = (math.clamp(heat, 0, 1) - 0.5) * L.Drill.Sweep
		local lit = math.floor(math.clamp(heat, 0, 1) * P.Pips + 0.5)
		if changed("Lit", lit) then
			for i, pip in pips do
				local color = zones[CofraoRules.Zone((i - 0.5) / P.Pips)]
				pip.BackgroundColor3 = if i <= lit then color else color:Lerp(C.Ink, 0.62)
			end
		end
		if changed("Zone", if boil then "Boil" else zone) then
			local hot = zone ~= "Green" and not boil -- fervendo, não há o que apertar
			drillRim(zones[zone])
			cool.BackgroundColor3 = if hot then rgb(P.Cool) else C.Off
			cool:SetAttribute("State", if hot then nil else "gray")
			water.Visible, fire.Visible = hot, zone ~= "Green"
			coolText.TextTransparency = if hot then 0 else 0.25
			beat = 0
		end
		if changed("Crew", crewNow) or changed("Boil", boil) then
			for i, bits in crew do
				for _, bit in bits do
					bit.BackgroundColor3 = if i <= crewNow then C.Blue else C.Off
				end
			end
			word.Text = if boil then UI.upper(Locale.T("COFRAO_BOIL")) elseif crewNow > 1 then Locale.T("COFRAO_CREW", { n = comma(CofraoRules.Speed(crewNow)) }) else UI.upper(Locale.T("COFRAO_DRILL"))
		end
		if calm then
			return
		end
		local now = os.clock()
		if belt then -- as setas correm na barra, mais depressa com mais gente; fervendo, param
			ran += (if boil then 0 else CofraoRules.Speed(crewNow)) * math.min(now - drawn, 0.1) * ARROWS
			belt.Position = UDim2.fromOffset((ran % 1 - 1) * belt.TileSize.X.Offset, 0)
		end
		drawn = now
		if zone ~= "Green" and not boil and now - beat > (if zone == "Red" then 0.36 else 0.72) then
			beat = now
			UI.pulse(cool, if zone == "Red" then 0.14 else 0.07)
			UI.pulse(fire, 0.25)
		end
		dial.Rotation = if boil then math.sin(now * 46) * 3 elseif zone == "Red" then math.sin(now * 38) * 1.4 else 0
	end

	local order: { number } = {} -- as pilhas já pegas, na ordem em que a tela as viu
	function handle.Clock(left: number, total: number, mask: number, barred: string?)
		local n = math.max(math.ceil(left), 0)
		local all = NoteRules.Left(mask, #CofraoRules.Points) == 0
		if changed("Second", n) then
			local hurry = n <= P.Hurry
			count.Text = tostring(n)
			count.TextColor3 = if hurry then C.Danger else C.White
			clockRim(if hurry then C.Danger else C.Action)
			for i, mark in marks do
				mark.BackgroundColor3 = if i <= total - n then C.Dark:Lerp(C.White, 0.16) elseif hurry then C.Danger else C.Action
			end
			if not UI.lessMotion() then
				UI.pulse(count, if hurry then 0.35 else 0.12)
			end
		end
		if changed("Barred", barred or false) then
			bag.Visible, sum.Visible, needIcon.Visible, need.Visible = not barred, not barred, barred ~= nil, barred ~= nil
			for _, dot in dots do
				dot.Visible = not barred
			end
			if barred then -- no tutorial, o cadeado; sem a arma, o desenho dela
				local weapon = if barred == "COFRAO_TUTORIAL" then nil else Config.BigHeists[Config.Cofrao.Id].Weapon
				need.Text = if weapon then Locale.T("COFRAO_NEED", { what = Locale.T("WEAPON_" .. weapon) }) else Locale.T("COFRAO_NEED_TUTORIAL")
				needIcon.Image = AssetIds[weapon and ShopView.WeaponIcons[weapon] or "kit_i_cadeado"] or ""
			end
		end
		if changed("Mask", mask) then
			local got = CofraoRules.Total(mask) * LevelRules.Loot(Players.LocalPlayer:GetAttribute("BaseLevel") :: any) -- o que as pilhas valem para ele
			sum.Text = "$" .. Format.Short(got)
			sum.TextColor3 = if got > 0 then C.Gain else C.Off
			title.Text = UI.upper(Locale.T(if all then "COFRAO_FULL" else "COFRAO_CLOSING"))
			-- as pastilhas enchem da esquerda para a direita, cada uma na cor da pilha que a pessoa acabou de pegar
			for k = #order, 1, -1 do
				if not NoteRules.Has(mask, order[k]) then
					table.remove(order, k)
				end
			end
			local had = #order
			for i in CofraoRules.Points do
				if NoteRules.Has(mask, i) and not table.find(order, i) then
					table.insert(order, i)
				end
			end
			for k, dot in dots do
				local i = order[k]
				dot.BackgroundColor3 = if i then PILES[Config.Cofrao.Piles[i][1]] else C.Off
				if k > had and i and not UI.lessMotion() then
					UI.pulse(dot, 0.6)
				end
			end
			if got > 0 and not UI.lessMotion() then
				UI.pulse(sum, 0.18)
			end
		end
	end

	function handle.Rest(left: number)
		local text = Locale.Time(left)
		if changed("Rest", text) then
			wait.Text = text
			if left <= P.Hurry and not UI.lessMotion() then
				UI.pulse(wait, 0.25)
			end
		end
	end

	function handle.Press(ok: boolean)
		if UI.lessMotion() then
			return
		end
		if ok then
			UI.pulse(cool, -0.12)
			UI.pulse(dial, 0.12)
		else
			UI.shake(cool)
		end
	end

	function handle.Keys(kind: string)
		if chip then
			chip:Destroy()
			chip = nil
		end
		if kind == "touch" then
			return
		end
		local image = ""
		if kind == "gamepad" then
			local ok, id = pcall(UserInputService.GetImageForKeyCode, UserInputService, Enum.KeyCode.ButtonX)
			image = if ok and type(id) == "string" then id else ""
		end
		local tag = UI.create("Frame", { Name = "KeyHint", Position = UDim2.fromOffset(6, 5), Size = UDim2.fromOffset(28, 28), BackgroundColor3 = C.Dark, BorderSizePixel = 0, ZIndex = 5, Skin = false, Parent = cool }, { UI.corner(8) })
		if image ~= "" then
			UI.create("ImageLabel", { Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Image = image, ZIndex = 6, Parent = tag })
		else
			UI.label({ AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(24, 24), Text = if kind == "gamepad" then "X" else "E", StrokeThickness = 1, ZIndex = 6, Parent = tag })
		end
		chip = tag
	end

	return handle
end

return CofraoScreen
