--[[
	GangFX (ModuleScript em StarterPlayer > StarterPlayerScripts): as duas cenas da quadrilha, só na tela de quem é do bando. As contas de cada
	instante são do Shared/GangActs; aqui é o desenho, por cima da tela: a câmera não muda, nada fica preso e dá para continuar andando.
	  • entrou alguém (GangJoined): um quadrinho de gibi com os bonecos do bando que estão no servidor batendo as mãos no alto (2 s)
	  • baú aberto (GangChest): o baú pula, a tampa estoura, voam moedas e o emblema aparece na luz, com o quanto a pessoa ganhou (2,6 s). Depois dela,
	    o aviso com o próximo baú
	Cada cena espera a vez (ScreenTurn): nada por cima de um roubo, de uma fuga ou de um painel. Se um deles começa no meio, ela sai da frente e, se
	ainda não tinha contado o que era, volta depois. Passou de Config.Gang.Fx.Wait segundos esperando, vira só um aviso, com o quanto. "Menos
	movimento": a foto parada. Gráficos baixos: menos bonecos e menos moedas.
	  GangFX.Start({ Host = a coluna dos avisos })
	  GangFX.On(kind, data)                              os dois eventos do servidor (Game/Gangs)
	  GangFX.Five(parent, models, look, words) -> Shot?  o quadrinho, montado; GangFX.Chest(parent, look, data) -> Shot: o baú
	  Shot = { Length, Paint(t), Beats = { { t, o que acontece } } }: quem toca é o Play
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local GangActs = require(Shared:WaitForChild("GangActs"))
local GangRules = require(Shared:WaitForChild("GangRules"))
local Locale = require(Shared:WaitForChild("Locale"))
local FX = require(script.Parent:WaitForChild("FX"))
local GangBadge = require(script.Parent:WaitForChild("GangBadge"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local GangFX = {}

local F = Config.Gang.Fx
local C = UI.Colors
local MID = Vector2.new(0.5, 0.5)
local WHITE, CREAM, SUN = Color3.new(1, 1, 1), Color3.fromHex("#FFF3B0"), Color3.fromHex("#FFD93B")
local NAME = "SceneGang"
local TOLD = 0.72 -- desta parte da cena em diante tudo já foi dito (o dinheiro do baú acaba de contar): cortada aí, ela não repete
local player = Players.LocalPlayer

export type Shot = { Length: number, Paint: (number) -> (), Beats: { { any } } }
type Scene = { Until: number, Build: (ScreenGui) -> Shot?, Say: () -> (), After: (() -> ())? }

local host: Instance? = nil
local line: { Scene } = {} -- as cenas na fila
local working = false

local function hex(n: number): Color3
	return Color3.fromRGB(bit32.rshift(n, 16), bit32.band(bit32.rshift(n, 8), 255), bit32.band(n, 255))
end

-- um quadro 3D de fundo transparente por cima da tela
local function view(parent: Instance, name: string, camera: Camera, z: number, world: WorldModel?): WorldModel
	local frame = UI.create("ViewportFrame", {
		Name = name, Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, CurrentCamera = camera, Ambient = Color3.fromRGB(176, 166, 178), LightColor = Color3.fromRGB(255, 248, 230), LightDirection = Vector3.new(0.4, -1, 0.75), ZIndex = z, Parent = parent,
	})
	local inside = world or Instance.new("WorldModel")
	inside.Parent = frame
	return inside
end

-- a camada que cresce e encolhe dentro do que já acompanha o tamanho da tela
local function springy(parent: Instance, props: { [string]: any }): (Frame, UIScale)
	props.BackgroundTransparency = props.BackgroundTransparency or 1
	props.Parent = parent
	local frame = UI.create("Frame", props)
	return frame, UI.create("UIScale", { Name = "Spring", Parent = frame })
end

---------------------------------------------------------------------
-- Entrou alguém: o toque no alto
---------------------------------------------------------------------

-- as medidas do boneco que a conta dos braços pede, com ele em pé no zero; nil = falta alguma junta
function GangFX.Measure(statue: SceneKit.Statue): GangActs.Body?
	statue.Place(CFrame.identity)
	local function spot(name: string): Vector3?
		for _, d in statue.Model:GetDescendants() do
			if d.Name == name then
				if d:IsA("Motor6D") and d.Part0 and statue.At[d.Part0.Name] then
					return (statue.At[d.Part0.Name] * d.C0).Position
				elseif d:IsA("AnimationConstraint") then
					local a = (d :: any).Attachment0
					local at = a and a.Parent and statue.At[a.Parent.Name]
					if at then
						return (at * a.CFrame).Position
					end
				end
			end
		end
		return nil
	end
	local scale = statue.Root.Size.Y / 2
	if statue.R6 then
		local joint, hand = spot("Right Shoulder"), statue.At["Right Arm"]
		if not joint or not hand then
			return nil
		end
		local palm = hand * Vector3.new(0, -statue.Size["Right Arm"].Y * 0.42, 0)
		return { Side = math.abs(joint.X), Rise = joint.Y, Out = math.abs(palm.X - joint.X), Upper = math.max(0.2, joint.Y - palm.Y), Lower = 0, Leg = 0, Tall = statue.Tall, Scale = scale }
	end
	local joint, elbow, hand, hip, ankle = spot("RightShoulder"), spot("RightElbow"), statue.At.RightHand, spot("RightHip"), spot("RightAnkle")
	if not (joint and elbow and hand) then
		return nil
	end
	return {
		Side = math.abs(joint.X), Rise = joint.Y, Out = math.abs(hand.X - joint.X), Upper = math.max(0.1, joint.Y - elbow.Y), Lower = math.max(0.1, elbow.Y - hand.Y),
		Leg = if hip and ankle then math.max(0, hip.Y - ankle.Y) else 0, Tall = statue.Tall, Scale = scale,
	}
end

local RAYS = 9 -- os risquinhos do estalo em cada encontro

function GangFX.Five(parent: Instance, models: { Model }, look: any, words: string): Shot?
	local world = Instance.new("WorldModel")
	local statues: { SceneKit.Statue }, bodies: { GangActs.Body } = {}, {}
	for _, model in models do
		if #statues < (if SceneKit.Low() then F.LowBodies else F.Bodies) then
			local statue = SceneKit.Statue(model, world)
			local body = statue and GangFX.Measure(statue)
			if statue and body then
				table.insert(statues, statue)
				table.insert(bodies, body)
			elseif statue then
				statue.Model:Destroy()
			end
		end
	end
	if #statues == 0 then
		world:Destroy()
		return nil
	end
	local still, color = SceneKit.Still(), GangBadge.Color(look)
	local w, h, pad = F.Card.W[#statues], F.Card.H, 12
	local root = UI.create("Frame", { Name = "GangFive", AnchorPoint = MID, Position = UDim2.fromScale(0.5, 0.4), Size = UDim2.fromOffset(w, h), BackgroundTransparency = 1, Parent = parent })
	UI.autoScale(root)
	-- o papel do gibi, meio torto, com a cor do bando e os raios atrás dos bonecos
	local card, size = springy(root, { Name = "Card", AnchorPoint = MID, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1, 1), Rotation = -1.5 })
	Toy.Shadow(card, 0.5, 12)
	UI.create("Frame", { Name = "Paper", Size = UDim2.fromScale(1, 1), BackgroundColor3 = WHITE, Skin = false, ZIndex = 1, Parent = card }, { UI.corner(20), UI.border(C.Ink, 5) })
	local at, full = UDim2.fromOffset(pad, pad), UDim2.new(1, -2 * pad, 1, -2 * pad)
	PanelKit.Plate(card, "Back", color:Lerp(WHITE, 0.12), { Position = at, Size = full, Skin = false, ZIndex = 2 })
	local stage = UI.create("Frame", { Name = "Stage", Position = at, Size = full, BackgroundTransparency = 1, ZIndex = 3, Parent = card })
	local camera = UI.create("Camera", { Parent = stage })
	view(stage, "Scene", camera, 3, world)
	local aspect = (w - 2 * pad) / (h - 2 * pad)
	-- o estalo: risquinhos brancos saindo de cada encontro de mãos
	local sparks: { { Frame } } = {}
	for i = 1, #statues - 1 do
		sparks[i] = {}
		for k = 1, RAYS do
			sparks[i][k] = UI.create("Frame", { Name = "Spark", AnchorPoint = MID, Rotation = k * 360 / RAYS + 90, BackgroundColor3 = CREAM, Skin = false, Visible = false, ZIndex = 5, Parent = stage }, { UI.corner(99), UI.border(C.Ink, 2) })
		end
	end
	-- TOCA AQUI!, estourando no canto
	local shout, loud = springy(card, { Name = "Shout", AnchorPoint = MID, Position = UDim2.new(0, 52, 0, 8), Size = UDim2.fromOffset(244, 134), Rotation = -9, ZIndex = 7 })
	if AssetIds.kit_estouro then
		UI.create("ImageLabel", { Name = "Burst", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Image = AssetIds.kit_estouro, ScaleType = Enum.ScaleType.Fit, ZIndex = 7, Parent = shout })
	end
	UI.label({ Name = "Text", AnchorPoint = MID, Position = UDim2.fromScale(0.5, 0.49), Size = UDim2.fromScale(0.68, 0.34), Text = Locale.T("GANG_FIVE"), Font = UI.TitleFont, StrokeThickness = 5, ZIndex = 8, Parent = shout })
	-- a tarja amarela da narração, com o emblema na ponta
	local strip = UI.create("Frame", { Name = "Strip", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 14, 1, -6), Size = UDim2.fromOffset(math.min(w - 40, 470), 60), Rotation = 2.5, BackgroundColor3 = SUN, Skin = false, ZIndex = 7, Parent = card }, { UI.corner(14), UI.border(C.Ink, 4) })
	UI.label({ Name = "Text", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, 58, 0.5, 0), Size = UDim2.new(1, -76, 0, 36), Text = words, Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 8, Parent = strip })
	GangBadge.Draw(strip, look, { AnchorPoint = MID, Position = UDim2.new(0, 12, 0.5, 0), Size = UDim2.fromOffset(88, 88), Rotation = -8, ZIndex = 9 })

	return {
		Length = if still then F.Still else GangActs.Length.Five,
		Beats = {
			{ 0, function()
				FX.Sound("UiTab", nil, 0.6)
			end },
			{ if still then 0 else GangActs.Meet, function()
				FX.Sound("Hit_Chinelo", nil, 0.45, 1.5) -- a palma na palma
				FX.Sound("LevelUp", nil, 0.5)
				local root3 = PanelKit.RootPart()
				if root3 and not still then
					FX.Template("QuadrilhaToque", root3.CFrame, 1) -- o efeito do dono, em volta da pessoa, se houver: soma com o nosso
				end
			end },
		},
		Paint = function(t: number)
			local five = GangActs.Five(t, bodies, aspect, still)
			for i, statue in statues do
				statue.Place(five.Bodies[i].Floor, five.Bodies[i].Pose)
			end
			camera.CFrame, camera.FieldOfView = five.Camera, five.Fov
			size.Scale, loud.Scale = math.max(0.001, five.Card), math.max(0.001, five.Word)
			for i, set in sparks do
				local x, y = GangActs.See(five.Meets[i], five.Camera, five.Fov, aspect)
				for k, spark in set do
					spark.Visible = five.Clap > 0
					if five.Clap > 0 then
						local turn, far = k * 2 * math.pi / RAYS, 20 + 46 * five.Clap
						local thin = 1 - five.Clap
						spark.Position = UDim2.new(x, math.cos(turn) * far, y, math.sin(turn) * far)
						spark.Size = UDim2.fromOffset(4 + 5 * thin, 10 + 18 * thin)
					end
				end
			end
		end,
	}
end

---------------------------------------------------------------------
-- O baú da semana
---------------------------------------------------------------------

local function piece(parent: Instance, shape: string, size: Vector3, color: number): Part
	local part = FX.Block(parent, size, { 255, 255, 255 }, if shape == "Ball" then Enum.PartType.Ball elseif shape == "Cylinder" then Enum.PartType.Cylinder else nil)
	part.Color = hex(color)
	if shape == "Egg" then -- a bola do Roblox é sempre redonda: a esticada é um bloco com a malha dentro
		UI.create("SpecialMesh", { MeshType = Enum.MeshType.Sphere, Parent = part })
	end
	return part
end

function GangFX.Chest(parent: Instance, look: any, data: any): Shot
	local still, low = SceneKit.Still(), SceneKit.Low()
	local w, h = F.Stage[1], F.Stage[2]
	local dim = UI.create("Frame", { Name = "Dim", Size = UDim2.fromScale(1, 1), BackgroundColor3 = C.Ink, BackgroundTransparency = 1, BorderSizePixel = 0, Skin = false, ZIndex = 1, Parent = parent })
	local root = UI.create("Frame", { Name = "GangChest", AnchorPoint = MID, Position = UDim2.fromScale(0.5, 0.48), Size = UDim2.fromOffset(w, h), BackgroundTransparency = 1, ZIndex = 2, Parent = parent })
	UI.autoScale(root)
	local all, size = springy(root, { Name = "All", AnchorPoint = MID, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1, 1) })
	-- de trás para a frente: a luz, a tampa, o emblema, o baú com as moedas, os letreiros
	local tall = h - 90 -- o quadro 3D; embaixo dele fica o dinheiro
	local stage = UI.create("Frame", { Name = "Stage", Size = UDim2.fromOffset(w, tall), BackgroundTransparency = 1, Parent = all })
	local aspect, cam = w / tall, GangActs.ChestCamera
	local camera = UI.create("Camera", { CFrame = cam.At, FieldOfView = cam.Fov, Parent = stage })
	local shine = UI.create("Frame", { Name = "Shine", AnchorPoint = MID, BackgroundColor3 = CREAM, BackgroundTransparency = 1, Skin = false, ZIndex = 2, Parent = stage }, { UI.corner(999) })
	local rays = if AssetIds.kit_raios then UI.create("ImageLabel", { Name = "Rays", AnchorPoint = MID, BackgroundTransparency = 1, Image = AssetIds.kit_raios, ImageColor3 = SUN, ImageTransparency = 1, ZIndex = 3, Parent = stage }, { UI.corner(999) }) else nil
	local behind = view(stage, "Behind", camera, 4)
	local badge, badgeSize = springy(stage, { Name = "Badge", AnchorPoint = MID, Size = UDim2.fromOffset(150, 150), Visible = false, ZIndex = 5 })
	GangBadge.Draw(badge, look, { Size = UDim2.fromScale(1, 1), ZIndex = 5 })
	local front = view(stage, "Front", camera, 6)

	local parts: { { any } } = {} -- { peça, a peça do GangActs, é da tampa }
	local lid = UI.create("Model", { Name = "Lid", Parent = front }) -- fechada, na frente com o baú; aberta, atrás do emblema
	for _, p in GangActs.Lid do
		table.insert(parts, { piece(lid, p[1], p[2], p[4]), p, true })
	end
	for _, p in GangActs.Box do
		table.insert(parts, { piece(front, p[1], p[2], p[4]), p, false })
	end
	local glow = piece(front, "Block", GangActs.Glow[1], GangActs.Glow[3])
	local shade = piece(behind, "Egg", GangActs.Shade[1], GangActs.Shade[2]) -- a sombra no chão, que cresce quando ele chega perto
	local total = if low then F.LowCoins else F.Coins
	local coins: { { Part } } = {}
	for i = 1, total do
		local look3 = GangActs.Coin
		coins[i] = { piece(front, "Cylinder", look3[1], look3[2]), piece(front, "Cylinder", look3[3], look3[4]) }
	end

	local title, titleSize = springy(all, { Name = "Title", AnchorPoint = MID, Position = UDim2.new(0.5, 0, 0, 36), Size = UDim2.fromOffset(w - 30, 72), Rotation = -2, ZIndex = 8 })
	UI.label({
		Name = "Text", Size = UDim2.fromScale(1, 1), Text = if (data.Count or 1) > 1 then Locale.T("GANG_CHESTS", { n = data.Count }) else Locale.T("GANG_CHEST", { n = data.Level }), Font = UI.TitleFont, TextColor3 = SUN, StrokeThickness = 6, ZIndex = 8, Parent = title,
	})
	local pill, pillSize = springy(all, { Name = "Money", AnchorPoint = MID, Position = UDim2.new(0.5, 0, 1, -48), Size = UDim2.fromOffset(330, 78), BackgroundTransparency = 0, BackgroundColor3 = C.Buy, Skin = false, ZIndex = 8 })
	UI.corner(26).Parent = pill
	UI.border(C.Ink, 5).Parent = pill
	UI.shine().Parent = pill
	local amount = UI.label({ Name = "Text", AnchorPoint = MID, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -36, 0, 56), Text = "", Font = UI.TitleFont, StrokeThickness = 5, ZIndex = 9, Parent = pill })

	local money = tonumber(data.Money) or 0
	local lastBox, lastLid, lastFat = nil :: CFrame?, nil :: number?, nil :: number?
	return {
		Length = if still then F.Still else GangActs.Length.Chest,
		Beats = if still
			then { { 0, function()
				FX.Sound("UiBuy", nil, 0.6)
			end } }
			else {
				{ 0.2, function()
					FX.Sound("Gaveta", nil, 0.7, 0.8)
				end },
				{ 0.53, function()
					FX.Sound("Gaveta", nil, 0.5, 1.1)
				end },
				{ GangActs.Burst, function()
					FX.Sound("Heist", nil, 0.5, 1.2)
					FX.Sound("LevelUp", nil, 0.7)
					local root3 = PanelKit.RootPart()
					if root3 then
						FX.Template("QuadrilhaBau", root3.CFrame, 1.5)
					end
				end },
				{ GangActs.Burst + 0.36, function()
					FX.Sound("Tchaching", nil, 0.7)
				end },
			},
		Paint = function(t: number)
			local s = GangActs.Chest(t, total, still)
			local fat, high = s.Fat, s.High
			-- as peças só andam quando o baú se mexe: parado, custa só o desenho
			if s.At ~= lastBox or s.Lid ~= lastLid or fat ~= lastFat then
				local hinge = s.At * CFrame.new(GangActs.Hinge * Vector3.new(fat, high, fat)) * CFrame.Angles(s.Lid, 0, 0)
				for _, it in parts do
					local part, p = it[1] :: Part, it[2]
					local at: CFrame = p[3]
					part.CFrame = (if it[3] then hinge else s.At) * (CFrame.new(at.X * fat, at.Y * high, at.Z * fat) * at.Rotation)
					if fat ~= lastFat then
						local up = at:VectorToObjectSpace(Vector3.yAxis) -- quanto de cada lado da peça está em pé
						local z: Vector3 = p[2]
						part.Size = Vector3.new(z.X * (fat + (high - fat) * up.X ^ 2), z.Y * (fat + (high - fat) * up.Y ^ 2), z.Z * (fat + (high - fat) * up.Z ^ 2))
					end
				end
				glow.CFrame = s.At * GangActs.Glow[2]
				lid.Parent = if s.Light > 0 then behind else front
				local near = 1 - math.clamp(s.At.Y / 4, 0, 1)
				shade.Size, shade.Transparency = GangActs.Shade[1] * (0.55 + 0.45 * near), 1 - 0.5 * near
				lastBox, lastLid, lastFat = s.At, s.Lid, fat
			end
			glow.Transparency = if s.Leak > 0.02 then 0 else 1
			for i, cf in s.Coins do
				coins[i][1].CFrame, coins[i][2].CFrame = cf, cf
			end
			local x, y = GangActs.See(s.Badge, cam.At, cam.Fov, aspect)
			badge.Visible = s.Light > 0
			badge.Position, badgeSize.Scale = UDim2.fromScale(x, y), s.BadgeSize
			local wide = 210 + 190 * s.Light
			shine.Position, shine.Size, shine.BackgroundTransparency = badge.Position, UDim2.fromOffset(wide * 0.62, wide * 0.62), 1 - 0.55 * s.Light
			if rays then
				rays.Position, rays.Size, rays.ImageTransparency = badge.Position, UDim2.fromOffset(wide, wide), 1 - 0.62 * s.Light
				rays.Rotation = if still then 0 else t * 26
			end
			dim.BackgroundTransparency = 1 - 0.42 * s.All * math.min(1, if still then 1 else t / 0.2)
			size.Scale = math.max(0.001, s.All)
			title.Visible, titleSize.Scale = s.Title > 0, math.max(0.001, s.Title)
			pill.Visible, pillSize.Scale = s.Money > 0, math.max(0.001, s.Money)
			amount.Text = "+" .. PanelKit.Money(money * s.Count)
		end,
	}
