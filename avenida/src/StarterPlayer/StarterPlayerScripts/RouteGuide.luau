--[[
	RouteGuide (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A rota na tela: o cartão no topo do meio (desenho do alvo, nome, metros e uma agulha que gira com a câmera), as setas no chão e o marco
	em cima do alvo (Wayfinder). Quem escolhe o alvo é o RouteRules.Goal: com o malote na mão é sempre a minha base, sem X para fechar; sem
	malote, o golpe que a pessoa marcou no celular (PhonePanel). Quando o tutorial acaba, marca sozinho o próximo golpe bom para ela: a loja do próximo
	tesouro (Shared/TreasureRules.Next). Depois de cada entrega também, até o mostruário encher ou ela fechar no X.
	Só guia: não muda prêmio, tempo nem distância de nada.
	  RouteGuide.Start(onHeight)    - cria tudo; onHeight(aparece, altura) avisa o ClientMain para descer o que vem embaixo
	  RouteGuide.Update(snapshot)   - recebe o State (Tutorial, Weapons, Cooldowns, PlotIndex)
	  RouteGuide.Mark(alvo ou nil)  - um golpe (o id dele), "Base", "JunkShop", "Plot<n>" (a vingança), "Crown<n>" (a coroa) ou nil para parar
	  RouteGuide.Marked()           - o que está marcado
	  RouteGuide.Suggest()          - entregou: sem nada marcado, aponta a loja do próximo tesouro
	  RouteGuide.StateOf(golpe)     - HeistBook.State com o que a tela sabe agora
	  RouteGuide.Target()           - o lugar que ele aponta agora (Attachment), ou nil
	  RouteGuide.Fly(desenho, de, tamanho) - o desenho voa do celular até o cartão
	  RouteGuide.SetTop(y)          - altura do cartão
	  RouteGuide.OnCarry            - função chamada com true/false quando o malote entra e sai da mão
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Config = require(Shared:WaitForChild("Config"))
local Format = require(Shared:WaitForChild("Format"))
local HeistBook = require(Shared:WaitForChild("HeistBook"))
local SpeedGate = require(Shared:WaitForChild("SpeedGate"))
local Locale = require(Shared:WaitForChild("Locale"))
local RouteRules = require(Shared:WaitForChild("RouteRules"))
local TreasureRules = require(Shared:WaitForChild("TreasureRules"))
local TrophyRules = require(Shared:WaitForChild("TrophyRules"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))
local Wayfinder = require(script.Parent:WaitForChild("Wayfinder"))

local RouteGuide = {}
RouteGuide.OnCarry = nil :: ((boolean) -> ())?

local C = UI.Colors
local R = Config.Route
local S = R.Card
local player = Players.LocalPlayer
local guide = Wayfinder.new("AvenidaRouteFX")

local mark: string? = nil
local tutorial: number? = nil
local snapshotNow: { [string]: any } = {}
local topY = UI.TOP_INSET + Config.UI.Toast.Margin
local onHeight: ((boolean, number) -> ())? = nil
local gui: ScreenGui? = nil
local card: any = nil -- as peças do cartão
local shown: string? = nil -- o alvo do cartão que está na tela
local arrivedAt: number? = nil
local carrying = false
local chased = false
local target: Attachment? = nil
local targetGoal: string? = nil
local ticked = -1e9
local enough = false -- fechou no X o tesouro que a rota sugeriu: nesta visita ela não sugere mais

function RouteGuide.Name(goal: string): string
	if goal == "Base" then
		return Locale.T("ROUTE_BASE")
	elseif goal == "JunkShop" then
		return Locale.T("ROUTE_JUNKSHOP")
	elseif string.match(goal, "^Plot%d+$") then -- a vingança
		local plots = Workspace:FindFirstChild("Plots")
		local plot = plots and plots:FindFirstChild(goal)
		return Locale.T("REVENGE_ROUTE", { name = tostring(plot and plot:GetAttribute("OwnerName") or "") })
	elseif string.match(goal, "^Crown%d+$") then -- a coroa da avenida (DisputePanel)
		local dispute = ReplicatedStorage:FindFirstChild("Dispute")
		return Locale.T("DISPUTE_ROUTE", { name = tostring(dispute and dispute:GetAttribute("CrownName") or "") })
	end
	return Locale.T("SHOP_" .. goal)
end

function RouteGuide.Icon(goal: string): string
	if string.match(goal, "^Crown%d+$") then
		return if (AssetIds.dis_coroa or "") ~= "" then "dis_coroa" else "EmblemaCoroa"
	end
	local heist = HeistBook.Find(goal)
	return if heist then heist.Icon elseif goal == "Base" then "casa" elseif goal ~= "JunkShop" then (if AssetIds.vinganca then "vinganca" else "casa") else "pecas"
end

function RouteGuide.StateOf(heist: HeistBook.Heist): (string, number?, number?)
	local folder = Workspace:FindFirstChild(heist.Folder)
	local round = Workspace:FindFirstChild("Shops") -- o relógio da rodada é um só, também para as lojinhas
	local model = folder and folder:FindFirstChild(heist.Id)
	local register = model and model:FindFirstChild("Register")
	local cooldowns = snapshotNow.Cooldowns
	return HeistBook.State(heist, {
		Now = Workspace:GetServerTimeNow(),
		Stock = model and tonumber(model:GetAttribute("Stock")),
		Closed = model and model:GetAttribute("Closed"),
		RoundEndsAt = round and tonumber(round:GetAttribute("RoundEndsAt")),
		Cooldown = if type(cooldowns) == "table" then cooldowns[heist.Id] else nil,
		HeldBy = register and register:GetAttribute("HeldBy"),
		ReopenAt = register and register:GetAttribute("ReopenAt"),
		UserId = player.UserId,
	})
end

local SOFT = Color3.fromHex("#6A6190") -- a letra pequena em cima do papel branco

-- o próximo tesouro, enquanto há lugar vago no mostruário e a loja dele está aberta
local function treasure(): any
	local state = snapshotNow.Treasures
	local goal = if type(state) == "table" and type(state.Next) == "table" then state.Next else nil
	if not goal or #TreasureRules.Decode(state.Text) >= (tonumber(state.Slots) or 0) then
		return nil
	end
	local heist = HeistBook.Find(goal.ShopId)
	return if heist and RouteGuide.StateOf(heist) == "open" then goal else nil
end

---------------------------------------------------------------------
-- O cartão
---------------------------------------------------------------------

local function build(screen: ScreenGui)
	local frame = UI.create("Frame", {
		Name = "Route", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, topY), Size = UDim2.fromOffset(S.W, S.H), Visible = false, Parent = screen,
	})
	local rim = Toy.Plate(frame, C.Action)
	UI.autoScale(frame)
	-- o desenho do golpe pula para fora da placa
	local icon = Toy.Image(frame, "Icon", "malote", {
		AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0, S.Icon * 0.42, 0.5, -5), Size = UDim2.fromOffset(S.Icon, S.Icon), Rotation = -5, ScaleType = Enum.ScaleType.Fit, ZIndex = 4,
	})
	-- a bússola: o mostrador parado e a seta que gira
	local dish = UI.create("Frame", { Name = "Dish", AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.fromOffset(S.Needle, S.Needle), BackgroundTransparency = 1, ZIndex = 3, Parent = frame })
	Toy.Image(dish, "Face", "toy_bussola", { Size = UDim2.fromScale(1, 1), ZIndex = 1 })
	local dial = Toy.Image(dish, "Dial", "toy_seta", { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.54, 0.54), ZIndex = 2 })
	local left = S.Icon * 0.92 + 4
	local function text(name: string, y: number, h: number, props: { [string]: any }): TextLabel
		props.Name, props.Position, props.Parent = name, UDim2.fromOffset(left, y), frame
		props.Size, props.ZIndex, props.TextXAlignment = UDim2.new(1, 0, 0, h), 3, Enum.TextXAlignment.Left
		return UI.label(props)
	end
	local title = text("Title", 0, 28, { Text = "", Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0 })
	local caption = text("Caption", 29, 22, { Text = "", Font = UI.NumberFont, TextColor3 = SOFT, StrokeThickness = 0 })
	local meters = UI.label({
		Name = "Meters", AnchorPoint = Vector2.new(1, 0.5), Size = UDim2.fromOffset(S.Meters, 32), Text = "", Font = UI.TitleFont, TextColor3 = C.Action, StrokeThickness = 3.5, TextXAlignment = Enum.TextXAlignment.Right, ZIndex = 3, Parent = frame,
	})
	local clear = UI.bare({
		Name = "Clear", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(1, -10, 0.5, 0), Size = UDim2.fromOffset(S.Clear, S.Clear), ZIndex = 5, Parent = frame,
	}, "", function()
		local prize = treasure()
		enough = enough or prize ~= nil and prize.ShopId == mark
		RouteGuide.Mark(nil)
	end)
	Toy.Image(clear, "Cross", "toy_xis", { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1.16, 1.16), ScaleType = Enum.ScaleType.Fit, ZIndex = 5 })
	card = { frame = frame, rim = rim, icon = icon, dish = dish, dial = dial, title = title, caption = caption, meters = meters, clear = clear, left = left }
