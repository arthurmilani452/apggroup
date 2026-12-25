--[[
	RaceFX (ModuleScript em StarterPlayer > StarterPlayerScripts): as peças da CORRIDA DO CAMBURÃO na rua, montadas na tela de cada um. Só enfeite: quem
	decide é o servidor (Game/Race), e toda conta sai do relógio dele, a mesma do meio da tela (RaceRules.Show).
	  • A CronometroPlaca da praça, a única que mora no mapa (builder/corrida.py): CORRIDA EM 4:32 dos dois lados. No último minuto o pé dela bate no chão;
	    nos 10 segundos finais as asinhas batem e o botão afunda a cada segundo
	  • Os dois pórticos infláveis: enchem quando a corrida começa (com o ventiladorzinho do lado) e murcham quando acaba. O painel da largada conta 3, 2, 1,
	    JÁ! (o de quem está correndo é o dele); o da chegada mostra o tempo de quem acabou de passar e o recorde de hoje
	  • A capivara juíza: a bandeira sobe a cada número e desce no JÁ!; depois ela espera na chegada e comemora cada um que passa
	  • As garrafinhas na pista: a que eu peguei some só para mim (quem dá o empurrão é o servidor)
	Cada peça é o modelo do Blender (Models3D) ou, sem ele, blocos arredondados. Com "menos movimento", o pórtico aparece cheio e ninguém se mexe.
	  RaceFX.Start()      - monta e liga (a corrida que já está valendo aparece como está: quem entrou agora vê a conta certa)
	  RaceFX.Step(now, t) - um passo: a hora do servidor e a daqui (o quadro chama; a conferência também)
	  RaceFX.Judge()      - onde a capivara está e o quadro dela (as cenas perguntam), ou nil
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local RaceRules = require(Shared:WaitForChild("RaceRules"))
local FX = require(script.Parent:WaitForChild("FX"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local RaceFX = {}

local R = Config.Race
local F = Config.FX.Race
local C = UI.Colors
local player = Players.LocalPlayer

-- as cores dos blocos (as mesmas do desenho no Blender)
local GREEN, YELLOW, GOLD, NIGHT = { 34, 178, 88 }, { 255, 214, 40 }, { 255, 198, 46 }, { 24, 24, 46 }
local WHITE, INK, BLUE, RED = { 255, 252, 244 }, { 30, 30, 42 }, { 36, 104, 232 }, { 236, 58, 62 }
local FUR, FUR_D, CREAM = { 200, 130, 74 }, { 126, 78, 50 }, { 252, 206, 146 }

-- { rótulo, tamanho, lugar no quadro do desenho (a frente é -Z), cor, forma?, giro em graus? }
type Block = { any }
type Piece = { Part: BasePart, Rel: CFrame, Size: Vector3, Up: Vector3, Label: string }
type Board = { Gui: SurfaceGui, Big: TextLabel, Small: TextLabel }
type Set = { At: CFrame, Pieces: { Piece }, Parts: { BasePart }, Frames: { CFrame } }
type Arch = { Set: Set, Fan: Set, Boards: { Board }, Air: number, Turn: number }
type Bottle = { X: number, Z: number, Parts: { BasePart } }
type Judge = { Set: Set, Pose: string, Now: { [string]: Vector3 }, Rise: number }

local UPRIGHT = { 0, 0, 90 } -- o cilindro nasce deitado no X
local function archBlocks(tube: { number }, ring: { number }): { Block }
	local list: { Block } = {
		{ "Tubo", { 54.6, 4.6, 4.6 }, { 0, 18.6, 0 }, tube, "Cylinder" }, { "Painel", { 14, 4, 6.6 }, { 0, 20.27, 0 }, NIGHT }, { "Moldura", { 15, 5, 6.2 }, { 0, 20.27, 0 }, ring },
		{ "Ventilador", { 1.4, 3.4, 3.4 }, { 27.3, 2.07, 6 }, YELLOW, "Cylinder", { 0, 90, 0 } }, { "Helice", { 2.8, 0.5, 0.3 }, { 27.3, 2.07, 6.9 }, WHITE },
	}
	for _, side in { -1, 1 } do
		table.insert(list, { "Tubo", { 18, 4.6, 4.6 }, { 27.3 * side, 9.2, 0 }, tube, "Cylinder", UPRIGHT })
		table.insert(list, { "Canto", { 5, 5, 5 }, { 27.3 * side, 18.6, 0 }, ring, "Ball" })
		table.insert(list, { "Pe", { 1.4, 5.4, 5.4 }, { 27.3 * side, 0.7, 0 }, WHITE, "Cylinder", UPRIGHT })
		for _, y in { 5, 10, 15 } do
			table.insert(list, { "Gomo", { 1.3, 4.9, 4.9 }, { 27.3 * side, y, 0 }, ring, "Cylinder", UPRIGHT })
		end
	end
	return list
end
local ARCHES = {
	{ Name = "PorticoLargada", X = R.From, Blocks = archBlocks(GREEN, YELLOW) },
	{ Name = "PorticoChegada", X = R.To, Blocks = archBlocks(GOLD, INK) },
}
local STIFF = { Ventilador = true, Mangueira = true } -- o que não é de ar (a hélice anda à parte)

-- a capivara em peças, com os rótulos das juntas do modelo
local JUDGE: { Block } = {
	{ "Corpo", { 2.9, 2.9, 2.9 }, { 0, 1.75, 0.1 }, FUR, "Ball" }, { "Corpo", { 2.1, 2.1, 2.1 }, { 0, 1.7, -0.55 }, WHITE, "Ball" },
	{ "Cabeca", { 2.3, 2.3, 2.3 }, { 0, 3.9, 0 }, FUR, "Ball" }, { "Cabeca", { 1.5, 1.5, 1.5 }, { 0, 3.5, -1 }, FUR_D, "Ball" }, { "Cabeca", { 2.36, 0.6, 0.9 }, { 0, 4.25, -0.75 }, INK },
	{ "Cabeca", { 2.5, 2.5, 0.6 }, { 0, 4.95, 0 }, GREEN, "Cylinder", UPRIGHT }, { "OrelhaE", { 0.6, 0.6, 0.6 }, { -1.05, 4.8, 0.5 }, FUR_D, "Ball" }, { "OrelhaD", { 0.6, 0.6, 0.6 }, { 1.05, 4.8, 0.5 }, FUR_D, "Ball" },
	{ "BracoE", { 1.6, 0.8, 0.8 }, { -1.6, 1.9, -0.1 }, FUR, "Cylinder", { 0, 0, 60 } }, { "BracoD", { 1.5, 0.8, 0.8 }, { 1.65, 2.95, -0.35 }, FUR, "Cylinder", { 0, 0, 35 } },
	{ "Bandeira", { 3.2, 0.2, 0.2 }, { 2.5, 4.3, -0.8 }, CREAM, "Cylinder", { 0, 0, 76 } }, { "Bandeira", { 2, 1.35, 0.12 }, { 3.7, 5, -0.95 }, WHITE },
	{ "Bandeira", { 1, 0.68, 0.14 }, { 3.2, 5.34, -0.95 }, INK }, { "Bandeira", { 1, 0.68, 0.14 }, { 4.2, 4.66, -0.95 }, INK }, { "Apito", { 0.5, 0.5, 0.5 }, { 0, 1.84, -1.66 }, RED, "Ball" },
	{ "PeE", { 1.1, 1.1, 1.1 }, { -0.7, 0.55, -0.2 }, FUR_D, "Ball" }, { "PeD", { 1.1, 1.1, 1.1 }, { 0.7, 0.55, -0.2 }, FUR_D, "Ball" },
}
-- as juntas dela (art/blender/Corrida.py, JUNTAS), quem segura antes de quem é segurado, e as poses de lá em graus, em cima da do modelo
local JOINTS = {
	{ "Corpo", nil, Vector3.new(0, 0.5, 0) }, { "Cabeca", "Corpo", Vector3.new(0, 2.92, 0.05) }, { "OrelhaE", "Cabeca", Vector3.new(-0.98, 4.66, 0.5) }, { "OrelhaD", "Cabeca", Vector3.new(0.98, 4.66, 0.5) },
	{ "BracoE", "Corpo", Vector3.new(-1.14, 2.58, 0.02) }, { "BracoD", "Corpo", Vector3.new(1.14, 2.58, 0.02) }, { "Bandeira", "BracoD", Vector3.new(2.16, 3.3, -0.62) },
	{ "Apito", "Corpo", Vector3.new(0, 2, -1.4) }, { "PeE", nil, Vector3.new(-0.62, 1, 0) }, { "PeD", nil, Vector3.new(0.62, 1, 0) },
}
local POSES: { [string]: { [string]: any } } = {
	Wait = { Cabeca = { 3, 14, 5 }, BracoE = { 28, 0, -10 }, BracoD = { -10, 0, -34 }, Bandeira = { 0, 0, 40 }, OrelhaE = { 0, 0, 10 }, PeE = { 14, 0, 0 } },
	["3"] = { Cabeca = { -3, 0, 0 }, BracoD = { -22, 0, -52 }, Bandeira = { 0, 0, -44 }, BracoE = { -6, 0, 0 } },
	["2"] = { Cabeca = { 3, 0, 2 }, BracoD = { -6, 0, -8 }, Bandeira = { 0, 0, -26 }, BracoE = { -10, 0, -8 } },
	["1"] = {
		Rise = 0.12, Corpo = { 3, 0, 0 }, Cabeca = { 8, 0, 4 }, BracoD = { 16, 0, 28 }, Bandeira = { 0, 0, -20 }, BracoE = { -14, 0, -18 }, OrelhaE = { 0, 0, -12 }, OrelhaD = { 0, 0, 12 },
	},
	["0"] = { Corpo = { -12, 0, 6 }, Cabeca = { -4, 0, -4 }, BracoD = { -62, 0, 16 }, Bandeira = { -44, 0, 24 }, BracoE = { 52, 0, -22 }, OrelhaE = { 0, 0, 26 }, OrelhaD = { 0, 0, -26 } },
	Cheer = {
		Rise = 0.9, Corpo = { 3, 0, -5 }, Cabeca = { 10, 0, 6 }, BracoD = { 0, 0, 50 }, Bandeira = { 0, 0, -64 }, BracoE = { 0, 0, -132 }, OrelhaE = { 0, 0, -16 }, OrelhaD = { 0, 0, 16 },
		PeE = { 24, 0, -8 }, PeD = { -20, 0, 8 },
	},
}

local folder: Folder? = nil -- tudo que é desta corrida
local standing: number? = nil -- de qual corrida (o RaceAt) são as peças montadas
local arches: { Arch } = {}
local judge: Judge? = nil
local bottles: { Bottle } = {}
local waiting: { RaceRules.Bottle } = {} -- as garrafinhas que ainda não foram montadas: umas por quadro, para a largada não engasgar
local stocked = false -- as garrafinhas desta corrida já foram pedidas (só para quem corre: para os outros, a rua continua limpa)
local lastTime: number? = nil
local cheerUntil = 0
local clocks: { TextLabel } = {} -- os números da placa da praça
local signs: { [string]: { Model: Model, Home: CFrame } } = {}
local signText = ""
local signAt: Vector3? = nil
local signLook: number? = nil -- a corrida para a qual a placa já foi procurada
local moved = false

---------------------------------------------------------------------
-- Peças
---------------------------------------------------------------------

-- o modelo do Blender ou os blocos: cada peça com o lugar dela no quadro do desenho
local function build(name: string, blocks: { Block }, at: CFrame, parent: Instance): Set
	local set: Set = { At = at, Pieces = {}, Parts = {}, Frames = {} }
	local function add(part: BasePart, rel: CFrame, label: string)
		local up = rel:VectorToObjectSpace(Vector3.yAxis) -- qual lado da peça é o alto: é por ele que ela enche
		table.insert(set.Pieces, { Part = part, Rel = rel, Size = part.Size, Up = Vector3.new(math.abs(up.X), math.abs(up.Y), math.abs(up.Z)), Label = label })
		table.insert(set.Parts, part)
	end
	local made = FX.Made(name)
	if made then
		local home = made:GetPivot()
		for _, part in made:GetDescendants() do
			if part:IsA("BasePart") then
				add(part, home:ToObjectSpace(part.CFrame), string.match(part.Name, "^(.-)_%x%x%x%x%x%x") or part.Name)
			end
		end
		made.Parent = parent
	else
		for _, b in blocks do
			local size, from, turn = b[2], b[3], b[6] or { 0, 0, 0 }
			local part = FX.Block(parent, Vector3.new(size[1], size[2], size[3]), b[4], if b[5] then (Enum.PartType :: any)[b[5]] else nil)
			part.Name = b[1]
			add(part, CFrame.new(from[1], from[2], from[3]) * CFrame.Angles(math.rad(turn[1]), math.rad(turn[2]), math.rad(turn[3])), b[1])
		end
	end
	return set
end

local function move(set: Set)
	Workspace:BulkMoveTo(set.Parts, set.Frames, Enum.BulkMoveMode.FireCFrameChanged)
end

local function near(at: Vector3): boolean
	local camera = Workspace.CurrentCamera
	return camera ~= nil and (camera.CFrame.Position - at).Magnitude < F.Near
end

---------------------------------------------------------------------
-- Os pórticos
---------------------------------------------------------------------

-- o vidro invisível na frente do painel, onde se escreve
local function board(set: Set, side: number, parent: Instance): Board
	local B = F.Board
	local part = FX.Block(parent, Vector3.new(B.W, B.H, 0.05), WHITE)
	part.Name, part.Transparency = "Placar", 1
	local gui = UI.create("SurfaceGui", {
		Name = "Gui", Face = Enum.NormalId.Front, SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud, PixelsPerStud = B.PPS, LightInfluence = 0, MaxDistance = B.Far, AutoLocalize = false, Enabled = false, Parent = part,
	})
	local function text(name: string, y: number, h: number): TextLabel
		return UI.label({ Name = name, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, y), Size = UDim2.fromScale(0.96, h), Text = "", Font = UI.TitleFont, TextColor3 = C.White, StrokeThickness = 0, Parent = gui })
	end
	local rel = CFrame.Angles(0, if side > 0 then math.pi else 0, 0) * CFrame.new(0, B.Y, -B.Z)
	table.insert(set.Pieces, { Part = part, Rel = rel, Size = part.Size, Up = Vector3.zero, Label = "Placar" })
	table.insert(set.Parts, part)
	return { Gui = gui, Big = text("Big", 0.5, 0.94), Small = text("Small", 0.83, 0.3) }
end

local function write(arch: Arch, big: string, color: Color3, small: string)
	for _, b in arch.Boards do
		if b.Big.Text ~= big then
			b.Big.Text = big
		end
		if b.Small.Text ~= small then
			b.Small.Text = small
			b.Big.Position = UDim2.fromScale(0.5, if small == "" then 0.5 else 0.36)
			b.Big.Size = UDim2.fromScale(0.96, if small == "" then 0.94 else 0.66)
		end
		b.Big.TextColor3 = color
	end
end

local AXLE = CFrame.new(F.Fan.At[1], F.Fan.At[2], F.Fan.At[3])

local function spin(arch: Arch)
	local turn = arch.Fan.At * AXLE * CFrame.Angles(0, 0, arch.Turn) * AXLE:Inverse()
	for i, piece in arch.Fan.Pieces do
		arch.Fan.Frames[i] = turn * piece.Rel
	end
	move(arch.Fan)
end

local function pose(arch: Arch, air: number, lean: number)
	local set = arch.Set
	local tilt = set.At * CFrame.Angles(lean, 0, 0)
	for i, piece in set.Pieces do
		local rel = piece.Rel
		if STIFF[piece.Label] then
			set.Frames[i] = set.At * rel
		else
			set.Frames[i] = tilt * (CFrame.new(rel.X, rel.Y * air, rel.Z) * rel.Rotation)
			if piece.Label ~= "Placar" then
				piece.Part.Size = piece.Size * (Vector3.one + piece.Up * (air - 1))
			end
		end
	end
	move(set)
end

-- o que o painel da largada diz: a conta de quem está olhando (a mesma do meio da tela dele); quem só assiste vê a dos primeiros
local function startWords(now: number, at: number): (string, Color3, string)
	local go = if player:GetAttribute("Racing") == true then tonumber(player:GetAttribute("RaceGo")) else nil
	local shown = RaceRules.Show(now, { At = at, Go = go or RaceRules.Go(at) })
	if shown.Big == "count" then
		local last = shown.Number == 0
		return if last then Locale.T("RACE_GO") else tostring(shown.Number), if last then C.Gain else C.White, ""
	elseif shown.Big == "out" then
		return tostring(shown.Number), C.Action, Locale.T("RACE_OUT")
	end
	return Locale.T("RACE_START"), C.White, ""
end

local function finishWords(): (string, Color3, string)
	local lang = Locale.Language()
	local last, record = tonumber(Workspace:GetAttribute("RaceLast")), tonumber(Workspace:GetAttribute("RaceRecord"))
	local small = if record then `{Locale.T("RACE_RECORD")} {RaceRules.Watch(record, lang)}` else ""
	if last then
		return RaceRules.Watch(last, lang), C.Action, small
	end
	return Locale.T("RACE_FINISH"), C.White, small
end

local function stepArches(now: number, at: number, over: number?, dt: number)
	local still = UI.lessMotion()
	local air = if still then (if over and now >= over then R.Arch.Flat else 1) else RaceRules.Air(now, at, over)
	local shaky = not still and (now - at < R.Arch.Time or over ~= nil)
	for i, arch in arches do
		local new = arch.Air < 0
		if arch.Air ~= air or shaky then
			pose(arch, air, if shaky then math.sin(now * 9 + i) * F.Sway * (1 - math.min(1, air * 0.9)) else 0)
			arch.Air = air
		end
		if new or not still and near(arch.Set.At.Position) then
			arch.Turn += dt * F.Fan.Turns * 2 * math.pi * (if over then air else 1)
			spin(arch)
		end
		for _, b in arch.Boards do
			b.Gui.Enabled = air > 0.9 -- o painel acende quando o pórtico está de pé
		end
	end
	local start, finish = arches[1], arches[2]
	if start and finish then
		write(start, startWords(now, at))
		write(finish, finishWords())
	end
end

---------------------------------------------------------------------
-- A capivara juíza
---------------------------------------------------------------------

local function judgePose(now: number, at: number): (string, boolean)
	local go = if player:GetAttribute("Racing") == true then tonumber(player:GetAttribute("RaceGo")) else nil
	if now - at < F.Judge.Stay or (go ~= nil and now < go + 1) then
		local n = RaceRules.Count(now, go or RaceRules.Go(at))
		-- quem sai depois vê a bandeira subir de novo na vez dele
		return if n and not (n == 0 and now - (go or RaceRules.Go(at)) > F.Judge.Down) then tostring(n) else "Wait", true
	end
	local last = tonumber(Workspace:GetAttribute("RaceLast"))
	if last ~= lastTime then
		lastTime = last
		cheerUntil = if last then now + F.Judge.Cheer else 0
	end
	return if now < cheerUntil then "Cheer" else "Wait", false
end

local function stepJudge(now: number, at: number, dt: number)
	local j = judge
	if not j then
		return
	end
	local name, atStart = judgePose(now, at)
	local X = if atStart then R.From - F.Judge.Start else R.To - F.Judge.Finish
	local home = Vector3.new(X, F.Road, -F.Judge.Side)
	j.Set.At = CFrame.lookAt(home, home + Vector3.new(1, 0, 0.45)) -- de olho em quem vem
	local new = j.Pose ~= name
	j.Pose = name
	if not (new or near(home)) then
		return
	end
	local still = UI.lessMotion()
	local want = POSES[name]
	local mix = if still then 1 else 1 - math.exp(-dt * F.Judge.Quick)
	local hop = if name == "Cheer" and not still then math.abs(math.sin(now * 7)) * (want.Rise or 0) else (want.Rise or 0) * (if still then 0 else 1)
	j.Rise += (hop - j.Rise) * mix
	local world: { [string]: CFrame } = {}
	for _, joint in JOINTS do
		local label, from, pivot = joint[1] :: string, joint[2] :: string?, joint[3] :: Vector3
		local to = want[label]
		local turn = (j.Now[label] or Vector3.zero):Lerp(if to then Vector3.new(to[1], to[2], to[3]) else Vector3.zero, mix)
		j.Now[label] = turn
		world[label] = (if from then world[from] else CFrame.identity) * CFrame.new(pivot) * CFrame.Angles(math.rad(turn.X), math.rad(turn.Y), math.rad(turn.Z)) * CFrame.new(-pivot)
	end
	local base = j.Set.At * CFrame.new(0, j.Rise, 0)
	for i, piece in j.Set.Pieces do
		j.Set.Frames[i] = base * (world[piece.Label] or CFrame.identity) * piece.Rel
	end
	move(j.Set)
end

function RaceFX.Judge(): (CFrame?, string?)
	local j = judge
	if j then
		return j.Set.At, j.Pose
	end
	return nil, nil
end

---------------------------------------------------------------------
-- As garrafinhas
---------------------------------------------------------------------

local BOTTLE: { Block } = {
	{ "Corpo", { 1.7, 1.15, 1.15 }, { 0, 0.95, 0 }, BLUE, "Cylinder", UPRIGHT }, { "Faixa", { 0.5, 1.2, 1.2 }, { 0, 0.95, 0 }, WHITE, "Cylinder", UPRIGHT }, { "Tampa", { 0.8, 0.8, 0.8 }, { 0, 1.95, 0 }, YELLOW, "Ball" },
}

local function addBottle(b: RaceRules.Bottle, parent: Instance)
	local at = CFrame.new(b.X, F.Road, b.Z)
	local set = build("Garrafinha", BOTTLE, at, parent)
	for i, piece in set.Pieces do
		set.Frames[i] = at * piece.Rel
	end
	-- a rodela parada no chão: de longe, é ela que se vê
	local ring = FX.Block(parent, Vector3.new(0.05, F.Bottle.Ring, F.Bottle.Ring), F.Bottle.Glow, Enum.PartType.Cylinder)
	ring.Name, ring.Material, ring.Transparency = "Rodela", Enum.Material.Neon, 0.45
	table.insert(set.Parts, ring)
	table.insert(set.Frames, at * CFrame.new(0, 0.03, 0) * CFrame.Angles(0, 0, math.pi / 2))
	move(set)
	table.insert(bottles, { X = b.X, Z = b.Z, Parts = set.Parts })
end

local function drink(at: Vector3)
	FX.Sound("Glass_Pop", nil, 0.5, 1.25)
	if UI.lessMotion() then
		return
	end
	for _ = 1, if SceneKit.Low() then 3 else F.Bottle.Drops do
		local drop = FX.Block(FX.Folder(), Vector3.one * (0.2 + math.random() * 0.25), F.Bottle.Blue, Enum.PartType.Ball)
		drop.Name = "RaceDrop"
		FX.Toss(drop, CFrame.new(at + Vector3.new(0, 1.5, 0)), Vector3.new((math.random() - 0.7) * 26, 12 + math.random() * 12, (math.random() - 0.5) * 22), Vector3.zero, 0.7, F.Road + 0.1)
	end
end

local function stepBottles(now: number, start: number)
	local home = folder
	if not stocked and player:GetAttribute("Racing") == true then
		stocked = true
		waiting = RaceRules.Bottles(start) -- da largada para a chegada: as primeiras ficam prontas primeiro
	end
	for _ = 1, 3 do
		local b = table.remove(waiting, 1)
		if b and home then
			addBottle(b, home)
		end
	end
	local go = tonumber(player:GetAttribute("RaceGo"))
	local _, root = SceneKit.Body()
	if player:GetAttribute("Racing") ~= true or not go or now < go or not root then
		return
	end
	local at = root.Position
	for i = #bottles, 1, -1 do
		local b = bottles[i]
		if math.abs(at.X - b.X) <= R.Bottle.Reach and (Vector2.new(at.X, at.Z) - Vector2.new(b.X, b.Z)).Magnitude <= R.Bottle.Reach then
			table.remove(bottles, i)
			for _, part in b.Parts do
				part:Destroy()
			end
			drink(Vector3.new(b.X, F.Road, b.Z))
		end
	end
end

---------------------------------------------------------------------
-- A placa da praça
---------------------------------------------------------------------

local function findSign()
	local map = Workspace:FindFirstChild("Map")
	local sign = map and map:FindFirstChild("CronometroPlaca")
	table.clear(clocks)
	table.clear(signs)
	if not sign then
		return
	end
	signText = ""
	for _, d in sign:GetDescendants() do
		if d:IsA("TextLabel") and d.Name == "Time" then
			table.insert(clocks, d)
		elseif d:IsA("Model") and (d.Name == "AsaD" or d.Name == "AsaE" or d.Name == "PeD" or d.Name == "Botao") then
			signs[d.Name] = { Model = d, Home = d:GetPivot() } -- os pedaços que se mexem (só o modelo do Blender tem)
		end
	end
	signAt = (sign :: Model):GetPivot().Position
end

local function stepSign(now: number)
	if clocks[1] and clocks[1].Parent == nil then
		findSign()
	end
	local start = RaceRules.Next(now)
	local eta = RaceRules.Eta(now, start)
	if eta <= R.Card and signLook ~= start then
		signLook = start
		findSign() -- a troca pelo modelo do Blender pode ter chegado depois
	end
	local text = RaceRules.Clock(eta)
	if text ~= signText then
		signText = text
		for _, label in clocks do
			label.Text = text
		end
	end
	local here = signAt
	local alive = here ~= nil and next(signs) ~= nil and eta <= R.Card and not UI.lessMotion() and near(here)
	if not alive and not moved then
		return
	end
	moved = alive
	local S = F.Sign
	local last = alive and eta <= R.Tick
	for name, part in signs do
		local turn = CFrame.identity
		if alive and name == "PeD" then
			turn = CFrame.Angles(0, math.max(0, math.sin(now * S.Tap)) * S.Foot, 0) -- o eixo de cada pedaço é o alto do pivô dele (Game/Swaps)
		elseif last and name == "Botao" then
			turn = CFrame.new(0, -S.Button * math.max(0, 1 - (now % 1) * 3), 0)
		elseif last and name ~= "PeD" then
			turn = CFrame.Angles(0, math.sin(now * S.Flap) * S.Wing * (if name == "AsaD" then 1 else -1), 0)
		end
		part.Model:PivotTo(part.Home * turn)
	end
end

---------------------------------------------------------------------
-- A corrida
---------------------------------------------------------------------

function RaceFX.Now(): number
	return Workspace:GetServerTimeNow()
end

local function clear()
	standing, judge, lastTime, cheerUntil, stocked = nil, nil, nil, 0, false
	table.clear(arches)
	table.clear(bottles)
	table.clear(waiting)
	if folder then
		folder:Destroy()
		folder = nil
	end
end

local function raise(at: number)
	clear()
	standing = at
	local home = Instance.new("Folder")
	home.Name = "Corrida"
	home.Parent = FX.Folder()
	folder = home
	for _, def in ARCHES do
		-- a frente do desenho (-Z) olha para quem vem correndo (+X)
		local all = build(def.Name, def.Blocks, CFrame.new(def.X, F.Road, 0) * CFrame.Angles(0, -math.pi / 2, 0), home)
		local body: Set, fan: Set = { At = all.At, Pieces = {}, Parts = {}, Frames = {} }, { At = all.At, Pieces = {}, Parts = {}, Frames = {} }
		for _, piece in all.Pieces do
			local set = if piece.Label == "Helice" then fan else body
			table.insert(set.Pieces, piece)
			table.insert(set.Parts, piece.Part)
		end
		table.insert(arches, { Set = body, Fan = fan, Boards = { board(body, -1, home), board(body, 1, home) }, Air = -1, Turn = 0 })
	end
	judge = { Set = build("CapivaraJuiza", JUDGE, CFrame.identity, home), Pose = "", Now = {}, Rise = 0 }
end

local before = 0
function RaceFX.Step(now: number, t: number)
	local dt = math.clamp(t - before, 0, 0.1)
	before = t
	stepSign(now)
	local at = tonumber(Workspace:GetAttribute("RaceAt"))
	if at ~= standing then
		if at then
			raise(at)
		else
			clear()
		end
	end
	if at then
		stepArches(now, at, tonumber(Workspace:GetAttribute("RaceEnd")), dt)
		stepJudge(now, at, dt)
		stepBottles(now, at)
	end
end

local started = false
function RaceFX.Start()
	if started then
		return
	end
	started = true
	local map = Workspace:WaitForChild("Map", 60)
	if map then
		map:WaitForChild("CronometroPlaca", 30)
		findSign()
	end
	local warned = false
	RunService.Heartbeat:Connect(function()
		local ok, err = pcall(RaceFX.Step, RaceFX.Now(), os.clock())
		if not ok and not warned then
			warned = true
			warn("[RaceFX]", err)
		end
	end)
end

return RaceFX
