--[[
	MalaBench (ModuleScript em StarterPlayer > StarterPlayerScripts): a oficina do Zé Gazua dentro da casa que está na tela (Config.Malas; o lugar é o
	HomeLayout.Malas): a bancada, o guaxinim trabalhando, as malas nos três lugares e os achados pendurados. Só desenho, nesta tela: as malas e os
	achados vêm do atributo Malas do terreno (MalaRules.Decode), que quem visita também vê; o tempo é o do servidor.
	  • a placa da frente tem um número só, para quem está perto: quanto falta para a mala que abre primeiro. O das outras está no painel (MalaPanel);
	  • ele cutuca uma mala por vez (MalaPose.Idle), acena para quem chega e mostra a que destrancou; com a casa sendo roubada, se esconde;
	  • menos movimento: parado numa pose, com as malas e a placa certas. Gráficos leves: metade dos quadros e sem as luzinhas;
	  • com os oito achados, a bancada fica dourada;
	  • a mala do amanhã (Config.Tomorrow) tem o vulto do achado na janela e o nome dele numa plaquinha na beirada do tampo; com a bancada cheia, ela
	    espera em cima da cabeça do Zé.
	  MalaBench.Start()
	  MalaBench.Now() -> Bench?                a bancada na tela
	  MalaBench.Cut(cena?)                     a cena de abrir assume a bancada: cena.Frame() devolve o State (MalaActs) de cada quadro; nil = acabou
	  MalaBench.Hung(rig, achado) -> (onde, escala)  como ele fica no gancho dele, no quadro da bancada
	  MalaBench.Reveal(achado)                 o achado chegou no gancho (a cena o traz voando): aparece com um pulo
]]

