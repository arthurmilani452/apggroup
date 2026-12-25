--[[
	CodePig (ModuleScript em StarterPlayer > StarterPlayerScripts): o BARÃO TOUCINHO vivo, só nesta tela. Ele mora na praça (builder/porco.py); aqui ele
	pisca, abana a orelha, ri, engole seco e espirra, e mostra as quatro janelas da barriga e a plaquinha.
	  CodePig.Start()             acha o porco e dá vida a ele (sem ele no mapa, nada roda)
	  CodePig.Ready()             ele está no mapa?
	  CodePig.Frame()             o pé dele, com a frente (-Z) para o meio da praça
	  CodePig.SetState(state)     o CodeRules.State: a plaquinha (o "!" de quem ainda não jogou hoje, ou quanto falta para a senha nova) e as janelas
	  CodePig.Paint(i, sign?, mark?)   a janela i; sem desenho, o "?"; só com a cor, um "certo"
	  CodePig.Flip(i, sign?, mark?) ela vira como plaquinha (Config.DailyCode.Scene.Flip s)
	  CodePig.Act(act, done?)     "Laugh", "Gulp" ou "Sneeze" (as contas no CodeRules.Pose); done() uma vez, no fim, também se ele for cortado
	  CodePig.Rest()              para a cena agora e volta ao lugar
	  CodePig.Hold(act, t)        parado no segundo t (as conferências e as fotos)
	As peças são achadas pelo nome do rótulo (Barriga, OrelhaE, Cartola...), na versão em blocos e no modelo do Blender: quando a troca acontece
	(o atributo Swapped do Model), ele junta tudo de novo. O ponto e o eixo de cada uma são os atributos Pivot_ e Axis_ do mesmo Model.
	Parado ele não custa nada: só mexe quando a câmera está a menos de Config.DailyCode.Life.Near, e com gráficos leves só nas cenas da tela.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local Rules = require(Shared:WaitForChild("CodeRules"))
local CodeSign = require(script.Parent:WaitForChild("CodeSign"))
local FX = require(script.Parent:WaitForChild("FX"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local CodePig = {}

local C = Config.DailyCode
local L, Life = C.Look, C.Life
local rgb = Color3.fromRGB
local STILL = { Placa = true, PlacaTexto = true, Pedestal = true, Anchor = true, Hitbox = true } -- não balança com o corpo
local LABELS = { "Barriga", "OrelhaE", "OrelhaD", "OlhoE", "OlhoD", "Focinho", "Cartola", "Monoculo", "Rabo" }

type Piece = { Part: BasePart, Rest: CFrame, Label: string }
type Window = { Part: BasePart, Card: Frame, Corner: UICorner, Sign: GuiObject?, Ask: TextLabel, What: string, Turn: number }

local anchor: BasePart? = nil
local pieces: { Piece } = {}
local pivots: { [string]: CFrame } = {}
local windows: { Window } = {}
local cheeks: { BasePart } = {}
local drop: BasePart? = nil
local title: TextLabel?, wait: TextLabel?, badge: GuiObject? = nil, nil, nil
local latest: Rules.State? = nil
local freshAt = 0 -- quando o State chegou (os.clock): o relógio da plaquinha conta daí
local acting: { Name: string, At: number, Done: (() -> ())?, Link: RBXScriptConnection }? = nil

---------------------------------------------------------------------
-- As peças
---------------------------------------------------------------------

local function labelOf(name: string): string
	for _, label in LABELS do
		if name == label or string.sub(name, 1, #label + 1) == label .. "_" then
			return label
		end
	end
	return if string.sub(name, 1, 6) == "Janela" then "Barriga" else "Corpo"
end

local function gather(foot: BasePart)
	local model = foot.Parent :: Instance
	local shape = if model:GetAttribute("Swapped") then Life.Model else Life
	for _, window in windows do
		window.Part.Size = Vector3.new(shape.Window, shape.Window, window.Part.Size.Z)
		window.Corner.CornerRadius = UDim.new(shape.Round, 0)
	end
	table.clear(pieces)
	table.clear(pivots)
	for _, label in LABELS do
		local point, axis = model:GetAttribute("Pivot_" .. label), model:GetAttribute("Axis_" .. label)
		if typeof(point) == "Vector3" and typeof(axis) == "Vector3" then
			local side = if math.abs(axis.Y) > 0.9 then Vector3.xAxis else Vector3.yAxis
			pivots[label] = CFrame.lookAlong(point, axis, side) -- o -Z daqui é o eixo
		end
	end
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") and not STILL[d.Name] and string.sub(d.Name, 1, 6) ~= "Placa_" and d.Name ~= "Pivot" then
			local rest = foot.CFrame:ToObjectSpace(d.CFrame)
			if not (labelOf(d.Name) == "Corpo" and rest.Y < Life.Foot) then -- no modelo, o pedestal e a almofada também são "Corpo"
				table.insert(pieces, { Part = d, Rest = rest, Label = labelOf(d.Name) })
			end
		end
	end
end

local ZERO = { 0, 0, 0, 0 }
local function place(pose: Rules.Pose, puff: number, sweat: number)
	local foot = anchor
	if not foot then
		return
	end
	local base = foot.CFrame
	local all = pose.Tudo or ZERO
	local whole = base * CFrame.new(all[2], all[3], all[4])
	local moved: { [string]: CFrame } = { Corpo = whole }
	for label, pivot in pivots do
		local v = pose[label] or ZERO
		moved[label] = whole * CFrame.new(v[2], v[3], v[4]) * pivot * CFrame.Angles(0, 0, -math.rad(v[1])) * pivot:Inverse() -- (o eixo é o -Z do ponto)
	end
	local parts, frames = table.create(#pieces), table.create(#pieces)
	for i, piece in pieces do
		parts[i], frames[i] = piece.Part, (moved[piece.Label] or whole) * piece.Rest
	end
	for i, window in windows do
		table.insert(parts, window.Part)
		table.insert(frames, (moved.Barriga or whole) * CFrame.new(C.Windows[i], Life.WindowY, C.View.Front - 0.05))
	end
	Workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
	for i, cheek in cheeks do
		cheek.Transparency = if puff > 0.02 then 0 else 1
		cheek.Size = Vector3.new(L.Cheek.Size[1], L.Cheek.Size[2], L.Cheek.Size[3]) * math.max(0.05, puff)
		cheek.CFrame = whole * CFrame.new((if i == 1 then -1 else 1) * L.Cheek.At[1], L.Cheek.At[2], L.Cheek.At[3])
	end
	if drop then
		drop.Transparency = if sweat > 0 then 0 else 1
		drop.CFrame = whole * CFrame.new(L.Sweat.At[1], L.Sweat.At[2] - sweat * L.Sweat.Fall, L.Sweat.At[3])
	end
end

---------------------------------------------------------------------
-- As cenas
---------------------------------------------------------------------

local function stop()
	local a = acting
	if not a then
		return
	end
	acting = nil
	a.Link:Disconnect()
	place({}, 0, 0)
	if a.Done then
		task.spawn(a.Done)
	end
end

function CodePig.Act(act: string, done: (() -> ())?)
	stop()
	if not anchor then
		if done then
			task.spawn(done)
		end
		return
	end
	local long, calm = Rules.Length(act), UI.lessMotion()
	local mine: any = { Name = act, At = os.clock(), Done = done }
	mine.Link = RunService.PreRender:Connect(function()
		local t = os.clock() - mine.At
		if acting ~= mine then
			return
		elseif t >= long then
			stop()
			return
		end
		place(Rules.Pose(act, t, calm))
	end)
	acting = mine
end

function CodePig.Rest()
	stop()
end

function CodePig.Hold(act: string, t: number)
	stop()
	place(Rules.Pose(act, t, UI.lessMotion()))
end

-- quem passa na praça: ele pisca e, de vez em quando, abana uma orelha
local function idle()
	local n = 0
	while anchor and anchor.Parent do
		task.wait(Life.Every[1] + math.random() * (Life.Every[2] - Life.Every[1]))
		local camera = Workspace.CurrentCamera
		local low = Players.LocalPlayer:GetAttribute("LowGfx") == true
		if camera and anchor and not acting and not low and not UI.lessMotion() and (camera.CFrame.Position - anchor.Position).Magnitude < Life.Near then
			n += 1
			CodePig.Act(if n % 4 == 0 then "Twitch" else "Blink")
		end
	end
end

---------------------------------------------------------------------
-- As janelas e a plaquinha
---------------------------------------------------------------------

local function board(name: string, size: Vector3, at: CFrame, pixels: number): (BasePart, SurfaceGui)
	local part = FX.Block(FX.Folder(), size, L.Tile)
	part.Name, part.Transparency, part.CFrame = name, 1, at
	local gui = UI.create("SurfaceGui", {
		Name = "Gui", Face = Enum.NormalId.Front, SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud, PixelsPerStud = pixels, LightInfluence = 0.25, MaxDistance = 80, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = part,
	})
	return part, gui
end

function CodePig.Paint(i: number, sign: number?, mark: number?)
	local window = windows[i]
	local what = (sign or 0) .. ":" .. tostring(mark)
	if not window or window.What == what then
		return
	end
	window.What = what
	if window.Sign then
		window.Sign:Destroy()
		window.Sign = nil
	end
	local shown = sign ~= nil or mark ~= nil -- só a cor, sem o desenho: um "certo"
	window.Ask.Visible = not shown
	window.Card.BackgroundColor3 = if shown then CodeSign.Tint(mark) else rgb(L.Glass[1], L.Glass[2], L.Glass[3])
	if shown then
		window.Sign = CodeSign.Draw(window.Card, sign, { ZIndex = 2 })
	end
end

function CodePig.Flip(i: number, sign: number?, mark: number?)
	local window = windows[i]
	if not window then
		return
	end
	window.Turn += 1
	local turn, half = window.Turn, C.Scene.Flip / 2
	if UI.lessMotion() then
		CodePig.Paint(i, sign, mark)
		return
	end
	TweenService:Create(window.Card, TweenInfo.new(half, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Size = UDim2.fromScale(1, 0.04) }):Play()
	task.delay(half, function()
		if window.Turn == turn then
			CodePig.Paint(i, sign, mark)
		end
		TweenService:Create(window.Card, TweenInfo.new(half, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Size = UDim2.fromScale(1, 1) }):Play()
	end)
end

-- de quem não está com a tela aberta: "?" até acabar, e a senha depois do fim (ela já sabe)
local function rest(state: Rules.State?)
	for i, window in windows do
		window.Turn += 1 -- fechou a tela com uma janela virando: ela não pinta por cima
		local code = state and state.Over and state.Code
		CodePig.Paint(i, if code then tonumber(string.sub(code, i, i)) else nil, if code then (if (state :: Rules.State).Won then 2 else 0) else nil)
	end
end
CodePig.Windows = function()
	rest(latest)
end

local function plaque()
	local state = latest
	if not (title and wait and badge) then
		return
	end
	local over = state ~= nil and state.Over
	title.Visible, wait.Visible, badge.Visible = not over, over, state ~= nil and not over and not state.Wait
	if over and state then
		local h, m = Rules.Clock(state.Left - (os.clock() - freshAt))
		wait.Text = Locale.T("CODE_NEW_IN", { h = h, m = m })
	end
end

function CodePig.SetState(state: Rules.State?)
	latest, freshAt = state, os.clock()
	plaque()
end

---------------------------------------------------------------------

function CodePig.Ready(): boolean
	return anchor ~= nil
end

function CodePig.Frame(): CFrame
	return if anchor then anchor.CFrame else CFrame.identity
end

local function build(foot: BasePart)
	for i, x in C.Windows do
		local part, gui = board("CodeWindow" .. i, Vector3.new(Life.Window, Life.Window, 0.04), foot.CFrame * CFrame.new(x, Life.WindowY, C.View.Front - 0.05), 120)
		local corner = UI.create("UICorner", { CornerRadius = UDim.new(Life.Round, 0) })
		local card = UI.create("Frame", {
			Name = "Card", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1, 1), BackgroundColor3 = rgb(L.Glass[1], L.Glass[2], L.Glass[3]), BorderSizePixel = 0, Skin = false, Parent = gui,
		}, { corner })
		local ask = UI.label({ Name = "Ask", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.7, 0.7), Text = "?", Font = UI.TitleFont, TextColor3 = rgb(L.Ask[1], L.Ask[2], L.Ask[3]), StrokeThickness = 4, Parent = card })
		windows[i] = { Part = part, Card = card, Corner = corner, Sign = nil, Ask = ask, What = "0:nil", Turn = 0 }
	end
	for i = 1, 2 do -- as bochechas cheias de ar e a gota de suor: só aparecem na cena
		cheeks[i] = FX.Block(FX.Folder(), Vector3.one * 0.05, L.Cheek.Color)
		cheeks[i].Name, cheeks[i].Transparency = "CodeCheek", 1
		UI.create("SpecialMesh", { MeshType = Enum.MeshType.Sphere, Parent = cheeks[i] })
	end
	local sweat = FX.Block(FX.Folder(), Vector3.new(L.Sweat.Size[1], L.Sweat.Size[2], L.Sweat.Size[3]), L.Sweat.Color)
	sweat.Name, sweat.Transparency = "CodeSweat", 1
	UI.create("SpecialMesh", { MeshType = Enum.MeshType.Sphere, Parent = sweat })
	drop = sweat
	-- a plaquinha: o nome do jogo é do mapa; aqui entram o "!" e o relógio
	local plate = (foot.Parent :: Instance):WaitForChild("PlacaTexto", 20)
	local gui = plate and plate:FindFirstChild("Gui")
	local text = gui and gui:FindFirstChild("Title")
	if gui and text and text:IsA("TextLabel") then
		title = text
		wait = UI.create("TextLabel", {
			Name = "Wait", Position = text.Position, Size = text.Size, BackgroundTransparency = 1, Font = text.Font, TextColor3 = text.TextColor3, TextScaled = true, Text = "", Visible = false, ZIndex = 2, Parent = gui,
		})
		local dot = UI.create("Frame", {
			Name = "New", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.fromScale(1, 0.5), Size = UDim2.fromScale(0.23, 0.86), BackgroundColor3 = UI.Colors.Red, BorderSizePixel = 0, Visible = false, ZIndex = 3, Skin = false, Parent = gui,
		}, { UI.create("UICorner", { CornerRadius = UDim.new(0.5, 0) }), UI.aspect(1) })
		UI.label({ Name = "Mark", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.9, 0.86), Text = "!", Font = UI.TitleFont, StrokeThickness = 2, ZIndex = 3, Parent = dot })
		badge = dot
	end
end

function CodePig.Start()
	local map = Workspace:WaitForChild("Map", 60)
	local model = map and (map:FindFirstChild("BaraoToucinho", true) or map:WaitForChild("BaraoToucinho", 30))
	local foot = model and model:WaitForChild("Anchor", 20)
	if not (model and foot and foot:IsA("BasePart")) then
		return
	end
	build(foot)
	anchor = foot
	gather(foot)
	-- o modelo do Blender entra depois, no lugar das peças (Game/Swaps). De longe o ModelCull o tira da tela e devolve (CullMoves): as peças são as
	-- mesmas e continuam valendo; só se ele estava fora quando foram contadas é que se conta de novo na volta
	local counted = model:FindFirstChild("Model3D")
	local function again()
		stop()
		task.wait(0.2)
		counted = model:FindFirstChild("Model3D")
		gather(foot)
	end
	model:GetAttributeChangedSignal("Swapped"):Connect(again)
	model.ChildAdded:Connect(function(child)
		if child.Name == "Model3D" and child ~= counted then
			again()
		end
	end)
	CodePig.SetState(latest)
	rest(latest)
	task.spawn(idle)
	task.spawn(function()
		while foot.Parent do
			task.wait(10)
			plaque()
		end
	end)
end

return CodePig