end

-- o X só existe na rota escolhida; sem ele, a bússola e os metros vão para a ponta
local function place(withClear: boolean)
	local right = if withClear then S.Clear / 2 + 16 else 8
	card.clear.Visible = withClear
	card.dish.Position = UDim2.new(1, -right - S.Needle / 2, 0.5, 0)
	card.meters.Position = UDim2.new(1, -(right + S.Needle + 6), 0.5, 0)
	local w = S.W - card.left - right - S.Needle - S.Meters - 12
	local two = card.caption.Text ~= ""
	card.title.Position = UDim2.fromOffset(card.left, if two then 4 else (S.H - 28) / 2)
	card.title.Size, card.caption.Size = UDim2.fromOffset(w, 28), UDim2.fromOffset(w, 22)
end

local function paint(goal: string?)
	local frame = card.frame
	local new = goal ~= shown
	shown = goal
	frame.Visible = goal ~= nil
	if new and onHeight then
		onHeight(goal ~= nil, if goal then S.H + S.Gap else 0)
	end
	if not goal then
		return
	end
	local color = if chased then C.Danger elseif carrying then C.Gain else C.Action
	card.rim(color)
	card.dial.ImageColor3, card.meters.TextColor3 = Skin.Tint(color), color
	local prize = if carrying then nil else treasure() -- a rota até o próximo tesouro mostra o item, e a loja embaixo
	prize = if prize and prize.ShopId == goal then prize else nil
	local trophy = if prize then TrophyRules.Of(prize.Item) else nil
	card.icon.Image = (if trophy then AssetIds[trophy.Icon] else nil) or AssetIds[if carrying then "kit_i_malote" else RouteGuide.Icon(goal)] or AssetIds.malote or ""
	card.title.Text = UI.upper(if arrivedAt
		then Locale.T("ROUTE_ARRIVED")
		elseif carrying then Locale.T("ROUTE_CARRY")
		elseif prize then Locale.T("ITEM_" .. prize.Item)
		else RouteGuide.Name(goal))
	local character = player.Character
	local bag = tonumber(character and character:GetAttribute("Carrying")) or 0
	card.caption.Text = if chased
		then Locale.T("ROUTE_CHASED")
		elseif carrying then Locale.T("ROUTE_BAG", { amount = Format.Number(bag, 0, if Locale.Language() == "pt" then "." else ",") })
		elseif arrivedAt then RouteGuide.Name(goal)
		elseif prize then Locale.T("ROUTE_TREASURE", { shop = RouteGuide.Name(goal) })
		else "" -- as setas no chão já dizem o resto
	card.caption.TextColor3 = if chased then C.Danger else SOFT
	place(not carrying and arrivedAt == nil)
	if new then
		UI.popIn(frame)
	end
