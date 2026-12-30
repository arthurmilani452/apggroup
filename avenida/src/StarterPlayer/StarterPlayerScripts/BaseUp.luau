--[[
	BaseUp (ModuleScript em StarterPlayer > StarterPlayerScripts): "melhorou a base". Comprou nível da casa, da cerca, da máquina de dinheiro ou da
	esteira: a peça antiga treme, some num puf, e a nova cai do alto, amassa no chão, quica como borracha e solta notas e luz.
	Puro enfeite, só na tela do dono: quem cobra, troca a peça e decide o nível é o servidor (Economy, Plots). Enquanto a festa roda, a peça de
	verdade está lá, com a colisão e os botões dela: só não aparece (LocalTransparencyModifier), e quem se mexe são cópias desta tela.
	A câmera só vai até lá na primeira vez de cada coisa e nos níveis grandes (Config.BaseUp.Kinds.Film), com o PULAR do Cutscenes e só com a pessoa
	em paz (Cutscenes.Calm); nos outros níveis a festa acontece sem tirar o controle, e espera o painel fechar. "Menos movimento": só a luz e o som.
	A máquina de dinheiro fica no salão da casa (Config.Home): ela nasce logo embaixo do teto e cai pouco. Comprada da rua, a tela pisca, mostra o
	salão por dentro (HomeInside.Show) em qualquer nível, e volta para onde a pessoa estava. Se não dá para sair da rua agora (alguém atrás, malote
	na mão, na casa de outro), um aviso curto, e a festa espera: toca quando ela entrar em casa.
	O efeito do dono: um modelo ReplicatedStorage/VFX/MelhoriaBase toca no lugar da batida (docs/animacoes-do-dono.md).
	  BaseUp.Before(tipo, id, state) -> função(ok)?   o PanelKit.Buy avisa que vai pedir a compra: guarda a cópia da peça de agora
	  BaseUp.Bought(dados)                            o servidor confirmou (Event "Bought")
	  BaseUp.Given(dados)                             a primeira entrega: vem um nível de presente (Event "FirstDelivery", gift = o nível)
	  BaseUp.Play(tipo, nível, filma?)                a festa agora, na própria base (as conferências)
	  BaseUp.Guest(plot, chega?, com?, depois?) -> larga()   a casa inteira de um ladrão rival, ou de quem está fora do jogo (Game/Neighbors): cai do céu
	                                                  quando chega, treme e some numa nuvem quando se vai; depois() = acabou, por bem ou por mal
	A dos vizinhos chega e sai sem avisar, então o Start põe um Guest em cada terreno, e outro quando ele acaba: nada aparece nem some a seco na praça.
]]

