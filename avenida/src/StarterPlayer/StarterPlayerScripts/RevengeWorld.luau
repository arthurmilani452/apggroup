--[[
	RevengeWorld (ModuleScript em StarterPlayer > StarterPlayerScripts): o que a VINGANÇA deixa no mundo, só nesta tela (Config.RevengeLook). Quem
	decide a hora é o RevengeFX; as contas são do Shared/RevengeRules.
	  RevengeWorld.Portrait(parent, id, props)   o retrato daquela pessoa num quadro: a cabeça e os ombros do boneco de verdade ou, com ele fora do
	                                             servidor, a foto do Roblox
	  RevengeWorld.Gates(vivos, agora)           os portões de perto: o cartaz de papel no de cada marcado (vivos = o RevengeRules.Live, só de quem quer
	                                             vingança) e o carimbo "DEVOLVIDO COM JUROS" (o atributo Juros do terreno), que todo mundo vê
	  RevengeWorld.Bags()                        os malotes de perto: o que acabou de virar vingança leva a batida do carimbo gigante
	  RevengeWorld.Slam(character, carimbo)      a batida, e o recado "COM JUROS!" que fica colado no malote até ele sair das costas
	  RevengeWorld.Clear()                       tira tudo dos portões
	Nada flutua nem brilha: o cartaz fica pregado na madeira e escurece com a rua. "Menos movimento" e gráficos leves: sem a batida, só o recado colado.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local Rules = require(Shared:WaitForChild("RevengeRules"))
local FX = require(script.Parent:WaitForChild("FX"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local RevengeWorld = {}

local L = Config.RevengeLook
local G, S, F = L.Gate, L.Slam, L.Face
local STAMPS = Config.Revenge.Stamps
local HAND = Enum.Font.PermanentMarker
local PPS = 120 -- px por stud nas folhas escritas
local T = Locale.T
local rgb = SceneKit.Color

type Thing = { Key: string, Folder: Folder }

local posters: { [Instance]: Thing }, seals: { [Instance]: Thing } = {}, {}
local bags: { [Player]: { Character: Model, Tier: any } } = {}

---------------------------------------------------------------------
-- O retrato
---------------------------------------------------------------------

function RevengeWorld.Portrait(parent: Instance, id: number, props: { [string]: any }): GuiObject
	props.Name, props.BackgroundTransparency, props.BorderSizePixel, props.Parent = "Portrait", 1, 0, parent
	local other = Players:GetPlayerByUserId(id)
	local character = other and other.Character
	if character and character:FindFirstChild("Head") then
		local view = UI.create("ViewportFrame", {
			Ambient = Color3.fromRGB(176, 166, 164), LightColor = Color3.fromRGB(255, 244, 224), LightDirection = Vector3.new(0.4, -0.7, 1), ImageColor3 = rgb(F.Tint),
		})
		for key, value in props do
			view[key] = value
		end
		local statue = SceneKit.Statue(character, UI.create("WorldModel", { Parent = view }))
		if statue then
			statue.Place(CFrame.identity, SceneKit.Rad(F.Pose))
			local head, size = statue.At.Head, statue.Size.Head
			if head then
				local top, low = head.Y + size.Y / 2 + F.Top * size.Y, head.Y - size.Y / 2 - F.Chest * size.Y
				local far = (top - low) / 2 / math.tan(math.rad(F.Lens / 2))
				local eye = Vector3.new(head.X, (top + low) / 2, head.Z - size.Z / 2 - far) -- a frente do boneco é o -Z
				view.CurrentCamera = UI.create("Camera", { FieldOfView = F.Lens, CFrame = CFrame.lookAt(eye, eye + Vector3.zAxis), Parent = view })
				return view
			end
		end
		view:Destroy()
	end
	props.Image, props.ScaleType, props.ImageColor3 = `rbxthumb://type=AvatarHeadShot&id={id}&w=150&h=150`, Enum.ScaleType.Crop, rgb(F.Tint)
	return UI.create("ImageLabel", props)
end

---------------------------------------------------------------------
-- As folhas escritas
---------------------------------------------------------------------

-- uma folha invisível na frente da peça, com a escrita: a luz da rua escurece ela junto (LightInfluence 1)
local function pane(parent: Instance, at: CFrame, w: number, h: number): SurfaceGui
	local part = FX.Block(parent, Vector3.new(w, h, 0.02), { 255, 255, 255 })
	part.Name, part.Transparency, part.CFrame = "Pane", 1, at
	return UI.create("SurfaceGui", {
		Name = "Paint", Face = Enum.NormalId.Front, SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud, PixelsPerStud = PPS, LightInfluence = 1, MaxDistance = G.Far, ClipsDescendants = true, Parent = part,
	})
end

local function write(parent: Instance, name: string, y: number, h: number, text: string, color: Color3, font: Enum.Font?, props: { [string]: any }?): TextLabel
	local all: { [string]: any } = {
		Name = name, Position = UDim2.fromScale(0.04, y), Size = UDim2.fromScale(0.92, h), BackgroundTransparency = 1, Font = font or UI.TitleFont, Text = text, TextColor3 = color, TextScaled = true, ZIndex = 3, Parent = parent,
	}
	for key, value in props or {} :: any do
		all[key] = value
	end
	return UI.create("TextLabel", all)
end

local function thing(name: string, key: string): Thing
	return { Key = key, Folder = UI.create("Folder", { Name = name, Parent = FX.Folder() }) }
end

local function drop(list: { [Instance]: Thing }, plot: Instance)
	if list[plot] then
		list[plot].Folder:Destroy()
		list[plot] = nil
	end
end

local function build(folder: Instance, name: string, at: CFrame): any
	local rig = MalaModel.New(name, folder)
	if rig then
		MalaModel.Put(rig, at)
		MalaModel.Flush()
	end
	return rig
end

local function paint(rig: any, label: string, tier: number)
	for i, part in if rig then rig.Parts else {} do
		if rig.Labels[i] == label then
			part.Color = rgb(STAMPS[tier].Color)
		end
	end
end

---------------------------------------------------------------------
-- Os portões
---------------------------------------------------------------------

-- a âncora do portão daquele terreno e o nível da cerca (0 = sem cerca; o portão é o Built.Gate do PlotBuilder)
local function gateOf(plot: Instance): (CFrame?, number)
	local anchors, made = plot:FindFirstChild("Anchors"), plot:FindFirstChild("Built")
	local anchor, gate = anchors and anchors:FindFirstChild("Gate"), made and made:FindFirstChild("Gate")
	return if anchor and anchor:IsA("Attachment") then anchor.WorldCFrame else nil, tonumber(gate and gate:GetAttribute("Level")) or 0
end

-- side: 1 = o lado do cartaz, -1 = o do carimbo. A frente da peça (-Z) vira para a rua
local function spot(gate: CFrame, level: number, side: number, lift: number, tilt: number): CFrame
	local where = G.Spots[math.clamp(level, 0, #G.Spots)]
	return gate * CFrame.new(where.X * side, where.Y + lift, where.Z) * CFrame.Angles(0, math.pi, math.rad(tilt))
end

-- sem cerca, uma estaca de madeira segura a peça
local function stake(folder: Instance, gate: CFrame, side: number)
	local where, post = G.Spots[0], G.Stake
	local pole = FX.Block(folder, Vector3.new(post[2], post[1], post[1]), L.Card.Wood[2], Enum.PartType.Cylinder)
	pole.Name, pole.CFrame = "Stake", gate * CFrame.new(where.X * side, post[2] / 2 - 0.3, where.Z - post[1] / 2) * CFrame.Angles(0, 0, math.pi / 2)
end

local function poster(plot: Instance, one: Rules.Live, gate: CFrame, level: number, close: boolean, key: string)
	local made = thing("RevengePoster", key)
	posters[plot] = made
	if level == 0 then
		stake(made.Folder, gate, 1)
	end
	local at = spot(gate, level, 1, 0, G.Tilt)
	build(made.Folder, "CartazProcurado", at)
	local card = L.Card
	local gui = pane(made.Folder, at * CFrame.new(0, 0, -G.Pane[3]), G.Pane[1], G.Pane[2])
	write(gui, "Title", 0.04, 0.13, T("REVENGE_WANTED"), rgb(card.Ink), nil, { Position = UDim2.fromScale(0.155, 0.04), Size = UDim2.fromScale(0.69, 0.13) }) -- (entre os dois pregos)
	local photo = UI.create("Frame", { Name = "Photo", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0.185), Size = UDim2.fromScale(0.56, 0.43), BackgroundColor3 = rgb(card.Photo[1]), BorderSizePixel = 0, Parent = gui }, {
		UI.border(rgb(card.Ink), 4),
	})
	if close then
		RevengeWorld.Portrait(photo, one.Id, { Size = UDim2.fromScale(1, 1) })
	end
	write(gui, "Who", 0.63, 0.1, one.Name, rgb(card.Ink), HAND)
	write(gui, "Pays", 0.735, 0.2, T("REVENGE_TAG", { n = math.floor(Config.Revenge.Share * 100 + 0.5) }), rgb(card.Pay))
end

local function seal(plot: Instance, tier: number, gate: CFrame, level: number, key: string)
	local made = thing("RevengeSeal", key)
	seals[plot] = made
	if level == 0 then
		stake(made.Folder, gate, -1)
	end
	local at = spot(gate, level, -1, G.SealY, G.SealTilt)
	paint(build(made.Folder, "MarcaCarimbo", at), "Tinta", tier)
	local gui = pane(made.Folder, at * CFrame.new(0, 0, -G.SealPane[3]), G.SealPane[1], G.SealPane[2])
	local ink = rgb(STAMPS[tier].Color):Lerp(rgb(L.Card.Ink), S.Dark) -- a cor do carimbo, escura o bastante para se ler no papel
	write(gui, "Text", 0.2, 0.6, T("REVENGE_SEAL"), ink, nil, { TextWrapped = true })
end

function RevengeWorld.Gates(live: { Rules.Live }, now: number)
	local plots = Workspace:FindFirstChild("Plots")
	local camera = Workspace.CurrentCamera
	if not (plots and camera) then
		return
	end
	local wanted: { [number]: Rules.Live } = {}
	for _, one in live do
		wanted[one.Plot] = one
	end
	for _, plot in plots:GetChildren() do
		local one = wanted[tonumber(plot:GetAttribute("Index")) or -1]
		local tier = Rules.Sealed(plot:GetAttribute("Juros"), now)
		if not (one or tier or posters[plot] or seals[plot]) then
			continue -- quase todo terreno, quase sempre
		end
		local gate, level = gateOf(plot)
		local far = if gate then (gate.Position - camera.CFrame.Position).Magnitude else math.huge
		if not gate or far > G.Far then
			one, tier = nil, nil
		end
		local close = far < G.Near
		local key = if one then `{one.Id}|{level}|{close}` else ""
		if not one or not posters[plot] or posters[plot].Key ~= key then
			drop(posters, plot)
			if one then
				poster(plot, one, gate :: CFrame, level, close, key)
			end
		end
		key = if tier then `{tier}|{level}` else ""
		if not tier or not seals[plot] or seals[plot].Key ~= key then
			drop(seals, plot)
			if tier then
				seal(plot, tier, gate :: CFrame, level, key)
			end
		end
	end
end

function RevengeWorld.Clear()
	for _, list in { posters, seals } do
		for plot in table.clone(list) do
			drop(list, plot)
		end
	end
end

---------------------------------------------------------------------
-- O carimbo no malote
---------------------------------------------------------------------

-- o lado de fora do malote: na barriga dele, com o -Z saindo das costas da pessoa, e a largura que se vê dali
local function outside(bag: Model, torso: BasePart): (CFrame, number)
	local cf, size = bag:GetBoundingBox()
	local function reach(axis: Vector3): number
		return math.abs(cf.XVector:Dot(axis)) * size.X + math.abs(cf.YVector:Dot(axis)) * size.Y + math.abs(cf.ZVector:Dot(axis)) * size.Z
	end
	local back, up = torso.CFrame.ZVector, torso.CFrame.YVector
	return CFrame.lookAlong(cf.Position + back * (reach(back) / 2) - up * S.Drop, back, up), reach(torso.CFrame.XVector)
end

-- o recado que fica: um cartão de papel colado no malote, que vai embora junto com ele
local function label(bag: Model, face: CFrame, wide: number, tier: number)
	local part = bag.PrimaryPart or bag:FindFirstChildWhichIsA("BasePart", true)
	if not part or bag:FindFirstChild("JurosCard") then
		return
	end
	local k = math.clamp(wide * S.Cover / S.Card[1], 0.5, 1.1)
	local card = FX.Block(bag, Vector3.new(S.Card[1] * k, S.Card[2] * k, 0.06), L.Card.Sheet[1])
	card.Name, card.CFrame = "JurosCard", face * CFrame.new(0, 0, -0.02) * CFrame.Angles(0, 0, math.rad(S.CardTilt))
	card.Massless, card.Anchored = true, false
	local weld = Instance.new("WeldConstraint")
	weld.Part0, weld.Part1, weld.Parent = part, card, card
	local ink = rgb(STAMPS[tier].Color):Lerp(rgb(L.Card.Ink), S.Dark)
	local gui = UI.create("SurfaceGui", { Name = "Paint", Face = Enum.NormalId.Front, SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud, PixelsPerStud = PPS, LightInfluence = 1, MaxDistance = S.Far, Parent = card })
	UI.create("Frame", { Name = "Rim", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -22, 1, -22), BackgroundTransparency = 1, Parent = gui }, { UI.corner(16), UI.border(rgb(STAMPS[tier].Color):Lerp(rgb(L.Card.Ink), 0.2), 11) })
	write(gui, "Text", 0.2, 0.6, T("REVENGE_BAG"), ink, nil, { Position = UDim2.fromScale(0.13, 0.2), Size = UDim2.fromScale(0.74, 0.6) })
end

function RevengeWorld.Slam(character: Model, tier: number)
	local bag = character:WaitForChild("MaloteBack", S.Wait)
	local torso = character:FindFirstChild("UpperTorso") or character:FindFirstChild("Torso")
	if not (bag and bag:IsA("Model") and torso and torso:IsA("BasePart") and STAMPS[tier]) then
		return
	end
	local rig = if SceneKit.Still() or SceneKit.Low() then nil else MalaModel.New("CarimboGigante", FX.Folder())
	paint(rig, "Base", tier)
	local t0, hit = os.clock(), false
	while bag.Parent == character do
		local t = if rig then os.clock() - t0 else S.In
		local face, wide = outside(bag, torso)
		if t >= S.In and not hit then
			hit = true
			FX.Play("Juros", face.Position, { Color = STAMPS[tier].Color })
			label(bag, face, wide, tier)
		end
		local gone = (t - S.In - S.Hold) / S.Out
		if not rig or gone >= 1 then
			break
		end
		-- a borracha encosta no malote e o cabo sai para trás: o -Z da folha vira o +Y do carimbo
		local away = if t < S.In then 1 - (t / S.In) ^ 2 elseif gone > 0 then gone ^ 2 else 0
		MalaModel.Put(rig, face * CFrame.Angles(-math.pi / 2, 0, 0) * CFrame.new(0, S.From * away, 0) * CFrame.Angles(S.Lift * away, 0, 0), nil, S.Size * (if gone > 0 then 1 - 0.75 * gone else 1))
		MalaModel.Flush()
		RunService.PreRender:Wait()
	end
	MalaModel.Drop(rig)
end

function RevengeWorld.Bags()
	local camera = Workspace.CurrentCamera
	for _, player in Players:GetPlayers() do
		local character = player.Character
		local tier = character and tonumber(character:GetAttribute("Juros"))
		local old = bags[player]
		if not (character and tier) then
			bags[player] = nil
		elseif not old or old.Character ~= character or old.Tier ~= tier then
			bags[player] = { Character = character, Tier = tier }
			local root = character:FindFirstChild("HumanoidRootPart")
			if camera and root and root:IsA("BasePart") and (root.Position - camera.CFrame.Position).Magnitude < S.Far then
				task.spawn(RevengeWorld.Slam, character, tier)
			end
		end
	end
end

Players.PlayerRemoving:Connect(function(player)
	bags[player] = nil
end)

return RevengeWorld