end

---------------------------------------------------------------------
-- A cada quadro
---------------------------------------------------------------------

local function hide()
	guide:Hide()
end

local function step()
	local character = player.Character
	local bag = tonumber(character and character:GetAttribute("Carrying")) or 0
	local goal = RouteRules.Goal({ Tutorial = tutorial, Carrying = bag, Mark = mark })
	local nowCarrying, nowChased = goal ~= nil and bag > 0, player:GetAttribute("Chased") == true
	local changed = goal ~= shown or nowCarrying ~= carrying or nowChased ~= chased
	if nowCarrying ~= carrying then
		carrying = nowCarrying
		arrivedAt = nil
		if RouteGuide.OnCarry then
			RouteGuide.OnCarry(carrying)
		end
	end
	if nowChased and not chased and goal then
		UI.pulse(card.frame, 0.08)
	end
	chased = nowChased
	if arrivedAt and os.clock() - arrivedAt >= R.ArrivedHold then
		arrivedAt, mark = nil, nil
		return
	end
	if changed then
		paint(goal)
	end
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not goal or arrivedAt or not (gui and gui.Enabled) or not (root and root:IsA("BasePart")) then
		hide()
		return
	end
	local now = os.clock()
	local tick = now - ticked >= R.Tick
	if targetGoal ~= goal or not (target and target.Parent) then
		if targetGoal ~= goal or tick then
			target, targetGoal, tick = Wayfinder.Find(goal, tonumber(snapshotNow.PlotIndex)), goal, true
		end
	end
	local to = target
	if not to then
		hide()
		return
	end
	guide:Show(root, to, {
		Color = if carrying then R.CarryColor else R.Color,
		Icon = RouteGuide.Icon(goal),
		Arrive = R.Arrive,
		Arrows = player:GetAttribute("RouteOff") ~= true,
	})
	local path = guide:pathTo(root, to)
	local x, z = RouteRules.At(path, R.Ahead)
	local ahead = if x and z then Vector3.new(x, 0, z) else to.WorldPosition
	local camera = Workspace.CurrentCamera
	local look = if camera then camera.CFrame.LookVector else root.CFrame.LookVector
	card.dial.Rotation = RouteRules.Needle(look.X, look.Z, ahead.X - root.Position.X, ahead.Z - root.Position.Z)
	if tick then
		ticked = now
		card.meters.Text = Locale.T("ROUTE_METERS", { n = RouteRules.Meters(RouteRules.Length(path)) })
		if not carrying and ((to.WorldPosition - root.Position) * Vector3.new(1, 0, 1)).Magnitude <= R.Arrive then
			arrivedAt = now
			paint(goal)
			UI.pulse(card.frame, 0.1)
			UISound.Play("UiEquip")
		end
	end