local ContentProvider = game:GetService("ContentProvider")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local HomeLayout = require(Shared:WaitForChild("HomeLayout"))
local Locale = require(Shared:WaitForChild("Locale"))
local MalaPose = require(Shared:WaitForChild("MalaPose"))
local ModelStore = require(Shared:WaitForChild("ModelStore"))
local MalaRules = require(Shared:WaitForChild("MalaRules"))
local HomeInside = require(script.Parent:WaitForChild("HomeInside"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local MalaBench = {}

local C = Config.Malas
local HOOK = 1.25 -- o maior lado de um achado no gancho
local RED, CREAM, OPEN, INK = Color3.fromHex("#D8362A"), Color3.fromHex("#FFF1D6"), Color3.fromHex("#8CF59A"), Color3.fromHex("#2B2233")
local LIGHT: { [string]: Color3 } = { -- a cor do número na placa escura: a da mala que ele conta, bem clara
	Comum = Color3.fromHex("#FFD9A8"), Rara = Color3.fromHex("#A9DBFF"), Epica = Color3.fromHex("#E3C4FF"), Lendaria = Color3.fromHex("#FFE27A"),
	Amanha = Color3.fromHex("#CBD4FF"),
}
local DARK = Color3.fromHex("#1B2145") -- o vulto do achado na janela acesa da mala do amanhã
local AWAY = CFrame.new(0, 4000, 0)
local NEAR = 17 -- até tantos studs da placa ela mostra o número (da porta da casa até ela são 10)
local BLEND = 0.3 -- s: o Zé vai da rotina para a cena, e volta, sem pular de uma pose para a outra
local FADE = 1 -- a tela só chama de pronta um segundo depois: o relógio dela pode estar um tico adiantado
local player = Players.LocalPlayer

-- slot 0 = na cabeça do Zé; find = o achado que a do amanhã promete, shade = o vulto dele e tag = a plaquinha com o nome
type Case = {
	slot: number, kind: string, ready: number, rig: MalaModel.Rig, find: string?,
	shade: { rig: MalaModel.Rig, at: Vector3, scale: number }?, tag: { rig: MalaModel.Rig, text: Instance? }?,
}
type Find = { rig: MalaModel.Rig, at: CFrame, scale: number, born: number }
export type Scene = { Slot: number, Hide: string?, Frame: () -> any } -- Hide = o achado que ainda vem voando
export type Bench = {
	Index: number, Plot: Instance, Frame: CFrame, Folder: Folder, -- Frame = o da bancada no mundo
	rig: MalaModel.Rig, ze: MalaModel.Rig, tools: { [string]: MalaModel.Rig }, cases: { [number]: Case }, finds: { [string]: Find }, board: TextLabel, near: boolean, draw: MalaModel.Drawer,
	first: MalaRules.Mala?, golden: boolean, raid: boolean, scene: Scene?, hide: string?, hop: { slot: number, from: number, at: number }?, links: { RBXScriptConnection }, step: RBXScriptConnection?,
	weight: number, came: number, left: number, second: number, skip: boolean,
	acting: boolean, pose: MalaPose.Pose?, lead: { Pose: MalaPose.Pose, At: number }?, -- a pose do Zé no último quadro, e a de onde ele sai ao entrar na cena ou voltar dela
}

local bench: Bench? = nil -- a que está na tela
local builtAt = 0 -- com quantas caixas de modelos ela foi montada (ModelStore.Stock)
local kept: Bench? = nil -- a última montada, fora do mundo: voltar para a mesma casa não monta de novo
local started = false

local function low(): boolean
	return player:GetAttribute("LowGfx") == true
end

local function now(): number
	return Workspace:GetServerTimeNow()
end

---------------------------------------------------------------------
-- Montar
---------------------------------------------------------------------

-- o que está escrito num pedaço da bancada (MalaPose.Sign, MalaPose.Board): { x, y, z do meio da face, largura, altura }, virado para quem chega
local function written(folder: Instance, frame: CFrame, name: string, spot: { number }, text: string, color: Color3, glow: number): TextLabel
	local part = Instance.new("Part")
	part.Name, part.Size, part.CFrame, part.Transparency = name, Vector3.new(spot[4] * 0.92, spot[5] * 0.84, 0.05), frame * CFrame.new(spot[1], spot[2], spot[3] - 0.04), 1
	part.Anchored, part.CanCollide, part.CanTouch, part.CanQuery, part.CastShadow = true, false, false, false, false
	part.Parent = folder
	local gui = Instance.new("SurfaceGui")
	gui.Face, gui.SizingMode, gui.PixelsPerStud, gui.LightInfluence = Enum.NormalId.Front, Enum.SurfaceGuiSizingMode.PixelsPerStud, 90, 1 - glow
	gui.Parent = part
	return UI.create("TextLabel", { Name = "Text", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Font = UI.TitleFont, Text = text, TextColor3 = color, TextScaled = true, Skin = false, Parent = gui })
end

local function build(index: number): Bench?
	local hall = HomeInside.Frame(index)
	local plots = Workspace:FindFirstChild("Plots")
	local plot = plots and plots:FindFirstChild("Plot" .. index)
	if not (hall and plot) then
		return nil
	end
	local L = HomeLayout.Malas
	local frame = hall * CFrame.new(L.X, 0, L.Z) * CFrame.Angles(0, math.rad(L.Yaw), 0)
	local folder = Instance.new("Folder")
	folder.Name = "AvenidaMalas"
	local base, ze = MalaModel.New("MalaBancada", folder), MalaModel.New("ZeGazua", folder)
	if not (base and ze) then
		folder:Destroy()
		return nil
	end
	local fresh: Bench = {
		Index = index, Plot = plot, Frame = frame, Folder = folder, rig = base, ze = ze, tools = {}, cases = {}, finds = {}, near = false, draw = MalaModel.Drawer(folder, frame, false),
		board = written(folder, frame, "MalaPlaca", MalaPose.Board, "", CREAM, 0.9),
		first = nil, golden = false, raid = false, scene = nil, hide = nil, hop = nil, links = {}, step = nil, weight = 0, came = 0, left = -100, second = -1, skip = false, acting = false, pose = nil, lead = nil,
	}
	MalaModel.Put(base, frame)
	for _, part in base.Parts do -- a bancada faz sombra no chão; o resto é miúdo
		part.CastShadow = part.Size.Magnitude > 3
	end
	written(folder, frame, "MalaLetreiro", MalaPose.Sign, Locale.T("MALA_SIGN_NAME"), RED, 0.6)
	task.spawn(function() -- as malhas já vão chegando antes de a porta abrir
		pcall(ContentProvider.PreloadAsync, ContentProvider, { folder })
	end)
	return fresh
end

local function scrap(old: Bench?)
	if old then
		old.draw.Drop()
		old.Folder:Destroy()
	end
end

---------------------------------------------------------------------
-- O que está na bancada agora
---------------------------------------------------------------------

function MalaBench.Hung(rig: MalaModel.Rig, id: string): (CFrame, number)
	local k = math.min(1, HOOK / math.max(rig.Size.X, rig.Size.Y, rig.Size.Z))
	return MalaPose.Hook(MalaRules.Hook[id]) * CFrame.new(0, 0, -rig.Size.Z * k / 2 - 0.05) * CFrame.new(-rig.Middle * k), k
end

local function hang(target: Bench, id: string)
	local rig = MalaModel.New("Achado" .. id, target.Folder)
	if rig then
		local at, k = MalaBench.Hung(rig, id)
		target.finds[id] = { rig = rig, at = at, scale = k, born = -100 }
		MalaModel.Put(rig, target.Frame * at, nil, k)
	end
end

local function drop(target: Bench, case: Case)
	MalaModel.Drop(case.rig)
	if case.shade then
		MalaModel.Drop(case.shade.rig)
	end
	if case.tag then
		MalaModel.Drop(case.tag.rig)
		if case.tag.text then
			case.tag.text:Destroy()
		end
	end
	target.cases[case.slot] = nil
end

-- a mala daquele lugar; a do amanhã vem com o vulto na janela e a plaquinha na beirada do tampo
local function place(target: Bench, slot: number, want: MalaRules.Mala)
	local rig = MalaModel.New("Mala" .. want.Kind, target.Folder)
	if not rig then
		return
	end
	local case: Case = { slot = slot, kind = want.Kind, ready = want.Ready, rig = rig, find = want.Find, shade = nil, tag = nil }
	target.cases[slot] = case
	local shade = if want.Find then MalaModel.New("Achado" .. want.Find, target.Folder) else nil
	if shade then
		for _, part in shade.Parts do
			part.Color, part.Material, part.Reflectance, part.CastShadow = DARK, Enum.Material.SmoothPlastic, 0, false
		end
		local at, scale = MalaPose.Shade(shade.Size, shade.Middle)
		case.shade = { rig = shade, at = at.Position, scale = scale }
	end
	local tag = if want.Find and slot > 0 then MalaModel.New("MalaEtiqueta", target.Folder) else nil
	if tag then
		local T, x = MalaPose.Tag, MalaPose.Slots[slot]
		MalaModel.Put(tag, target.Frame * CFrame.new(x, T[1], T[2]))
		local text = written(target.Folder, target.Frame, "MalaNome", { x, T[1], T[2] - 0.03, T[3], T[4] }, Locale.T("ACHADO_" .. (want.Find :: string)), INK, 0.7)
		case.tag = { rig = tag, text = (text.Parent :: Instance).Parent }
	end
end

local function refresh(target: Bench)
	if target.scene then
		return -- a cena está com a bancada: arruma no fim dela
	end
	local state = MalaRules.Decode(target.Plot:GetAttribute("Malas"))
	target.raid = target.Plot:GetAttribute("Owner") ~= player.UserId
	target.first = MalaRules.Next(state)
	target.second = -1
	for slot = 0, C.Slots do
		local want, have = MalaRules.At(state, slot), target.cases[slot]
		if have and (not want or want.Kind ~= have.kind or want.Find ~= have.find) then
			drop(target, have)
			have = nil
		end
		if want and have then
			have.ready = want.Ready
		elseif want then
			place(target, slot, want)
		end
	end
	for id, find in target.finds do
		if not state.Found[id] then
			MalaModel.Drop(find.rig)
			target.finds[id] = nil
		end
	end
	for id in state.Found do
		if not target.finds[id] and id ~= target.hide then
			hang(target, id)
		end
	end
	local golden = MalaRules.Golden(state.Found) and target.hide == nil
	if golden ~= target.golden then
		target.golden = golden
		MalaModel.Gild(target.rig, golden)
	end
end

---------------------------------------------------------------------
-- Um quadro
---------------------------------------------------------------------

-- a mala e o vulto na janela dela, que some quando a tranca sai
local function carry(case: Case, at: CFrame, moves: MalaModel.Moves?, k: number?)
	local scale = k or 1
	MalaModel.Put(case.rig, at, moves, scale)
	local shade = case.shade
	if shade then
		local gone = moves ~= nil and moves.Cadeado1 ~= nil
		MalaModel.Put(shade.rig, if gone then AWAY else at * CFrame.new(shade.at * scale), nil, shade.scale * scale)
	end
end

-- a placa: de longe, o que ele faz; de perto, o número da mala que abre primeiro; durante a cena, nada
local function board(target: Bench, time: number)
	local first = target.first
	local text, color = Locale.T("MALA_SIGN_JOB"), CREAM
	if target.scene then
		text = ""
	elseif first and target.near then
		local open = first.Ready + FADE <= time
		text, color = if open then Locale.T("MALA_DONE") else MalaRules.Clock(first.Ready - time), if open then OPEN else LIGHT[first.Kind]
	end
	local label = target.board
	if label.Text ~= text or label.TextColor3 ~= color then
		label.Text, label.TextColor3 = text, color
	end
end

-- onde a pessoa está, no quadro da bancada
local function whereabouts(target: Bench): Vector3?
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then target.Frame:PointToObjectSpace(root.Position) else nil
end

-- quem está olhando, e há quanto tempo chegou
local function eyes(target: Bench, at: Vector3?, time: number, dt: number): MalaPose.Look?
	if not at then
		return nil
	end
	local close = at.Z < 0.5 and at.Z > -12 and math.abs(at.X) < 9
	if close and target.weight <= 0 and time - target.left > 6 then
		target.came = time
	end
	if close then
		target.left = time
	end
	target.weight = math.clamp(target.weight + (if close then 2.6 else -1.8) * dt, 0, 1)
	return { X = at.X, Z = at.Z, W = target.weight, Since = time - target.came }
end

local function step(target: Bench, dt: number)
	local scene = target.scene
	local s = if scene then scene.Frame() else nil
	local still = UI.lessMotion()
	if not s and low() then -- metade dos quadros
		target.skip = not target.skip
		if target.skip then
			return
		end
	end
	local time, me = now(), whereabouts(target)
	local near = me ~= nil and Vector3.new(me.X, 0, me.Z).Magnitude < NEAR
	if math.floor(time) ~= target.second or near ~= target.near then
		target.second, target.near = math.floor(time), near
		board(target, time)
	end
	local frame = target.Frame
	local waiting, ready = {}, {}
	for slot = 1, C.Slots do
		local case = target.cases[slot]
		if case then
			table.insert(if case.ready + FADE <= time then ready else waiting, slot)
		end
	end

	-- o Zé: o da cena, o escondido ou o da rotina
	local pose, tool
	if s and s.Ze then
		pose, tool = s.Ze, s.Tool
	elseif target.raid then
		pose = MalaPose.Hide(if still then 0 else time)
	else
		local clock = if still then (if #ready > 0 then 2 else 1) * MalaPose.Cycle + 3 else time
		pose, tool = MalaPose.Idle(clock, waiting, ready, if still then nil else eyes(target, me, time, dt))
	end
	local acting = s ~= nil and s.Ze ~= nil
	if acting ~= target.acting then
		target.acting, target.lead = acting, if target.pose and not still then { Pose = target.pose, At = os.clock() } else nil
	end
	local lead = target.lead
	if lead then
		local u = (os.clock() - lead.At) / BLEND
		if u < 1 then
			pose = MalaPose.Mix(lead.Pose, pose, MalaPose.Smooth(u))
		else
			target.lead = nil
		end
	end
	target.pose = pose
	local ze = MalaPose.Frames(pose, tool)
	MalaModel.Put(target.ze, frame * ze.At, ze.Moves)
	for name, rig in target.tools do
		if name ~= tool then
			MalaModel.Put(rig, AWAY)
		end
	end
	if tool and ze.Tool then
		local rig = target.tools[tool] or MalaModel.New(tool, target.Folder)
		if rig then
			target.tools[tool] = rig
			MalaModel.Put(rig, frame * ze.Tool)
		end
	end
	for _, e in ze.Extra do
		target.draw.Part(e.Shape, e.At, e.Size, e.Color, e.Material, e.Alpha)
	end

	-- as malas: paradas, pulando de prontas, ou como a cena manda
	for slot, case in target.cases do
		local open = case.ready + FADE <= time
		if slot == 0 then -- na cabeça dele, até vagar um lugar
			carry(case, frame * ze.At * MalaPose.Crown(ze.Moves), MalaPose.Still(case.kind, open), MalaPose.Held[4])
			continue
		end
		local at, moves: MalaModel.Moves? = MalaPose.Slot(slot), MalaPose.Still(case.kind, open)
		if s and scene and slot == scene.Slot then
			at, moves = (if s.Ze then MalaPose.Slot(2) else at) * s.Case, s.Moves
		elseif s and s.Other and slot == 2 then
			at *= s.Other
		elseif target.hop and target.hop.slot == slot then -- a que trocou de lugar na cena volta para o dela
			local u = MalaPose.Ramp(time, target.hop.at, target.hop.at + 0.35)
			at = CFrame.new(target.hop.from * (1 - MalaPose.Smooth(u)), 0.6 * MalaPose.Hump(u, 0, 1), 0) * at
			if u >= 1 then
				target.hop = nil
			end
		elseif open and not s and not still then
			at *= MalaPose.Rattle(time, slot)
		end
		carry(case, frame * at, moves)
		if open and not s and not low() then
			local shine = MalaRules.Rank[case.kind]
			target.draw.Lamp(Vector3.new(MalaPose.Slots[slot], MalaPose.Top + 1.2, -0.4), ({ 0xFFE9A8, 0x6FD2FF, 0xE06BFF, 0xFFE27A, 0xFFE08A })[shine], 6, 0.5 + 0.15 * math.min(shine, 4))
		end
	end
	for _, find in target.finds do -- o achado que acabou de chegar pula no gancho
		local u = time - find.born
		if u < 0.6 then
			MalaModel.Put(find.rig, frame * find.at, nil, find.scale * (1 + 0.35 * math.sin(math.min(1, u / 0.5) * math.pi * 2.5) * (1 - u / 0.6)))
		elseif find.rig.Scale ~= find.scale then
			MalaModel.Put(find.rig, frame * find.at, nil, find.scale)
		end
	end
	target.draw.Done()
	MalaModel.Flush()
end

---------------------------------------------------------------------
-- Entrar e sair
---------------------------------------------------------------------

local function close()
	local old = bench
	bench = nil
	if old then
		for _, link in old.links do
			link:Disconnect()
		end
		table.clear(old.links)
		if old.step then
			old.step:Disconnect()
			old.step = nil
		end
		old.scene, old.hide, old.hop = nil, nil, nil
		old.Folder.Parent = nil
	end
end

local function open(index: number)
	close()
	local plots = Workspace:FindFirstChild("Plots")
	local stock = ModelStore.Stock() -- (chegaram mais modelos: a bancada simples dá lugar à de verdade)
	if not (kept and kept.Index == index and kept.Plot == (plots and plots:FindFirstChild("Plot" .. index)) and builtAt == stock) then
		scrap(kept)
		kept, builtAt = build(index), stock
	end
	local target = kept
	if not target then
		return
	end
	bench = target
	target.weight, target.left, target.acting, target.pose, target.lead = 0, -100, false, nil, nil
	refresh(target)
	target.Folder.Parent = Workspace
	for _, name in { "Malas", "Owner" } do
		table.insert(target.links, target.Plot:GetAttributeChangedSignal(name):Connect(function()
			refresh(target)
		end))
	end
	local warned = false
	target.step = RunService.PreRender:Connect(function(dt)
		local ok, err = pcall(step, target, dt)
		if not ok and not warned then
			warned = true
			warn("[MalaBench]", err)
		end
	end)
end

function MalaBench.Now(): Bench?
	return bench
end

function MalaBench.Cut(scene: Scene?)
	local target = bench
	if not target then
		return
	end
	local old = target.scene
	target.scene = scene
	if scene then
		target.hide = scene.Hide
		board(target, now())
	elseif old then
		if old.Slot ~= 2 and target.cases[2] and not UI.lessMotion() then
			target.hop = { slot = 2, from = MalaPose.Slots[old.Slot], at = now() }
		end
		refresh(target)
	end
end

function MalaBench.Reveal(id: string)
	local target = bench
	if target and target.hide == id then
		target.hide = nil
		refresh(target)
		local find = target.finds[id]
		if find then
			find.born = if UI.lessMotion() then -100 else now()
		end
	end
end

function MalaBench.Start()
	if started or not Config.Home.On then
		return
	end
	started = true
	local function show(index: number, on: boolean)
		local ok, err = pcall(function()
			if on then
				open(index)
			elseif bench and bench.Index == index then
				close()
			end
		end)
		if not ok then
			warn("[MalaBench]", err)
		end
	end
	HomeInside.Changed:Connect(show)
	local at = HomeInside.Now()
	if at then
		show(at, true)
	end
end

return MalaBench
