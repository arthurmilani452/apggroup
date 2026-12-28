--[[
	TreadmillPicker (ModuleScript em StarterPlayer > StarterPlayerScripts): o quadro dos jogos, do lado de cada esteira: seis botões em relevo com a medalha
	de cada um. Clicou (mouse), tocou (celular) ou apertou (controle), o botão afunda e o mini-jogo começa: em cima da lona, na hora; do lado dela, o boneco
	dá um pulo para cima da lona e começa. As contas (o lugar, o tamanho na tela, os botões) são do Shared/TreadmillMenu; quem joga é o TreadmillGames;
	quem manda é o servidor (remoto TreadmillPick: ele confere quem é, onde está e se já não é hora de pagar).
	- Cada tela desenha os quadros de perto; o do dono fica no lugar em que cabe na tela dele e a placa olha para a câmera dele (gira em volta do poste).
	  Com o celular em pé, enquanto ele corre, o quadro vai para o alto, por cima da cabeça.
	- Com um mini-jogo na esteira o quadro sai (desce na grama, ou sobe) e volta no fim, com a medalha nova entrando no botão.
	- O quadro de outra pessoa não joga: o botão só balança.
	- Som, só o toque curto e baixo de quem apertou. Nada de laço.
	- O modelo é o QuadroJogos (Blender); sem ele, a placa em blocos do Menu.Rows com as coisas do TreadmillToys em cima.
	  TreadmillPicker.Start()
]]