local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BaseUpRules = require(Shared:WaitForChild("BaseUpRules"))
local Config = require(Shared:WaitForChild("Config"))
local HomeLayout = require(Shared:WaitForChild("HomeLayout"))
local BaseNear = require(script.Parent:WaitForChild("BaseNear"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local HomeInside = require(script.Parent:WaitForChild("HomeInside"))
local HomeScene = require(script.Parent:WaitForChild("HomeScene"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local MintFX = require(script.Parent:WaitForChild("MintFX"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local BaseUp = {}

local B = Config.BaseUp
local R = B.Room
local KEEP = { AvenidaCinema = true }
local TURNS = { 24, -24, 0, 46, -46, 70, -70, 96, -96, 130, -130, 180 } -- por onde a câmera tenta olhar (graus a partir da frente da base)
local MESHES = { SpecialMesh = true, BlockMesh = true, SurfaceAppearance = true, Decal = true, Texture = true }
local AWAY = CFrame.new(0, -500, 0)
local player = Players.LocalPlayer
local random = Random.new()

-- a cópia de uma peça da base: cada parte no frame do meio dela, no chão, virado como a base
type Piece = { part: BasePart, at: Vector3, turn: CFrame, size: Vector3, x: Vector3, y: Vector3, z: Vector3 }
type Rig = { folder: Folder, pieces: { Piece }, parts: { BasePart }, frames: { CFrame }, frame: CFrame, size: Vector3, tall: number, wide: number, view: { frame: CFrame, size: Vector3 }?, whole: { frame: CFrame, size: Vector3 }? } -- view = o que a câmera enquadra, se não for só a peça; whole = o prédio inteiro, no fim
type Show = {
	kind: string, level: number, plot: Instance, row: any, stage: string, film: boolean,
	home: number?, -- a peça fica no salão desta base (a máquina de dinheiro, com a casa por dentro)
	old: Rig?, new: Rig?, t0: number, puffed: boolean, hit: boolean, inside: boolean,
	hidden: { [BasePart]: number }, off: { Instance }, links: { RBXScriptConnection },
	after: (() -> ())?, -- acabou: quem espera o próximo efeito deste terreno
}

local current: Show? = nil
local later: Show? = nil -- a máquina comprada da rua sem dar para mostrar: a festa espera a pessoa entrar em casa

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

-- as peças desta compra que estão na base agora ("Guest": tudo, a casa de um ladrão rival)
local function sources(plot: Instance, kind: string): { Instance }
	local list = {}
	local built = plot:FindFirstChild("Built")
	for _, child in if built then built:GetChildren() else {} do
		if kind == "Guest" or BaseUpRules.Mine(kind, child.Name) then
			table.insert(list, child)
		end
	end
	local skin = if kind == "Farm" then MintFX.Skin(plot) else nil
	if skin and not skin:IsDescendantOf(plot) then -- a tela não mostra o salão: o MintFX guardou o modelo
		table.insert(list, skin)
	end
	return list
end

-- a base em que a máquina está dentro de casa (nil: no quintal, ou ainda as pequenas em blocos)
local function homeOf(plot: Instance, kind: string): number?
	local built = plot:FindFirstChild("Built")
	return if Config.Home.On and kind == "Farm" and built and built:FindFirstChild("Mint") then tonumber(plot:GetAttribute("Index")) else nil
end

-- o frame em que a peça é medida: o chão dela, com a frente em +Z
local function frameOf(plot: Instance, kind: string): CFrame?
	if homeOf(plot, kind) then
		local anchor = ((plot :: any).Built.Mint :: Instance):FindFirstChild("Anchor")
		return if anchor and anchor:IsA("BasePart") then anchor.CFrame * CFrame.Angles(0, math.pi / 2, 0) else nil -- a frente da máquina é o +X
	end
	local anchors = plot:FindFirstChild("Anchors")
	return if anchors and anchors:IsA("BasePart") then anchors.CFrame else nil
end

-- a base subindo de nível: só entram na festa as peças que chegam agora (ou as que vão embora, na cópia da antiga)
local function picked(kind: string, source: Instance, d: Instance, level: number, old: boolean): boolean
	if kind ~= "Level" then
		return true
	end
	local floor = d:FindFirstAncestorWhichIsA("Model")
	local extra = tonumber(floor and floor:GetAttribute("Extra")) -- um dos pavimentos simples (Andar<n>): qual
	while floor and floor.Parent and floor.Parent ~= source do
		floor = floor:FindFirstAncestorWhichIsA("Model")
	end
	return BaseUpRules.Pick(source.Name, if floor and floor ~= source then tonumber(floor:GetAttribute("Floor")) else nil, d.Name, level, old, extra)
end

-- with = o que mais vai junto (o monte de sacos do ladrão); level e old = o nível a que a base está subindo e se esta é a cópia da antiga (picked)
local function rigOf(plot: Instance, kind: string, with: Instance?, level: number?, old: boolean?): Rig?
	local base, from = frameOf(plot, kind), sources(plot, kind)
	if not base then
		return nil
	end
	if with then
		table.insert(from, with)
	end
	local folder = Instance.new("Folder")
	folder.Name = "BaseUpRig"
	local found: { { part: BasePart, rel: CFrame } } = {}
	local lo, hi = Vector3.one * math.huge, Vector3.one * -math.huge
	local low = SceneKit.Low()
	local function take(d: Instance, source: Instance)
		if not d:IsA("BasePart") or d.Transparency >= 0.9 or d.Name == "Pivot" or not picked(kind, source, d, level or 0, old == true) then
			return
		end
		local rel = base:ToObjectSpace(d.CFrame)
		if kind == "Guest" and rel.Position.Y > HomeLayout.Up / 2 then
			return -- o que fica no salão, lá no alto: da rua ninguém vê, e a nuvem subiria até ele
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
		take(source, source)
		for _, d in source:GetDescendants() do
			take(d, source)
		end
	end
	if #found == 0 then
		folder:Destroy()
		return nil
	end
	local foot = if kind == "Level" then math.max(0, lo.Y) else 0 -- o andar novo amassa em cima do de baixo, não no chão
	local middle = CFrame.new((lo.X + hi.X) / 2, foot, (lo.Z + hi.Z) / 2)
	local rig: Rig = { folder = folder, pieces = {}, parts = {}, frames = {}, frame = base * middle, size = Vector3.new(hi.X - lo.X, hi.Y - foot, hi.Z - lo.Z), tall = 1, wide = 1 }
	local view = B.Kinds.Level.View
	if kind == "Level" then
		local see = BaseUpRules.View(hi.Y)
		rig.view = { frame = base * CFrame.new(0, see.low, -14), size = Vector3.new(view[1], see.tall, view[2]) }
		rig.whole = if see.whole then { frame = base * CFrame.new(0, 0, -14), size = Vector3.new(view[1], see.whole, view[2]) } else nil
	end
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
		end
		d.LocalTransparencyModifier = 1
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
		local function veiled(d: Instance)
			if picked(show.kind, source, d, show.level, false) then
				hide(show, d)
			end
		end
		veiled(source)
		for _, d in source:GetDescendants() do
			veiled(d)
		end
		table.insert(show.links, source.DescendantAdded:Connect(veiled))
	end
end

-- a casa inteira de um vizinho: o que já chegou e o que ainda vai chegar (pela rede, a pasta vem antes das peças)
local function veil(show: Show, built: Instance)
	for _, d in built:GetDescendants() do
		hide(show, d)
	end
	table.insert(show.links, built.DescendantAdded:Connect(function(d)
		hide(show, d)
	end))
end

-- o que outras telas põem num terreno com casa (o cachorro, as luzes da esteira, o cartaz de PROCURADO): espera junto com ela
local function company(show: Show)
	local base, dog = frameOf(show.plot, "Guest"), "Cao" .. tostring(show.plot:GetAttribute("Index"))
	for _, view in FX.Folder():GetChildren() do
		local first = if base and B.Guest.With[view.Name] then view:FindFirstChildWhichIsA("BasePart", true) else nil
		if view.Name == dog or (first and (first.Position - (base :: CFrame).Position).Magnitude < B.Guest.Lot) then
			for _, d in view:GetDescendants() do
				hide(show, d)
			end
		end
	end
end

-- a cópia da antiga aparece no lugar dela, se a tela mostra esse lugar agora
local function stand(show: Show)
	local seen = not show.home or player:GetAttribute("HomeIn") == show.home or HomeInside.Shown(show.home :: number)
	if show.old then
		show.old.folder.Parent = if seen then FX.Folder() else nil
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
	if later == show then
		later = nil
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
	BaseNear.Again(show.plot) -- o miúdo que ele já tinha apagado de longe voltou junto
	drop(show.old)
	drop(show.new)
	if show.kind == "Farm" then
		MintFX.Free(show.plot)
	end
	if show.after then
		task.defer(show.after)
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

-- a poeira sai pela beirada, para fora
local function skirt(rig: Rig, row: any)
	local size = rig.size
	for i = 1, row.Puffs + 3 do
		local a = (i + random:NextNumber(-0.3, 0.3)) / (row.Puffs + 3) * 2 * math.pi
		local side = Vector3.new(math.cos(a), 0, math.sin(a))
		local edge = math.min(size.X / 2 / math.max(0.01, math.abs(side.X)), size.Z / 2 / math.max(0.01, math.abs(side.Z)))
		FX.Puff(rig.frame * CFrame.lookAt(side * edge * 0.94 + Vector3.yAxis * 0.4, side * edge * 2 + Vector3.yAxis * (edge * 0.35)), row.Dust or B.Dust)
	end
end

local function impact(show: Show, rig: Rig)
	local at, size, row = rig.frame.Position, rig.size, show.row
	if show.kind == "Guest" then -- a casa de um ladrão não é festa de ninguém: só o baque e a poeira
		FX.Sound("Boing", at, 0.5, 0.7)
		local root = PanelKit.RootPart()
		Juice.Shake(B.Quake * 0.7 * math.clamp(1.2 - (if root then (root.Position - at).Magnitude else math.huge) / 90, 0, 1), 0.3)
		skirt(rig, row)
		return
	end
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
	skirt(rig, row)
	FX.Puff(rig.frame * CFrame.new(0, size.Y * 0.55, 0), B.Spark)
	local note, part = B.Note, 1
	if show.home then -- no salão as paredes estão perto
		note, part = table.clone(B.Note), R.Part
		note.Out, note.Up = R.Out, R.Up
	end
	if show.kind ~= "Fence" then
		SceneKit.Ring(at + Vector3.yAxis * 0.25, math.max(size.X, size.Z) * 1.1 * part, B.Ring)
	end
	SceneKit.Notes(at + Vector3.yAxis * size.Y * 0.5, at.Y, math.ceil(row.Notes * part), note)
end

---------------------------------------------------------------------
-- A festa
---------------------------------------------------------------------

local function step(show: Show, t: number)
	if show.kind == "Guest" and show.new then
		company(show)
	end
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
			if not new then -- a casa que foi embora: se já há outra base no lugar, ela aparece dentro da nuvem
				finish(show)
				return
			end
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
		local high = if show.inside then 0 else BaseUpRules.Height(row, new.size.Y, if show.home then HomeLayout.Room.H else nil)
		local n = BaseUpRules.New(t, high, row.Hop, row.Spread, show.home ~= nil)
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

-- o que tapa a câmera deste ponto até ali: o que é todo invisível (a parede de cima do muro, a caixa da grade da frente) não tapa nada
local function blocked(from: Vector3, way: Vector3, params: RaycastParams): RaycastResult?
	for _ = 1, 12 do
		local hit = workspace:Spherecast(from, 0.8, way, params)
		if not hit or hit.Instance.Transparency < Config.Combat.SeeThrough then
			return hit
		end
		params:AddToFilter(hit.Instance)
	end
	return nil
end

-- a câmera: olha a peça de frente, meio de lado, pelo primeiro lado livre; vai girando e chegando perto
local function shotOf(rig: Rig, row: any, side: number?): ((number) -> CFrame, number) -- side = o lado já escolhido: o prédio inteiro (rig.whole), visto dali
	local from_ = if side then rig.whole :: any else rig.view or rig
	local size, frame = from_.size, from_.frame
	local look = frame.Position + Vector3.yAxis * size.Y * 0.4
	local camera = workspace.CurrentCamera
	local screen = if camera then camera.ViewportSize else Vector2.new(16, 9)
	local fit = math.clamp(1.25 / math.max(0.3, screen.X / math.max(1, screen.Y)), 1, 2.1) -- o celular em pé vê menos dos lados
	local want = (math.max(size.X, size.Z, size.Y * 1.2) * row.Eye.Far + row.Eye.Add) * fit
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { FX.Folder(), player.Character :: any }
	local up = math.rad(row.Eye.Up)
	local function toward(turn: number): Vector3
		local flat = frame:VectorToWorldSpace(Vector3.new(math.sin(turn), 0, math.cos(turn)))
		return flat * math.cos(up) + Vector3.yAxis * math.sin(up)
	end
	local best, bestTurn = -1, 0
	for _, turn in if side then { side } else TURNS do
		-- de fora para dentro: as caixas da própria peça não contam como parede
		local dir = toward(math.rad(turn))
		local near = look + dir * (math.max(size.X, size.Z) * 0.6)
		local hit = blocked(near, look + dir * want - near, params)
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
	end, bestTurn
end

-- a primeira cerca não tem antiga para tremer: começa já no fim do tremor
local function early(show: Show): number
	return if show.old then 0 else B.Shake * 0.7
end

-- a cópia da nova espera, longe, a hora de cair
local function ready(show: Show)
	local new = show.new
	if new then -- (a casa que vai embora não tem outra no lugar)
		place(new, AWAY, 1, 1)
		new.folder.Parent = FX.Folder()
		local root = PanelKit.RootPart()
		local rel = if root then new.frame:PointToObjectSpace(root.Position) else Vector3.one * 1e4
		show.inside = not show.film and math.abs(rel.X) < new.size.X / 2 and math.abs(rel.Z) < new.size.Z / 2 and math.abs(rel.Y) < 60 and show.kind ~= "Fence"
	end
end

local function run(show: Show, lead: number)
	show.stage = "playing"
	ready(show)
	show.t0 = os.clock() + lead - early(show)
	table.insert(show.links, RunService.PreRender:Connect(function()
		local ok, err = pcall(step, show, os.clock() - show.t0)
		if not ok then
			warn("[BaseUp]", err)
			finish(show)
		end
	end))
end

-- a batida treme a câmera da cena (o Juice só mexe na do jogador); hit = há quanto tempo ela bateu
local function quake(cf: CFrame, t: number, hit: number): CFrame
	if hit <= 0 or hit >= 0.4 then
		return cf
	end
	local k = B.Quake * (1 - hit / 0.4) ^ 2
	return cf * CFrame.new(math.noise(t * 40, 1) * k, math.noise(t * 40, 9) * k, 0) * CFrame.Angles(0, 0, math.noise(t * 40, 5) * k * 0.03)
end

-- a passagem da rua para o salão e de volta: a tela pisca. As duas faixas da cena fecham como uma pálpebra, a câmera troca de lugar no escuro e
-- elas abrem. lids("shut" | "open" | "last"): last = já fechada, abre e some
local function eyelids(): (string) -> ()
	local gui = UI.create("ScreenGui", { Name = "BaseUpCut", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = Config.Cutscenes.DisplayOrder + 1, Parent = player:WaitForChild("PlayerGui") })
	local lids = {}
	for _, y in { 0, 1 } do
		table.insert(lids, UI.create("Frame", { AnchorPoint = Vector2.new(0, y), Position = UDim2.fromScale(0, y), Size = UDim2.fromScale(1, 0), BackgroundColor3 = Color3.new(), BorderSizePixel = 0, Parent = gui }))
	end
	local info = TweenInfo.new(R.Cut, Enum.EasingStyle.Quad, Enum.EasingDirection.InOut)
	return function(what: string)
		for _, lid in lids do
			if what == "last" then
				lid.Size = UDim2.fromScale(1, 0.51)
			end
			TweenService:Create(lid, info, { Size = UDim2.fromScale(1, if what == "shut" then 0.51 else 0) }):Play()
		end
		if what == "last" then
			Debris:AddItem(gui, R.Cut + 0.1)
		end
	end
end

-- a pessoa está na rua e a máquina, no salão: a câmera vai lá e volta. false = agora não dá
local function visit(show: Show): boolean
	local home, camera = show.home :: number, workspace.CurrentCamera
	if not (camera and SceneKit.Calm() and HomeInside.Frame(home)) then
		return false
	end
	local street = camera.CFrame
	local lids: ((string) -> ())? = nil
	local eye, lead = shotOf(show.new :: Rig, show.row), R.Cut + R.Look
	local stop = lead + BaseUpRules.Total() - early(show)
	local t0, there, back = os.clock(), false, false
	local filmed = Cutscenes.Film(function(): (CFrame?, number?)
		local t = os.clock() - t0
		if t < R.Cut then
			return street, nil
		end
		if not there then
			there = true
			if not HomeInside.Show(home) then
				return nil, nil
			end
			stand(show)
			if lids then
				lids("open")
			end
		end
		if t > stop - R.Cut and not back then
			back = true
			if lids then
				lids("shut")
			end
		end
		if t > stop then
			return nil, nil
		end
		return quake(eye((t - R.Cut) / (stop - R.Cut)), t, t - lead - BaseUpRules.Land() + early(show)), B.Fov
	end, {
		blend = 0, out = 0.01, keep = KEEP,
		setup = function()
			lids = eyelids()
			;(lids :: any)("shut")
		end,
		skip = function()
			finish(show)
		end,
		done = function()
			HomeInside.Hide()
			if lids then
				lids("last")
			end
			finish(show) -- já acabou, a não ser que o salão não tenha aparecido
		end,
	})
	if filmed then
		show.film = true
		run(show, lead)
	end
	return filmed
end

-- agora não dá para mostrar: um aviso, e a festa espera a pessoa entrar em casa
local function wait_(show: Show)
	drop(show.new)
	show.new = nil
	if later and later ~= show then
		finish(later :: Show)
	end
	show.stage = "later"
	later = show
	if current == show then
		current = nil
	end
	PanelKit.Toast(if show.kind == "Level" then "BASE_GREW" else "MINT_HOME", "good")
end

-- a peça está noutro lugar: a máquina no salão com a pessoa na rua, ou a base crescendo lá fora com a pessoa dentro de casa
local function awayFrom(show: Show): boolean
	local at = player:GetAttribute("HomeIn")
	return if show.kind == "Level" then at ~= nil else show.home ~= nil and at ~= show.home
end

local function begin(show: Show)
	local still = SceneKit.Still()
	local away = awayFrom(show)
	show.new = if still then nil else rigOf(show.plot, show.kind, nil, show.level, false)
	if not show.new then -- "menos movimento" (ou a base sem modelo): a peça já trocou; só a luz e o som
		local rig = rigOf(show.plot, show.kind, nil, show.level, false)
		finish(show)
		if away then
			PanelKit.Toast(if show.kind == "Level" then "BASE_GREW" else "MINT_HOME", "good")
		elseif rig then
			impact(show, rig)
		end
		drop(rig)
		return
	end
	if away then
		if show.kind == "Level" or not visit(show) then
			wait_(show)
		end
		return
	end
	if not (show.film and (SceneKit.Calm() or show.home and Cutscenes.Calm())) then
		show.film = false
		run(show, 0)
		return
	end
	local new = show.new :: Rig
	local eye, side = shotOf(new, show.row)
	local all = if new.whole then shotOf(new, show.row, side) else nil -- o prédio inteiro, no fim
	local pull = if all then show.row.Pull else 0
	local total, t0 = BaseUpRules.Total() + pull + B.Blend - early(show), os.clock()
	local filmed = Cutscenes.Film(function(): (CFrame?, number?)
		local t = os.clock() - t0
		if t > total then
			return nil, nil
		end
		local beat = t - B.Blend + early(show)
		local at = eye(math.min(1, t / (total - pull)))
		return quake(if all then at:Lerp(all(1), BaseUpRules.Back(beat, pull)) else at, t, beat - BaseUpRules.Land()), B.Fov
	end, {
		blend = B.Blend, out = B.Out, keep = KEEP, lead = true,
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
	local away = show.home ~= nil and player:GetAttribute("HomeIn") ~= show.home -- da rua a câmera vai ao salão em qualquer nível
	if show.kind == "Level" and player:GetAttribute("HomeIn") then
		show.film = false
	end
	if show.stage == "waiting" then
		return -- comprou de novo com o painel aberto: a mesma festa, com a peça mais nova
	end
	show.stage = "waiting"
	local limit = os.clock() + B.Panel
	while PanelKit.IsOpen() and os.clock() < limit and show.stage == "waiting" do
		if (show.film or away) and (SceneKit.Calm() or show.home and not away and Cutscenes.Calm()) then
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

local function blank(kind: string, plot: Instance, row: any): Show
	return {
		kind = kind, level = 0, plot = plot, row = row, stage = "asked", film = false, home = homeOf(plot, kind), old = nil, new = nil, t0 = 0, puffed = false,
		hit = false, inside = false, hidden = {}, off = {}, links = {},
	}
end

local function open(kind: string, plot: Instance): Show
	local show = blank(kind, plot, BaseUpRules.Kind(kind))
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
		local home = homeOf(plot, kind)
		if home ~= show.home then -- a de blocos (o modelo que não carregou) fica no quintal, e a outra, dentro de casa: a antiga não treme longe da nova
			show.home = home
			drop(show.old)
			show.old = nil
		end
		cover(show)
		stand(show)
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
	local kept = later
	if not show and kept and kept.kind == kind and kept.plot == plot then -- outra máquina antes de ver a primeira: uma festa só
		show, current, later = kept, kept, nil
		kept.stage = "asked"
	else
		kept = nil
	end
	if not show then
		show = open(kind, plot)
		;(show :: Show).level = BaseUpRules.Level(kind, state) + 1
		if not SceneKit.Still() then
			(show :: Show).old = rigOf(plot, kind, nil, (show :: Show).level, true)
		end
		if kind == "Farm" then
			MintFX.Hold(plot)
		end
	end
	local home = (show :: Show).home
	if home and player:GetAttribute("HomeIn") == nil then
		HomeInside.Prepare(home) -- o salão já fica montado para a câmera ir lá
	end
	local mine = show :: Show
	mine.level = BaseUpRules.Level(kind, state) + 1
	return function(ok: boolean)
		if not ok and mine.stage == "asked" and kept then
			mine.stage, later, current = "later", mine, nil -- não deu para comprar a outra: a de antes continua esperando
		elseif not ok and mine.stage == "asked" then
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

-- a base de presente (a primeira entrega; Game/Newcomer): ninguém abriu a janela de comprar, então a cópia da base de agora é guardada aqui. O "Bought" que
-- vem Config.Start.Gift.Wait segundos depois toca a festa, com a câmera
function BaseUp.Given(data: any)
	local level = if type(data) == "table" then tonumber(data.gift) else nil
	local answer = if level then BaseUp.Before("Level", nil, { Farm = level - 1 }) else nil
	if answer then
		answer(true)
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
		stand(show)
	end
	launch(show)
end

-- entrou em casa (ou saiu): a festa que ficou esperando. Primeiro a cena da porta termina e a pessoa vê a máquina antiga no lugar
local function arrived()
	local show = later
	if not show then
		return
	end
	stand(show)
	if awayFrom(show) or show.stage ~= "later" then
		return
	end
	show.stage = "entering"
	repeat
		task.wait(R.Wait)
	until later ~= show or not (Cutscenes.Busy() or HomeScene.Busy())
	if later ~= show then
		return
	end
	if awayFrom(show) then
		show.stage = "later"
		return
	end
	if current then
		finish(current)
	end
	later, current = nil, show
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
		show.old = rigOf(plot, kind, nil, level, true)
	end
	if kind == "Farm" then
		MintFX.Hold(plot)
	end
	cover(show)
	stand(show)
	task.spawn(launch, show)
	return true
end

---------------------------------------------------------------------
-- A casa de um ladrão rival (Rivals) ou de quem está fora do jogo (Game/Neighbors): ninguém compra, ela chega e vai embora
---------------------------------------------------------------------

-- como ela chega ou sai agora, nesta tela: "fall" = a cena inteira; "cloud" = gráficos leves, sem a cópia (são umas 300 peças), só a nuvem; nil = com "menos
-- movimento", ou de muito longe, ela só aparece (e só some)
local function manner(plot: Instance): string?
	local base, camera = frameOf(plot, "Guest"), workspace.CurrentCamera
	if SceneKit.Still() or not base or not camera or (base.Position - camera.CFrame.Position).Magnitude > B.Guest.Far then
		return nil
	end
	return if SceneKit.Low() then "cloud" else "fall"
end

local function cloud(plot: Instance)
	local base, size = frameOf(plot, "Guest"), B.Guest.Cloud
	if base then
		puff({ frame = base, size = Vector3.new(size[1], size[2], size[3]) } :: any, B.Guest)
	end
end

-- coming = espera a casa nascer neste terreno vago, e ela cai do céu; senão, guarda como ela é agora (with = o que mais vai junto) e, quando o servidor a tirar, ela
-- treme e some numa nuvem. Devolve a função que larga tudo: a de verdade aparece, se houver
function BaseUp.Guest(plot: Instance, coming: boolean, with: Instance?, after: (() -> ())?): () -> ()
	local show = blank("Guest", plot, B.Guest)
	show.after = after
	local owner = plot:GetAttribute("Owner")
	local veiled = false -- a casa que chegou está escondida, esperando a hora dela
	local function go()
		local ok, err = pcall(run, show, 0)
		if not ok then
			warn("[BaseUp]", err)
			finish(show)
		end
	end
	-- a casa chega inteira antes de o nome do ladrão, ou o Away do vizinho, entrar no terreno
	local function land()
		if not plot:FindFirstChild("Built") or (plot:GetAttribute("Rival") == nil and plot:GetAttribute("Away") ~= true) then
			return
		end
		if coming and show.stage == "asked" then
			show.stage = "waiting"
			show.new = if veiled then rigOf(plot, "Guest") else nil
			if show.new then
				go()
				return
			end
			if manner(plot) == "cloud" then
				cloud(plot)
			end
			finish(show)
		elseif show.stage == "playing" and veiled and not show.new then -- um vizinho deu o lugar a outro: um some, e o outro cai
			show.new = rigOf(plot, "Guest")
			ready(show)
		end
	end
	if not coming and not SceneKit.Still() and not SceneKit.Low() then
		show.old = rigOf(plot, "Guest", with)
	end
	for _, name in { "Rival", "Away" } do
		table.insert(show.links, plot:GetAttributeChangedSignal(name):Connect(land))
	end
	-- a base de quem joga não espera nada: assim que se sabe que é a dela, aparece
	local function mine(): boolean
		return plot:GetAttribute("Owner") ~= nil and plot:GetAttribute("Away") ~= true
	end
	table.insert(show.links, plot:GetAttributeChangedSignal("Owner"):Connect(function()
		if coming and show.stage == "asked" and plot:FindFirstChild("Built") and mine() then
			finish(show)
		end
	end))
	table.insert(show.links, plot.ChildAdded:Connect(function(child)
		if child.Name ~= "Built" then
			return
		elseif not coming and show.stage == "playing" and not show.new then
			veiled = true -- a vaga já é de outra pessoa: a base dela aparece quando a nuvem tapar a troca
			veil(show, child)
			land()
			return
		elseif not coming or show.stage ~= "asked" or mine() then
			finish(show) -- a base de alguém nasceu no meio do efeito: a de verdade manda
			return
		end
		if manner(plot) == "fall" then
			veiled = true
			veil(show, child)
		end
		task.delay(B.Wait, function() -- ninguém disse de quem ela é: nada fica escondido
			if show.stage == "asked" then
				finish(show)
			end
		end)
		land()
	end))
	table.insert(show.links, plot.ChildRemoved:Connect(function(child)
		if child.Name ~= "Built" then
			return
		end
		local same = plot:GetAttribute("Away") == true and plot:GetAttribute("Owner") == owner -- a mesma casa, refeita com um modelo que chegou depois
		local how = if coming or same or show.stage ~= "asked" then nil else manner(plot)
		if how == "fall" and show.old then
			show.old.folder.Parent = FX.Folder()
			go()
			return
		end
		if how then
			cloud(plot)
		end
		finish(show)
	end))
	return function()
		finish(show)
	end
end

-- este terreno pode virar a casa de quem está fora do jogo, e voltar a ser vaga, a qualquer hora: acabou um efeito, ele já espera o próximo
local function watch(plot: Instance)
	local function again()
		watch(plot)
	end
	local built = plot:FindFirstChild("Built")
	if built and plot:GetAttribute("Away") == true then
		BaseUp.Guest(plot, false, nil, again)
		return
	elseif not built and plot:GetAttribute("Owner") == nil then
		BaseUp.Guest(plot, true, nil, again)
		return
	end
	local links: { RBXScriptConnection } = {} -- a base de quem joga: espera mudar
	local function changed()
		if #links > 0 then
			for _, link in links do
				link:Disconnect()
			end
			table.clear(links)
			task.defer(again)
		end
	end
	for _, signal in { plot.ChildAdded, plot.ChildRemoved, plot:GetAttributeChangedSignal("Owner"), plot:GetAttributeChangedSignal("Away") } :: { RBXScriptSignal } do
		table.insert(links, signal:Connect(changed))
	end
end

-- a festa de agora (a obra do próximo nível, o ScaffoldFX, e as conferências): "asked", "waiting", "playing", "later" (espera a pessoa entrar em casa) ou nil; e, tocando, o segundo dela
function BaseUp.Stage(): (string?, number?)
	local show = current or later
	return if show then show.stage else nil, if show and show.stage == "playing" then os.clock() - show.t0 else nil
end

function BaseUp.Start()
	PanelKit.OnBuy = BaseUp.Before
	player:GetAttributeChangedSignal("HomeIn"):Connect(arrived)
	local plots = if Config.Neighbors.On and not Config.Rivals.On then workspace:WaitForChild("Plots", 30) else nil -- (os ladrões rivais, se voltarem, cuidam da casa deles)
	for _, plot in if plots then plots:GetChildren() else {} do
		watch(plot)
	end
end

BaseUp.On = { Bought = BaseUp.Bought, FirstDelivery = BaseUp.Given }

return BaseUp
