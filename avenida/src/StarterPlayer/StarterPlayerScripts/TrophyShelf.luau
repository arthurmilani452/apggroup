--[[
	TrophyShelf (ModuleScript em StarterPlayer > StarterPlayerScripts): as miniaturas da estante de troféus de cada base (Built.Shelf), os mesmos
	modelos que a pessoa carregou. Puro enfeite: quem sabe o que cada um tem é o servidor (atributo Trophies do terreno, TrophyRules.Encode).
	  • com a casa por dentro (Config.Home), só na estante do salão em que se está; sem ela, nas da rua perto da câmera, no máximo Max de uma vez
	    e, com gráficos leves, só na própria (números no Config.Trophies);
	  • na própria estante, de perto, o que falta aparece em sombra; o de ouro e o de arco-íris têm as cores que tinham na vitrine (ShineRules);
	  • o troféu novo voa do dono até o lugar dele, gira, encolhe e quica no tampo (os que ele entregou lá fora, quando entra em casa, um atrás
	    do outro); nas estantes dos outros ele só pula para fora;
	  • a placa de tábua: de quem é e quantos já tem, na letra de quem pintou.
	Em "menos movimento" nada voa, quica nem muda de cor: aparece no lugar.
	  TrophyShelf.Start()
	  TrophyShelf.Scan(eye?)   uma volta agora, olhando de `eye` (o laço chama; as conferências também)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local HomeLayout = require(Shared:WaitForChild("HomeLayout"))
local Locale = require(Shared:WaitForChild("Locale"))
local ShineRules = require(Shared:WaitForChild("ShineRules"))
local TrophyRules = require(Shared:WaitForChild("TrophyRules"))
local FX = require(script.Parent:WaitForChild("FX"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local TrophyShelf = {}

local S = Config.Trophies
local MIRROR = Config.Loot.Shine.Look.Mirror
local INK = Color3.fromHex("#2B2233")
local SHADE = 0 -- o "acabamento" de quem falta
local player = Players.LocalPlayer
local random = Random.new()

type Tint = { part: BasePart, light: number, high: number } -- o claro/escuro da peça e a altura dela no item (0 a 1)
type Mini = { finish: number, model: Model, at: CFrame, scale: number, busy: boolean, parts: { Tint }? }
type View = { shelf: Instance, plot: Instance, frame: CFrame, folder: Folder, mine: boolean, minis: { [number]: Mini }, title: TextLabel, count: TextLabel, lang: string? }

local views: { [Instance]: View } = {}
local seen: { [Instance]: { owner: any, items: TrophyRules.Items } } = {} -- o que cada estante mostrava da última vez: o que não estava lá chega voando
local started = false
local hue = 0

local function lowGfx(): boolean
	return player ~= nil and player:GetAttribute("LowGfx") == true
end

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

---------------------------------------------------------------------
-- Uma miniatura
---------------------------------------------------------------------

local function paint(model: Model, finish: number): { Tint }?
	local tints: { Tint } = {}
	local box, size = model:GetBoundingBox()
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") and part.Transparency < 1 then
			local c = part.Color
			local light = ShineRules.Light(c.R, c.G, c.B)
			if finish == SHADE then
				part.Color, part.Material = rgb(S.Shade), Enum.Material.SmoothPlastic
			elseif finish == TrophyRules.Finish.Ouro then
				part.Color = Color3.new(ShineRules.Gold(light))
				part.Material, part.Reflectance = Enum.Material.SmoothPlastic, MIRROR.Ouro
			elseif finish == TrophyRules.Finish.ArcoIris then
				part.Material, part.Reflectance = Enum.Material.SmoothPlastic, MIRROR.ArcoIris
				table.insert(tints, { part = part, light = light, high = math.clamp(box:PointToObjectSpace(part.Position).Y / size.Y + 0.5, 0, 1) })
			end
		end
	end
	return if finish == TrophyRules.Finish.ArcoIris then tints else nil
end

TrophyShelf.Paint = paint -- os tesouros da frente da base (TreasureStand) usam as mesmas cores

function TrophyShelf.Rainbow(tints: { Tint }, at: number)
	for _, tint in tints do
		tint.part.Color = Color3.fromHSV(ShineRules.Rainbow(tint.high, tint.light, at, 1))
	end
end

local function rainbow(tints: { Tint })
	for _, tint in tints do
		tint.part.Color = Color3.fromHSV(ShineRules.Rainbow(tint.high, tint.light, hue, 1))
	end
end

local function pose(mini: Mini, at: CFrame, times: number)
	mini.model:ScaleTo(mini.scale * times)
	mini.model:PivotTo(at)
end

local function drop(view: View, index: number)
	local mini = view.minis[index]
	if mini then
		view.minis[index] = nil
		mini.model:Destroy()
	end
end

-- monta a miniatura no lugar dela (ou nada, se o modelo ainda não chegou: a volta seguinte tenta de novo)
local function put(view: View, trophy: TrophyRules.Trophy, finish: number): Mini?
	local model = FX.Prop(trophy.Model)
	if not model then
		return nil
	end
	local box, size = model:GetBoundingBox()
	local scale = math.min(S.Mini[1] / size.X, S.Mini[2] / size.Y, S.Mini[3] / size.Z)
	local x, z, _, foot = TrophyRules.Spot(trophy)
	local middle = model:GetPivot():PointToObjectSpace(box.Position) * scale
	-- os itens olham para -Z e a rua é +Z; cada um um tiquinho torto, como quem arrumou com a mão
	local at = view.frame * CFrame.new(x, foot, z) * CFrame.Angles(0, math.pi + math.rad((trophy.Index * 37) % 17 - 8), 0)
		* CFrame.new(-middle.X, size.Y * scale / 2 - middle.Y, -middle.Z)
	model.Name = trophy.Item
	local mini: Mini = { finish = finish, model = model, at = at, scale = scale, busy = false, parts = paint(model, finish) }
	if mini.parts then
		rainbow(mini.parts)
	end
	pose(mini, at, 1)
	model.Parent = view.folder
	drop(view, trophy.Index)
	view.minis[trophy.Index] = mini
	return mini
end

---------------------------------------------------------------------
-- O troféu novo chegando
---------------------------------------------------------------------

local function alive(view: View, index: number, mini: Mini): boolean
	return views[view.plot] == view and view.minis[index] == mini and mini.model.Parent ~= nil
end

-- quica no tampo: estica, amassa e para
local function land(view: View, trophy: TrophyRules.Trophy, mini: Mini)
	local from = os.clock()
	while alive(view, trophy.Index, mini) do
		local t = (os.clock() - from) / S.Land
		if t >= 1 then
			pose(mini, mini.at, 1)
			break
		end
		pose(mini, mini.at + Vector3.new(0, math.abs(math.sin(t * math.pi * 2)) * (1 - t) * 0.5, 0), 1 + math.sin(t * math.pi) * 0.32)
		RunService.RenderStepped:Wait()
	end
	mini.busy = false
end

local function sparkle(view: View, at: CFrame, big: boolean)
	FX.Puff(CFrame.lookAlong(at.Position + Vector3.new(0, 0.6, 0), view.frame.LookVector * -1 + Vector3.new(0, 0.5, 0)), S.Burst, if big then 1 else 0.45)
end

local function arrive(view: View, trophy: TrophyRules.Trophy, mini: Mini, done: boolean, order: number)
	mini.busy = true
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not (view.mine and root and root:IsA("BasePart")) then
		pose(mini, mini.at, 0.2)
		sparkle(view, mini.at, false)
		land(view, trophy, mini)
		return
	end
	mini.model.Parent = nil
	-- a volta de câmera da primeira entrega acaba antes: o voo é para ser visto
	local gui = player:FindFirstChildOfClass("PlayerGui")
	local until_ = os.clock() + S.Wait
	while os.clock() < until_ and gui and gui:FindFirstChild("AvenidaCinema") do
		task.wait(0.1)
	end
	task.wait((order - 1) * S.Next)
	if views[view.plot] ~= view or view.minis[trophy.Index] ~= mini or not root.Parent then
		return
	end
	local start = root.Position + Vector3.new(0, 3.5, 0)
	mini.model.Parent = view.folder
	local goal = mini.at.Position
	local high = math.clamp((goal - start).Magnitude * 0.3, S.FlyHigh, S.FlyHigh * 3)
	local turn = mini.at.Rotation
	local from = os.clock()
	FX.Sound("Throw", start)
	while alive(view, trophy.Index, mini) do
		local t = math.min(1, (os.clock() - from) / S.Fly)
		local along = 1 - (1 - t) ^ 1.6
		pose(mini, CFrame.new(start:Lerp(goal, along) + Vector3.new(0, 4 * high * along * (1 - along), 0)) * CFrame.Angles(0, (1 - t) * math.pi * 4, (1 - t) * math.pi * 2) * turn, 1 + (1 - t) * 1.6)
		if t >= 1 then
			break
		end
		RunService.RenderStepped:Wait()
	end
	if alive(view, trophy.Index, mini) then
		FX.Sound(if done then "Legendary" else "Grab_" .. trophy.Rarity, goal)
		sparkle(view, mini.at, done)
		land(view, trophy, mini)
	end
end

---------------------------------------------------------------------
-- A estante
---------------------------------------------------------------------

local function plaque(board: BasePart): (SurfaceGui, TextLabel, TextLabel)
	local gui = UI.create("SurfaceGui", {
		Name = "TrophyPlaque", Adornee = board, Face = Enum.NormalId.Back, SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud, PixelsPerStud = 60, LightInfluence = 0.7, MaxDistance = S.MineFar, ResetOnSpawn = false,
	})
	local function line(name: string, y: number, tall: number, turn: number): TextLabel
		return UI.create("TextLabel", {
			Name = name, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, y), Size = UDim2.fromScale(0.94, tall), Rotation = turn, BackgroundTransparency = 1, Font = Enum.Font.PermanentMarker,
			TextColor3 = INK, TextScaled = true, Text = "", Parent = gui,
		})
	end
	return gui, line("Title", 0.25, 0.44, -1.1), line("Count", 0.76, 0.4, 0.8)
end

local function write(view: View)
	local name = view.plot:GetAttribute("OwnerName")
	view.title.Text = UI.upper(if view.mine then Locale.T("SHELF_SIGN_MINE") else Locale.T("SHELF_SIGN", { name = tostring(name or "?") }))
	local key, count = TrophyRules.Sign(view.plot:GetAttribute("Trophies"), view.mine)
	view.count.Text = Locale.T(key, count)
end

local function close(view: View)
	if views[view.plot] == view then
		views[view.plot] = nil
	end
	view.folder:Destroy()
end

local function openView(shelf: Instance, plot: Instance, frame: CFrame, mine: boolean): View
	local folder = Instance.new("Folder")
	folder.Name = "Trophies"
	local board = shelf:FindFirstChild("Board") :: BasePart
	local gui, title, count = plaque(board)
	gui.Parent = folder
	if not lowGfx() then
		local light = Instance.new("PointLight") -- a gambiarra de lâmpadas ilumina a estante de noite (da frente: colada na placa, só a fileira de cima aparecia)
		light.Color, light.Range, light.Brightness, light.Shadows = rgb(S.Light.Color), S.Light.Range, S.Light.Brightness, false
		local lamp = Instance.new("Attachment")
		lamp.Name = "Lamp"
		lamp.CFrame = board.CFrame:ToObjectSpace(frame * CFrame.new(S.Light.At[1], S.Light.At[2], S.Light.At[3]))
		lamp.Parent = board
		light.Parent = lamp
		folder.Destroying:Once(function()
			lamp:Destroy()
		end)
	end
	folder.Parent = shelf
	return { shelf = shelf, plot = plot, frame = frame, folder = folder, mine = mine, minis = {}, title = title, count = count }
end

-- o que falta pôr, tirar ou trocar nesta estante
local function fill(view: View, distance: number)
	local owner = view.plot:GetAttribute("Owner")
	local items = TrophyRules.Decode(view.plot:GetAttribute("Trophies"))
	write(view)
	local before = seen[view.plot]
	if not before or before.owner ~= owner then
		before = { owner = owner, items = items } -- a primeira vez que se olha: já estavam lá
	end
	seen[view.plot] = { owner = owner, items = items }
	local shades = view.mine and not lowGfx() and distance <= S.ShadeFar
	local still = UI.lessMotion()
	local made, new = 0, 0
	for _, trophy in TrophyRules.List do
		local finish = items[trophy.Item]
		local mini = view.minis[trophy.Index]
		local want = finish or if shades then SHADE else nil
		if want == nil then
			drop(view, trophy.Index)
		elseif not (mini and mini.finish == want) and not (mini and mini.busy) then
			mini = put(view, trophy, want)
			made += 1
			if mini and finish and finish > (before.items[trophy.Item] or 0) and not still then
				new += 1
				-- a festa é da peça que fecha a zona (a que paga o prêmio)
				task.spawn(arrive, view, trophy, mini, TrophyRules.Left(items, trophy.Zone) == 0 and TrophyRules.Left(before.items, trophy.Zone) > 0, new)
			end
			if made % S.PerFrame == 0 then
				task.wait()
				if views[view.plot] ~= view or not view.folder:IsDescendantOf(workspace) then
					return
				end
			end
		end
	end
end

-- com a casa por dentro, a estante fica no salão, lá em cima do terreno: só existe para quem está nele (a câmera ou o corpo)
local function inHall(plot: Instance, points: { Vector3 }): boolean
	local anchors = plot:FindFirstChild("Anchors")
	if not (anchors and anchors:IsA("BasePart")) then
		return false
	end
	local R, M = HomeLayout.Room, S.Wall
	local hall = anchors.CFrame * CFrame.new(0, HomeLayout.Up, HomeLayout.DoorZ)
	for _, point in points do
		local p = hall:PointToObjectSpace(point)
		if p.X > R.X0 - M and p.X < R.X1 + M and p.Z > R.Z0 - M and p.Z < R.Z1 + M and p.Y > -M and p.Y < R.H + M then
			return true
		end
	end
	return false
end

function TrophyShelf.Scan(eye: Vector3?)
	local plots = workspace:FindFirstChild("Plots")
	local camera = workspace.CurrentCamera
	local from = eye or (camera and camera.CFrame.Position)
	if not (plots and from and player) then
		return
	end
	local low = lowGfx()
	local inside = Config.Home.On
	local points = { from }
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	if eye == nil and root and root:IsA("BasePart") then
		table.insert(points, root.Position)
	end
	local near: { { plot: Instance, shelf: Instance, anchor: BasePart, mine: boolean, distance: number } } = {}
	for _, plot in plots:GetChildren() do
		local owner = tonumber(plot:GetAttribute("Owner")) or 0
		local built = plot:FindFirstChild("Built")
		local shelf = built and built:FindFirstChild("Shelf")
		local anchor = shelf and shelf:FindFirstChild("Anchor")
		if owner > 0 and shelf and anchor and anchor:IsA("BasePart") and shelf:FindFirstChild("Board") then
			local mine = owner == player.UserId
			if inside then
				if inHall(plot, points) then
					table.insert(near, { plot = plot, shelf = shelf, anchor = anchor, mine = mine, distance = 0 })
				elseif mine and plot:GetAttribute("Trophies") and (seen[plot] == nil or seen[plot].owner ~= owner) then
					-- o que já tinha: o que entregar daqui em diante chega voando quando ela entrar em casa
					seen[plot] = { owner = owner, items = TrophyRules.Decode(plot:GetAttribute("Trophies")) }
				end
			else
				local distance = (anchor.Position - from).Magnitude
				local limit = (if low then (if mine then S.LowFar else 0) elseif mine then S.MineFar else S.Far) + (if views[plot] then S.Keep else 0)
				if limit > S.Keep and distance <= limit then
					table.insert(near, { plot = plot, shelf = shelf, anchor = anchor, mine = mine, distance = distance })
				end
			end
		end
	end
	table.sort(near, function(a, b)
		return if a.mine ~= b.mine then a.mine else a.distance < b.distance -- a própria nunca perde a vez
	end)
	local keep: { [Instance]: boolean } = {}
	for i, one in near do
		if i <= S.Max then
			keep[one.plot] = true
		end
	end
	for plot, view in views do
		if not keep[plot] or view.shelf.Parent == nil or not view.folder:IsDescendantOf(workspace) then
			close(view)
		end
	end
	for plot in seen do
		if not plot:IsDescendantOf(workspace) then
			seen[plot] = nil
		end
	end
	for i, one in near do
		if i <= S.Max then
			local view = views[one.plot]
			if view and view.shelf ~= one.shelf then -- a estante foi trocada (uma prateleira ficou completa)
				close(view)
				view = nil :: any
			end
			if not view then
				view = openView(one.shelf, one.plot, one.anchor.CFrame, one.mine)
				views[one.plot] = view
			end
			fill(view, one.distance)
		end
	end
	-- os de arco-íris vão mudando de cor
	if not low and not UI.lessMotion() then
		hue = (hue + S.Scan * S.Hue) % 1
		for _, view in views do
			for _, mini in view.minis do
				if mini.parts then
					rainbow(mini.parts)
				end
			end
		end
	end
end

function TrophyShelf.Start()
	if started then
		return
	end
	started = true
	task.wait(random:NextNumber() * S.Scan)
	while true do
		local ok, err = pcall(TrophyShelf.Scan)
		if not ok then
			warn("[TrophyShelf]", err)
		end
		task.wait(S.Scan)
	end
end

return TrophyShelf
