--[[
	BaseUp (ModuleScript em StarterPlayer > StarterPlayerScripts): "melhorou a base". Comprou nível da casa, da cerca, da máquina de dinheiro ou da
	esteira: a peça antiga treme, some num puf, e a nova cai do alto, amassa no chão, quica como borracha e solta notas e luz.
	Puro enfeite, só na tela do dono: quem cobra, troca a peça e decide o nível é o servidor (Economy, Plots). Enquanto a festa roda, a peça de
	verdade está lá, com a colisão e os botões dela: só não aparece (LocalTransparencyModifier), e quem se mexe são cópias desta tela.
	A câmera só vai até lá na primeira vez de cada coisa e nos níveis grandes (Config.BaseUp.Kinds.Film), com o PULAR do Cutscenes e só com a pessoa
	em paz (Cutscenes.Calm); nos outros níveis a festa acontece sem tirar o controle, e espera o painel fechar. "Menos movimento": só a luz e o som.
	O efeito do dono: um modelo ReplicatedStorage/VFX/MelhoriaBase toca no lugar da batida (docs/animacoes-do-dono.md).
	  BaseUp.Before(tipo, id, state) -> função(ok)?   o PanelKit.Buy avisa que vai pedir a compra: guarda a cópia da peça de agora
	  BaseUp.Bought(dados)                            o servidor confirmou (Event "Bought")
	  BaseUp.Play(tipo, nível, filma?)                a festa agora, na própria base (as conferências)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BaseUpRules = require(Shared:WaitForChild("BaseUpRules"))
local Config = require(Shared:WaitForChild("Config"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local MintFX = require(script.Parent:WaitForChild("MintFX"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))

local BaseUp = {}

local B = Config.BaseUp
local KEEP = { AvenidaCinema = true }
local TURNS = { 24, -24, 0, 46, -46, 70, -70, 96, -96, 130, -130, 180 } -- por onde a câmera tenta olhar (graus a partir da frente da base)
local MESHES = { SpecialMesh = true, BlockMesh = true, SurfaceAppearance = true, Decal = true, Texture = true }
local AWAY = CFrame.new(0, -500, 0)
local player = Players.LocalPlayer
local random = Random.new()

-- a cópia de uma peça da base: cada parte no frame do meio dela, no chão, virado como a base
type Piece = { part: BasePart, at: Vector3, turn: CFrame, size: Vector3, x: Vector3, y: Vector3, z: Vector3 }
type Rig = { folder: Folder, pieces: { Piece }, parts: { BasePart }, frames: { CFrame }, frame: CFrame, size: Vector3, tall: number, wide: number }
type Show = {
	kind: string, level: number, plot: Instance, row: any, stage: string, film: boolean,
	old: Rig?, new: Rig?, t0: number, puffed: boolean, hit: boolean, inside: boolean,
	hidden: { [BasePart]: number }, off: { Instance }, links: { RBXScriptConnection },
}

local current: Show? = nil

---------------------------------------------------------------------
-- As cópias
---------------------------------------------------------------------

local function myPlot(): Instance?
	local plots = workspace:FindFirstChild("Plots")
	for _, plot in if plots then plots:GetChildren() else {} do
		if plot:GetAttribute("Owner") == player.UserId then
			return plot
		end
	end
	return nil
end

-- as peças desta compra que estão na base agora
local function sources(plot: Instance, kind: string): { Instance }
	local list = {}
	local built = plot:FindFirstChild("Built")
	for _, child in if built then built:GetChildren() else {} do
		if BaseUpRules.Mine(kind, child.Name) then
			table.insert(list, child)
		end
	end
	return list
end

local function rigOf(plot: Instance, from: { Instance }): Rig?
	local anchors = plot:FindFirstChild("Anchors")
	if not (anchors and anchors:IsA("BasePart")) then
		return nil
	end
	local base = anchors.CFrame
	local folder = Instance.new("Folder")
	folder.Name = "BaseUpRig"
	local found: { { part: BasePart, rel: CFrame } } = {}
	local lo, hi = Vector3.one * math.huge, Vector3.one * -math.huge
	local low = SceneKit.Low()
	local function take(d: Instance)
		if not d:IsA("BasePart") or d.Transparency >= 0.9 or d.Name == "Pivot" then
			return
		end
		local copy = d:Clone()
		for _, child in copy:GetChildren() do
			if not MESHES[child.ClassName] then
				child:Destroy()
			end
		end
		copy.Anchored, copy.CanCollide, copy.CanTouch, copy.CanQuery = true, false, false, false
		copy.LocalTransparencyModifier = 0
		copy.CastShadow = copy.CastShadow and not low
		local rel = base:ToObjectSpace(d.CFrame)
		local half = d.Size / 2
		local reach = Vector3.new(
			math.abs(rel.RightVector.X) * half.X + math.abs(rel.UpVector.X) * half.Y + math.abs(rel.LookVector.X) * half.Z,
			math.abs(rel.RightVector.Y) * half.X + math.abs(rel.UpVector.Y) * half.Y + math.abs(rel.LookVector.Y) * half.Z,
			math.abs(rel.RightVector.Z) * half.X + math.abs(rel.UpVector.Z) * half.Y + math.abs(rel.LookVector.Z) * half.Z
		)
		lo, hi = lo:Min(rel.Position - reach), hi:Max(rel.Position + reach)
		copy.Parent = folder
		table.insert(found, { part = copy, rel = rel })
	end
	for _, source in from do
		take(source)
		for _, d in source:GetDescendants() do
			take(d)
		end
	end
	if #found == 0 then
		folder:Destroy()
		return nil
	end
	local middle = CFrame.new((lo.X + hi.X) / 2, 0, (lo.Z + hi.Z) / 2)
	local rig: Rig = { folder = folder, pieces = {}, parts = {}, frames = {}, frame = base * middle, size = Vector3.new(hi.X - lo.X, hi.Y, hi.Z - lo.Z), tall = 1, wide = 1 }
	for i, f in found do
		local rel = middle:ToObjectSpace(f.rel)
		rig.pieces[i] = { part = f.part, at = rel.Position, turn = rel.Rotation, size = f.part.Size, x = rel.RightVector, y = rel.UpVector, z = rel.LookVector }
		rig.parts[i] = f.part
	end
	return rig
end

-- extra = o tremor ou a altura, no frame da peça; tall e wide = quanto ela estica e alarga agora
local function place(rig: Rig, extra: CFrame, tall: number, wide: number)
	local at, scale = rig.frame * extra, Vector3.new(wide, tall, wide)
	local resize = math.abs(tall - rig.tall) > 0.001 or math.abs(wide - rig.wide) > 0.001
	for i, p in rig.pieces do
		rig.frames[i] = at * CFrame.new(p.at * scale) * p.turn
		if resize then
			p.part.Size = Vector3.new(p.size.X * (p.x * scale).Magnitude, p.size.Y * (p.y * scale).Magnitude, p.size.Z * (p.z * scale).Magnitude)
		end
	end
	if resize then
		rig.tall, rig.wide = tall, wide
	end
	workspace:BulkMoveTo(rig.parts, rig.frames, Enum.BulkMoveMode.FireCFrameChanged)
end

local function drop(rig: Rig?)
	if rig then
		rig.folder:Destroy()
	end
end

---------------------------------------------------------------------
-- A peça de verdade some da tela enquanto a cópia faz a festa
---------------------------------------------------------------------

local function hide(show: Show, d: Instance)
	if d:IsA("BasePart") then
		if show.hidden[d] == nil then
			show.hidden[d] = d.LocalTransparencyModifier
			d.LocalTransparencyModifier = 1
		end
	elseif (d:IsA("LayerCollector") or d:IsA("Light") or d:IsA("ParticleEmitter") or d:IsA("Beam") or d:IsA("Trail")) and (d :: any).Enabled then
		(d :: any).Enabled = false
		table.insert(show.off, d)
	end
end

local function cover(show: Show)
	local list = sources(show.plot, show.kind)
	if show.kind == "Treadmill" and list[1] then -- as luzes e as setas que o TreadmillFX desenha em volta dela
		local at = (list[1] :: any):GetPivot().Position
		for _, view in FX.Folder():GetChildren() do
			local first = if view.Name == "TreadmillView" then view:FindFirstChildWhichIsA("BasePart", true) else nil
			if first and (first.Position - at).Magnitude < B.Near then
				table.insert(list, view)
			end
		end
	end
	for _, source in list do
		hide(show, source)
		for _, d in source:GetDescendants() do
			hide(show, d)
		end
		table.insert(show.links, source.DescendantAdded:Connect(function(d)
			hide(show, d)
		end))
	end
end

-- acabou (ou foi cortada no meio): a peça de verdade aparece, inteira, onde sempre esteve
local function finish(show: Show)
	if show.stage == "done" then
		return
	end
	show.stage = "done"
	if current == show then
		current = nil
	end
	for _, link in show.links do
		link:Disconnect()
	end
	for part, was in show.hidden do
		part.LocalTransparencyModifier = was
	end
	for _, d in show.off do
		(d :: any).Enabled = true
	end
	drop(show.old)
	drop(show.new)
	if show.kind == "Farm" then
		MintFX.Free(show.plot)
	end
end

---------------------------------------------------------------------
-- O puf e a batida
---------------------------------------------------------------------

local function puff(rig: Rig, row: any)
	local size = rig.size
	for _ = 1, row.Puffs do
		local at = rig.frame * CFrame.new((random:NextNumber() - 0.5) * size.X * 0.8, random:NextNumber(0.15, 0.85) * size.Y, (random:NextNumber() - 0.5) * size.Z * 0.8)
		FX.Puff(at, B.Smoke)
	end
	FX.Sound("Smoke", rig.frame.Position, 0.5, 1.1)
end

local function impact(show: Show, rig: Rig)
	local at, size, row = rig.frame.Position, rig.size, show.row
	local yours = FX.Template("MelhoriaBase", rig.frame, 3) -- o efeito do dono, se houver, entra no lugar da poeira, do anel e das notas
	SceneKit.Flash(at + Vector3.yAxis * (size.Y * 0.5 + 2), B.Light, math.max(size.X, size.Z) + 14)
	local pitch = if show.kind == "House" then 0.78 elseif show.kind == "Fence" then 0.9 else 1.05
	FX.Sound("Boing", at, 0.55, pitch)
	FX.Sound("Tchaching", at, 0.5, 1)
	if show.kind == "Farm" then
		MintFX.Free(show.plot) -- a placa de "nível novo" e as estrelinhas da máquina já entram na batida
	else
		FX.Sound("LevelUp", at, 0.45, 1)
	end
	if SceneKit.Still() then
		return
	end
	local root = PanelKit.RootPart()
	local far = if root then (root.Position - at).Magnitude else math.huge
	Juice.Shake(B.Quake * math.clamp(1.3 - far / 90, 0, 1), 0.35)
	if yours then
		return
	end
	for i = 1, row.Puffs + 3 do -- a poeira sai pela beirada, para fora
		local a = (i + random:NextNumber(-0.3, 0.3)) / (row.Puffs + 3) * 2 * math.pi
		local side = Vector3.new(math.cos(a), 0, math.sin(a))
		local edge = math.min(size.X / 2 / math.max(0.01, math.abs(side.X)), size.Z / 2 / math.max(0.01, math.abs(side.Z)))
		FX.Puff(rig.frame * CFrame.lookAt(side * edge * 0.94 + Vector3.yAxis * 0.4, side * edge * 2 + Vector3.yAxis * (edge * 0.35)), B.Dust)
	end
	FX.Puff(rig.frame * CFrame.new(0, size.Y * 0.55, 0), B.Spark)
	if show.kind ~= "Fence" then
		SceneKit.Ring(at + Vector3.yAxis * 0.25, math.max(size.X, size.Z) * 1.1, B.Ring)
	end
	SceneKit.Notes(at + Vector3.yAxis * size.Y * 0.5, at.Y, row.Notes, B.Note)
end

---------------------------------------------------------------------
-- A festa
---------------------------------------------------------------------

local function step(show: Show, t: number)
	for part in show.hidden do
		if part.LocalTransparencyModifier ~= 1 then -- o BaseNear mexe no miúdo quando a câmera chega perto
			part.LocalTransparencyModifier = 1
		end
	end
	local old, new, row = show.old, show.new, show.row
	if old then
		local o = BaseUpRules.Old(t)
		if o.size <= 0 then
			drop(old)
			show.old = nil
		else
			local n = t * 34
			local shake = CFrame.new(math.noise(n, 1) * B.Jolt * 2 * o.shake, 0, math.noise(n, 7) * B.Jolt * 2 * o.shake)
				* CFrame.Angles(math.noise(n, 3) * math.rad(B.Tilt) * o.shake, math.noise(n, 11) * math.rad(B.Tilt) * o.shake, math.noise(n, 5) * math.rad(B.Tilt) * o.shake)
			place(old, shake, o.size, o.size)
			if t >= B.Shake and not show.puffed then
				show.puffed = true
				puff(old, row)
			end
		end
	end
	if new and t >= BaseUpRules.Drop() then
		local n = BaseUpRules.New(t, if show.inside then 0 else row.Height, row.Hop, row.Spread)
		place(new, CFrame.new(0, n.lift, 0), n.tall, n.wide)
		if n.landed and not show.hit then
			show.hit = true
			impact(show, new)
		end
	end
	if t >= BaseUpRules.Land() + B.Bounce then
		finish(show)
	end
end

-- a câmera: olha a peça de frente, meio de lado, pelo primeiro lado livre; vai girando e chegando perto
local function shotOf(rig: Rig, row: any): (number) -> CFrame
	local size = rig.size
	local look = rig.frame.Position + Vector3.yAxis * size.Y * 0.4
	local camera = workspace.CurrentCamera
	local screen = if camera then camera.ViewportSize else Vector2.new(16, 9)
	local fit = math.clamp(1.25 / math.max(0.3, screen.X / math.max(1, screen.Y)), 1, 2.1) -- o celular em pé vê menos dos lados
	local want = (math.max(size.X, size.Z, size.Y * 1.2) * row.Eye.Far + row.Eye.Add) * fit
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { FX.Folder(), player.Character :: any }
	local up = math.rad(row.Eye.Up)
	local function toward(turn: number): Vector3
		local flat = rig.frame:VectorToWorldSpace(Vector3.new(math.sin(turn), 0, math.cos(turn)))
		return flat * math.cos(up) + Vector3.yAxis * math.sin(up)
	end
	local best, bestTurn = -1, 0
	for _, turn in TURNS do
		-- de fora para dentro: as caixas da própria peça não contam como parede
		local dir = toward(math.rad(turn))
		local near = look + dir * (math.max(size.X, size.Z) * 0.6)
		local hit = workspace:Spherecast(near, 0.8, look + dir * want - near, params)
		local free = if hit then (hit.Position - look):Dot(dir) - 1 else want
		if free > best + 0.5 then
			best, bestTurn = free, turn
		end
		if free >= want - 0.1 then
			break
		end
	end
	local far, from = math.max(best, want * 0.5), math.rad(bestTurn)
	return function(u: number): CFrame
		local eased = u * u * (3 - 2 * u)
		local turn = from + math.rad(B.Drift) * (eased - 0.5) * (if bestTurn < 0 then 1 else -1)
		return CFrame.lookAt(look + toward(turn) * far * (1 - B.Push * eased), look)
	end
end

-- a primeira cerca não tem antiga para tremer: começa já no fim do tremor
local function early(show: Show): number
	return if show.old then 0 else B.Shake * 0.7
end

local function run(show: Show, lead: number)
	show.stage = "playing"
	local new = show.new :: Rig
	place(new, AWAY, 1, 1)
	new.folder.Parent = FX.Folder()
	local root = PanelKit.RootPart()
	local rel = if root then new.frame:PointToObjectSpace(root.Position) else Vector3.one * 1e4
	show.inside = not show.film and math.abs(rel.X) < new.size.X / 2 and math.abs(rel.Z) < new.size.Z / 2 and show.kind ~= "Fence"
	show.t0 = os.clock() + lead - early(show)
	table.insert(show.links, RunService.PreRender:Connect(function()
		local ok, err = pcall(step, show, os.clock() - show.t0)
		if not ok then
			warn("[BaseUp]", err)
			finish(show)
		end
	end))
end

local function begin(show: Show)
	local still = SceneKit.Still()
	show.new = if still then nil else rigOf(show.plot, sources(show.plot, show.kind))
	if not show.new then -- "menos movimento" (ou a base sem modelo): a peça já trocou; só a luz e o som
		local rig = rigOf(show.plot, sources(show.plot, show.kind))
		finish(show)
		if rig then
			impact(show, rig)
			drop(rig)
		end
		return
	end
	if not (show.film and SceneKit.Calm()) then
		show.film = false
		run(show, 0)
		return
	end
	local eye, total, t0 = shotOf(show.new :: Rig, show.row), BaseUpRules.Total() + B.Blend - early(show), os.clock()
	local filmed = Cutscenes.Film(function(): (CFrame?, number?)
		local t = os.clock() - t0
		if t > total then
			return nil, nil
		end
		local cf = eye(t / total)
		local hit = t - B.Blend - BaseUpRules.Land() + early(show)
		if hit > 0 and hit < 0.4 then -- a batida treme a câmera da cena (o Juice só mexe na do jogador)
			local k = B.Quake * (1 - hit / 0.4) ^ 2
			cf *= CFrame.new(math.noise(t * 40, 1) * k, math.noise(t * 40, 9) * k, 0) * CFrame.Angles(0, 0, math.noise(t * 40, 5) * k * 0.03)
		end
		return cf, B.Fov
	end, {
		blend = B.Blend, out = B.Out, keep = KEEP,
		skip = function()
			finish(show)
		end,
	})
	show.film = filmed
	run(show, if filmed then B.Blend else 0)
end

-- a compra foi confirmada: com um painel aberto a festa espera (ou, nas filmadas, fecha o painel)
local function launch(show: Show)
	show.film = show.film or BaseUpRules.Film(show.kind, show.level)
	if show.stage == "waiting" then
		return -- comprou de novo com o painel aberto: a mesma festa, com a peça mais nova
	end
	show.stage = "waiting"
	local limit = os.clock() + B.Panel
	while PanelKit.IsOpen() and os.clock() < limit and show.stage == "waiting" do
		if show.film and SceneKit.Calm() then
			PanelKit.CloseCurrent()
			task.wait(Config.UI.Motion.CloseTime)
			break
		end
		task.wait(0.05)
	end
	if show.stage == "waiting" then
		local ok, err = pcall(begin, show)
		if not ok then
			warn("[BaseUp]", err)
			finish(show)
		end
	end
end

local function open(kind: string, plot: Instance): Show
	local show: Show = {
		kind = kind, level = 0, plot = plot, row = BaseUpRules.Kind(kind), stage = "asked", film = false, old = nil, new = nil, t0 = 0, puffed = false,
		hit = false, inside = false, hidden = {}, off = {}, links = {},
	}
	current = show
	table.insert(show.links, plot.ChildAdded:Connect(function(child)
		if child.Name ~= "Built" or show.stage == "done" then
			return
		end
		if show.stage == "playing" then
			finish(show) -- a base foi refeita no meio da festa: a de verdade manda
			return
		end
		table.clear(show.hidden)
		table.clear(show.off)
		cover(show)
		if show.old then
			show.old.folder.Parent = FX.Folder()
		end
	end))
	return show
end

function BaseUp.Before(kind: string, _: string?, state: any): ((boolean) -> ())?
	if not BaseUpRules.Kind(kind) then
		return nil
	end
	local plot = myPlot()
	if not plot then
		return nil
	end
	local show = current
	if show and (show.kind ~= kind or show.stage == "playing" or show.plot ~= plot) then
		finish(show)
		show = nil
	end
	if not show then
		show = open(kind, plot)
		if not SceneKit.Still() then
			(show :: Show).old = rigOf(plot, sources(plot, kind))
		end
		if kind == "Farm" then
			MintFX.Hold(plot)
		end
	end
	local mine = show :: Show
	mine.level = BaseUpRules.Level(kind, state) + 1
	return function(ok: boolean)
		if not ok and mine.stage == "asked" then
			finish(mine)
		elseif ok then
			task.delay(B.Wait, function() -- comprou, mas o aviso do servidor não veio: nada fica escondido
				if mine.stage == "asked" then
					finish(mine)
				end
			end)
		end
	end
end

function BaseUp.Bought(data: any)
	local kind = if type(data) == "table" then data.kind else nil
	if not BaseUpRules.Kind(kind) then
		return
	end
	local show = current
	if not (show and show.kind == kind) then
		return -- a compra não passou por uma tela daqui (o administrador, uma conferência)
	end
	if show.stage == "asked" and next(show.hidden) == nil then -- a esteira: a base não foi refeita, a peça é a mesma
		cover(show)
		if show.old then
			show.old.folder.Parent = FX.Folder()
		end
	end
	launch(show)
end

function BaseUp.Play(kind: string, level: number, film: boolean?): boolean
	local plot = myPlot()
	if not (plot and BaseUpRules.Kind(kind)) then
		return false
	end
	if current then
		finish(current)
	end
	local show = open(kind, plot)
	show.level, show.film = level, film == true
	if not SceneKit.Still() then
		show.old = rigOf(plot, sources(plot, kind))
	end
	if kind == "Farm" then
		MintFX.Hold(plot)
	end
	cover(show)
	if show.old then
		show.old.folder.Parent = FX.Folder()
	end
	task.spawn(launch, show)
	return true
end

-- a festa de agora (as conferências): "asked", "waiting", "playing" ou nil
function BaseUp.Stage(): string?
	return if current then current.stage else nil
end

function BaseUp.Start()
	PanelKit.OnBuy = BaseUp.Before
end

BaseUp.On = { Bought = BaseUp.Bought }

return BaseUp
