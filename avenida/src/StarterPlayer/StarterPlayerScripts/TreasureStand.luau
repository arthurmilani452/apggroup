--[[
	TreasureStand (ModuleScript em StarterPlayer > StarterPlayerScripts): os TESOUROS em cima do mostruário da frente de cada base (Built.Treasures; os
	números: Shared/TreasureBook). Puro desenho: quem sabe o que cada um tem é o servidor (o atributo Treasures do terreno, TreasureRules.Encode).
	  • os itens são os mesmos modelos das vitrines; o dourado e o arco-íris têm as cores de lá (TrophyShelf.Paint);
	  • o tesouro novo voa do dono até o lugar dele, gira e quica; na primeira vez da vida a câmera mostra;
	  • no mostruário da própria pessoa, de tempos em tempos um deles dá um pulinho e sobe o quanto ele rende; o lugar vago mostra a sombra do próximo;
	  • o que alguém está levando some do lugar; a plaquinha diz quanto o mostruário rende, e a colocação dele na praça;
	  • a disputa: quem tem os melhores tesouros ganha um estandarte (ouro, prata e bronze) que se vê da praça inteira, e a pessoa ouve quando passa alguém
	    ou quando passam ela (TreasureRules.Rank e Moved). A conta é da tela, com o que o servidor já publica nos terrenos: não paga nada;
	  • quem para na frente de um mostruário lê, em cima de cada item, quanto ele rende.
	Só os mostruários perto da câmera (Near, no máximo Max); com gráficos leves, só o da própria pessoa e o mais perto. Em "menos movimento" nada voa nem pula.
	  TreasureStand.Start()
	  TreasureStand.SetSnapshot(snap)   o State do servidor: o próximo tesouro (a sombra)
	  TreasureStand.Delivered(news)     chegou um novo (o "Delivered" do servidor, treasure): o aviso e a cena da primeira vez
	  TreasureStand.On(kind, data)      "TreasureTaken" e "TreasureStolen"
	  TreasureStand.Scan(eye?)          uma volta agora, olhando de `eye` (o laço chama; as conferências também)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Book = require(Shared:WaitForChild("TreasureBook"))
local Config = require(Shared:WaitForChild("Config"))
local Format = require(Shared:WaitForChild("Format"))
local LevelRules = require(Shared:WaitForChild("LevelRules"))
local Locale = require(Shared:WaitForChild("Locale"))
local TreasureRules = require(Shared:WaitForChild("TreasureRules"))
local TrophyRules = require(Shared:WaitForChild("TrophyRules"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local TrophyShelf = require(script.Parent:WaitForChild("TrophyShelf"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local R = Book.Rank
local TreasureStand = { Toast = function(_: string, _: string) end } -- o ClientMain liga no aviso curto

local L = Book.Look
local SHADE = 0 -- o "acabamento" da sombra do próximo
local player = Players.LocalPlayer

type Mini = { key: string, item: string, finish: number, rate: number, model: Model, at: CFrame, scale: number, tall: number, busy: boolean, tints: any }
type View = { stand: Instance, plot: Instance, frame: CFrame, folder: Folder, mine: boolean, level: number, minis: { [number]: Mini }, label: TextLabel, turn: number, pop: number, tags: { [number]: BillboardGui } }

local views: { [Instance]: View } = {}
local seen: { [Instance]: { owner: any, items: { [string]: number } } } = {} -- quantos de cada havia na última olhada: o que não estava lá chega voando
local goal: TreasureRules.Goal? = nil
local started = false
local ranking: { TreasureRules.Row } = {}
local flags: { [Instance]: { medal: number, model: Model } } = {}
local told = -1e9
local TINT = { Comum = "#5FD35A", Raro = "#3FA9FF", Epico = "#B766FF", Lendario = "#FFC233" } -- a cor do rendimento em cima do item, pela raridade
local hue = 0

local function lowGfx(): boolean
	return player ~= nil and player:GetAttribute("LowGfx") == true
end

local function money(n: number): string
	return Format.Digits(math.floor(n + 0.5), if Locale.Language() == "pt" then "." else ",")
end

-- os tesouros rendem uma parte da máquina: num nível alto da base, cada um rende mais (a mesma conta do Game/Treasures)
local function grown(plot: Instance): number
	return LevelRules.Scale(plot:GetAttribute("BaseLevel") :: any)
end

---------------------------------------------------------------------
-- Um tesouro no lugar dele
---------------------------------------------------------------------

local function pose(mini: Mini, at: CFrame, times: number)
	mini.model:ScaleTo(mini.scale * times)
	mini.model:PivotTo(at)
end

local function drop(view: View, place: number)
	local mini = view.minis[place]
	if mini then
		view.minis[place] = nil
		mini.model:Destroy()
	end
end

-- a caixa do que se vê, no frame do pivô: (o meio, o tamanho). A peça Pivot dos modelos é invisível e fica abaixo do item: com ela na conta, ele flutua
local function visible(model: Model): (Vector3, Vector3)
	local pivot = model:GetPivot()
	local low, high = Vector3.one * math.huge, Vector3.one * -math.huge
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") and part.Transparency < 1 then
			local cf, half = pivot:ToObjectSpace(part.CFrame), part.Size / 2
			local r, u, l = cf.RightVector * half.X, cf.UpVector * half.Y, cf.LookVector * half.Z
			local reach = Vector3.new(math.abs(r.X) + math.abs(u.X) + math.abs(l.X), math.abs(r.Y) + math.abs(u.Y) + math.abs(l.Y), math.abs(r.Z) + math.abs(u.Z) + math.abs(l.Z))
			low, high = low:Min(cf.Position - reach), high:Max(cf.Position + reach)
		end
	end
	if low.X > high.X then
		return Vector3.zero, Vector3.one
	end
	return (low + high) / 2, high - low
end

local function put(view: View, place: number, key: string, item: string, finish: number, rate: number): Mini?
	local trophy = TrophyRules.Of(item)
	local spots = Book.Stand[view.level].Spots
	local spot = spots[place]
	local model = if trophy and spot then FX.Prop(trophy.Model) else nil
	if not (model and spot) then
		return nil
	end
	local center, size = visible(model)
	local high = if spot[3] > 0 and math.abs(spot[1]) < 1 then L.Low else L.Item[2]
	local scale = math.min(L.Item[1] / size.X, high / size.Y, L.Item[3] / size.Z)
	local middle = center * scale
	-- os itens olham para -Z e a praça é +Z; os de fora viram um pouco para o meio, como numa vitrine
	local turn = math.pi + math.rad(-spot[1] * L.Turn)
	local at = view.frame * CFrame.new(spot[1], spot[2], spot[3]) * CFrame.Angles(0, turn, 0) * CFrame.new(-middle.X, size.Y * scale / 2 - middle.Y, -middle.Z)
	model.Name = item
	local mini: Mini = { key = key, item = item, finish = finish, rate = rate, model = model, at = at, scale = scale, tall = size.Y * scale, busy = false, tints = TrophyShelf.Paint(model, finish) }
	if finish == SHADE then
		for _, part in model:GetDescendants() do
			if part:IsA("BasePart") and part.Transparency < 1 then
				part.Transparency = L.Shade
			end
		end
	end
	if mini.tints then
		TrophyShelf.Rainbow(mini.tints, hue)
	end
	pose(mini, at, 1)
	drop(view, place)
	model.Parent = view.folder
	view.minis[place] = mini
	return mini
end

local function alive(view: View, mini: Mini): boolean
	return views[view.plot] == view and mini.model.Parent ~= nil
end

-- um pulinho no lugar: estica, amassa e para
local function hop(view: View, mini: Mini, high: number, time: number)
	mini.busy = true
	local from = os.clock()
	while alive(view, mini) do
		local t = (os.clock() - from) / time
		if t >= 1 then
			pose(mini, mini.at, 1)
			break
		end
		pose(mini, mini.at + Vector3.new(0, math.abs(math.sin(t * math.pi * 2)) * (1 - t) * high, 0), 1 + math.sin(t * math.pi) * 0.14)
		RunService.RenderStepped:Wait()
	end
	mini.busy = false
end

-- o novo voa do dono até o lugar
local function arrive(view: View, mini: Mini)
	mini.busy = true
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if view.mine and root and root:IsA("BasePart") then
		mini.model.Parent = nil
		local gui = player:FindFirstChildOfClass("PlayerGui") -- a volta de câmera da primeira entrega acaba antes: o voo é para ser visto
		local until_ = os.clock() + L.Wait
		while os.clock() < until_ and gui and gui:FindFirstChild("AvenidaCinema") do
			task.wait(0.1)
		end
		if views[view.plot] ~= view or not root.Parent then
			return
		end
		local start = root.Position + Vector3.new(0, 3.5, 0)
		local target = mini.at.Position
		local high = math.clamp((target - start).Magnitude * 0.3, 5, 14)
		mini.model.Parent = view.folder
		FX.Sound("Throw", start)
		local from = os.clock()
		while alive(view, mini) do
			local t = math.min(1, (os.clock() - from) / L.Fly)
			local along = 1 - (1 - t) ^ 1.6
			pose(mini, CFrame.new(start:Lerp(target, along) + Vector3.new(0, 4 * high * along * (1 - along), 0)) * CFrame.Angles(0, (1 - t) * math.pi * 4, 0) * mini.at.Rotation, 0.6 + 0.4 * along)
			if t >= 1 then
				break
			end
			RunService.RenderStepped:Wait()
		end
	end
	if alive(view, mini) then
		local trophy = TrophyRules.Of(mini.item)
		FX.Sound(if trophy then "Grab_" .. trophy.Rarity else "Grab_Comum", mini.at.Position)
		FX.Puff(CFrame.new(mini.at.Position) * CFrame.Angles(math.pi / 2, 0, 0), Config.Trophies.Burst, 0.6)
		hop(view, mini, 0.9, 0.5)
	end
	mini.busy = false
end

---------------------------------------------------------------------
-- O mostruário
---------------------------------------------------------------------

-- quanto cada um rende, em cima dele: só no mostruário em que a pessoa parou na frente
local function tags(view: View, list: { TreasureRules.Shown }, on: boolean)
	local T = L.Tag
	for place in Book.Stand[view.level].Spots do
		local mini, one = view.minis[place], list[place]
		local want = on and one ~= nil and not one.Out and mini ~= nil and mini.finish ~= SHADE
		local gui = view.tags[place]
		local key = if one then one.Item .. one.Finish .. grown(view.plot) else ""
		if gui and (not want or gui:GetAttribute("Key") ~= key) then
			gui:Destroy()
			view.tags[place], gui = nil :: any, nil :: any
		end
		if want and not gui then
			local trophy = TrophyRules.Of((one :: any).Item)
			local made = UI.create("BillboardGui", {
				Name = "TreasureTag", Adornee = view.stand:FindFirstChild("Anchor"), Size = UDim2.fromScale(T.W, T.H), MaxDistance = T.Far, LightInfluence = 0, Parent = view.folder,
				StudsOffsetWorldSpace = (view.frame * Vector3.new(table.unpack(Book.Stand[view.level].Spots[place]))) - (view.stand:FindFirstChild("Anchor") :: BasePart).Position + Vector3.new(0, (mini :: Mini).tall + T.Up, 0),
			})
			made:SetAttribute("Key", key)
			local text = UI.create("TextLabel", {
				Name = "Text", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Font = Enum.Font.FredokaOne, TextScaled = true, Parent = made,
				Text = Locale.T("TREASURE_TAG", { amount = money((one :: any).Rate * grown(view.plot)) }), TextColor3 = Color3.fromHex(TINT[if trophy then trophy.Rarity else "Comum"] or TINT.Comum),
			})
			UI.create("UIStroke", { Thickness = 2.5, Color = Color3.fromHex("#2B2233"), Parent = text })
			view.tags[place] = made
		end
	end
end

local function close(view: View)
	if views[view.plot] == view then
		views[view.plot] = nil
	end
	view.folder:Destroy()
end

local function openView(stand: Instance, plot: Instance, mine: boolean): View?
	local anchors = plot:FindFirstChild("Anchors")
	local board = stand:FindFirstChild("Board")
	if not (anchors and anchors:IsA("BasePart") and board and board:IsA("BasePart")) then
		return nil
	end
	local folder = Instance.new("Folder")
	folder.Name = "TreasureItems"
	local gui = UI.create("SurfaceGui", {
		Name = "TreasureSign", Adornee = board, Face = Enum.NormalId.Front, SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud, PixelsPerStud = 60, LightInfluence = 0.8, MaxDistance = L.SignFar, Parent = folder,
	})
	local label = UI.create("TextLabel", {
		Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.94, 0.86), BackgroundTransparency = 1, Font = Enum.Font.FredokaOne,
		TextColor3 = Color3.fromRGB(L.Ink[1], L.Ink[2], L.Ink[3]), TextScaled = true, Text = "", Parent = gui,
	})
	folder.Parent = stand
	return {
		stand = stand, plot = plot, frame = anchors.CFrame * CFrame.new(Book.At.X, 0, Book.At.Z), folder = folder, mine = mine, minis = {}, tags = {}, label = label, turn = 0, pop = os.clock() + L.Pop,
		level = math.clamp(tonumber(stand:GetAttribute("Level")) or 1, 1, #Book.Stand),
	}
end

local function counts(list: { TreasureRules.Shown }): { [string]: number }
	local out: { [string]: number } = {}
	for _, one in list do
		out[one.Item .. one.Finish] = (out[one.Item .. one.Finish] or 0) + 1
	end
	return out
end

local function fill(view: View)
	local owner = view.plot:GetAttribute("Owner")
	local list = TreasureRules.Decode(view.plot:GetAttribute("Treasures"))
	local income, now = 0, counts(list)
	for _, one in list do
		income += if one.Out then 0 else one.Rate
	end
	income *= grown(view.plot)
	local row: TreasureRules.Row? = nil
	for _, one in ranking do
		row = if one.Key == view.plot then one else row
	end
	view.label.Text = if income > 0 and row and row.Medal
		then Locale.T("TREASURE_SIGN_PLACE", { n = row.Place, amount = money(income) })
		elseif income > 0 then Locale.T("TREASURE_SIGN", { amount = money(income) }) elseif view.mine then Locale.T("TREASURE_SIGN_EMPTY") else ""
	local before = seen[view.plot]
	local fresh = before ~= nil and before.owner == owner
	seen[view.plot] = { owner = owner, items = now }
	local still = UI.lessMotion()
	local left: { [string]: number } = if fresh then table.clone((before :: any).items) else {}
	local slots = #Book.Stand[view.level].Spots
	for place = 1, slots do
		local one = list[place]
		local mini = view.minis[place]
		if one and not one.Out then
			local id = one.Item .. one.Finish
			local new = fresh and (left[id] or 0) <= 0
			left[id] = (left[id] or 0) - 1
			if not (mini and mini.item == one.Item and mini.finish == one.Finish) then
				local made = put(view, place, id, one.Item, one.Finish, one.Rate)
				if made and new and not still then
					task.spawn(arrive, view, made)
				end
			end
		elseif one == nil and view.mine and goal and place == #list + 1 and not lowGfx() then
			if not (mini and mini.item == goal.Item and mini.finish == SHADE) then
				put(view, place, "next", goal.Item, SHADE, goal.Rate)
			end
		else
			drop(view, place) -- vago, ou alguém está levando o que mora aqui
		end
	end
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	tags(view, list, root ~= nil and root:IsA("BasePart") and (root.Position - view.frame.Position).Magnitude <= L.Tag.Near)
	-- na vez dele, um dá um pulinho e mostra quanto rende. Só no da própria pessoa, para a praça não virar uma chuva de números
	if view.mine and os.clock() >= view.pop then
		view.pop = os.clock() + L.Pop
		for _ = 1, slots do
			view.turn = view.turn % slots + 1
			local mini = view.minis[view.turn]
			if mini and mini.finish ~= SHADE and not mini.busy then
				local part = mini.model.PrimaryPart or mini.model:FindFirstChildWhichIsA("BasePart", true)
				local camera = workspace.CurrentCamera
				if part and camera and (part.Position - camera.CFrame.Position).Magnitude <= L.PopFar then
					Juice.MoneyPop(part, "+$" .. money(mini.rate * grown(view.plot)), nil, 1.4)
					if not still then
						task.spawn(hop, view, mini, 0.45, 0.42)
					end
				end
				break
			end
		end
	end
end

---------------------------------------------------------------------
-- A disputa da praça
---------------------------------------------------------------------

-- o estandarte de quem está entre os três: aparece crescendo, e some de quem perdeu o lugar
local function flag(plot: Instance, medal: number?, from: Vector3)
	local anchors = plot:FindFirstChild("Anchors")
	local now = flags[plot]
	local frame = if anchors and anchors:IsA("BasePart") then anchors.CFrame * CFrame.new(Book.At.X + R.At[1], R.At[2], Book.At.Z + R.At[3]) else nil
	local far = if lowGfx() then R.LowFar else R.Far
	local want = if frame and medal and (frame.Position - from).Magnitude <= far then medal else nil
	if now and (now.medal ~= want or now.model.Parent == nil) then
		now.model:Destroy()
		flags[plot] = nil
		now = nil :: any
	end
	if want and frame and not now then
		local model = FX.Prop(R.Models[want])
		if not model then
			return
		end
		model.Name = "TreasureFlag" .. want
		model:ScaleTo(R.Scale)
		model:PivotTo(frame)
		model.Parent = workspace
		local one = { medal = want, model = model }
		flags[plot] = one
		if not UI.lessMotion() then
			task.spawn(function()
				local start = os.clock()
				while flags[plot] == one and model.Parent do
					local t = math.min(1, (os.clock() - start) / 0.45)
					model:ScaleTo(R.Scale * math.max(0.05, 1 + 2.2 * (t - 1) ^ 3 + 1.2 * (t - 1) ^ 2)) -- cresce, passa um pouco e volta
					model:PivotTo(frame)
					if t >= 1 then
						break
					end
					RunService.RenderStepped:Wait()
				end
			end)
		end
	end
end

local function compete(plots: Instance, from: Vector3)
	local bases: { TreasureRules.Base } = {}
	for _, plot in plots:GetChildren() do
		local owner = tonumber(plot:GetAttribute("Owner")) or 0
		if owner > 0 then
			table.insert(bases, { Key = plot, Id = owner, Name = tostring(plot:GetAttribute("OwnerName") or "?"), Text = plot:GetAttribute("Treasures"), Times = grown(plot) })
		end
	end
	local before = ranking
	ranking = TreasureRules.Rank(bases)
	local medals: { [Instance]: number } = {}
	for _, row in ranking do
		medals[row.Key] = row.Medal :: any
	end
	for _, plot in plots:GetChildren() do
		flag(plot, medals[plot], from)
	end
	for plot, one in flags do
		if not plot:IsDescendantOf(workspace) then
			one.model:Destroy()
			flags[plot] = nil
		end
	end
	local moved = TreasureRules.Moved(before, ranking, player.UserId)
	if moved and os.clock() - told >= R.Rest then
		told = os.clock()
		task.delay(R.Wait, function() -- depois do item pousar
			if moved.Up then
				TreasureStand.Toast(Locale.T("TREASURE_PASSED", { who = moved.Who, n = moved.Place }), "good")
			else
				TreasureStand.Toast(Locale.T("TREASURE_PASSED_BY", { who = moved.Who, amount = money(moved.Gap) }), "bad")
			end
		end)
	end
end

function TreasureStand.Scan(eye: Vector3?)
	local plots = workspace:FindFirstChild("Plots")
	local camera = workspace.CurrentCamera
	local from = eye or (camera and camera.CFrame.Position)
	if not (plots and from and player and Book.On) then
		return
	end
	compete(plots, from)
	local low = lowGfx()
	local near: { { plot: Instance, stand: Instance, mine: boolean, distance: number } } = {}
	for _, plot in plots:GetChildren() do
		local owner = tonumber(plot:GetAttribute("Owner")) or 0
		local built = plot:FindFirstChild("Built")
		local stand = built and built:FindFirstChild("Treasures")
		local anchor = stand and stand:FindFirstChild("Anchor")
		if owner > 0 and stand and anchor and anchor:IsA("BasePart") then
			local mine = owner == player.UserId
			local distance = (anchor.Position - from).Magnitude
			if mine and (seen[plot] == nil or seen[plot].owner ~= owner) and plot:GetAttribute("Treasures") then
				seen[plot] = { owner = owner, items = counts(TreasureRules.Decode(plot:GetAttribute("Treasures"))) } -- o que já tinha: o próximo chega voando
			end
			if distance <= (if mine then L.MineFar elseif low then L.LowFar else L.Far) + (if views[plot] then L.Keep else 0) then
				table.insert(near, { plot = plot, stand = stand, mine = mine, distance = distance })
			end
		end
	end
	table.sort(near, function(a, b)
		return if a.mine ~= b.mine then a.mine else a.distance < b.distance
	end)
	local most = if low then L.LowMax else L.Max
	local keep: { [Instance]: boolean } = {}
	for i = 1, math.min(most, #near) do
		keep[near[i].plot] = true
	end
	for plot, view in views do
		if not keep[plot] or view.stand.Parent == nil or not view.folder:IsDescendantOf(workspace) then
			close(view)
		end
	end
	for plot in seen do
		if not plot:IsDescendantOf(workspace) then
			seen[plot] = nil
		end
	end
	for i = 1, math.min(most, #near) do
		local one = near[i]
		local view = views[one.plot]
		if view and view.stand ~= one.stand then -- a base foi refeita
			close(view)
			view = nil :: any
		end
		if not view then
			view = openView(one.stand, one.plot, one.mine) :: any
			if view then
				views[one.plot] = view
			end
		end
		if view then
			fill(view)
		end
	end
	if not low and not UI.lessMotion() then
		hue = (hue + L.Scan * Config.Trophies.Hue) % 1
		for _, view in views do
			for _, mini in view.minis do
				if mini.tints then
					TrophyShelf.Rainbow(mini.tints, hue)
				end
			end
		end
	end
end

---------------------------------------------------------------------
-- O que o servidor conta
---------------------------------------------------------------------

function TreasureStand.SetSnapshot(snap: any)
	local state = if type(snap) == "table" then snap.Treasures else nil
	goal = if type(state) == "table" and type(state.Next) == "table" then state.Next else nil
end

-- a primeira vez da vida: a câmera vai para a frente do mostruário e vê o item chegar
local function show(plot: Instance): boolean
	local anchors = plot:FindFirstChild("Anchors")
	if not (anchors and anchors:IsA("BasePart")) or UI.lessMotion() then
		return false
	end
	local S = L.First
	local frame = anchors.CFrame * CFrame.new(Book.At.X, 0, Book.At.Z)
	local a = CFrame.lookAt(frame * Vector3.new(S.From[1], S.From[2], S.From[3]), frame * Vector3.new(0, 2.6, -1))
	local b = CFrame.lookAt(frame * Vector3.new(S.To[1], S.To[2], S.To[3]), frame * Vector3.new(0, 3, -1.8))
	local start = os.clock()
	return Cutscenes.Film(function()
		local t = (os.clock() - start) / S.Time
		if t >= 1 then
			return nil, nil
		end
		return a:Lerp(b, 1 - (1 - t) ^ 2), S.Fov
	end, { blend = 0.35, out = 0.5 } :: any)
end

function TreasureStand.Delivered(news: any)
	if type(news) ~= "table" or type(news.Item) ~= "string" then
		return
	end
	local rate = money(tonumber(news.Rate) or 0)
	if news.First then
		task.spawn(function()
			local until_ = os.clock() + L.Wait
			while Cutscenes.Busy() and os.clock() < until_ do
				task.wait(0.1)
			end
			local plots = workspace:FindFirstChild("Plots")
			for _, plot in if plots then plots:GetChildren() else {} do
				if plot:GetAttribute("Owner") == player.UserId then
					pcall(show, plot)
				end
			end
			TreasureStand.Toast(Locale.T("TREASURE_FIRST", { rate = rate }), "good")
		end)
	else
		TreasureStand.Toast(Locale.T("TREASURE_NEW", { loot = Locale.T("ITEM_" .. news.Item), rate = rate }), "good")
	end
end

function TreasureStand.On(kind: string, data: any)
	if type(data) ~= "table" then
		return
	elseif kind == "TreasureTaken" then
		TreasureStand.Toast(Locale.T("TREASURE_TAKEN"), "good")
	elseif kind == "TreasureStolen" then
		if type(data.news) == "table" then
			TreasureStand.Toast(Locale.T("TREASURE_MINE", { loot = Locale.T("ITEM_" .. tostring(data.item)), rate = money(tonumber(data.news.Rate) or 0) }), "good")
		else
			TreasureStand.Toast(Locale.T("TREASURE_SOLD", { amount = money(tonumber(data.cash) or 0) }), "good")
		end
	end
end

function TreasureStand.Start()
	if started then
		return
	end
	started = true
	while true do
		local ok, err = pcall(TreasureStand.Scan)
		if not ok then
			warn("[TreasureStand]", err)
		end
		task.wait(L.Scan)
	end
end

return TreasureStand