local ContextActionService = game:GetService("ContextActionService")
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Menu = require(Shared:WaitForChild("TreadmillMenu"))
local Play = require(Shared:WaitForChild("TreadmillPlay"))
local Toys = require(Shared:WaitForChild("TreadmillToys"))
local FX = require(script.Parent:WaitForChild("FX"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local TreadmillFX = require(script.Parent:WaitForChild("TreadmillFX"))
local TreadmillGames = require(script.Parent:WaitForChild("TreadmillGames"))
local Parts = require(script.Parent:WaitForChild("TreadmillParts"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local TreadmillPicker = {}

local M = Config.FX.TreadmillMenu
local NEAR = Config.FX.Near
local BAR = Config.FX.Treadmill.Bar
local SPARK = Config.FX.TreadmillPlay.Spark
local HAND = "rbxasset://SystemCursors/PointingHand"
local MOVE, PRESS = "TreadmillPickerMove", "TreadmillPickerPress"
local POP = 0.45 -- a medalha nova entrando no botão
local AGAIN = 0.4 -- de um aperto ao outro

local player = Players.LocalPlayer

-- uma peça: onde ela fica no frame dela (o da placa ou o do botão), na escala 1
type Piece = { part: BasePart, at: CFrame, size: Vector3 }
type Key = { n: number, center: Vector3, body: { Piece }, ring: { Piece }, medal: number, hover: number, pressed: number, denied: number, popped: number, last: boolean, lit: boolean }
type Board = {
	model: Model, plot: Instance, belt: BasePart, frame: CFrame, mine: boolean, folder: Model, labels: { [string]: { Piece } },
	keys: { Key }, place: Menu.Place, yaw: number, u: number, toys: string?, shown: any, wave: number, hold: number, drawn: boolean, moved: boolean, want: Menu.Place?, wantAt: number,
}

local boards: { [Model]: Board } = {}
local been: { [Instance]: number } = {} -- quanto de presença tinha o quadro de cada base (a esteira refeita não faz o quadro subir de novo)
local remote: RemoteEvent? = nil
local picked = false -- já escolheu alguma coisa nesta visita: o convite não aparece mais
local lastPress = 0
local touches: { [InputObject]: { at: Vector3, born: number } } = {}
local pad: { n: number, till: number } = { n = 1, till = 0 }
local padOn = 0 -- 0 = nada preso no controle; 1 = só os lados; 2 = escolhendo
local pointing = false -- o cursor virou a mãozinha
local leaping = false

local function lowGfx(): boolean
	return player:GetAttribute("LowGfx") == true
end

local function color(rgb: { number }): Color3
	return Color3.fromRGB(rgb[1], rgb[2], rgb[3])
end

local function smooth(u: number): number
	return u * u * (3 - 2 * u)
end

---------------------------------------------------------------------
-- a montagem
---------------------------------------------------------------------
local function flat(model: Model, from: CFrame, scale: number, into: { Piece }, parent: Instance)
	local origin = model:GetPivot()
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			local at = origin:ToObjectSpace(part.CFrame)
			table.insert(into, { part = part, at = from * CFrame.new(at.Position * scale) * at.Rotation, size = part.Size * scale })
			part.Parent = parent
		end
	end
	model:Destroy()
end

-- as peças pelo nome (o começo dele, antes do "_" da cor): a placa, a moldura de cada lugar, os seis botões, os dois aros, a coroa
local function pieces(folder: Model): { [string]: { Piece } }
	local labels: { [string]: { Piece } } = {}
	local function put(label: string, piece: Piece)
		local list = labels[label] or {}
		labels[label] = list
		table.insert(list, piece)
	end
	local model = FX.Made(M.Model)
	if model then
		local origin = model:GetPivot()
		for _, part in model:GetDescendants() do
			if part:IsA("BasePart") then
				put(string.match(part.Name, "^%a+") or "Quadro", { part = part, at = origin:ToObjectSpace(part.CFrame), size = part.Size })
				part.Parent = folder
			end
		end
		model:Destroy()
		return labels
	end
	for _, row in Menu.Rows() do
		local size = Vector3.new(row.Size[1], row.Size[2], row.Size[3])
		local part = FX.Block(folder, size, row.Color, if row.Shape == "Cylinder" then Enum.PartType.Cylinder elseif row.Shape == "Ball" then Enum.PartType.Ball else nil)
		part.Name = row.Part
		put(row.Part, { part = part, at = CFrame.new(row.At[1], row.At[2], row.At[3]) * Parts.Turn(row.At[4], row.At[5], row.At[6]), size = size })
	end
	for n, kind in Menu.Kinds do
		local spec, list = Menu.Things[kind], {}
		local right, up = Menu.Spot(n)
		local thing, lift, scale = Parts.Make(spec.Thing)
		thing:ScaleTo(scale * spec.K)
		local at = CFrame.new(-right - spec.At[1], up + spec.At[2], -spec.At[3]) * Parts.Turn(spec.Turn[1], spec.Turn[2], spec.Turn[3]) * CFrame.new(0, lift * spec.K, 0)
		flat(thing, at, 1, list, folder)
		labels[kind] = list
	end
	return labels
end

local function away(piece: Piece, center: Vector3): Piece
	return { part = piece.part, at = CFrame.new(-center) * piece.at, size = piece.size }
end

local function copies(list: { Piece }?, first: Vector3, folder: Model): { Piece }
	local out = {}
	for _, piece in list or {} do
		local part = piece.part:Clone()
		part.Parent = folder
		table.insert(out, away({ part = part, at = piece.at, size = piece.size }, first))
	end
	return out
end

-- o aro de cada botão: liso, ou o da medalha, na cor dela
local function dress(board: Board, key: Key, medal: number)
	for _, piece in key.ring do
		piece.part:Destroy()
	end
	local right, up = Menu.Spot(1)
	key.medal = medal
	key.ring = copies(board.labels[if medal > 0 then "AroMedalha" else "Aro"], Vector3.new(-right, up, 0), board.folder)
	for _, piece in key.ring do
		piece.part.Transparency = 0
		piece.part.Color = if medal > 0 then color(Toys.Tones[medal][1]) else color(M.Colors.Ring)
	end
	board.moved = true
end

-- que peça aparece em cada lugar: a moldura com o poste (do lado) ou com o braço (no alto); a coroa, só com os seis ouros
local function shows(board: Board, label: string): boolean
	if string.find(label, "Lado$") then
		return not board.place.High
	elseif string.find(label, "Alta$") then
		return board.place.High
	elseif label == "Coroa" then
		return board.shown.Crown
	end
	return label ~= "Aro" and label ~= "AroMedalha"
end

local function resize(board: Board)
	local k = board.place.K
	for label, list in board.labels do
		local on = shows(board, label)
		for _, piece in list do
			piece.part.Size = piece.size * k
			piece.part.Parent = if on then board.folder else nil
		end
	end
	for _, key in board.keys do
		for _, list in { key.body, key.ring } do
			for _, piece in list do
				piece.part.Size = piece.size * k
			end
		end
	end
end

local function build(model: Model, plot: Instance, belt: BasePart, mine: boolean): Board
	local folder = Instance.new("Model")
	folder.Name = "TreadmillMenu"
	local board: Board = {
		model = model, plot = plot, belt = belt, frame = TreadmillFX.FrameOf(belt), mine = mine, folder = folder, labels = pieces(folder), keys = {}, place = Menu.Stand(), yaw = M.Stand.Yaw,
		u = been[plot] or (if mine then 0 else 1), toys = nil, shown = Play.DecodeToys(nil), wave = 0, hold = 0, drawn = false, moved = true, want = nil, wantAt = 0,
	}
	for n, kind in Menu.Kinds do
		local right, up = Menu.Spot(n)
		local center = Vector3.new(-right, up, 0)
		local body = {}
		for _, piece in board.labels[kind] or {} do
			table.insert(body, away(piece, center))
		end
		board.labels[kind] = nil
		board.keys[n] = { n = n, center = center, body = body, ring = {}, medal = -1, hover = 0, pressed = -9, denied = -9, popped = -9, last = false, lit = false }
	end
	for _, label in { "Aro", "AroMedalha" } do -- os dois são moldes: cada botão usa uma cópia
		for _, piece in board.labels[label] or {} do
			piece.part.Transparency = 1
			piece.part.Parent = nil
		end
	end
	for _, key in board.keys do
		dress(board, key, 0)
	end
	resize(board)
	return board
end

local function drop(board: Board)
	boards[board.model] = nil
	been[board.plot] = board.u
	for _, list in board.labels do
		for _, piece in list do
			piece.part:Destroy()
		end
	end
	board.folder:Destroy()
end

---------------------------------------------------------------------
-- o lugar e o desenho
---------------------------------------------------------------------
local function rootOf(): (BasePart?, Humanoid?)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	return if root and root:IsA("BasePart") and humanoid and humanoid.Health > 0 then root else nil, humanoid
end

-- em cima da lona (no pulo também)
local function onBelt(belt: BasePart): boolean
	local root = rootOf()
	if not root then
		return false
	end
	local at, half = belt.CFrame:PointToObjectSpace(root.Position), belt.Size / 2
	return math.abs(at.X) <= half.X + 0.4 and math.abs(at.Z) <= half.Z + 0.4 and at.Y > 0 and at.Y < half.Y + 9
end

local function rootFrame(board: Board): CFrame
	local at = Menu.Turned(board.place, board.yaw)
	return board.frame * CFrame.new(at.X, at.Y + Menu.Shift(board.u, at), at.Z) * Parts.Turn(at.Tilt, at.Yaw, 0)
end

local moving: { BasePart }, frames: { CFrame } = {}, {}

local function put(piece: Piece, frame: CFrame, k: number)
	table.insert(moving, piece.part)
	table.insert(frames, frame * (CFrame.new(piece.at.Position * k) * piece.at.Rotation))
end

local function draw(board: Board, now: number, still: boolean)
	local k, frame = board.place.K, rootFrame(board)
	table.clear(moving)
	table.clear(frames)
	local busy, light = board.moved, 0 -- light = os clarinhos de todos os botões são uma peça só: vão com o botão que está se mexendo
	for _, key in board.keys do
		local dip = Menu.Dip(now - key.pressed)
		local wave = if still then 0 else Menu.Wave(key.n, now - board.wave)
		local up = key.hover * M.Hover.Up + wave * M.Wave.Up - dip * M.Press.Dip
		local side = Menu.Shake(now - key.denied) * M.Deny.Side
		local pop = math.clamp((now - key.popped) / POP, 0, 1)
		local glow = now - key.pressed < M.Press.Glow or pop < 1 and pop > 0.25 or board.mine and now < pad.till and pad.n == key.n
		if busy or up ~= 0 or side ~= 0 or pop < 1 or key.last then
			busy = true
			key.last = up ~= 0 or side ~= 0 or pop < 1
			local at = frame * CFrame.new((key.center + Vector3.new(-side, 0, -up)) * k)
			for _, piece in key.body do
				put(piece, at, k)
			end
			local grow = if pop < 1 and not still then 1 + 0.7 * (1 - smooth(math.min(1, pop / 0.55))) - 0.08 * math.sin(math.pi * math.clamp((pop - 0.5) / 0.5, 0, 1)) else 1
			for _, piece in key.ring do
				piece.part.Size = piece.size * k * grow
				put(piece, at, k * grow)
			end
			if math.abs(up) > math.abs(light) then
				light = up
			end
		end
		if key.lit ~= glow then
			key.lit = glow
			for _, piece in key.ring do
				piece.part.Material = if glow then Enum.Material.Neon else Enum.Material.SmoothPlastic
				piece.part.Color = if key.medal > 0 then color(Toys.Tones[key.medal][if glow then 3 else 1]) else color(if glow then M.Colors.Rim else M.Colors.Ring)
			end
		end
	end
	if busy then
		for label, list in board.labels do
			if shows(board, label) then
				local at = if label == "Claro" then frame * CFrame.new(0, 0, -light * k) else frame
				for _, piece in list do
					put(piece, at, k)
				end
			end
		end
		workspace:BulkMoveTo(moving, frames, Enum.BulkMoveMode.FireCFrameChanged)
	end
	board.moved = false
end

local function sameSpot(a: Menu.Place, b: Menu.Place): boolean
	return a.High == b.High and math.abs(a.X - b.X) + math.abs(a.Y - b.Y) + math.abs(a.Z - b.Z) + math.abs(a.K - b.K) * 4 < 0.05
end

-- a medalha nova entra no botão quando o quadro está de volta
local function award(board: Board, now: number)
	local toys = board.model:GetAttribute("Toys") or ""
	if toys == board.toys or board.drawn and board.u < 1 then
		return
	end
	local first = not board.drawn
	local old, new = board.shown, Play.DecodeToys(toys)
	board.toys, board.shown = toys :: any, new
	local best = 0
	for _, key in board.keys do
		local medal = new.Medal[Menu.Kinds[key.n]]
		if medal ~= key.medal then
			local won = medal > math.max(0, key.medal) and not first
			dress(board, key, medal)
			if won then
				best = math.max(best, medal)
				key.popped = now
				FX.Puff(rootFrame(board) * CFrame.new((key.center + Vector3.new(0, 0, -M.Front - 0.2)) * board.place.K), SPARK, 0.5)
			end
		end
	end
	if new.Crown and not old.Crown and not first then
		best = 3
	end
	if best > 0 and board.mine then
		FX.Sound(if best == 3 then "Grab_Lendario" else "Grab_Raro", nil, 0.24)
	end
	resize(board)
	board.moved = true
end

local function move(board: Board, now: number, dt: number, camera: Camera, still: boolean)
	local busy = TreadmillGames.Busy(board.model) and now > board.hold
	if not board.want or now - board.wantAt > 0.2 then -- a tela girou? subiu na lona?
		board.want = if board.mine then Menu.Place(Hud.Screen(Vector2.new(BAR.W, BAR.H)), onBelt(board.belt)) else Menu.Stand()
		board.wantAt = now
	end
	local want = board.want :: Menu.Place
	local right = sameSpot(want, board.place)
	local goal = if busy or not right then 0 else 1
	if board.u ~= goal then
		local step = dt / (if goal > board.u then M.Rise else M.Sink)
		board.u = if still then goal elseif goal > board.u then math.min(1, board.u + step) else math.max(0, board.u - step)
		board.moved = true
	end
	if board.u == 0 or not board.drawn then
		if not right then -- trocou de lugar (a tela girou, subiu na lona com o celular em pé): some num e aparece no outro
			board.place, board.yaw = want, want.Yaw
			resize(board)
			board.moved = true
		end
	end
	board.folder.Parent = if board.u > 0 then FX.Folder() else nil
	-- a placa do dono olha para a câmera dele: na tela ela é sempre um retângulo certinho
	local yaw = board.place.Yaw
	if board.mine and not board.place.High and (camera.CFrame.Position - board.belt.Position).Magnitude < M.Turn.Far then
		local look = board.frame:VectorToObjectSpace(camera.CFrame.LookVector)
		if math.abs(look.X) + math.abs(look.Z) > 0.05 then
			yaw = math.deg(math.atan2(look.X, look.Z))
		end
	end
	local turn = (yaw - board.yaw + 180) % 360 - 180
	if math.abs(turn) > 0.4 then
		board.yaw += if still or not board.drawn then turn else turn * (1 - math.exp(-M.Turn.Quick * dt))
		board.moved = true
	end
	if board.u > 0 then
		award(board, now)
		draw(board, now, still)
		board.drawn = true
	end
end

---------------------------------------------------------------------
-- o aperto
---------------------------------------------------------------------
-- o que está embaixo do dedo é da tela? (um botão; a área do direcional não conta: um toque curto nela é um toque)
local function covered(x: number, y: number): boolean
	local list = player:FindFirstChildOfClass("PlayerGui")
	for _, object in if list then list:GetGuiObjectsAtPosition(x, y) else {} do
		if object:IsA("GuiButton") and object.Name ~= "TreadmillShield" then
			return true
		end
	end
	return false
end

-- que botão está em (x, y) da tela (sem a faixa de cima do Roblox), do quadro mais perto; walls = uma parede na frente esconde
local function under(x: number, y: number, walls: boolean): (Board?, number?)
	local camera = workspace.CurrentCamera
	if not camera then
		return nil, nil
	end
	local ray = camera:ScreenPointToRay(x, y)
	local found: Board?, key: number?, near = nil, nil, 90
	for _, board in boards do
		if board.u < 1 then
			continue
		end
		local frame, k = rootFrame(board), board.place.K
		local from, way = frame:PointToObjectSpace(ray.Origin), frame:VectorToObjectSpace(ray.Direction)
		if way.Z > 0.05 and from.Z < 0 then -- vindo da frente
			local far = (-M.Front * k - from.Z) / way.Z
			local at = from + way * far
			local n = Menu.Cell(-at.X / k, at.Y / k)
			if n and far > 0 and far < near then
				found, key, near = board, n, far
			end
		end
	end
	if found and walls then
		local params = RaycastParams.new()
		params.FilterDescendantsInstances = { player.Character or workspace.CurrentCamera :: any, FX.Folder() }
		local hit = workspace:Raycast(ray.Origin, ray.Direction * math.max(0, near - 2), params)
		if hit and hit.Instance:IsA("BasePart") and hit.Instance.Transparency < 0.5 and not hit.Instance:IsDescendantOf(found.plot) then
			return nil, nil
		end
	end
	return found, key
end

local function close(board: Board): boolean -- perto o bastante para apertar
	local root = rootOf()
	return root ~= nil and (root.Position - board.belt.Position).Magnitude <= M.Reach
end

-- do lado da lona: um pulo em arco para cima dela, de frente para o painel (com o malote nas costas ele vai andando)
local function climb(board: Board)
	local root, humanoid = rootOf()
	local belt = board.belt
	if not (root and humanoid) or leaping or onBelt(belt) then
		return
	end
	local legs = if humanoid.RigType == Enum.HumanoidRigType.R6 then 2 else humanoid.HipHeight
	local floor = belt.CFrame * Vector3.new(0, belt.Size.Y / 2, 0)
	if (tonumber(root.Parent and root.Parent:GetAttribute("Carrying")) or 0) > 0 or root.Anchored then
		humanoid:MoveTo(floor)
		return
	end
	humanoid.Sit = false
	leaping = true
	local from = root.CFrame
	local to = CFrame.lookAt(floor + Vector3.new(0, legs + root.Size.Y / 2 + 0.05, 0), floor + Vector3.new(0, legs + root.Size.Y / 2 + 0.05, 0) - belt.CFrame.RightVector)
	local time = M.Leap.Base + M.Leap.Each * (to.Position - from.Position).Magnitude
	local born, link = os.clock(), nil :: RBXScriptConnection?
	FX.Sound("Boing", nil, 0.16, 1.25)
	link = RunService.PreSimulation:Connect(function()
		local u = math.min(1, (os.clock() - born) / time)
		if not root.Parent or humanoid.Health <= 0 or not belt.Parent then
			u = 1
		else
			local at = from.Position:Lerp(to.Position, u) + Vector3.new(0, 4 * u * (1 - u) * M.Leap.High, 0)
			root.CFrame = CFrame.new(at) * from.Rotation:Lerp(to.Rotation, smooth(u))
			root.AssemblyLinearVelocity = Vector3.zero
		end
		if u >= 1 and link then
			link:Disconnect()
			leaping = false
		end
	end)
end

local function press(board: Board, n: number)
	local key, now = board.keys[n], os.clock()
	if now - lastPress < AGAIN or not close(board) then
		return
	end
	lastPress = now
	if not board.mine then
		key.denied = now
		FX.Sound("UiDeny", nil, 0.3)
		return
	end
	picked = true
	key.pressed, board.hold = now, now + M.Press.Down + M.Press.Hold + 0.12 -- ele só desce depois de o botão afundar
	pad.till = 0
	FX.Sound("UiPress", nil, 0.55, 0.92 + 0.05 * n)
	FX.Puff(rootFrame(board) * CFrame.new((key.center + Vector3.new(0, 0, -M.Front - 0.2)) * board.place.K), SPARK, 0.4)
	if remote then
		remote:FireServer(Menu.Kinds[n])
	end
	climb(board)
end

---------------------------------------------------------------------
-- mouse, dedo e controle
---------------------------------------------------------------------
local function began(input: InputObject, processed: boolean)
	local at = input.Position
	if input.UserInputType == Enum.UserInputType.MouseButton1 then
		if not processed and not covered(at.X, at.Y) then
			local board, n = under(at.X, at.Y, true)
			if board and n then
				press(board, n)
			end
		end
	elseif input.UserInputType == Enum.UserInputType.Touch and not covered(at.X, at.Y) then
		touches[input] = { at = at, born = os.clock() }
	end
end

local function ended(input: InputObject)
	local touch = touches[input]
	touches[input] = nil
	if touch and input.UserInputState ~= Enum.UserInputState.Cancel and os.clock() - touch.born <= M.Tap.Time and (input.Position - touch.at).Magnitude <= M.Tap.Move then
		local board, n = under(touch.at.X, touch.at.Y, true)
		if board and n then
			press(board, n)
		end
	end
end

local function myBoard(): Board?
	for _, board in boards do
		if board.mine and board.u >= 1 then
			return board
		end
	end
	return nil
end

local WAYS = { [Enum.KeyCode.DPadLeft] = { -1, 0 }, [Enum.KeyCode.DPadRight] = { 1, 0 }, [Enum.KeyCode.DPadUp] = { 0, 1 }, [Enum.KeyCode.DPadDown] = { 0, -1 } }

local function padMove(_, state: Enum.UserInputState, input: InputObject): Enum.ContextActionResult
	local way = WAYS[input.KeyCode]
	if state == Enum.UserInputState.Begin and way then
		if os.clock() < pad.till then
			pad.n = Menu.Next(pad.n, way[1], way[2])
		end
		pad.till = os.clock() + M.Pad
		FX.Sound("UiTab", nil, 0.25)
	end
	return Enum.ContextActionResult.Sink
end

local function padPress(_, state: Enum.UserInputState, input: InputObject): Enum.ContextActionResult
	if state == Enum.UserInputState.Begin then
		local board = myBoard()
		if input.KeyCode == Enum.KeyCode.ButtonB or not board then
			pad.till = 0
		else
			press(board, pad.n)
		end
	end
	return Enum.ContextActionResult.Sink
end

-- os lados do controle chamam o quadro; escolhendo, o alto e o baixo também andam nele, A aperta e B larga. Com uma janela na tela elas são da janela
local function watchPad()
	local board = myBoard()
	local on = board ~= nil and onBelt(board.belt) and string.find(UserInputService:GetLastInputType().Name, "Gamepad") ~= nil
	local want = Menu.Pad(on, PanelKit.IsOpen() or GuiService.SelectedObject ~= nil, os.clock() < pad.till)
	if want == padOn then
		return
	end
	padOn = want
	if want == 0 then -- larga a escolha: a janela que abriu não pode herdar o botão escolhido
		pad.till = 0
	end
	ContextActionService:UnbindAction(MOVE)
	ContextActionService:UnbindAction(PRESS)
	local high = Enum.ContextActionPriority.High.Value + 5
	if want == 2 then
		ContextActionService:BindActionAtPriority(MOVE, padMove, false, high, Enum.KeyCode.DPadLeft, Enum.KeyCode.DPadRight, Enum.KeyCode.DPadUp, Enum.KeyCode.DPadDown)
		ContextActionService:BindActionAtPriority(PRESS, padPress, false, high, Enum.KeyCode.ButtonA, Enum.KeyCode.ButtonB)
	elseif want == 1 then
		ContextActionService:BindActionAtPriority(MOVE, padMove, false, high, Enum.KeyCode.DPadLeft, Enum.KeyCode.DPadRight)
	end
end

-- o botão embaixo do mouse (ou o do controle) sai um pouco, e o cursor vira a mãozinha
local function hover(dt: number)
	local board: Board?, n: number? = nil, nil
	if os.clock() < pad.till then
		board, n = myBoard(), pad.n
	elseif UserInputService.MouseEnabled and next(boards) and UserInputService:GetLastInputType() ~= Enum.UserInputType.Touch then
		local at = UserInputService:GetMouseLocation() - GuiService:GetGuiInset()
		if not covered(at.X, at.Y) then
			board, n = under(at.X, at.Y, false)
			if board and not (board.mine and close(board)) then
				board, n = nil, nil
			end
		end
	end
	for _, each in boards do
		for _, key in each.keys do
			local goal = if each == board and key.n == n then 1 else 0
			if key.hover ~= goal then
				local step = M.Hover.Quick * dt
				key.hover = if math.abs(goal - key.hover) <= step then goal else key.hover + math.sign(goal - key.hover) * step
				each.moved = true
			end
		end
	end
	local hand = board ~= nil and os.clock() >= pad.till
	if hand ~= pointing then
		pointing = hand
		player:GetMouse().Icon = if hand then HAND else ""
	end
end

---------------------------------------------------------------------
-- que quadros existem
---------------------------------------------------------------------
local function scan()
	local plots, camera = workspace:FindFirstChild("Plots"), workspace.CurrentCamera
	if not (plots and camera) then
		return
	end
	local eye, far = camera.CFrame.Position, if lowGfx() then NEAR.LowFar else NEAR.Far
	local alive: { [Model]: boolean } = {}
	for _, plot in plots:GetChildren() do
		local built = plot:FindFirstChild("Built")
		local model = built and built:FindFirstChild("Treadmill")
		local belt = model and model:FindFirstChild("Belt")
		if not (model and model:IsA("Model") and belt and belt:IsA("BasePart")) then
			been[plot] = nil
			continue
		end
		local seen = boards[model]
		if (belt.Position - eye).Magnitude > far + (if seen then NEAR.Margin else 0) then
			continue
		end
		alive[model] = true
		local mine = plot:GetAttribute("Owner") == player.UserId
		if seen and (seen.belt ~= belt or seen.mine ~= mine) then
			drop(seen)
			seen = nil :: any
		end
		if not seen then
			boards[model] = build(model, plot, belt, mine)
		end
	end
	for model, board in boards do
		if not alive[model] then
			drop(board)
		end
	end
end

local function step(dt: number)
	local camera = workspace.CurrentCamera
	if not camera then
		return
	end
	local now, still = os.clock(), UI.lessMotion()
	hover(dt)
	for _, board in table.clone(boards) do
		if not board.belt.Parent then
			drop(board)
			continue
		end
		-- o convite: quem corre e ainda não escolheu nada vê os botões pularem um depois do outro
		if board.mine and not picked and not still and board.u >= 1 and now - board.wave > M.Wave.Every and onBelt(board.belt) then
			board.wave = now
		end
		move(board, now, dt, camera, still)
	end
end

function TreadmillPicker.Start()
	remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("TreadmillPick", 20) :: any
	UserInputService.InputBegan:Connect(began)
	UserInputService.InputEnded:Connect(ended)
	local broken = 0
	RunService.PreRender:Connect(function(dt: number)
		if broken > 5 then
			return
		end
		local ok, err = pcall(step, dt)
		if not ok then
			broken += 1
			warn("[TreadmillPicker]", err)
			for _, board in table.clone(boards) do
				pcall(drop, board)
			end
		end
	end)
	while true do
		local ok, err = pcall(function()
			scan()
			watchPad()
		end)
		if not ok then
			warn("[TreadmillPicker]", err)
		end
		task.wait(NEAR.Scan)
	end
end

return TreadmillPicker
