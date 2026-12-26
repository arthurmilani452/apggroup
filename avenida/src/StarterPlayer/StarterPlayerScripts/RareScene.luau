--[[
	RareScene (ModuleScript em StarterPlayer > StarterPlayerScripts): a ARMA RARA APARECENDO (Config.RareArms), só na tela de quem ganhou. O malote que a pessoa entregou cai
	na frente dela, treme, a boca abre com a luz da raridade, a arma sobe girando, faz a graça dela e voa para a mão. As contas de cada instante são do Shared/RareActs;
	aqui é só o desenho:
	  • o lugar, os controles e quem está no caminho são do StageSpot;
	  • o malote é o modelo de sempre, que amassa e incha a partir do chão; na hora de abrir, o nó e as notas somem na nuvem e a boca de pano (Shared/SackMouth) abre em volta da luz;
	  • a arma é a do WeaponBuilder, com as peças que se mexem (o cuco, as asas da arara, a pedra do estilingue); no fim ela vai presa à mão de verdade;
	  • a câmera, as faixas e o PULAR são do Cutscenes.Film. Pulou, caiu, morreu, foi perseguida ou a empurraram: tudo volta como estava na mesma hora.
	Quando a boca abre, procura antes o efeito do dono em ReplicatedStorage/VFX, ArmaRara (docs/animacoes-do-dono.md): com ele, a nossa nuvem não sai.
	Não dá nada nem fala com o servidor: a arma já é dela antes da cena, e o cartão da entrega espera a cena acabar.
	  RareScene.Won(news) -> boolean        a arma que saiu nesta entrega ({ Id }): espera um instante a tela ficar livre e toca. false = agora não dá: só o cartão
	  RareScene.Play(n, done?) -> boolean   n = a arma, na ordem do Config.RareArms.List; done() = acabou: uma vez só, também quando a pessoa pula. false = nada aconteceu
	  RareScene.Busy() -> boolean
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local ArmRules = require(Shared:WaitForChild("ArmRules"))
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local Config = require(Shared:WaitForChild("Config"))
local GiftClips = require(Shared:WaitForChild("GiftClips"))
local Locale = require(Shared:WaitForChild("Locale"))
local OpeningRules = require(Shared:WaitForChild("OpeningRules"))
local RareActs = require(Shared:WaitForChild("RareActs"))
local SackMouth = require(Shared:WaitForChild("SackMouth"))
local WeaponBuilder = require(Shared:WaitForChild("WeaponBuilder"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local StageSpot = require(script.Parent:WaitForChild("StageSpot"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local RareScene = {}

-- os números de ajuste
local BLEND, BACK = 0.3, 0.5 -- a câmera vai para a cena e volta (s)
local TURN = 0.2 -- a pessoa se vira para o malote (s)
local STEP = 1 / 12 -- o quadro engasgado não pula um pedaço da cena: ela anda no máximo isto por quadro (s)
local LATE = 3 -- o vigia solta tudo este tempo depois da hora de acabar (s)
local PATIENCE = 0.6 -- o malote ainda está saindo das costas dela quando o aviso chega: espera até isto (s)
local STRAY = 3.5 -- empurraram a pessoa mais longe que isto: a cena acaba (studs)
local SPOT = { Wide = 1.7, Flat = 0.35, Step = 0.8, Open = 12 } -- o chão do malote: a folga em volta, quanto pode ser torto, o degrau até o dela e a altura sem teto (studs)
local LENS, LOOK = 0.45, 0.05 -- a folga em volta da câmera (studs), e de quanto em quanto confere se nada a tapa (s)
local CROWD = { Lens = 8, Pack = 4.5 } -- outra pessoa tão perto da câmera ou do malote some, só nesta tela (studs)
local SIDES = { 1, -1 }
local HALO = { Size = 0.85, Alpha = 0.12, Rate = 24 } -- a luz atrás da arma
local LIGHT = { Range = 14, Power = 1.2 }
local TITLE = { Size = 62, Y = 0.77, Out = 0.16 } -- o nome dela, desde que ela voa para a mão: o tamanho, a altura na tela e em quanto tempo ele encolhe no fim (s)
local PALM = Vector3.new(0, -0.15, 0) -- a palma, a partir do meio da mão

BodyClips.Add(GiftClips :: any) -- os sustos (GiftStart, GiftBack)
BodyClips.Add(RareActs.Clips :: any)

type Stage = {
	N: number, Def: any, Color: Color3, Tint: number, Low: boolean, T: number, Last: number, Done: (() -> ())?,
	Character: Model, Root: BasePart, Humanoid: Humanoid, Hand: BasePart?, Home: Vector3, From: CFrame, Face: CFrame, Turned: boolean, AutoRotate: boolean, Skin: { any },
	Frame: CFrame, Back: CFrame, Side: number, Folder: Folder, Bag: MalaModel.Rig, Places: { CFrame }, Arm: MalaModel.Rig, Draw: MalaModel.Drawer, Halo: ParticleEmitter?, HaloAt: Attachment?,
	Score: { any }, Next: number, Pose: string?, Stop: (() -> ())?, Hidden: { [BasePart]: number }, Gui: ScreenGui?,
}

local on: Stage? = nil

function RareScene.Busy(): boolean
	return on ~= nil
end

local function smooth(u: number): number
	return u * u * (3 - 2 * u)
end

---------------------------------------------------------------------
-- O desenho
---------------------------------------------------------------------

-- o malote amassa e incha a partir do chão; aberto, o nó e as notas não estão mais lá
local function sack(s: Stage, bag: any)
	local rig, k, at = s.Bag, bag.Stretch, s.Frame * bag.At
	for i, part in rig.Parts do
		if bag.Open > 0 and (SackMouth.Gone :: any)[rig.Labels[i]] == false then
			s.Places[i] = CFrame.new(0, 4000, 0)
			continue
		end
		local rest = rig.Rest[i]
		local size = rig.Sizes[i] * SackMouth.Grown(k, rest)
		if (part.Size - size).Magnitude > 0.002 then
			part.Size = size
		end
		s.Places[i] = at * CFrame.new((rest.Position + Vector3.new(0, SackMouth.Base, 0)) * k) * rest.Rotation
	end
	Workspace:BulkMoveTo(rig.Parts, s.Places, Enum.BulkMoveMode.FireCFrameChanged)
end

local function draw(s: Stage, row: RareActs.Row)
	local n, t, bag, arm = s.N, s.T, row.Bag, row.Arm
	local function bits(list: { any })
		for _, bit in list do
			s.Draw.Part(bit.Shape, bit.At, bit.Size, bit.Color, if bit.Neon then "Neon" else nil, 1 - bit.Alpha)
		end
	end
	if bag then
		sack(s, bag)
		bits(SackMouth.Bits(bag, bag.Open * (1 - math.clamp((t - RareActs.Beats(n).Act) / 0.4, 0, 1)), s.Tint)) -- a arma saiu: a luz do fundo apaga
	elseif s.Bag.Model.Parent then
		MalaModel.Drop(s.Bag)
	end
	local glow, middle = 0, nil
	if arm then
		local at, hand = arm.At, s.Hand
		if arm.Held and hand then -- a mão é a dela, do tamanho que for
			at = CFrame.new((s.Back * hand.CFrame) * PALM) * arm.Grip
		end
		MalaModel.Put(s.Arm, s.Frame * at, arm.Frames, arm.Scale)
		glow, middle = arm.Glow, (at * CFrame.new(s.Arm.Middle * arm.Scale)).Position
	end
	bits(RareActs.Bits(n, t, s.Low, s.Side))
	for _, ray in RareActs.Rays(n, t, s.Low, s.Side) do
		s.Draw.Shaft(table.unpack(ray))
	end
	local halo, spot = s.Halo, s.HaloAt
	if halo and spot then
		halo.Enabled = middle ~= nil and glow > 0.05
		if arm and middle then
			spot.Position = middle
			halo.Size, halo.Transparency = NumberSequence.new(HALO.Size * s.Arm.Size.Magnitude * arm.Scale), NumberSequence.new(1 - HALO.Alpha * glow)
		end
	end
	if middle and not s.Low then
		s.Draw.Lamp(middle, s.Tint, LIGHT.Range, LIGHT.Power * glow)
	end
	s.Draw.Done()
	MalaModel.Flush()
end

---------------------------------------------------------------------
-- A pauta: o que acontece uma vez só, na hora certa
---------------------------------------------------------------------

-- o nome dela em letras grandes, da cor da raridade, com o aviso pequeno em cima
local function title(s: Stage)
	local gui = s.Gui
	if not gui then
		return
	end
	local holder = UI.create("Frame", {
		Name = "ArmTitle", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, TITLE.Y), Size = UDim2.fromOffset(TITLE.Size * 12, TITLE.Size * 1.9), BackgroundTransparency = 1,
		ZIndex = 6, Parent = gui,
	})
	local small = UI.label({
		Name = "Kind", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0), Size = UDim2.fromScale(1, 0.36), Text = Locale.T("ARM_NEW"), Font = UI.TitleFont,
		TextColor3 = Color3.new(1, 1, 1), StrokeThickness = 3.5, Parent = holder,
	})
	local name = UI.label({
		Name = "Name", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 1), Size = UDim2.fromScale(1, 0.62), Text = Locale.T("ARM_" .. s.Def.Id), Font = UI.TitleFont,
		TextColor3 = s.Color:Lerp(Color3.new(1, 1, 1), 0.12), StrokeThickness = 5, Parent = holder,
	})
	for _, label in { small, name } do
		label.TextScaled = true
	end
	local scale, camera = UI.autoScale(holder), Workspace.CurrentCamera
	if camera then -- na tela em pé o nome comprido cabe inteiro
		holder.Size = UDim2.fromOffset(math.min(TITLE.Size * 12, 0.92 * camera.ViewportSize.X / math.max(0.1, scale.Scale)), TITLE.Size * 1.9)
	end
	UI.popIn(holder)
	table.insert(s.Score, { RareActs.Length(s.N) - 0.04, function() -- encolhe junto com as faixas da cena
		UI.popOut(holder, TITLE.Out)
	end })
end

local function score(s: Stage): { any }
	local n, B, kind = s.N, RareActs.Beats(s.N), s.Def.Rarity
	local function sound(name: string, volume: number, speed: number): () -> ()
		return function()
			FX.Sound(name, s.Frame * Vector3.new(0, 1.5, -1), volume, speed)
		end
	end
	local list: { any } = {
		{ B.Thud, sound("GiftPum", 0.9, 0.7) },
		{ B.Shake, sound("RareShake", 1, 1) },
		{ B.Open, sound("RareOpen", 1, if kind == "Lendario" then 0.94 elseif kind == "Epico" then 1 else 1.06) },
		{ B.Act, sound("RareAct" .. n, 1, 1) },
		{ B.Catch, sound("GiftPremio", 1, 1) },
		{ B.Fly + 0.04, function()
			title(s)
		end },
	}
	for _, dust in RareActs.Dust(n, s.Side) do
		table.insert(list, { dust.T, function()
			local at = s.Frame * CFrame.new(dust.At)
			local open = string.sub(dust.Puff, 1, 4) == "Open"
			if not (open and FX.Template("ArmaRara", at, 1.5)) then
				FX.Puff(at * CFrame.Angles(math.rad(90), 0, 0), RareActs.Puffs[dust.Puff])
			end
		end })
	end
	table.sort(list, function(a: any, b: any): boolean
		return a[1] < b[1]
	end)
	return list
end

---------------------------------------------------------------------
-- A cena
---------------------------------------------------------------------

local function close(s: Stage)
	if on ~= s then
		return
	end
	on = nil
	StageSpot.Controls(true)
	s.Humanoid.AutoRotate = s.AutoRotate
	StageSpot.Show(s.Hidden)
	local stop = s.Stop
	if stop then
		stop()
	end
	if s.T > 0.2 and s.T < RareActs.Beats(s.N).Catch - 0.1 then -- cortada: o malote some na nuvem agora
		FX.Puff(s.Frame * CFrame.new(0, 0.6, 0) * CFrame.Angles(math.rad(90), 0, 0), RareActs.Puffs.Thud)
	end
	s.Folder:Destroy()
	local done = s.Done
	if done then
		task.spawn(done)
	end
end

local function turn(s: Stage)
	if s.Turned then
		return
	end
	local u = math.min(1, s.T / TURN)
	local at, v = s.Root.Position, s.Root.AssemblyLinearVelocity
	s.Turned = u >= 1
	s.Root.CFrame = CFrame.new(s.Home.X, at.Y, s.Home.Z) * s.From:Lerp(s.Face, smooth(u))
	s.Root.AssemblyLinearVelocity = Vector3.new(0, v.Y, 0) -- vinha correndo com o saco: para
end

local function pose(s: Stage, name: string?)
	if name ~= s.Pose then
		s.Pose = name
		if name then
			s.Stop = BodyAnim.Play(s.Character, name)
		end
	end
end

local function frame(s: Stage): (CFrame?, number?)
	local now = os.clock()
	s.T += math.min(now - s.Last, STEP)
	s.Last = now
	local camera = Workspace.CurrentCamera
	if on ~= s or s.T >= RareActs.Length(s.N) or not camera or StageSpot.Broken(s.Character, s.Root, s.Home, STRAY) then
		return nil, nil
	end
	local row = RareActs.At(s.N, s.T, s.Side)
	turn(s)
	pose(s, row.Person)
	draw(s, row)
	while s.Score[s.Next] and s.T >= s.Score[s.Next][1] do
		s.Next += 1
		s.Score[s.Next - 1][2]()
	end
	local eye, aim, lens = RareActs.Cam(s.N, s.T, s.Side)
	local view = camera.ViewportSize
	local from = s.Frame * eye
	StageSpot.Crowd(s.Hidden, s.Skin, from, s.Frame.Position, CROWD)
	return CFrame.lookAt(from, s.Frame * aim), OpeningRules.Fov(lens, view.X / math.max(1, view.Y))
end

local function build(folder: Folder, n: number, def: any, character: Model, root: BasePart, humanoid: Humanoid, at: CFrame, side: number): Stage?
	local low = SceneKit.Low()
	local bag = MalaModel.New("Malote", folder)
	if not bag then
		return nil
	end
	local model, handle = WeaponBuilder.Weapon(def.Weapon, def.Model)
	local arm = MalaModel.From(model, handle.CFrame, folder)
	for _, rig in { bag, arm } do
		for _, part in rig.Parts do
			part.CastShadow = not low
		end
	end
	local rgb = Config.Loot.Glow[def.Rarity]
	local color = Color3.fromRGB(rgb[1], rgb[2], rgb[3])
	local halo, spot = nil, nil
	if not low then
		local host = FX.Block(folder, Vector3.one * 0.1, { 0, 0, 0 })
		host.Name, host.Transparency, host.CFrame = "RareHost", 1, at
		halo, spot = StageSpot.Halo(host, color, HALO.Rate)
	end
	local toward = root.CFrame.LookVector * Vector3.new(1, 0, 1)
	local hand = character:FindFirstChild("RightHand") or character:FindFirstChild("Right Arm")
	local s: Stage = {
		N = n, Def = def, Color = color, Tint = rgb[1] * 65536 + rgb[2] * 256 + rgb[3], Low = low, T = 0, Last = os.clock(), Done = nil,
		Character = character, Root = root, Humanoid = humanoid, Hand = if hand and hand:IsA("BasePart") then hand else nil, Home = root.Position, Turned = false, AutoRotate = humanoid.AutoRotate,
		From = CFrame.lookAt(Vector3.zero, if toward.Magnitude > 0.05 then toward else Vector3.zAxis), Face = CFrame.lookAt(Vector3.zero, -at.LookVector), Skin = StageSpot.Skin(character),
		Frame = at, Back = at:Inverse(), Side = side, Folder = folder, Bag = bag, Places = {}, Arm = arm, Draw = MalaModel.Drawer(folder, at, if low then false else nil), Halo = halo, HaloAt = spot,
		Score = {}, Next = 1, Pose = nil, Stop = nil, Hidden = {}, Gui = nil,
	}
	s.Score = score(s)
	return s
end

-- o quadro da cena no mundo e o lado da câmera, ou nil quando não cabe aqui
local function pick(n: number, root: BasePart): (CFrame?, number?)
	local times = {}
	for t = 0, RareActs.Length(n), LOOK do
		table.insert(times, t)
	end
	local at, side = StageSpot.Find(root, RareActs.Person.Magnitude, SPOT, SIDES, function(params, where, way)
		return StageSpot.Sees(params, where, function(t: number): (Vector3, Vector3)
			local eye, aim = RareActs.Cam(n, t, way)
			return eye, aim
		end, times, LENS)
	end)
	return at, side
end

function RareScene.Play(n: number, done: (() -> ())?): boolean
	local def = Config.RareArms.List[n]
	if on or not def or SceneKit.Still() or not SceneKit.Calm() then
		return false
	end
	local character, root, humanoid = StageSpot.Free()
	if not (character and root and humanoid) then
		return false
	end
	local at, side = pick(n, root)
	if not (at and side) then
		return false
	end
	local folder = Instance.new("Folder")
	folder.Name = "RareScene"
	folder.Parent = FX.Folder()
	local built, s = pcall(build, folder, n, def, character, root, humanoid, at, side)
	if not (built and s) then
		warn("[RareScene] não deu para montar a cena:", s)
		folder:Destroy()
		return false
	end
	s.Done = done
	on = s
	local filming = Cutscenes.Film(function(): (CFrame?, number?)
		return frame(s)
	end, {
		blend = BLEND, out = BACK, keep = { AvenidaCinema = true },
		setup = function(gui: ScreenGui)
			s.Gui = gui
			StageSpot.Controls(false)
			humanoid.AutoRotate = false
		end,
		done = function()
			close(s)
		end,
	})
	if not filming then
		on = nil
		folder:Destroy()
		return false
	end
	task.delay(RareActs.Length(n) + LATE, close, s)
	return true
end

-- a mesma arma na mão de verdade, para ela continuar segurando depois da cena
local function hold(weapon: string)
	local character, _, humanoid = SceneKit.Body()
	local bag = Players.LocalPlayer:FindFirstChildOfClass("Backpack")
	for _, tool in if character and humanoid and bag then bag:GetChildren() else {} do
		if tool:IsA("Tool") and tool:GetAttribute("WeaponId") == weapon and (humanoid :: Humanoid).MoveDirection.Magnitude < 0.1 then
			(humanoid :: Humanoid):EquipTool(tool)
			return
		end
	end
end

function RareScene.Won(news: any): boolean
	local n = if type(news) == "table" then ArmRules.Number(news.Id) else nil
	if not n then
		return false
	end
	local till = os.clock() + PATIENCE
	while not (SceneKit.Calm() and StageSpot.Free()) and os.clock() < till do
		task.wait()
	end
	return RareScene.Play(n, function()
		hold(Config.RareArms.List[n].Weapon)
	end)
end

return RareScene
