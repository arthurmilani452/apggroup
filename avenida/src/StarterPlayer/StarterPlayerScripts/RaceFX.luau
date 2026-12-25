--[[
	RaceFX (ModuleScript em StarterPlayer > StarterPlayerScripts): as peças da CORRIDA DO CAMBURÃO na rua, montadas na tela de cada um. Só enfeite: quem
	decide é o servidor (Game/Race), e toda conta sai do relógio dele, a mesma do meio da tela (RaceRules.Show).
	  • A CronometroPlaca da praça, a única que mora no mapa (builder/corrida.py): CORRIDA EM 4:32 dos dois lados. No último minuto o pé dela bate no chão;
	    nos 10 segundos finais as asinhas batem e o botão afunda a cada segundo
	  • Os dois pórticos infláveis: enchem quando a corrida começa (com o ventiladorzinho do lado) e murcham quando acaba. O painel da largada conta 3, 2, 1,
	    JÁ! (o de quem está correndo é o dele); o da chegada mostra o tempo de quem acabou de passar e o recorde de hoje
	  • A capivara juíza: a bandeira sobe a cada número e desce no JÁ!; depois ela espera na chegada e comemora cada um que passa
	  • O pombo fotógrafo, do outro lado da chegada: levanta a câmera e bate a foto de cada um que passa
	  • As garrafinhas na pista: a que eu peguei some só para mim (quem dá o empurrão é o servidor)
	Cada peça é o modelo do Blender (Models3D) ou, sem ele, blocos arredondados. Com "menos movimento", o pórtico aparece cheio e ninguém se mexe.
	  RaceFX.Start()      - monta e liga (a corrida que já está valendo aparece como está: quem entrou agora vê a conta certa)
	  RaceFX.Step(now, t) - um passo: a hora do servidor e a daqui (o quadro chama; a conferência também)
	  RaceFX.Judge()      - onde a capivara está e o quadro dela (as cenas perguntam), ou nil
	  RaceFX.Guest        - Judge e Pigeon: enquanto uma cena precisa do bicho, a função dela diz onde ele fica, a pose e o pulinho (nil = o de sempre)
A medalha e o tênis dourado que cada um veste são do RaceWear (ligado aqui).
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
local RaceKit = require(script.Parent:WaitForChild("RaceKit"))
local RaceWear = require(script.Parent:WaitForChild("RaceWear"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local RaceFX = {}

export type Guest = (number) -> (CFrame?, string, number?)
RaceFX.Guest = {} :: { Judge: Guest?, Pigeon: Guest? }

local R = Config.Race
local F = Config.FX.Race
local C = UI.Colors
local player = Players.LocalPlayer

local build, move = RaceKit.Build, RaceKit.Move
local GREEN, YELLOW, GOLD, NIGHT = RaceKit.Green, RaceKit.Yellow, RaceKit.Gold, RaceKit.Night
local WHITE, INK, BLUE = RaceKit.White, RaceKit.Ink, RaceKit.Blue

type Block = RaceKit.Block
type Set = RaceKit.Set
type Board = { Gui: SurfaceGui, Big: TextLabel, Small: TextLabel }
type Arch = { Set: Set, Fan: Set, Boards: { Board }, Air: number, Turn: number }
type Bottle = { X: number, Z: number, Parts: { BasePart } }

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

local folder: Folder? = nil -- tudo que é desta corrida
local standing: number? = nil -- de qual corrida (o RaceAt) são as peças montadas
local arches: { Arch } = {}
local judge: RaceKit.Figure? = nil
local pigeon: RaceKit.Figure? = nil
local bottles: { Bottle } = {}
local waiting: { RaceRules.Bottle } = {} -- as garrafinhas que ainda não foram montadas: umas por quadro, para a largada não engasgar
local stocked = false -- as garrafinhas desta corrida já foram pedidas (só para quem corre: para os outros, a rua continua limpa)
local lastTime: number? = nil
local crossedAt: number? = nil -- quando esta tela soube que alguém cruzou a chegada
local shot = true -- a foto dele já foi batida
local clocks: { TextLabel } = {} -- os números da placa da praça
local signs: { [string]: { Model: Model, Home: CFrame } } = {}
local signText = ""
local signAt: Vector3? = nil
local signLook: number? = nil -- a corrida para a qual a placa já foi procurada
local moved = false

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
			RaceKit.Blow(arch.Set, air, if shaky then math.sin(now * 9 + i) * F.Sway * (1 - math.min(1, air * 0.9)) else 0, STIFF)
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
-- A capivara juíza e o pombo fotógrafo
---------------------------------------------------------------------

-- alguém cruzou agora? (o RaceLast é o tempo de quem acabou de passar)
local function stepLast(now: number)
	local last = tonumber(Workspace:GetAttribute("RaceLast"))
	if last ~= lastTime then
		lastTime = last
		crossedAt, shot = if last then now else nil, last == nil
	end
end

local function judgePose(now: number, at: number): (string, boolean)
	local go = if player:GetAttribute("Racing") == true then tonumber(player:GetAttribute("RaceGo")) else nil
	if now - at < F.Judge.Stay or (go ~= nil and now < go + 1) then
		local n = RaceRules.Count(now, go or RaceRules.Go(at))
		-- quem sai depois vê a bandeira subir de novo na vez dele
		return if n and not (n == 0 and now - (go or RaceRules.Go(at)) > F.Judge.Down) then tostring(n) else "Wait", true
	end
	return if crossedAt and now < crossedAt + F.Judge.Cheer then "Cheer" else "Wait", false
end

-- a pose nova vale mesmo de longe; o movimento até ela, só de perto
local function act(figure: RaceKit.Figure, home: CFrame, name: string, dt: number, rise: number?)
	if figure.Pose ~= name or near(home.Position) then
		local still = UI.lessMotion()
		RaceKit.Act(figure, home, name, if still then 1 else 1 - math.exp(-dt * F.Judge.Quick), if still then 0 else rise)
	end
end

-- a cena que pediu o bicho manda nele; true = já foi
local function lent(guest: Guest?, figure: RaceKit.Figure, now: number, dt: number): boolean
	if not guest then
		return false
	end
	local home, name, rise = guest(now)
	if not home then
		return false
	end
	act(figure, home, name, dt, rise)
	return true
end

local function stepJudge(now: number, at: number, dt: number)
	if judge and not lent(RaceFX.Guest.Judge, judge, now, dt) then
		local name, atStart = judgePose(now, at)
		local home = Vector3.new(if atStart then R.From - F.Judge.Start else R.To - F.Judge.Finish, F.Road, -F.Judge.Side)
		act(judge, CFrame.lookAt(home, home + Vector3.new(1, 0, 0.45)), name, dt, if name == "Cheer" then math.abs(math.sin(now * 7)) * F.Judge.Hop else nil) -- de olho em quem vem
	end
end

-- a foto sai na mesma hora em que a fita arrebenta na cena de quem cruzou (Finish.Snap)
local function stepPigeon(now: number, dt: number)
	local p = pigeon
	if not p or lent(RaceFX.Guest.Pigeon, p, now, dt) then
		return
	end
	local P = F.Pigeon
	local home = Vector3.new(R.To - P.Ahead, F.Road, P.Side)
	local since = if crossedAt and not UI.lessMotion() then now - crossedAt - F.Finish.Snap else math.huge
	local name = if since < 0 then "Aim" elseif since < P.Click then "Click" elseif since < P.Cheer then "Cheer" else "Wait"
	act(p, CFrame.lookAt(home, Vector3.new(R.To, F.Road, 0)), name, dt, if name == "Cheer" then math.abs(math.sin(now * 9)) * P.Hop else nil)
	if not shot and since >= 0 then
		shot = true
		if since < P.Click and near(home) then
			SceneKit.Flash(home + Vector3.new(0, 2.6, 0), P.Flash, P.Range)
		end
	end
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
	local set = build("Garrafinha", at, parent, BOTTLE)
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
	standing, judge, pigeon, stocked = nil, nil, nil, false
	lastTime, crossedAt, shot = nil, nil, true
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
		local all = build(def.Name, CFrame.new(def.X, F.Road, 0) * CFrame.Angles(0, -math.pi / 2, 0), home, def.Blocks)
		local body: Set, fan: Set = { At = all.At, Pieces = {}, Parts = {}, Frames = {} }, { At = all.At, Pieces = {}, Parts = {}, Frames = {} }
		for _, piece in all.Pieces do
			local set = if piece.Label == "Helice" then fan else body
			table.insert(set.Pieces, piece)
			table.insert(set.Parts, piece.Part)
		end
		table.insert(arches, { Set = body, Fan = fan, Boards = { board(body, -1, home), board(body, 1, home) }, Air = -1, Turn = 0 })
	end
	judge, pigeon = RaceKit.Figure("CapivaraJuiza", home), RaceKit.Figure("PomboFotografo", home)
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
		stepLast(now)
		stepJudge(now, at, dt)
		stepPigeon(now, dt)
		stepBottles(now, at)
	end
end

local started = false
function RaceFX.Start()
	if started then
		return
	end
	started = true
	RaceWear.Start()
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
