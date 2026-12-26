--[[
	GiftScene (ModuleScript em StarterPlayer > StarterPlayerScripts): a ENTREGA DO PRESENTE (Config.Gifts), só na tela de quem abre. O pombo-correio traz a
	embalagem até a frente da pessoa, a tampa estoura e o prêmio voa para ela. As contas de cada instante são do Shared/GiftActs, e as medidas, do Shared/GiftLook;
	aqui é só o desenho:
	  • acha um pedaço de chão livre em volta dela, sem teto em cima, e um lado por onde a câmera e o pombo passam sem atravessar nada;
	  • a embalagem amassa e a piada estica: as peças mudam de lugar e de tamanho aqui; o pombo é do MalaModel; a corda, as penas, os raios e a luz, do Drawer dele;
	  • o corpo da pessoa é o de verdade, com os movimentos do Shared/GiftClips e o CheerPunch; os controles esperam a cena acabar;
	  • a câmera, as faixas e o PULAR são do Cutscenes.Film. Pulou, caiu, morreu, alguém foi atrás dela ou a empurrou: tudo volta como estava na mesma hora.
	Quando a tampa estoura, procura antes o efeito do dono em ReplicatedStorage/VFX, PresenteEstouro (docs/animacoes-do-dono.md): com ele, o nosso estouro não sai.
	Não mexe em dinheiro nem fala com o servidor: o prêmio já entrou antes da cena.
	  GiftScene.Play(n, items, done) -> boolean   n = a embalagem (1 a 12); items = o que veio, do jeito que o servidor manda (NatalRules.Items); done() = acabou: uma vez
	                                              só, também quando a pessoa pula ou a cena é cortada. false = agora não dá (menos movimento, sem calma, sem lugar): nada
	                                              aconteceu, e o done não é chamado
	  GiftScene.Busy() -> boolean
]]

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local GiftActs = require(Shared:WaitForChild("GiftActs"))
local GiftClips = require(Shared:WaitForChild("GiftClips"))
local GiftLook = require(Shared:WaitForChild("GiftLook"))
local NatalScreenRules = require(Shared:WaitForChild("NatalScreenRules"))
local OpeningRules = require(Shared:WaitForChild("OpeningRules"))
local Alarm = require(script.Parent:WaitForChild("Alarm"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))
local PrizeWords = require(script.Parent:WaitForChild("PrizeWords"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local GiftScene = {}

-- os números de ajuste
local BLEND, BACK = 0.3, 0.5 -- a câmera vai para a cena e volta (s)
local TURN = 0.25 -- a pessoa se vira para o pacote (s)
local STEP = 1 / 12 -- o quadro engasgado não pula um pedaço da cena: ela anda no máximo isto por quadro (s)
local GONE = 0.14 -- a nuvem do fim sai este tanto antes de acabar: a embalagem encolhe dentro dela (s)
local LATE = 3 -- o vigia solta tudo este tempo depois da hora de acabar (s)
local STRAY = 3.5 -- empurraram a pessoa mais longe que isto: a cena acaba (studs)
local TURNS = { 0, 30, -30, 60, -60, 95, -95, 135, -135, 180 } -- para que lado procura chão livre, a partir de onde ela olha (graus)
local SPOT = { Wide = 1.6, Flat = 0.35, Step = 0.8, Open = 15 } -- o chão do pacote: a folga em volta, quanto pode ser torto, o degrau até o dela e a altura sem teto (studs)
local BODY, LENS = 1.1, 0.45 -- a folga em volta do pombo e da câmera (studs)
local LOOKS = { 0, 0.35, 0.7, 1.3, 1.65, 2.3, 3.1, 3.5, 3.65, 3.8, 4.1, 4.95 } -- os segundos em que confere se nada tapa a câmera
local WINGS, SOAR, LEAP = 0.8, 0.9, 6 -- por onde o pombo passa: de quanto em quanto confere (studs), o meio dele acima dos pés, e o pulo que separa um voo do outro
local STUDS = { 2.5, 2.1 } -- o desenho do prêmio: um só, ou cada um quando são dois
local TALL = 1.34 -- a altura da placa do prêmio, com a quantidade embaixo (em desenhos)
local CROWD = { Lens = 8, Pack = 4 } -- outra pessoa tão perto da câmera ou do pacote some, só nesta tela (studs)
local THIN = 0.4 -- quanto a fumaça do chinelo e o gelo deixam ver
local ROPE, STRAW = 0.13, 0xEBCF8E -- a corda
local LIGHT = { Color = 0xFFD98A, Range = 16, Power = 2 }
local HALO = { Color = Color3.fromRGB(255, 230, 160), Size = 0.7, Alpha = 0.13, Rate = 24 } -- a luz atrás do prêmio: quatro brilhos por cima um do outro

local GOLD = #GiftLook.Packs -- a caixa dourada: o pombo sobe na tampa e só depois é jogado longe
local AWAY = CFrame.new(0, 4000, 0)
local UP = CFrame.Angles(math.rad(90), 0, 0) -- vira a frente para cima
local KEEP = { AvenidaCinema = true }
local TIED = { "Knocked", "Hidden", "Skate", "Zipline", "Wheel", "Parasol" } -- com um destes no boneco, o corpo já está ocupado
local WHITE, SUN = Color3.new(1, 1, 1), Color3.fromHex("#FFD63D")

BodyClips.Add(GiftClips :: any)

type Vitrine = { Point: Attachment, Gui: BillboardGui, Pictures: { ImageLabel }, Wide: number, Tall: number }
type Stage = {
	N: number, Look: any, Low: boolean, T: number, Last: number, Done: (() -> ())?,
	Character: Model, Root: BasePart, Humanoid: Humanoid, Home: Vector3, From: CFrame, Face: CFrame, Turned: boolean, AutoRotate: boolean, Skin: { any },
	Frame: CFrame, Side: GiftActs.Stage, Pass: boolean, Folder: Folder, Bird: MalaModel.Rig, Flying: boolean, Pack: MalaModel.Rig, Places: { CFrame }, Cords: { BasePart }, Loose: number,
	Draw: MalaModel.Drawer, Prize: Vitrine?, Halo: ParticleEmitter?, HaloAt: Attachment?, Score: { any }, Next: number, Theirs: boolean,
	Hidden: { [BasePart]: number }, Stop: (() -> ())?,
}

local player = Players.LocalPlayer
local on: Stage? = nil

function GiftScene.Busy(): boolean
	return on ~= nil
end

local function smooth(u: number): number
	return u * u * (3 - 2 * u)
end

local function v3(p: { number }): Vector3
	return Vector3.new(p[1], p[2], p[3])
end

---------------------------------------------------------------------
-- O lugar: um pedaço de chão livre, e um lado para a câmera e o pombo
---------------------------------------------------------------------

-- o raio atravessa o que nem se vê nem segura (as zonas); a caixa invisível de um modelo tem colisão e conta
local function cast(params: RaycastParams, from: Vector3, way: Vector3, wide: number?): RaycastResult?
	for _ = 1, 12 do
		local hit = if wide then Workspace:Spherecast(from, wide, way, params) else Workspace:Raycast(from, way, params)
		if not hit or hit.Instance.CanCollide or hit.Instance.Transparency < 0.95 then
			return hit
		end
		params:AddToFilter(hit.Instance)
	end
	return nil
end

-- a altura do chão neste ponto (at.Y = a altura da pessoa), se ele está limpo em volta e sem nada por cima
local function floorAt(params: RaycastParams, at: Vector3): number?
	local top, down = at + Vector3.yAxis * SPOT.Open, Vector3.yAxis * -(SPOT.Open + 3)
	local middle = cast(params, top, down)
	if not middle or middle.Material == Enum.Material.Water or not middle.Instance.CanCollide or math.abs(middle.Position.Y - at.Y) > SPOT.Step then
		return nil
	end
	local floor = middle.Position.Y
	local around = cast(params, top, down, SPOT.Wide) -- uma bola larga descendo: bate no toldo, no galho, no banco, no poste e no muro
	if not around or math.abs(around.Position.Y - floor) > SPOT.Flat then
		return nil
	end
	for i = 1, 4 do -- nenhuma beirada no vazio
		local edge = cast(params, top + CFrame.Angles(0, math.rad(90 * i), 0) * Vector3.new(SPOT.Wide * 0.8, 0, 0), down)
		if not edge or math.abs(edge.Position.Y - floor) > SPOT.Flat then
			return nil
		end
	end
	return floor
end

-- os voos do pombo no quadro da cena, sempre do pacote para fora: chegando, jogado longe (some em Away), e a passada torta lá atrás
type Flight = { Come: { Vector3 }, Gone: { Vector3 }, Pass: { Vector3 }, Away: number }
local flights: { [number]: { [GiftActs.Stage]: Flight } } = {}
local function flightOf(n: number, side: GiftActs.Stage): Flight
	local known = flights[n] or {}
	flights[n] = known
	if not known[side] then
		local B, length = GiftActs.Beats(n), GiftActs.Length(n)
		local function spot(t: number, last: Vector3?): Vector3? -- last = onde ele estava: se agora ele está longe, já é outro voo
			local bird = GiftActs.At(n, t, side).Bird
			local at = if bird then bird.At * Vector3.new(0, SOAR, 0) else nil
			return if at and last and (at - last).Magnitude > LEAP then nil else at
		end
		-- de quando ele aparece até sumir, de ponto em ponto, e o último instante em que se vê ele
		local function path(t: number, to: number): ({ Vector3 }, number)
			local out: { Vector3 }, at, step = {}, spot(t), if to > t then 0.08 else -0.08
			while math.abs(to - t) > 1e-6 do
				if at and (#out == 0 or (at - out[#out]).Magnitude > WINGS) then
					table.insert(out, at)
				end
				local soon = if math.abs(to - t) < math.abs(step) then to else t + step
				local there = spot(soon, at)
				if at and not there then
					for _ = 1, 4 do
						local middle = (t + soon) / 2
						local one = spot(middle, at)
						if one then
							t, at = middle, one
						else
							soon = middle
						end
					end
					break
				end
				t, at = soon, there
			end
			if at and out[#out] ~= at then
				table.insert(out, at)
			end
			return out, t
		end
		local gone, away = path(B.Burst, length)
		known[side] = { Come = path(B.Drop, 0), Gone = gone, Pass = path(away + 0.02, length), Away = away }
	end
	return known[side]
end

-- a bola larga não enxerga a parede em que já nasce encostada: por isso cada voo sai de cima do pacote, que está livre, e vai de ponto em ponto
local function open(params: RaycastParams, frame: CFrame, from: Vector3, path: { Vector3 }): boolean
	for _, at in path do
		if (at - from).Magnitude > 0.05 and cast(params, frame * from, frame:VectorToWorldSpace(at - from), BODY) then
			return false
		end
		from = at
	end
	return true
end

-- dá para o pombo vir e ir por este lado, e a câmera vê a cena do começo ao fim? E sobra lugar para a passada dele lá atrás?
local function clear(params: RaycastParams, frame: CFrame, n: number, side: GiftActs.Stage): (boolean, boolean)
	local flight, top = flightOf(n, side), Vector3.new(0, GiftLook.Packs[n].Top + 2, 0)
	if not (open(params, frame, top, flight.Come) and open(params, frame, top, flight.Gone)) then
		return false, false
	end
	for _, t in LOOKS do
		local eye, aim = GiftActs.Cam(n, t, side)
		local look = frame * aim
		if cast(params, look, frame * eye - look, LENS) then
			return false, false
		end
	end
	return true, open(params, frame, top, flight.Pass)
end

-- o quadro da cena no mundo (a origem no chão do pacote, a pessoa em GiftActs.Person), o lado, e se o pombo passa lá atrás no fim; nil = não cabe aqui
local function pick(n: number, root: BasePart): (CFrame?, GiftActs.Stage?, boolean)
	local skip: { Instance } = { FX.Folder() }
	for _, p in Players:GetPlayers() do
		if p.Character then
			table.insert(skip, p.Character)
		end
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = skip
	local under = cast(params, root.Position, Vector3.yAxis * -8)
	if not under then
		return nil, nil, false
	end
	local home = Vector3.new(root.Position.X, under.Position.Y, root.Position.Z)
	local ahead = root.CFrame.LookVector * Vector3.new(1, 0, 1)
	ahead = if ahead.Magnitude > 0.05 then ahead.Unit else Vector3.zAxis
	local far = GiftActs.Person.Magnitude
	for _, turn in TURNS do
		local way = CFrame.Angles(0, math.rad(turn), 0) * ahead
		local spot = home + way * far
		-- na altura do peito, nada entre ela e o pacote
		local floor = if cast(params, home + Vector3.yAxis * 2, way * far, 0.9) then nil else floorAt(params, spot)
		if floor then
			spot = Vector3.new(spot.X, floor, spot.Z)
			local frame, plain = CFrame.lookAt(spot, spot - way), nil
			for _, side in GiftActs.Stages do
				local fits, pass = clear(params, frame, n, side)
				if fits and pass then
					return frame, side, true
				end
				plain = plain or (if fits then side else nil)
			end
			if plain then
				return frame, plain, false
			end
		end
	end
	return nil, nil, false
end

---------------------------------------------------------------------
-- O desenho
---------------------------------------------------------------------

-- quanto cada lado de uma peça cresce quando o quadro em volta dela estica k
local function grown(k: Vector3, turn: CFrame): Vector3
	return Vector3.new((k * turn.RightVector).Magnitude, (k * turn.UpVector).Magnitude, (k * turn.LookVector).Magnitude)
end

-- a embalagem: a piada estica a partir da junta dela, e o pacote todo amassa a partir do chão
local function shape(s: Stage, pack: any)
	local rig, joints, whole, at = s.Pack, s.Look.Joints, pack.Scale, s.Frame * pack.At
	for i, part in rig.Parts do
		local label = rig.Labels[i]
		local move = pack.Frames[label]
		if move == false then
			s.Places[i] = AWAY
			continue
		end
		local place, size = rig.Rest[i], rig.Sizes[i]
		local k = pack.Stretch[label]
		if k then
			local joint = v3(joints[label])
			size *= grown(k, place)
			place = CFrame.new(joint + (place.Position - joint) * k) * place.Rotation
		end
		place = if move then move * place else place
		size *= grown(whole, place)
		if (part.Size - size).Magnitude > 0.002 then
			part.Size = size
		end
		s.Places[i] = at * CFrame.new(place.Position * whole) * place.Rotation
	end
	Workspace:BulkMoveTo(rig.Parts, s.Places, Enum.BulkMoveMode.FireCFrameChanged)
	if pack.Loose ~= s.Loose then
		s.Loose = pack.Loose
		for _, part in s.Cords do
			part.Transparency = 1 - pack.Loose
		end
	end
end

-- os desenhos do que veio, lado a lado, com a quantidade embaixo. O que ainda não tem desenho no jogo fica de fora: a luz sobe do mesmo jeito
local function vitrine(host: BasePart, items: { NatalScreenRules.Item }): Vitrine?
	local list = {}
	for _, item in items do
		local icon = AssetIds[item.Icon]
		if icon and icon ~= "" then
			table.insert(list, { Icon = icon, Text = if item.Amount > 1 then PrizeWords.Amount(item) else "" })
		end
	end
	local count = #list
	if count == 0 then
		return nil
	end
	local studs, share = STUDS[math.min(count, #STUDS)], 1 / count
	local point = Instance.new("Attachment")
	point.Parent = host
	local gui = UI.create("BillboardGui", {
		Name = "GiftPrize", Adornee = point, Size = UDim2.fromScale(0, 0), SizeOffset = Vector2.new(0, (1 - TALL) / 2 / TALL), LightInfluence = 0, Enabled = false, Parent = host,
	})
	local one: Vitrine = { Point = point, Gui = gui, Pictures = {}, Wide = studs * count * 1.02, Tall = studs * TALL }
	for i, item in list do
		one.Pictures[i] = UI.create("ImageLabel", {
			Name = "Picture", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale((i - 0.5) * share, 0), Size = UDim2.fromScale(share, 1 / TALL), BackgroundTransparency = 1,
			Image = item.Icon, ScaleType = Enum.ScaleType.Stretch, Parent = gui, -- (Stretch: ele roda feito moeda, estreitando)
		})
		if item.Text ~= "" then
			UI.label({
				Name = "Amount", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale((i - 0.5) * share, 1), Size = UDim2.fromScale(0.96 * share, 0.46 / TALL), Text = item.Text,
				Font = UI.TitleFont, TextColor3 = if i == 1 then SUN else WHITE, StrokeThickness = 4, ZIndex = 2, Parent = gui,
			})
		end
	end
	return one
end

local function lit(host: BasePart): (ParticleEmitter, Attachment)
	local spot, e = Instance.new("Attachment"), Instance.new("ParticleEmitter")
	e.Texture = "rbxasset://textures/particles/sparkles_main.dds"
	e.Rate, e.Lifetime, e.Speed = HALO.Rate, NumberRange.new(0.16), NumberRange.new(0)
	e.Rotation, e.LockedToPart, e.LightEmission, e.ZOffset = NumberRange.new(0, 360), true, 1, -1
	e.Color, e.Enabled = ColorSequence.new(HALO.Color), false
	e.Parent, spot.Parent = spot, host
	return e, spot
end

-- a peça comprida de a até b
local function along(a: Vector3, b: Vector3): CFrame
	local way = b - a
	return CFrame.lookAt((a + b) / 2, b, if math.abs(way.Unit.Y) > 0.9 then Vector3.xAxis else Vector3.yAxis) * CFrame.Angles(0, math.rad(90), 0)
end

local function draw(s: Stage)
	local n, t, side, B = s.N, s.T, s.Side, GiftActs.Beats(s.N)
	local row = GiftActs.At(n, t, side)
	local bird = if s.Pass or t <= flightOf(n, side).Away then row.Bird else nil
	local mine = not (s.Theirs and t >= B.Burst and t < B.Prize) -- o efeito do dono está no lugar do nosso clarão
	shape(s, row.Pack)
	if bird then
		MalaModel.Put(s.Bird, s.Frame * bird.At, bird.Frames)
	elseif s.Flying then
		MalaModel.Put(s.Bird, AWAY)
	end
	s.Flying = bird ~= nil
	local rope = row.Rope
	if rope and (rope[2] - rope[1]).Magnitude > 0.05 then
		s.Draw.Part("Cylinder", along(rope[1], rope[2]), Vector3.new((rope[2] - rope[1]).Magnitude, ROPE, ROPE), STRAW)
	end
	for _, bit in GiftActs.Bits(n, t, side, s.Low) do
		if not (s.Theirs and bit.Kind == "Burst") then
			s.Draw.Part(bit.Shape, bit.At, bit.Size, bit.Color, if bit.Kind == "Star" then "Neon" else nil, 1 - bit.Alpha)
		end
	end
	if mine then
		for _, ray in GiftActs.Rays(n, t, side, s.Low) do
			s.Draw.Shaft(table.unpack(ray))
		end
	end
	local glow = if mine then row.Glow else nil
	if glow and not s.Low then
		s.Draw.Lamp(glow.At, LIGHT.Color, LIGHT.Range, LIGHT.Power * glow.Alpha)
	end
	local halo, spot = s.Halo, s.HaloAt
	if halo and spot then
		halo.Enabled = glow ~= nil
		if glow then
			spot.Position = glow.At
			halo.Size, halo.Transparency = NumberSequence.new(HALO.Size * glow.Size), NumberSequence.new(1 - HALO.Alpha * glow.Alpha)
		end
	end
	local thing, show = row.Prize, s.Prize
	if show then
		show.Gui.Enabled = thing ~= nil
		if thing then
			show.Point.Position = thing.At
			show.Gui.Size = UDim2.fromScale(show.Wide * thing.Scale, show.Tall * thing.Scale)
			for _, picture in show.Pictures do
				picture.Size = UDim2.fromScale(thing.Wide / #show.Pictures, 1 / TALL)
			end
		end
	end
	s.Draw.Done()
	MalaModel.Flush()
end

---------------------------------------------------------------------
-- A pauta: o que acontece uma vez só, na hora certa
---------------------------------------------------------------------

local function act(s: Stage, clip: string)
	s.Stop = BodyAnim.Play(s.Character, clip)
end

local function cloud(s: Stage)
	FX.Puff(s.Frame * CFrame.new(0, 0.8, 0) * UP, GiftActs.Puffs.Burst)
end

local function score(s: Stage): { any }
	local B, look = GiftActs.Beats(s.N), s.Look
	local top, mouth, back = Vector3.new(0, look.Top + 1, 0), v3(look.Mouth), Vector3.new(0, 7, 9)
	local late = if s.N == GOLD then 0.66 else 0
	local function sound(name: string, at: Vector3, volume: number, speed: number): () -> ()
		return function()
			FX.Sound(name, s.Frame * at, volume, speed)
		end
	end
	local list: { any } = {
		{ 0.04, sound("GiftAsas", s.Side.Way * 0.6, 0.8, 1) }, -- vem batendo asa, com o peso
		{ 0.1, function() act(s, "GiftSee") end },
		{ 0.56, sound("GiftPru", top * 2, 0.8, 1.18) }, -- quase deixa cair
		{ B.Drop + 0.02, sound("GiftAsas", top * 2, 0.5, 1.4) }, -- sem o peso, sobe feito rolha
		{ B.Thud, function()
			FX.Sound("GiftPum", s.Frame.Position, 1, 0.62)
			for i = 1, 8 do -- a poeira, em roda
				FX.Puff(s.Frame * CFrame.Angles(0, math.rad(45 * i), 0) * CFrame.lookAt(Vector3.new(0, 0.3, -1), Vector3.new(0, 0.55, -2)), GiftActs.Puffs.Thud)
			end
			act(s, "GiftStart")
		end },
		{ B.Salute + 0.06, sound("GiftPru", top, 1, 0.92) }, -- entrega feita
		{ B.Burst, function()
			local at = s.Frame * CFrame.new(mouth)
			s.Theirs = FX.Template("PresenteEstouro", at, 1.5)
			if not s.Theirs then
				FX.Puff(at * UP, GiftActs.Puffs.Burst)
			end
			FX.Sound("GiftPum", at.Position, 1, 1)
			act(s, "GiftBack")
		end },
		{ B.Burst + late + 0.05, sound("GiftPru", top * 2, 1, 1.45) }, -- lá vai ele
		{ B.Prize, sound("GiftPremio", mouth, 1, 1) },
		{ B.Catch, function()
			FX.Puff(s.Frame * CFrame.new(GiftActs.Hand), GiftActs.Puffs.Shine)
			act(s, "CheerPunch")
		end },
		{ GiftActs.Length(s.N) - GONE, function() cloud(s) end }, -- é sempre a última
	}
	if s.Pass then
		table.insert(list, { B.Pass + 0.1, sound("GiftAsas", back, 0.35, 1.15) }) -- e passa torto lá atrás
	end
	table.sort(list, function(a: any, b: any): boolean
		return a[1] < b[1]
	end)
	return list
end

---------------------------------------------------------------------
-- A cena
---------------------------------------------------------------------

local function controls(free: boolean)
	pcall(function()
		GuiService.TouchControlsEnabled = free
	end)
	pcall(function()
		ProximityPromptService.Enabled = free
	end)
	pcall(function()
		local scripts = player:FindFirstChild("PlayerScripts")
		local module = scripts and scripts:FindFirstChild("PlayerModule")
		local keys = module and (require(module) :: any):GetControls()
		if keys then
			(if free then keys.Enable else keys.Disable)(keys)
		end
	end)
end

-- quem está na frente da câmera ou em cima do pacote some, só nesta tela; e a pessoa aparece, mesmo se ela joga em primeira pessoa
local function crowd(s: Stage, eye: Vector3)
	for _, d in s.Skin do
		d.LocalTransparencyModifier = 0
	end
	for _, p in Players:GetPlayers() do
		local character, root = SceneKit.Body(p)
		if p ~= player and character and root then
			local near = (root.Position - eye).Magnitude < CROWD.Lens or (root.Position - s.Frame.Position).Magnitude < CROWD.Pack
			for _, part in if near then character:GetDescendants() else {} do
				if part:IsA("BasePart") then
					if s.Hidden[part] == nil then
						s.Hidden[part] = part.LocalTransparencyModifier
					end
					part.LocalTransparencyModifier = 1
				end
			end
		end
	end
end

-- a cena não segue: ela caiu, morreu ou trocou de boneco, alguém foi atrás dela, o alarme tocou, ou a tiraram do lugar
local function broken(s: Stage): boolean
	local character = SceneKit.Body()
	if character ~= s.Character or Alarm.IsActive() or player:GetAttribute("Chased") == true or player:GetAttribute("Racing") == true or player:GetAttribute("HomeIn") ~= nil then
		return true
	end
	return s.Character:GetAttribute("Knocked") == true or (tonumber(s.Character:GetAttribute("Carrying")) or 0) > 0 or (s.Root.Position - s.Home).Magnitude > STRAY
end

local function close(s: Stage)
	if on ~= s then
		return
	end
	on = nil
	controls(true)
	s.Humanoid.AutoRotate = s.AutoRotate
	for part, was in s.Hidden do
		part.LocalTransparencyModifier = was
	end
	local stop = s.Stop
	if stop and s.T < GiftActs.Beats(s.N).Catch then -- cortada: o corpo volta já
		stop()
	elseif stop then -- no fim ela acaba de comemorar, a não ser que saia andando
		local link = s.Humanoid:GetPropertyChangedSignal("MoveDirection"):Once(stop)
		task.delay(1, link.Disconnect, link)
	end
	if s.T > 0.5 and s.Next <= #s.Score then -- cortada: a embalagem some na nuvem agora
		cloud(s)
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
	s.Root.AssemblyLinearVelocity = Vector3.new(0, v.Y, 0) -- vinha correndo: para
end

local function frame(s: Stage): (CFrame?, number?)
	local now = os.clock()
	s.T += math.min(now - s.Last, STEP)
	s.Last = now
	local camera = Workspace.CurrentCamera
	if on ~= s or s.T >= GiftActs.Length(s.N) or not camera or broken(s) then
		return nil, nil
	end
	turn(s)
	draw(s)
	while s.Score[s.Next] and s.T >= s.Score[s.Next][1] do
		s.Next += 1
		s.Score[s.Next - 1][2]()
	end
	local eye, aim, lens = GiftActs.Cam(s.N, s.T, s.Side)
	local view = camera.ViewportSize
	local from = s.Frame * eye
	crowd(s, from)
	return CFrame.lookAt(from, s.Frame * aim), OpeningRules.Fov(lens, view.X / math.max(1, view.Y))
end

local function build(folder: Folder, n: number, items: any, character: Model, root: BasePart, humanoid: Humanoid, at: CFrame, side: GiftActs.Stage, pass: boolean): Stage?
	local look, low = GiftLook.Packs[n], SceneKit.Low()
	local bird, pack = MalaModel.New(GiftLook.Bird.Name, folder, GiftLook), MalaModel.New(look.Name, folder, GiftLook)
	if not (bird and pack) then
		return nil
	end
	local host = FX.Block(folder, Vector3.one * 0.1, { 0, 0, 0 })
	host.Name, host.Transparency, host.CFrame = "GiftHost", 1, at
	local cords, skin = {}, {}
	for i, part in pack.Parts do
		if pack.Labels[i] == "Corda" then
			table.insert(cords, part)
		elseif part.Material == Enum.Material.Glass then
			part.Material, part.Transparency = Enum.Material.SmoothPlastic, THIN
		end
	end
	for _, rig in { bird, pack } do
		for _, part in rig.Parts do
			part.CastShadow = not low
		end
	end
	for _, d in character:GetDescendants() do
		if d:IsA("BasePart") or d:IsA("Decal") then
			table.insert(skin, d)
		end
	end
	local halo, spot = nil, nil
	if not low then
		halo, spot = lit(host)
	end
	local toward = root.CFrame.LookVector * Vector3.new(1, 0, 1)
	local home = root.Position
	local s: Stage = {
		N = n, Look = look, Low = low, T = 0, Last = os.clock(), Done = nil,
		Character = character, Root = root, Humanoid = humanoid, Home = home, Turned = false, AutoRotate = humanoid.AutoRotate, Skin = skin,
		From = CFrame.lookAt(Vector3.zero, if toward.Magnitude > 0.05 then toward else Vector3.zAxis), Face = CFrame.lookAt(Vector3.zero, -at.LookVector),
		Frame = at, Side = side, Pass = pass, Folder = folder, Bird = bird, Flying = true, Pack = pack, Places = {}, Cords = cords, Loose = 1,
		Draw = MalaModel.Drawer(folder, at, if low then false else nil), Prize = vitrine(host, NatalScreenRules.Items(items)), Halo = halo, HaloAt = spot, Score = {}, Next = 1,
		Theirs = false, Hidden = {}, Stop = nil,
	}
	s.Score = score(s)
	return s
end

-- ela está livre, de pé e parada no chão?
local function free(): (Model?, BasePart?, Humanoid?)
	local character, root, humanoid = SceneKit.Body()
	if not (character and root and humanoid) or player:GetAttribute("HandsBusy") == true or player:GetAttribute("Treading") == true then
		return nil, nil, nil
	end
	for _, key in TIED do
		local value = character:GetAttribute(key)
		if value and value ~= 0 then
			return nil, nil, nil
		end
	end
	if humanoid.SeatPart or root.Anchored or humanoid.FloorMaterial == Enum.Material.Air or humanoid.FloorMaterial == Enum.Material.Water then
		return nil, nil, nil
	end
	return character, root, humanoid
end

function GiftScene.Play(n: number, items: any, done: (() -> ())?): boolean
	if on or not GiftLook.Packs[n] or SceneKit.Still() or not SceneKit.Calm() then
		return false
	end
	local character, root, humanoid = free()
	if not (character and root and humanoid) then
		return false
	end
	local at, side, pass = pick(n, root)
	if not (at and side) then
		return false
	end
	local folder = Instance.new("Folder")
	folder.Name = "GiftScene"
	folder.Parent = FX.Folder()
	local built, s = pcall(build, folder, n, items, character, root, humanoid, at, side, pass)
	if not (built and s) then
		warn("[GiftScene] não deu para montar a cena:", s)
		folder:Destroy()
		return false
	end
	s.Done = done
	on = s
	local filming = Cutscenes.Film(function(): (CFrame?, number?)
		return frame(s)
	end, {
		blend = BLEND, out = BACK, keep = KEEP,
		setup = function()
			controls(false)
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
	task.delay(GiftActs.Length(n) + LATE, close, s)
	return true
end

return GiftScene