end

---------------------------------------------------------------------
-- Entradas
---------------------------------------------------------------------

function RouteGuide.Mark(goal: string?)
	mark, arrivedAt = goal, nil
	if goal and shown == goal then
		paint(goal)
	end
end

function RouteGuide.Marked(): string?
	return mark
end

function RouteGuide.Target(): Attachment?
	return if mark then Wayfinder.Find(mark, tonumber(snapshotNow.PlotIndex)) else nil
end

function RouteGuide.Playing(): boolean
	return tutorial ~= nil and tutorial > Config.Tutorial.Steps
end

function RouteGuide.Suggest()
	local goal = if RouteGuide.Playing() and not mark and not enough then treasure() else nil
	if goal then
		RouteGuide.Mark(goal.ShopId)
	end
end

function RouteGuide.Update(snapshot: any)
	if type(snapshot) ~= "table" then
		return
	end
	snapshotNow = snapshot
	local before = tutorial
	tutorial = tonumber(snapshot.Tutorial) or tutorial
	-- acabou de sair do tutorial: já aponta o próximo golpe
	if before and before <= Config.Tutorial.Steps and RouteGuide.Playing() then
		RouteGuide.Suggest()
	end
	if before and before <= Config.Tutorial.Steps and RouteGuide.Playing() and not mark then
		local heist = HeistBook.Pick(snapshot.Weapons, function(h)
			return RouteGuide.StateOf(h) == "open"
		end, SpeedGate.Kmh(snapshot))
		RouteGuide.Mark(heist and heist.Id)
	end
end

function RouteGuide.Fly(image: string, from: Vector2, size: Vector2)
	if UI.lessMotion() or not gui then
		return
	end
	local layer = UI.create("ScreenGui", {
		Name = "AvenidaRouteFly", IgnoreGuiInset = true, ResetOnSpawn = false, DisplayOrder = Config.UI.Panel.ToastDisplayOrder - 1, Parent = gui.Parent,
	})
	local scale = UI.currentScale()
	local small = S.Icon * scale
	local inset = if card then card.frame.AbsolutePosition.Y - topY else 0 -- a posição absoluta conta a barra do Roblox
	local picture = UI.create("ImageLabel", {
		Image = AssetIds[image] or "", BackgroundTransparency = 1, ScaleType = Enum.ScaleType.Fit, Position = UDim2.fromOffset(from.X, from.Y - inset), Size = UDim2.fromOffset(size.X, size.Y), Parent = layer,
	})
	TweenService:Create(picture, TweenInfo.new(R.Fly, Enum.EasingStyle.Quad, Enum.EasingDirection.In), {
		Position = UDim2.new(0.5, -S.W / 2 * scale, 0, topY), Size = UDim2.fromOffset(small, small),
	}):Play()
	task.delay(R.Fly, function()
		layer:Destroy()
	end)
end

function RouteGuide.SetTop(y: number)
	topY = y
	if card then
		card.frame.Position = UDim2.new(0.5, 0, 0, y)
	end
end

function RouteGuide.Start(heightCallback: ((boolean, number) -> ())?)
	onHeight = heightCallback
	local screen = UI.create("ScreenGui", {
		Name = "AvenidaRoute",
		ResetOnSpawn = false,
		IgnoreGuiInset = true,
		DisplayOrder = 5, -- como o tutorial: acima do HUD, abaixo dos painéis e dos avisos
		ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
		Parent = player:WaitForChild("PlayerGui"),
	})
	gui = screen
	build(screen)
	RunService.Heartbeat:Connect(function()
		local ok, err = pcall(step)
		if not ok then
			warn("[RouteGuide]", err)
			guide:Clear()
		end
	end)
end

return RouteGuide
