--[[
	RoboModel (ModuleScript em StarterPlayer > StarterPlayerScripts): o corpo do DELEGADO ROBÔ na tela, junta por junta. É o modelo do Blender
	(Config.Robo.Look.Model) ou, enquanto ele não foi enviado, o de peças redondas do Shared/RoboBody, com as mesmas juntas. As poses são do
	Shared/RoboPose. Só desenha: quem manda é quem chama (RoboFight, RoboScene, RoboMini).
	  RoboModel.Build(parent, scale?, mini?) -> Body       mini = sem as peças que ficariam pequenas demais, e com a sirene apagada
	  RoboModel.Place(body, base, pose, extra, clock)      põe tudo no lugar, de uma vez. base = o chão entre os pés, a frente para -Z
	  RoboModel.Spot(body, joint, x, y, z) -> Vector3      um ponto do desenho, onde ele está agora
	  RoboModel.Mouth(body) / Pipe(body, n) -> Vector3     a boca do lançador de rosquinhas; e a do cano da vez (n = 1, 2, 3...: um cano de cada vez)
	  RoboModel.Loose(body, joint) -> Model?               a peça se solta: some do corpo e vem numa cópia
	  RoboModel.Donut(parent) -> Set / RoboModel.Move(set, at)   a rosquinha gigante
	  RoboModel.Piece(parent, index, wide?) -> Set         a peça do MINI DELEGADO (1 a 5), com o meio em 0
	  RoboModel.Shade(set)                                 ela vira só uma sombra: é a que falta
	  RoboModel.Rows(parent, pieces, scale) -> Set         um desenho solto do RoboBody (a base e o espantalho do salão)
	  RoboModel.Picture(parent, index, props, got) -> GuiObject  ela num quadro da tela; got = false: só a sombra dela
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local RoboBody = require(Shared:WaitForChild("RoboBody"))
local RoboPose = require(Shared:WaitForChild("RoboPose"))
local FX = require(script.Parent:WaitForChild("FX"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local RoboModel = {}

local L = Config.Robo.Look
local AWAY = CFrame.new(0, -600, 0)
local SMALL = 0.13 -- no mini: peça mais fina que isto não aparece

export type Piece = { Part: BasePart, Rel: CFrame, Joint: string, Tag: string?, Color: Color3 }
export type Body = {
	Home: Folder, Pieces: { Piece }, Parts: { BasePart }, Frames: { CFrame }, Joints: any, Made: boolean, Own: boolean, Scale: number, -- Own = o desenho próprio do mini
	Gone: { [string]: boolean }, At: { [string]: CFrame }, Lit: string, Light: PointLight?, Spots: { Pipes: { { number } }, Mouth: { number } },
}
export type Set = { Parts: { BasePart }, Rels: { CFrame }, Frames: { CFrame }, Home: Instance }

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

local function turned(r: { number }?): CFrame
	return if r then CFrame.Angles(math.rad(r[1]), math.rad(r[2]), math.rad(r[3])) else CFrame.identity
end

-- uma peça redonda do RoboBody
local function solid(parent: Instance, p: RoboBody.Piece, k: number): BasePart
	local size = Vector3.new(p.Size[1], p.Size[2], p.Size[3]) * k
	local part: BasePart
	if p.Shape == "Tube" then
		part = FX.Block(parent, size, p.Color, Enum.PartType.Cylinder)
	else
		part = FX.Block(parent, size, p.Color)
		if p.Shape == "Egg" then
			local mesh = Instance.new("SpecialMesh")
			mesh.MeshType = Enum.MeshType.Sphere
			mesh.Parent = part
		end
	end
	if p.Mat then
		part.Material = (Enum.Material :: any)[p.Mat]
	end
	part.Transparency = p.Clear or 0
	return part
end

local function relOf(p: RoboBody.Piece): CFrame
	return CFrame.new(p.At[1], p.At[2], p.At[3]) * turned(p.Rot)
end

---------------------------------------------------------------------
-- O corpo
---------------------------------------------------------------------

local BIG = { Tronco = true, Cabeca = true, Quadril = true, PeE = true, PeD = true, OmbroE = true, OmbroD = true, AntebracoE = true, AntebracoD = true, CoxaE = true, CoxaD = true }

local function painted(body: Body, text: any)
	local part = FX.Block(body.Home, Vector3.new(text.W, text.H, 0.05), { 255, 255, 255 })
	part.Name, part.Transparency = "Letra", 1
	local gui = UI.create("SurfaceGui", { Name = "Paint", Face = Enum.NormalId.Front, SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud, PixelsPerStud = 50, LightInfluence = 1, MaxDistance = L.Near, Parent = part })
	UI.label({
		Name = "Text", Size = UDim2.fromScale(1, 1), Text = if text.Key then Locale.T(text.Key) else text.Text, TextWrapped = true, Font = UI.TitleFont, TextColor3 = rgb(text.Color), StrokeThickness = 0, Parent = gui,
	})
	table.insert(body.Pieces, { Part = part, Rel = CFrame.new(text.At[1], text.At[2], text.At[3]) * turned(text.Rot), Joint = text.Joint, Tag = nil, Color = part.Color })
end

function RoboModel.Build(parent: Instance, scale: number?, mini: boolean?): Body
	local k = scale or 1
	local home = Instance.new("Folder")
	home.Name = "DelegadoRobo"
	local body: Body = { Home = home, Pieces = {}, Parts = {}, Frames = {}, Joints = RoboBody.Joints, Made = false, Own = false, Scale = k, Gone = {}, At = {}, Lit = "", Light = nil, Spots = RoboBody.Spots }
	local small = if mini then FX.Made(L.Mini) else nil -- o MINI DELEGADO tem desenho próprio, mais leve; sem ele, é o grande encolhido
	local made = small or FX.Made(L.Model)
	if made then
		body.Made, body.Own = true, small ~= nil
		if small then
			body.Joints = L.MiniJoints
			k *= Config.Robo.Height / L.Home.Drawn
			body.Scale = k
		elseif next(L.Joints) then
			body.Joints, body.Spots = L.Joints, L.Spots
		end
		made:ScaleTo(made:GetScale() * k)
		local origin = made:GetPivot()
		for _, part in made:GetDescendants() do
			if part:IsA("BasePart") then
				local joint = string.match(part.Name, "^[^_]+") or part.Name
				local rel = origin:ToObjectSpace(part.CFrame)
				local neon = part.Material == Enum.Material.Neon
				local tag = if neon and joint == "Sirene" then (if part.Color.R > part.Color.B then "Red" else "Blue") elseif neon and joint == "Bateria" then "Cell" else nil
				part.CastShadow = BIG[joint] == true
				table.insert(body.Pieces, { Part = part, Rel = CFrame.new(rel.Position / k) * rel.Rotation, Joint = if body.Joints[joint] then joint else "Tronco", Tag = tag, Color = part.Color })
			end
		end
		for _, piece in body.Pieces do
			piece.Part.Parent = home
		end
		made:Destroy()
	else
		for _, p in RoboBody.Pieces do
			local size = table.clone(p.Size)
			table.sort(size)
			if not (mini and (size[2] * k < SMALL or p.Tag == "Shoe")) then
				local part = solid(home, p, k)
				part.Name = p.Joint :: string
				part.CastShadow = BIG[p.Joint :: string] == true and size[1] > 1.4
				table.insert(body.Pieces, { Part = part, Rel = relOf(p), Joint = p.Joint :: string, Tag = p.Tag, Color = part.Color })
			end
		end
		if not mini then
			for _, text in RoboBody.Texts do
				painted(body, text)
			end
		end
	end
	local bulb: BasePart? = nil -- onde nasce a luz da sirene: a bola do meio dos blocos, ou uma das duas lâmpadas do Blender. O lamps troca a cor dela
	for i, piece in body.Pieces do
		body.Parts[i], body.Frames[i] = piece.Part, AWAY
		piece.Part.CFrame = AWAY
		if piece.Joint == "Sirene" and piece.Tag and (not bulb or piece.Tag == "White") then
			bulb = piece.Part
		end
	end
	if bulb and not mini then
		body.Light = UI.create("PointLight", { Range = L.Siren.Range, Brightness = 0, Shadows = false, Parent = bulb }) :: PointLight
	end
	home.Parent = parent
	return body
end

local GLOW = { Red = Color3.fromRGB(255, 70, 60), Blue = Color3.fromRGB(80, 140, 255) }

-- as luzes: a sirene alternando, a bateria piscando com a portinha aberta. Só mexe nas peças quando muda
local function lamps(body: Body, extra: RoboPose.Extra, clock: number)
	local side = if extra.Lit <= 0.4 then "off" elseif clock * 3.2 % 1 < 0.5 then "Red" else "Blue"
	local cell = extra.Door > 40 and clock * 5 % 1 < 0.6
	local now = side .. (if cell then "+" else "-") .. (if extra.Loose then "L" else "")
	if now == body.Lit then
		return
	end
	body.Lit = now
	for _, piece in body.Pieces do
		local tag = piece.Tag
		if tag == "Red" or tag == "Blue" or tag == "Cell" then
			local on = if tag == "Cell" then cell else side == tag
			piece.Part.Material = if on then Enum.Material.Neon else Enum.Material.SmoothPlastic
			piece.Part.Color = if on then piece.Color:Lerp(Color3.new(1, 1, 1), 0.12) else piece.Color:Lerp(Color3.new(0, 0, 0), if tag == "Cell" then 0.1 else 0.35)
		end
	end
	local light = body.Light
	if light then
		light.Brightness = if side == "off" or SceneKit.Low() then 0 else L.Siren.Bright
		light.Color = GLOW[side] or light.Color
	end
end

function RoboModel.Place(body: Body, base: CFrame, pose: RoboPose.Pose, extra: RoboPose.Extra, clock: number)
	local k = body.Scale
	local frames = RoboPose.Solve(pose, body.Joints)
	local door = body.Joints.Portinha
	if door then
		local pin = Vector3.new(door.At[1], door.At[2], door.At[3])
		frames.Portinha = frames.Portinha * CFrame.new(pin) * CFrame.Angles(0, math.rad(extra.Door) * (if pin.X > 0 then 1 else -1), 0) * CFrame.new(-pin)
	end
	body.At = frames
	for joint, cf in frames do
		frames[joint] = if k == 1 then base * cf else base * CFrame.new(cf.Position * k) * cf.Rotation
	end
	for i, piece in body.Pieces do
		if body.Gone[piece.Joint] or (piece.Tag == "Shoe" and not extra.Loose) then
			body.Frames[i] = AWAY
		else
			local rel = piece.Rel
			body.Frames[i] = frames[piece.Joint] * (if k == 1 then rel else CFrame.new(rel.Position * k) * rel.Rotation)
		end
	end
	Workspace:BulkMoveTo(body.Parts, body.Frames, Enum.BulkMoveMode.FireCFrameChanged)
	lamps(body, extra, clock)
end

function RoboModel.Spot(body: Body, joint: string, x: number, y: number, z: number): Vector3
	local cf = body.At[joint]
	return if cf then cf * (Vector3.new(x, y, z) * body.Scale) else Vector3.zero
end

function RoboModel.Mouth(body: Body): Vector3
	local at = body.Spots.Mouth
	return RoboModel.Spot(body, "Rosquinheira", at[1], at[2], at[3])
end

function RoboModel.Pipe(body: Body, n: number): Vector3
	local pipes = body.Spots.Pipes
	local at = pipes[(n - 1) % #pipes + 1]
	return RoboModel.Spot(body, "Tronco", at[1], at[2], at[3])
end

function RoboModel.Loose(body: Body, joint: string): Model?
	if body.Gone[joint] then
		return nil
	end
	body.Gone[joint] = true
	local model = Instance.new("Model")
	model.Name = "FxRobo"
	for i, piece in body.Pieces do
		if piece.Joint == joint then
			local copy = piece.Part:Clone()
			copy.CFrame = body.Frames[i]
			copy.Parent = model
		end
	end
	if #model:GetChildren() == 0 then
		return nil
	end
	model.WorldPivot = model:GetBoundingBox()
	return model
end

---------------------------------------------------------------------
-- As peças soltas
---------------------------------------------------------------------

local function newSet(parent: Instance, name: string): Set
	local home = Instance.new("Folder")
	home.Name = name
	home.Parent = parent
	return { Parts = {}, Rels = {}, Frames = {}, Home = home }
end

local function gather(set: Set, made: Model)
	local origin = made:GetPivot()
	for _, part in made:GetDescendants() do
		if part:IsA("BasePart") then
			table.insert(set.Parts, part)
			table.insert(set.Rels, origin:ToObjectSpace(part.CFrame))
		end
	end
	for _, part in set.Parts do
		part.CFrame, part.Parent = AWAY, set.Home
	end
	made:Destroy()
end

function RoboModel.Donut(parent: Instance): Set
	local set = newSet(parent, "Rosquinha")
	local made = FX.Made(L.Donut)
	if made then
		-- o meio dela em 0, qualquer que seja a origem do desenho
		made.WorldPivot = CFrame.new(made:GetBoundingBox().Position)
		gather(set, made)
		return set
	end
	for i, p in RoboBody.Donut do
		if i % 3 ~= 0 or parent:GetAttribute("Low") ~= true then
			local part = solid(set.Home, p, 1)
			part.CastShadow = i % 3 == 1
			part.CFrame = AWAY
			table.insert(set.Parts, part)
			table.insert(set.Rels, relOf(p))
		end
	end
	return set
end

function RoboModel.Move(set: Set, at: CFrame?)
	for i, rel in set.Rels do
		set.Frames[i] = if at then at * rel else AWAY
	end
	Workspace:BulkMoveTo(set.Parts, set.Frames, Enum.BulkMoveMode.FireCFrameChanged)
end

local SOURCE = { "Sirene", "", "Bigode", "Bateria", "PeE" } -- de que junta do corpo sai cada peça (o distintivo tem desenho próprio)

function RoboModel.Piece(parent: Instance, index: number, wide: number?): Set -- wide = o lado maior dela (studs; sem ele, 2)
	local set = newSet(parent, "Peca")
	local made = FX.Made("Peca" .. Config.Robo.Parts[index])
	if made then
		local size = made:GetExtentsSize()
		made:ScaleTo(made:GetScale() * (wide or 2) / math.max(size.X, size.Y, size.Z, 0.01))
		made.WorldPivot = CFrame.new(made:GetBoundingBox().Position)
		gather(set, made)
		return set
	end
	local list = {}
	if SOURCE[index] == "" then
		list = RoboBody.Badge
	else
		for _, p in RoboBody.Pieces do
			if p.Joint == SOURCE[index] then
				table.insert(list, p)
			end
		end
	end
	local low, high = Vector3.one * math.huge, Vector3.one * -math.huge
	for _, p in list do
		local at = Vector3.new(p.At[1], p.At[2], p.At[3])
		local half = Vector3.one * math.min(p.Size[1], p.Size[2], p.Size[3]) / 2
		low, high = low:Min(at - half), high:Max(at + half)
	end
	local span = high - low
	local k = (wide or 2) / math.max(span.X, span.Y, span.Z)
	local middle = (low + high) / 2
	for _, p in list do
		local part = solid(set.Home, p, k)
		local rel = relOf(p)
		part.CFrame = AWAY
		if p.Tag == "Red" or p.Tag == "Blue" or p.Tag == "Cell" then
			part.Material = Enum.Material.Neon
		end
		table.insert(set.Parts, part)
		table.insert(set.Rels, CFrame.new((rel.Position - middle) * k) * rel.Rotation)
	end
	return set
end

function RoboModel.Shade(set: Set)
	for _, part in set.Parts do
		part.Color, part.Material, part.CastShadow = Color3.fromRGB(34, 38, 62), Enum.Material.SmoothPlastic, false
		if part:IsA("MeshPart") then
			part.TextureID = ""
		end
	end
end

function RoboModel.Rows(parent: Instance, pieces: { RoboBody.Piece }, scale: number): Set
	local set = newSet(parent, "Base")
	for _, p in pieces do
		local part = solid(set.Home, p, scale)
		local rel = relOf(p)
		part.CastShadow = math.max(p.Size[1], p.Size[2], p.Size[3]) > 0.7
		part.CFrame = AWAY
		table.insert(set.Parts, part)
		table.insert(set.Rels, CFrame.new(rel.Position * scale) * rel.Rotation)
	end
	return set
end

local TILT = { CFrame.Angles(math.rad(12), math.rad(-24), 0), CFrame.Angles(0, math.rad(-18), 0), CFrame.Angles(math.rad(6), math.rad(-14), 0), CFrame.Angles(math.rad(12), math.rad(150), 0), CFrame.Angles(math.rad(18), math.rad(-36), 0) }

function RoboModel.Picture(parent: Instance, index: number, props: { [string]: any }, got: boolean): GuiObject
	props.Name, props.BackgroundTransparency, props.Parent = "Picture", 1, parent
	local icon = AssetIds["peca_" .. string.lower(Config.Robo.Parts[index])]
	if icon and icon ~= "" then
		props.Image, props.ScaleType, props.ImageColor3, props.ImageTransparency = icon, Enum.ScaleType.Fit, if got then Color3.new(1, 1, 1) else Color3.new(), if got then 0 else 0.55
		return UI.create("ImageLabel", props)
	end
	props.Ambient, props.LightColor, props.LightDirection = Color3.fromRGB(190, 188, 204), Color3.new(1, 1, 1), Vector3.new(0.5, -0.9, 1)
	props.ImageTransparency = if got then 0 else 0.55
	local view = UI.create("ViewportFrame", props) :: ViewportFrame
	local set = RoboModel.Piece(view, index)
	for i, part in set.Parts do
		part.CFrame = TILT[index] * set.Rels[i]
		if not got then
			part.Color, part.Material = Color3.new(), Enum.Material.Neon
		end
	end
	local lens = 24
	local camera = Instance.new("Camera")
	camera.FieldOfView = lens
	camera.CFrame = CFrame.lookAt(Vector3.new(0, 0, -1.5 / math.tan(math.rad(lens / 2))), Vector3.zero)
	camera.Parent = view
	view.CurrentCamera = camera
	return view
end

return RoboModel
