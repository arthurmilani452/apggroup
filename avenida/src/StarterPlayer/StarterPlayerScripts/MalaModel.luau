--[[
	MalaModel (ModuleScript em StarterPlayer > StarterPlayerScripts): os bonecos e as peças soltas da oficina do Zé Gazua (Config.Malas), só nesta tela.
	Um "boneco" (Rig) é o modelo do Blender (ReplicatedStorage.Models3D, com as peças <Rótulo>_<cor>) ou, sem ele, as peças simples do Shared/MalaLook (ou TunnelLook):
	quem anima não sabe a diferença, porque mexe pelo rótulo. As contas de onde vai cada rótulo são do Shared/MalaPose e do Shared/MalaActs.
	  MalaModel.New(nome, pasta, look?) -> Rig?          nil = ninguém sabe desenhar este nome; look = outra tabela de peças simples no lugar do MalaLook
	                                                     (o Shared/JailLook, da cadeia)
	  MalaModel.From(modelo, quadro, pasta) -> Rig       um modelo já montado por outro (a arma do WeaponBuilder): fica parado no ar, sem as juntas, medido a partir do `quadro`
	  MalaModel.Put(rig, onde, moves?, escala?)          moves = { [rótulo] = CFrame no quadro do boneco, ou false para sumir }; vale no Flush
	  MalaModel.Flush()                                  leva tudo ao lugar de uma vez (BulkMoveTo)
	  MalaModel.Weld(rig, parte, encaixe, escala)        solto do chão e colado naquela parte (a mala na mão)
	  MalaModel.Area(rig, rótulo?) -> (tamanho, meio)?   a caixa do rótulo (ou do boneco todo), no quadro dele
	  MalaModel.Gild(rig, sim)                           a bancada de quem tem os oito achados
	  MalaModel.Drop(rig)
	  MalaModel.Picture(parent, nome, props, vulto?)     a figurinha: o ícone (Shared/AssetIds, mala_rara, achado_pato_real) ou, sem ele, o modelo num quadro;
	                                                     vulto = quanto ele escurece o fundo (0 a 1): só a forma, sem os detalhes
	  MalaModel.Drawer(pasta, quadro) -> Drawer          as peças soltas, os feixes e as luzes de um quadro: Part, Shaft, Lamp, Done, Drop
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local MalaLook = require(Shared:WaitForChild("MalaLook"))
local TunnelLook = require(Shared:WaitForChild("TunnelLook"))
local FX = require(script.Parent:WaitForChild("FX"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local MalaModel = {}

local AWAY = CFrame.new(0, 4000, 0) -- onde espera o que não está em uso
local GOLD, RICH = Color3.fromHex("#FFC634"), 0.74 -- a cor e o quanto dela na bancada de ouro
local UNSEEN: { [string]: boolean } = { Acordada = true } -- o que não aparece na figurinha: a lua da mala do amanhã, nela, dorme

export type Rig = {
	Name: string, Model: Model, Made: boolean, Parts: { BasePart }, Labels: { string }, Rest: { CFrame }, Sizes: { Vector3 }, Colors: { Color3 }, Size: Vector3, Middle: Vector3, Scale: number,
}
export type Moves = { [string]: any }

local moved: { BasePart }, places: { CFrame } = {}, {}

local function hex(n: number): Color3
	return Color3.fromRGB(bit32.rshift(n, 16), bit32.band(bit32.rshift(n, 8), 255), bit32.band(n, 255))
end
MalaModel.Color = hex

-- uma peça só de enfeite; bola e cilindro do Roblox são sempre redondos: os esticados são um bloco com a malha dentro
local function piece(parent: Instance, shape: string, size: Vector3): Part
	local part = FX.Block(parent, size, { 255, 255, 255 }, if shape == "Ball" then Enum.PartType.Ball elseif shape == "Cylinder" then Enum.PartType.Cylinder else nil)
	if shape == "Egg" or shape == "Drum" then
		local mesh = Instance.new("SpecialMesh")
		mesh.MeshType = if shape == "Egg" then Enum.MeshType.Sphere else Enum.MeshType.Cylinder
		mesh.Parent = part
	end
	return part
end

local function shapeOf(shape: string, size: Vector3): string
	if shape == "Ball" then
		return if math.max(size.X, size.Y, size.Z) - math.min(size.X, size.Y, size.Z) < 0.01 then "Ball" else "Egg"
	elseif shape == "Cylinder" then
		return if math.abs(size.Y - size.Z) < 0.01 then "Cylinder" else "Drum"
	end
	return "Block"
end

-- a caixa das peças escolhidas, no quadro do boneco
local function area(rig: Rig, label: string?): (Vector3?, Vector3?)
	local low, high = Vector3.one * math.huge, Vector3.one * -math.huge
	for i, rest in rig.Rest do
		if not label or rig.Labels[i] == label then
			local half = rig.Sizes[i] / 2
			local x, y, z = rest.RightVector * half.X, rest.UpVector * half.Y, rest.LookVector * half.Z
			local reach = Vector3.new(math.abs(x.X) + math.abs(y.X) + math.abs(z.X), math.abs(x.Y) + math.abs(y.Y) + math.abs(z.Y), math.abs(x.Z) + math.abs(y.Z) + math.abs(z.Z))
			low, high = low:Min(rest.Position - reach), high:Max(rest.Position + reach)
		end
	end
	if low.X > high.X then
		return nil, nil
	end
	return high - low, (high + low) / 2
end
MalaModel.Area = area

local function blank(name: string): Rig
	return { Name = name, Model = nil :: any, Made = false, Parts = {}, Labels = {}, Rest = {}, Sizes = {}, Colors = {}, Size = Vector3.one, Middle = Vector3.zero, Scale = 1 }
end

local function add(rig: Rig, part: BasePart, label: string, rest: CFrame)
	table.insert(rig.Parts, part)
	table.insert(rig.Labels, label)
	table.insert(rig.Rest, rest)
	table.insert(rig.Sizes, part.Size)
	table.insert(rig.Colors, part.Color)
end

local function adopt(rig: Rig, made: Model, origin: CFrame)
	rig.Model, rig.Made = made, true
	for _, d in made:GetDescendants() do
		if d:IsA("BasePart") then
			add(rig, d, string.match(d.Name, "^[^_]+") or d.Name, origin:ToObjectSpace(d.CFrame))
		end
	end
end

local function ready(rig: Rig, parent: Instance): Rig
	rig.Model.Name = rig.Name
	local size, middle = area(rig)
	rig.Size, rig.Middle = size or Vector3.one, middle or Vector3.zero
	for _, part in rig.Parts do
		part.CFrame = AWAY
	end
	rig.Model.Parent = parent
	return rig
end

function MalaModel.From(model: Model, origin: CFrame, parent: Instance): Rig
	local rig = blank(model.Name)
	adopt(rig, model, origin)
	for _, d in model:GetDescendants() do
		if d:IsA("JointInstance") or d:IsA("WeldConstraint") then
			d:Destroy()
		end
	end
	for _, part in rig.Parts do
		part.Anchored, part.CanCollide, part.CanTouch, part.CanQuery = true, false, false, false
	end
	return ready(rig, parent)
end

function MalaModel.New(name: string, parent: Instance, source: any?): Rig?
	local rig = blank(name)
	local made = FX.Made(name)
	if made then
		adopt(rig, made, made:GetPivot())
	else
		local look = (source or MalaLook).Get(name)
		if not look then
			look = TunnelLook.Get(name) -- as peças da obra do Doutor Tatu
		end
		if not look then
			return nil
		end
		local model = Instance.new("Model")
		rig.Model = model
		for _, p in look do
			local size = Vector3.new(p.Size[1], p.Size[2], p.Size[3])
			local part = piece(model, shapeOf(p.Shape, size), size)
			part.Name, part.Color = p.Label, hex(p.Color)
			part.Material = if p.Material then (Enum.Material :: any)[p.Material] else Enum.Material.SmoothPlastic
			if p.Material == "Glass" then
				part.Material, part.Transparency = Enum.Material.SmoothPlastic, 0.35
			end
			add(rig, part, p.Label, CFrame.new(p.At[1], p.At[2], p.At[3]) * CFrame.Angles(math.rad(p.Turn[1]), math.rad(p.Turn[2]), math.rad(p.Turn[3])))
		end
	end
	return ready(rig, parent)
end

local function scaled(cf: CFrame, k: number): CFrame
	return if k == 1 then cf else CFrame.new(cf.Position * k) * cf.Rotation
end

local function fit(rig: Rig, k: number)
	if math.abs(rig.Scale - k) > 1e-3 then
		rig.Scale = k
		for i, part in rig.Parts do
			part.Size = rig.Sizes[i] * k
		end
	end
end

function MalaModel.Put(rig: Rig, at: CFrame, moves: Moves?, scale: number?)
	local k = scale or 1
	fit(rig, k)
	local spots: { [string]: any } = {}
	for i, part in rig.Parts do
		local label = rig.Labels[i]
		local spot = spots[label]
		if spot == nil then
			local move = if moves then moves[label] else nil
			spot = if move == false then false elseif move then at * scaled(move, k) else at
			spots[label] = spot
		end
		table.insert(moved, part)
		table.insert(places, if spot then spot * scaled(rig.Rest[i], k) else AWAY)
	end
end

function MalaModel.Flush()
	if #moved > 0 then
		workspace:BulkMoveTo(moved, places, Enum.BulkMoveMode.FireCFrameChanged)
		table.clear(moved)
		table.clear(places)
	end
end

function MalaModel.Weld(rig: Rig, to: BasePart, offset: CFrame, scale: number)
	fit(rig, scale)
	for i, part in rig.Parts do
		part.CFrame = to.CFrame * offset * scaled(rig.Rest[i], scale)
		part.Massless, part.Anchored = true, false
		local weld = Instance.new("WeldConstraint")
		weld.Part0, weld.Part1 = to, part
		weld.Parent = part
	end
end

function MalaModel.Gild(rig: Rig, on: boolean)
	for i, part in rig.Parts do
		local plain = part.Material == Enum.Material.Neon or part.Material == Enum.Material.Glass
		if not plain then
			part.Color = if on then rig.Colors[i]:Lerp(GOLD, RICH) else rig.Colors[i]
			part.Reflectance = if on then 0.16 else 0
		end
	end
end

function MalaModel.Drop(rig: Rig?)
	if rig then
		rig.Model:Destroy()
	end
end

function MalaModel.Picture(parent: Instance, name: string, props: { [string]: any }, shape: number?, source: any?, look: CFrame?): GuiObject -- look = para onde a câmera olha (peça comprida, de lado)
	props.Name, props.BackgroundTransparency, props.Parent = "Picture", 1, parent
	props.ImageTransparency = 1 - (shape or 1)
	local icon = AssetIds[string.lower((string.gsub(name, "(%l)(%u)", "%1_%2")))]
	if icon and icon ~= "" then
		props.Image, props.ScaleType, props.ImageColor3 = icon, Enum.ScaleType.Fit, if shape then Color3.new() else Color3.new(1, 1, 1)
		return UI.create("ImageLabel", props)
	end
	props.Ambient, props.LightColor, props.LightDirection = Color3.fromRGB(186, 184, 200), Color3.new(1, 1, 1), Vector3.new(0.5, -0.9, 1)
	local view = UI.create("ViewportFrame", props)
	local rig = MalaModel.New(name, view, source)
	if rig then
		for i, part in rig.Parts do
			part.CFrame = rig.Rest[i]
			if UNSEEN[rig.Labels[i]] then
				part.Transparency = 1
			end
			if shape then
				part.Color, part.Material, part.Reflectance = Color3.new(), Enum.Material.Neon, 0
			end
		end
		local lens = 24
		local far = rig.Size.Magnitude / 2 / math.sin(math.rad(lens / 2)) * 0.88
		local eye = rig.Middle + (if string.find(name, "^Mala") then Vector3.new(0.5, 0.42, -1.3) else Vector3.new(0.28, 0.24, -1.4)).Unit * far
		view.CurrentCamera = UI.create("Camera", { FieldOfView = lens, CFrame = if look then CFrame.new(rig.Middle) * look * CFrame.new(0, 0, far) else CFrame.lookAt(eye, rig.Middle), Parent = view })
	end
	return view
end

---------------------------------------------------------------------
-- As peças soltas de cada quadro
---------------------------------------------------------------------

type Loose = { part: BasePart, size: Vector3, color: number, material: string, alpha: number }
type Pool = { list: { Loose }, used: number, shown: number }
type Ray = { from: Attachment, to: Attachment, beams: { Beam } }
export type Drawer = {
	Part: (shape: string, at: CFrame, size: Vector3, color: number, material: string?, alpha: number?) -> (), -- `at` no quadro do Drawer
	Shaft: (from: Vector3, to: Vector3, w0: number, w1: number, color: number, a0: number, a1: number) -> (),
	Lamp: (at: Vector3, color: number, range: number, power: number) -> (),
	Move: (frame: CFrame) -> (), -- o quadro muda de lugar
	Done: () -> (), -- o que sobrou do quadro de antes some; depois dele, MalaModel.Flush
	Drop: () -> (),
}

function MalaModel.Drawer(parent: Instance, frame: CFrame, soft: boolean?): Drawer
	local host = FX.Block(parent, Vector3.one * 0.1, { 0, 0, 0 })
	host.Name, host.Transparency, host.CFrame = "MalaHost", 1, frame
	local base = frame
	local pools: { [string]: Pool } = {}
	local rays: { Ray }, raysUsed = {}, 0
	local lamps: { { spot: Attachment, light: PointLight } }, lampsUsed = {}, 0
	local draw = {} :: any

	function draw.Part(shape: string, at: CFrame, size: Vector3, color: number, material: string?, alpha: number?)
		local kind = shapeOf(shape, size)
		local pool = pools[kind]
		if not pool then
			pool = { list = {}, used = 0, shown = 0 }
			pools[kind] = pool
		end
		pool.used += 1
		local one = pool.list[pool.used]
		if not one then
			local part = piece(parent, kind, size)
			part.Name = "MalaBit"
			one = { part = part, size = size, color = -1, material = "SmoothPlastic", alpha = 0 }
			pool.list[pool.used] = one
		end
		local part, stuff, clear = one.part, material or "SmoothPlastic", alpha or 0
		if one.size ~= size then
			one.size, part.Size = size, size
		end
		if one.color ~= color then
			one.color, part.Color = color, hex(color)
		end
		if one.material ~= stuff then
			one.material, part.Material = stuff, (Enum.Material :: any)[stuff]
		end
		if one.alpha ~= clear then
			one.alpha, part.Transparency = clear, clear
		end
		table.insert(moved, part)
		table.insert(places, base * at)
	end

	-- um feixe: dois Beams de frente para a câmera, o largo mais fraco e o miolo, para a beirada não ficar dura
	function draw.Shaft(from: Vector3, to: Vector3, w0: number, w1: number, color: number, a0: number, a1: number)
		raysUsed += 1
		local ray = rays[raysUsed]
		if not ray then
			local a, b = Instance.new("Attachment"), Instance.new("Attachment")
			ray = { from = a, to = b, beams = {} }
			for i = 1, if soft == false then 1 else 2 do
				local beam = Instance.new("Beam")
				beam.Attachment0, beam.Attachment1, beam.Segments, beam.FaceCamera = a, b, 1, true
				beam.LightEmission, beam.LightInfluence = 1, 0
				beam.Parent = a
				ray.beams[i] = beam
			end
			a.Parent, b.Parent = host, host
			rays[raysUsed] = ray
		end
		ray.from.Position, ray.to.Position = from, to
		local tone, share = ColorSequence.new(hex(color)), if #ray.beams == 1 then 0.8 else 0.55
		local clear = NumberSequence.new(1 - (1 - a0) * share, 1 - (1 - a1) * share)
		for i, beam in ray.beams do
			local k = if i == 1 then 1 else 0.5
			beam.Width0, beam.Width1, beam.Color, beam.Transparency, beam.Enabled = w0 * k, w1 * k, tone, clear, true
		end
	end

	function draw.Lamp(at: Vector3, color: number, range: number, power: number)
		lampsUsed += 1
		local one = lamps[lampsUsed]
		if not one then
			local spot, light = Instance.new("Attachment"), Instance.new("PointLight")
			light.Shadows = false
			light.Parent, spot.Parent = spot, host
			one = { spot = spot, light = light }
			lamps[lampsUsed] = one
		end
		one.spot.Position = at
		one.light.Color, one.light.Range, one.light.Brightness, one.light.Enabled = hex(color), math.min(60, range), power, power > 0.01
	end

	function draw.Move(to: CFrame)
		base, host.CFrame = to, to
	end

	function draw.Done()
		for _, pool in pools do
			for i = pool.used + 1, pool.shown do
				table.insert(moved, pool.list[i].part)
				table.insert(places, AWAY)
			end
			pool.shown, pool.used = pool.used, 0
		end
		for i = raysUsed + 1, #rays do
			for _, beam in rays[i].beams do
				beam.Enabled = false
			end
		end
		for i = lampsUsed + 1, #lamps do
			lamps[i].light.Enabled = false
		end
		raysUsed, lampsUsed = 0, 0
	end

	function draw.Drop()
		for _, pool in pools do
			for _, one in pool.list do
				one.part:Destroy()
			end
		end
		host:Destroy()
	end

	return draw
end

return MalaModel