end

---------------------------------------------------------------------
-- A vez de cada uma
---------------------------------------------------------------------

-- pode aparecer agora? (e continuar na tela: a polícia chegou, abriu um painel, ela some)
local function free(): boolean
	return not SceneKit.Busy() and ScreenTurn.Free(host, NAME)
end

-- toca a cena: true se ela passou; o segundo, se foi cortada antes de contar o que era
function GangFX.Play(build: (ScreenGui) -> Shot?): (boolean, boolean)
	local cut = false
	local gui = UI.create("ScreenGui", { Name = NAME, DisplayOrder = F.DisplayOrder, IgnoreGuiInset = true, ResetOnSpawn = false, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = player:WaitForChild("PlayerGui") })
	local ok, err = pcall(function()
		local shot = build(gui)
		if not shot then
			error("sem nenhum boneco para mostrar", 0)
		end
		local start, looked, beat = os.clock(), 0, 1
		while true do
			local t = os.clock() - start
			if t >= shot.Length then
				break
			elseif t - looked > 0.2 then
				looked = t
				if not free() then
					cut = t < shot.Length * TOLD
					break
				end
			end
			while shot.Beats[beat] and t >= shot.Beats[beat][1] do
				beat += 1
				shot.Beats[beat - 1][2]()
			end
			shot.Paint(t)
			RunService.RenderStepped:Wait()
		end
	end)
	gui:Destroy()
	if not ok then
		warn("[GangFX] a cena não tocou:", err)
	end
	return ok, cut
end

local function run()
	if working then
		return
	end
	working = true
	task.spawn(function()
		while #line > 0 do
			local scene = table.remove(line, 1) :: Scene
			while not free() and os.clock() < scene.Until do
				task.wait(0.25)
			end
			local played, cut = false, false
			if free() then
				played, cut = GangFX.Play(scene.Build)
			end
			if cut and os.clock() < scene.Until then
				table.insert(line, 1, scene) -- espera a vez dela de novo
			elseif cut or not played then
				scene.Say()
			elseif scene.After then
				scene.After()
			end
			task.wait(0.3)
		end
		working = false
	end)
end

-- quem aparece no quadrinho: quem entrou e a própria pessoa no meio, e os outros em volta
function GangFX.Cast(here: { any }, new: number): { Model }
	local order: { Player } = {}
	local function add(id: any)
		local who = Players:GetPlayerByUserId(tonumber(id) or 0)
		local character = who and who.Character
		if who and character and not table.find(order, who) and character:FindFirstChild("HumanoidRootPart") and character:GetAttribute("Hidden") ~= true then
			table.insert(order, who)
		end
	end
	add(new)
	add(player.UserId)
	for _, id in here do
		add(id)
	end
	local cast: { Model } = {}
	for i, who in order do -- um para cada lado, do meio para as pontas
		table.insert(cast, if i % 2 == 1 then 1 else #cast + 1, who.Character :: Model)
	end
	return cast
end

function GangFX.On(kind: any, data: any)
	if type(data) ~= "table" then
		return
	end
	local ends = os.clock() + F.Wait
	if kind == "GangJoined" then
		local look = GangRules.Decode(data.Look)
		if not look then
			return
		end
		local mine = data.Id == player.UserId
		table.insert(line, {
			Until = ends,
			Build = function(gui)
				local words = if mine then Locale.T("GANG_HELLO") else UI.upper(Locale.T("GANG_JOINED", { name = tostring(data.Name) }))
				return GangFX.Five(gui, GangFX.Cast(if type(data.Here) == "table" then data.Here else {}, tonumber(data.Id) or 0), look, words)
			end,
			Say = function()
				PanelKit.Toast(if mine then "GANG_HELLO" else "GANG_JOINED", "good", { name = tostring(data.Name) })
			end,
		})
		run()
	elseif kind == "GangChest" then
		local look = GangRules.Decode(player:GetAttribute("GangLook"))
		local function nextOne()
			if data.Next then
				PanelKit.Toast("GANG_CHEST_NEXT", "info", { n = data.Next })
			end
		end
		local function say()
			PanelKit.Toast("GANG_CHEST_SAY", "good", { n = data.Level, money = PanelKit.Money(tonumber(data.Money) or 0) })
			nextOne()
		end
		if not look then
			say()
			return
		end
		table.insert(line, {
			Until = ends,
			Build = function(gui)
				return GangFX.Chest(gui, look, data)
			end,
			Say = say, After = nextOne,
		})
		run()
	end
end

function GangFX.Start(deps: { Host: Instance? })
	host = deps.Host
	local remotes = ReplicatedStorage:WaitForChild("Remotes")
	remotes:WaitForChild("Event").OnClientEvent:Connect(GangFX.On)
end

return GangFX
