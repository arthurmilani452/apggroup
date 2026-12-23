--[[
	Opening (ModuleScript em StarterPlayer > StarterPlayerScripts): a cena de abertura, uma vez só, para quem entra pela primeira vez
	(Config.Opening; as contas no Shared/OpeningRules; quem chama, e cuida do Pular, da câmera devolvida e dos prazos, é o Cutscenes.Title).
	Cinco quadros em ~11 s: corre para a joalheria, leva a coroa, foge com a polícia atrás, o policial escorrega na casca, a casa cresce.
	Só na tela deste jogador: nada vai ao servidor e nada muda no save. Os atores são cópias (o avatar de quem joga, com a máscara de
	ladrão, e os policiais do mapa) guardadas numa pasta própria; o mapa é o de verdade, só com a porta aberta e a coroa fora do lugar enquanto dura.
	  local scene = Opening.Prepare(prazo)   monta tudo (espera até `prazo` s); nil = não deu, e o título segue como era
	  scene.Mount(PlayerGui)                 a tela da cena e a câmera no primeiro quadro
	  scene.Play(function(erro) ... end)     toca até o fim e avisa uma vez
	  scene.Frame(quadro, segundo)           põe tudo no lugar daquele instante (é o que o Play faz a cada quadro)
	  scene.Clear()                          desfaz tudo; pode chamar a qualquer hora, quantas vezes for
	"Menos movimento": cada quadro vira uma imagem parada, sem clarão nem tremida. "Gráficos baixos": um policial e metade das notas a menos.
]]

local CollectionService = game:GetService("CollectionService")
local ContentProvider = game:GetService("ContentProvider")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Format = require(Shared:WaitForChild("Format"))
local Locale = require(Shared:WaitForChild("Locale"))
local Rules = require(Shared:WaitForChild("OpeningRules"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local FX = require(script.Parent:WaitForChild("FX"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local ZoneLight = require(script.Parent:WaitForChild("ZoneLight"))

local Opening = {}

local O = Config.Opening
local player = Players.LocalPlayer
local AWAY = Vector3.new(0, 2600, 0) -- quem não está no quadro espera bem alto (lá embaixo o Roblox apaga as peças)
local INK, WHITE = Color3.fromRGB(14, 16, 39), Color3.new(1, 1, 1)
local RED, BLUE = Color3.fromRGB(255, 40, 40), Color3.fromRGB(40, 90, 255)
local STRIP = { "LuaSourceContainer", "Sound", "BillboardGui", "Highlight", "Tool", "ProximityPrompt", "ParticleEmitter", "Trail", "ForceField" }

type Actor = {
	model: Model, root: BasePart, head: BasePart, torso: BasePart, lift: number,
	run: AnimationTrack?, idle: AnimationTrack?, playing: AnimationTrack?,
	bag: Model?, crown: Model?, clips: { [number]: boolean }, stops: { () -> () },
}

local function v3(p: { number }): Vector3
	return Vector3.new(p[1], p[2], p[3])
end

---------------------------------------------------------------------
-- Os corpos
---------------------------------------------------------------------

-- só enfeite: sem scripts, etiquetas, colisão nem física; a raiz ancorada leva o resto
local function clean(model: Model)
	for _, d in model:GetDescendants() do
		for _, class in STRIP do
			if d:IsA(class) then
				d:Destroy()
				break
			end
		end
	end
	for _, d in { model :: Instance, table.unpack(model:GetDescendants()) } do
		for _, tag in CollectionService:GetTags(d) do
			CollectionService:RemoveTag(d, tag)
		end
		if d:IsA("BasePart") then
			d.CanCollide, d.CanTouch, d.CanQuery, d.Massless = false, false, false, true
			d.Anchored = d.Name == "HumanoidRootPart"
		end
	end
	for key in model:GetAttributes() do
		if key ~= "HipHeight" then
			model:SetAttribute(key, nil)
		end
	end
end

local function track(animator: Animator, id: string): AnimationTrack?
	local animation = Instance.new("Animation")
	animation.AnimationId = id
	local ok, made = pcall(animator.LoadAnimation, animator, animation)
	if ok and made then
		made.Looped = true
		return made
	end
	return nil
end

-- um modelo vira ator (ou nil, se faltar parte do corpo)
local function actorOf(model: Model, parent: Instance): Actor?
	local root, head = model:FindFirstChild("HumanoidRootPart"), model:FindFirstChild("Head")
	local torso = model:FindFirstChild("UpperTorso")
	if not (root and root:IsA("BasePart") and head and head:IsA("BasePart") and torso and torso:IsA("BasePart")) then
		model:Destroy()
		return nil
	end
	clean(model)
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	local hip = if humanoid then humanoid.HipHeight else tonumber(model:GetAttribute("HipHeight")) or 2
	local holder: Instance? = humanoid or model:FindFirstChildOfClass("AnimationController")
	if humanoid then
		humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
		humanoid.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
		humanoid.EvaluateStateMachine = false
	end
	model.PrimaryPart = root
	model.Parent = parent
	for _, d in model:GetChildren() do -- o Humanoid liga a colisão do tronco ao entrar no mapa
		if d:IsA("BasePart") then
			d.CanCollide = false
		end
	end
	root.CFrame = CFrame.new(AWAY)
	local actor: Actor = { model = model, root = root, head = head, torso = torso, lift = hip + root.Size.Y / 2, clips = {}, stops = {} }
	local animator = holder and (holder:FindFirstChildOfClass("Animator") or UI.create("Animator", { Parent = holder }))
	if animator then
		actor.run, actor.idle = track(animator, Config.Animations.Guard.Run), track(animator, Config.Animations.Guard.Idle)
	end
	return actor
end

-- prende um enfeite num membro
local function wear(prop: Model, limb: BasePart, at: CFrame)
	prop:PivotTo(limb.CFrame * at)
	for _, d in prop:GetDescendants() do
		if d:IsA("BasePart") then
			UI.create("Weld", { Part0 = limb, Part1 = d, C0 = limb.CFrame:ToObjectSpace(d.CFrame), Parent = d })
			d.Massless = true
			d.Anchored = false
		end
	end
end

-- um modelo do Blender com a origem dele no lugar: a peça Pivot ou, sem ela, o centro de baixo (a regra do Swaps)
local function prop(name: string): Model?
	local model = FX.Prop(name)
	if not model then
		return nil
	end
	local origin = model:FindFirstChild("Pivot", true)
	model.PrimaryPart = nil
	if origin and origin:IsA("BasePart") then
		model.WorldPivot = origin.CFrame
		origin:Destroy()
	else
		local cf, size = model:GetBoundingBox()
		model.WorldPivot = cf * CFrame.new(0, -size.Y / 2, 0)
	end
	return model
end

-- o tamanho de um enfeite, em vezes o normal dele
local normal: { [Model]: number } = setmetatable({}, { __mode = "k" }) :: any
local function resize(model: Model, k: number)
	normal[model] = normal[model] or model:GetScale()
	model:ScaleTo(normal[model] * math.max(0.05, k))
end

-- um corpo de rua do servidor (PedestrianBodies), sem boné: a reserva dos dois papéis
local function streetBody(): Model?
	local list = ReplicatedStorage:FindFirstChild("PedestrianBodies")
	for _, body in if list then list:GetChildren() else {} do
		local look = Config.PedestrianLook.Clothes[tonumber(body:GetAttribute("Outfit")) or 0]
		if body:IsA("Model") and look and not look.Cap and not look.Scale then
			return body:Clone()
		end
	end
	return nil
end

-- o avatar de quem joga, no tamanho normal do Roblox e sem o que taparia a máscara, a coroa e o saco
local function avatar(): Model?
	local ok, model = pcall(function()
		local desc = Players:GetHumanoidDescriptionFromUserId(player.UserId)
		desc.HeightScale, desc.WidthScale, desc.DepthScale, desc.HeadScale, desc.BodyTypeScale, desc.ProportionScale = 1, 1, 1, 1, 0, 0
		desc.HatAccessory, desc.FaceAccessory, desc.BackAccessory, desc.FrontAccessory = "", "", "", ""
		return Players:CreateHumanoidModelFromDescription(desc, Enum.HumanoidRigType.R15)
	end)
	return if ok and typeof(model) == "Instance" and model:IsA("Model") then model else nil
end

-- a máscara de ladrão: a faixa preta com os olhos brancos
local function mask(actor: Actor)
	local H = actor.head.Size
	local group = Instance.new("Model")
	local function piece(size: Vector3, at: Vector3, color: Color3)
		UI.create("Part", { Size = size, CFrame = CFrame.new(at), Color = color, Material = Enum.Material.SmoothPlastic, CanCollide = false, CanTouch = false, CanQuery = false, CastShadow = false, Parent = group })
	end
	piece(Vector3.new(H.X * 1.03, H.Y * 0.32, H.Z * 1.03), Vector3.zero, INK)
	for _, side in { -1, 1 } do
		piece(Vector3.new(H.X * 0.23, H.Y * 0.2, 0.05), Vector3.new(side * H.X * 0.2, 0, -H.Z * 0.525), WHITE)
		piece(Vector3.new(H.X * 0.1, H.Y * 0.13, 0.05), Vector3.new(side * H.X * 0.18, -H.Y * 0.01, -H.Z * 0.55), INK)
	end
	group.WorldPivot = CFrame.identity
	group.Name, group.Parent = "Mascara", actor.model
	wear(group, actor.head, CFrame.new(0, H.Y * 0.1, 0))
end

-- um policial: a cópia de um que está na rua; sem nenhum pronto, um corpo de rua de farda azul e quepe
local function officers(count: number): { Model }
	local out = {}
	local police = Workspace:FindFirstChild("Police")
	for _, m in if police then police:GetChildren() else {} do
		if #out < count and m:IsA("Model") and string.sub(m.Name, 1, 8) == "Officer_" and m:FindFirstChildOfClass("Humanoid") and m:FindFirstChild("UpperTorso") then
			local archivable = m.Archivable
			m.Archivable = true
			table.insert(out, m:Clone())
			m.Archivable = archivable
		end
	end
	while #out < count do
		local body = streetBody()
		if not body then
			break
		end
		for _, d in body:GetChildren() do
			if d:IsA("BasePart") and (string.find(d.Name, "Arm") or string.find(d.Name, "Torso")) then
				d.Color = Color3.fromRGB(46, 99, 200)
			elseif d:IsA("BasePart") and string.find(d.Name, "Leg") then
				d.Color = Color3.fromRGB(30, 42, 85)
			end
		end
		local head, cap = body:FindFirstChild("Head"), prop("Quepe")
		if cap and head and head:IsA("BasePart") then
			cap.Parent = body
			wear(cap, head, CFrame.new(0, head.Size.Y / 2, 0))
		end
		table.insert(out, body)
	end
	return out
end

---------------------------------------------------------------------
-- Prepare
---------------------------------------------------------------------

-- a porta da loja: as folhas giradas para dentro, só nesta tela; devolve a função que as põe como estavam
local function openDoor(shop: Instance?): () -> ()
	local door = shop and shop:FindFirstChild("FrontDoor")
	local center = door and door:FindFirstChild("Center")
	local moved: { [BasePart]: { CFrame } } = {} -- { como estava, como ficou }
	local prompt = center and center:FindFirstChildWhichIsA("ProximityPrompt", true)
	if door and center and center:IsA("BasePart") and not (prompt and prompt:GetAttribute("ActionKey") == "PROMPT_DOOR_CLOSE") then
		for _, name in { "Leaf1", "Leaf2" } do
			local leaf = door:FindFirstChild(name)
			local hinge, panel = leaf and leaf:FindFirstChild("Hinge", true), leaf and leaf:FindFirstChild("Panel", true)
			if leaf and hinge and panel and hinge:IsA("BasePart") and panel:IsA("BasePart") then
				local out, tip = center.CFrame.LookVector, panel.Position - hinge.Position
				local inward = if -tip.Z * out.X + tip.X * out.Z >= 0 then 1 else -1
				local from = CFrame.new(hinge.Position) * hinge.CFrame.Rotation
				local to = CFrame.new(hinge.Position) * CFrame.Angles(0, math.rad(Config.ShopDoors.Angle) * inward, 0) * hinge.CFrame.Rotation
				for _, d in leaf:GetDescendants() do
					if d:IsA("BasePart") then
						local was = d.CFrame
						d.CFrame = to * from:ToObjectSpace(was)
						moved[d] = { was, d.CFrame }
					end
				end
			end
		end
	end
	return function()
		for part, cf in moved do
			if (part.CFrame.Position - cf[2].Position).Magnitude < 0.05 then -- se o servidor mexeu na porta nesse meio tempo, vale a dele
				part.CFrame = cf[1]
			end
		end
	end
end

-- a peça de verdade no pedestal some enquanto a de mentira voa para o saco
local function hideLoot(shop: Instance?, slot: number): () -> ()
	local items = shop and shop:FindFirstChild("LootItems")
	local parts: { BasePart } = {}
	for _, item in if items then items:GetChildren() else {} do
		if item:GetAttribute("Slot") == slot then
			for _, d in item:GetDescendants() do
				if d:IsA("BasePart") then
					d.LocalTransparencyModifier = 1
					table.insert(parts, d)
				end
			end
		end
	end
	return function()
		for _, part in parts do
			part.LocalTransparencyModifier = 0
		end
	end
end

local function ball(parent: Instance, radius: number, at: Vector3, color: Color3)
	UI.create("Part", { Name = "Morro", Shape = Enum.PartType.Ball, Size = Vector3.one * radius * 2, Position = at, Color = color, Material = Enum.Material.SmoothPlastic,
		Anchored = true, CanCollide = false, CanQuery = false, CanTouch = false, CastShadow = false, Parent = parent })
end

function Opening.Prepare(budget: number): any?
	local deadline = os.clock() + budget
	local lowGfx = player:GetAttribute("LowGfx") == true
	local still = UI.lessMotion()
	local folder = Instance.new("Folder")
	folder.Name = "OpeningScene"
	folder.Parent = Workspace

	-- o avatar vem do Roblox: espera até o prazo, com folga para o resto
	local body: Model?, answered = nil, false
	task.spawn(function()
		local got = avatar()
		if answered then
			if got then
				got:Destroy() -- chegou tarde: a cena já começou com outro corpo
			end
			return
		end
		body, answered = got, true
	end)
	while not answered and os.clock() < deadline - budget * 0.25 do
		task.wait()
	end
	answered = true
	local actors: { [string]: Actor } = {}
	local source = body or streetBody()
	local robber = source and actorOf(source, folder)
	if not robber then
		folder:Destroy()
		return nil
	end
	actors.Robber = robber
	mask(robber)
	local bag, crown = prop("Malote"), prop("Coroa")
	if bag then
		bag.Name = "Saco"
		wear(bag, robber.torso, CFrame.new(0, -1, Config.Carry.BagBackOffset + 0.2))
		robber.bag = bag
	end
	if crown then
		wear(crown, robber.head, CFrame.new(0, robber.head.Size.Y / 2 + 0.05, 0))
		robber.crown = crown
	end
	for i, model in officers(if lowGfx then 2 else 3) do
		actors["Cop" .. i] = actorOf(model, folder)
	end

	-- os modelos de cada quadro, um de cada
	local props: { [string]: Model } = {}
	local function need(key: string, name: string)
		if not props[key] then
			local made = prop(name)
			if made then
				made:PivotTo(CFrame.new(AWAY))
				made.Parent = folder
				props[key] = made
			end
		end
	end
	local stage: any = nil
	for _, shot in O.Shots do
		for _, p in shot.Props or {} do
			need(p.Model, p.Model)
		end
		if shot.Take then
			need(shot.Take.Model, shot.Take.Model)
		end
		for i, house in shot.Houses or {} do
			if not lowGfx or i == 1 or i == #shot.Houses then
				need(house.Model, house.Model)
			end
		end
		for i, item in shot.Set or {} do
			need("Set" .. i, item[1])
		end
		stage = stage or (if shot.Stage then shot else nil)
	end

	-- o gramado da última cena, com os morros em volta, bem acima do mapa
	local home = v3(O.Stage)
	local notes: { BasePart } = {}
	if stage then
		UI.create("Part", { Name = "Gramado", Shape = Enum.PartType.Cylinder, Size = Vector3.new(2, 420, 420), CFrame = CFrame.new(home - Vector3.yAxis) * CFrame.Angles(0, 0, math.rad(90)),
			Color = Color3.fromRGB(111, 209, 90), Material = Enum.Material.SmoothPlastic, Anchored = true, CanCollide = false, CanQuery = false, CanTouch = false, Parent = folder })
		for _, h in O.Hills do
			ball(folder, h[3], home + Vector3.new(h[1], -h[4], h[2]), Color3.fromRGB(92, 191, 76))
		end
		for _ = 1, if lowGfx then O.Notes.Count // 2 else O.Notes.Count do
			local note = UI.create("Part", { Name = "Nota", Size = v3(O.Notes.Size), Position = AWAY, Color = Color3.fromRGB(70, 201, 107), Material = Enum.Material.SmoothPlastic, Anchored = true,
				CanCollide = false, CanQuery = false, CanTouch = false, CastShadow = false, Parent = folder })
			table.insert(notes, note)
		end
	end
	local lamp = UI.create("PointLight", { Color = RED, Range = 34, Brightness = 0, Parent = robber.root })

	-- o que ainda está baixando chega antes da primeira imagem, se der tempo
	local loaded = false
	task.spawn(function()
		pcall(ContentProvider.PreloadAsync, ContentProvider, { folder })
		loaded = true
	end)
	while not loaded and os.clock() < deadline do
		task.wait()
	end

	-----------------------------------------------------------------
	-- A cena montada
	-----------------------------------------------------------------
	local scene: any = { Folder = folder, Actors = actors, Props = props }
	local gui: ScreenGui? = nil
	local alarm: Frame?, flash: Frame?, money: TextLabel? = nil, nil, nil
	local verbKey: string?, verbHolder: Frame? = nil, nil
	local current, cleared = 0, false
	local undo: { () -> () } = {}
	local siren: Sound? = nil
	local played: { [number]: boolean } = {}
	local camera = Workspace.CurrentCamera
	local oldFov = if camera then camera.FieldOfView else 70
	local connection: RBXScriptConnection? = nil
	local flashAt = -1

	local function show(actor: Actor, look: any)
		if actor.bag then
			actor.bag.Parent = if look.Crown then nil else actor.model
		end
		if actor.crown then
			actor.crown.Parent = if look.Crown then actor.model else nil
		end
	end

	local function pose(actor: Actor, speed: number)
		local want = if speed > 1 then actor.run else actor.idle
		if want ~= actor.playing then
			if actor.playing then
				actor.playing:Stop(0.12)
			end
			if want then
				want:Play(0.12)
			end
			actor.playing = want
		end
		if want and want == actor.run then
			want:AdjustSpeed(if still then 0 else math.clamp(speed / Config.Animations.Guard.RunRef, 0.8, 1.7))
		end
	end

	-- troca de quadro: quem não aparece neste espera lá em cima, os clipes do anterior param, o verbo troca
	local function enter(index: number, now: number)
		local shot = O.Shots[index]
		current = index
		table.clear(played)
		for _, actor in actors do
			for _, stop in actor.stops do
				stop()
			end
			table.clear(actor.stops)
			table.clear(actor.clips)
			actor.root.CFrame = CFrame.new(AWAY)
		end
		for _, model in props do
			model:PivotTo(CFrame.new(AWAY))
		end
		for _, note in notes do
			note.CFrame = CFrame.new(AWAY)
		end
		for _, look in shot.Actors do
			if actors[look.Who] then
				show(actors[look.Who], look)
			end
		end
		if money then
			money.Visible = shot.Money ~= nil
		end
		if index > 1 and not still then
			flashAt = now
		end
		if gui and shot.Verb ~= verbKey then
			verbKey = shot.Verb
			if verbHolder then
				verbHolder:Destroy()
			end
			verbHolder = UI.burst(gui, "Verbo", Locale.T(shot.Verb), 68, 0.17)
		end
	end

	local function wail(on: boolean)
		if on and not siren then
			siren = FX.Loop("Siren", SoundService)
		elseif not on and siren then
			siren:Destroy()
			siren = nil
		end
	end

	-- o instante `t` (segundos) do quadro `index`; `now` é o relógio da cena
	function scene.Frame(index: number, t: number, now: number?)
		local shot = O.Shots[index]
		local clock = now or t
		if index ~= current then
			enter(index, clock)
		end
		local at = if still then shot.Still else t
		local base = if shot.Stage then home else Vector3.zero

		for _, look in shot.Actors do
			local actor = actors[look.Who]
			if actor then
				local pos, yaw, speed = Rules.Walk(look.Path, at, look.Yaw)
				if speed < 1 and look.Face then
					yaw = Rules.Toward(pos, look.Face)
				end
				actor.root.CFrame = CFrame.new(base + v3(pos) + Vector3.new(0, actor.lift, 0)) * CFrame.Angles(0, math.rad(yaw), 0)
				pose(actor, speed)
				for i, clip in look.Clips or {} do
					if t >= (if still then 0 else clip.T) and not actor.clips[i] then
						actor.clips[i] = true
						local stop = BodyAnim.Play(actor.model, clip.Name, { seconds = clip.Seconds })
						if stop then
							table.insert(actor.stops, stop)
						end
					end
				end
			end
		end

		for _, p in shot.Props or {} do
			local model = props[p.Model]
			if model then
				local pos, yaw = Rules.Walk(p.Path, at)
				model:PivotTo(CFrame.new(base + v3(pos)) * CFrame.Angles(0, math.rad(yaw + (p.Turn or 0)), 0))
				if p.Siren then -- o giroflex: um aceso e o outro apagado, no ritmo do posto
					local first = still or math.floor(clock / Config.Police.Post.Flash) % 2 == 0
					for _, d in model:GetDescendants() do
						if d:IsA("BasePart") and string.sub(d.Name, 1, 8) == "Giroflex" then
							local lit = (string.find(d.Name, "FF2828") ~= nil) == first
							d.Material = if lit then Enum.Material.Neon else Enum.Material.SmoothPlastic
							d.Color = if string.find(d.Name, "FF2828") then RED else BLUE
						end
					end
				end
			end
		end

		local take = shot.Take
		local crownModel = take and props[take.Model]
		if take and crownModel then
			local k = (at - take.Leave) / (take.Land - take.Leave)
			if k >= 1 then
				crownModel:PivotTo(CFrame.new(AWAY))
			else
				local pos = if k <= 0 then take.At else Rules.Arc(take.At, take.To, take.Lift, k)
				resize(crownModel, 1 - 0.5 * math.max(0, k))
				crownModel:PivotTo(CFrame.new(v3(pos)) * CFrame.Angles(0, math.rad(180 + 360 * math.max(0, k)), 0))
			end
		end

		if shot.Houses then
			local index2, age = Rules.Step(shot.Houses, at)
			if not props[shot.Houses[index2].Model] then -- "gráficos baixos": da primeira casa para a última
				index2, age = (if index2 >= #shot.Houses then index2 else 1), 9
			end
			for i, house in shot.Houses do
				local model = props[house.Model]
				if model and i == index2 then
					resize(model, Rules.Pop(if still or lowGfx then 9 else age))
					model:PivotTo(CFrame.new(home))
				elseif model then
					model:PivotTo(CFrame.new(AWAY))
				end
			end
			for i, item in shot.Set do
				local model = props["Set" .. i]
				if model then
					local size = if item[6] > 0 then Rules.Pop(at - item[6]) else 1
					if size > 0 then
						resize(model, item[5] * size)
						model:PivotTo(CFrame.new(home + Vector3.new(item[2], 0, item[3])) * CFrame.Angles(0, math.rad(item[4]), 0))
					end
				end
			end
			local places = table.create(#notes)
			for i in notes do
				local x, y, z, spin = Rules.Note(i, at, O.Notes)
				places[i] = CFrame.new(home + Vector3.new(x, y, z)) * CFrame.Angles(0, math.rad(spin), 0) * CFrame.Angles(math.rad(53), 0, 0)
			end
			if #notes > 0 then
				Workspace:BulkMoveTo(notes, places, Enum.BulkMoveMode.FireCFrameChanged)
			end
		end
		if money and shot.Money then
			local n = Rules.Money(at / (shot.Time - 0.4), shot.Money)
			money.Text = "$" .. Format.Number(n, 0, if Locale.Language() == "pt" then "." else ",")
		end

		for i, sound in shot.Sounds or {} do
			if t >= sound[1] and not played[i] then
				played[i] = true
				FX.Sound(sound[2])
			end
		end

		-- o alarme: a borda vermelha e a luz pulsam devagar (menos de 2 vezes por segundo); parado, ficam acesas
		local ringing = shot.Alarm ~= nil and at >= shot.Alarm
		local glow = if not ringing then 0 elseif still then 0.6 else 0.5 + 0.5 * math.sin(clock * math.pi * 2 * 1.5)
		wail(ringing)
		lamp.Brightness = 3 * glow
		if alarm then
			alarm.Visible = ringing
			for _, edge in alarm:GetChildren() do
				(edge :: Frame).BackgroundTransparency = 1 - 0.75 * glow
			end
		end
		if flash then
			local k = if flashAt < 0 then 1 else (clock - flashAt) / O.Flash
			flash.BackgroundTransparency = if k >= 1 or k < 0 then 1 else 0.15 + 0.85 * k
		end

		local eye = Workspace.CurrentCamera
		if eye then
			local from, to = Rules.Camera(shot, t / shot.Time, still)
			local view = UI.viewport()
			local aspect = if view.Y > 0 then view.X / view.Y else 16 / 9
			local fov = Rules.Fov(shot.Fov or O.Fov, aspect)
			if shot.Star then
				to = Rules.Aim(from, to, shot.Star, fov, aspect)
			end
			local cf = CFrame.lookAt(base + v3(from), base + v3(to))
			if shot.Shake and not still then
				cf *= CFrame.new(math.noise(clock * 9, 1) * shot.Shake * 2, math.noise(clock * 11, 2) * shot.Shake * 2, 0)
			end
			eye.CameraType = Enum.CameraType.Scriptable
			eye.CFrame = cf
			eye.FieldOfView = fov
		end
	end

	function scene.Mount(parent: Instance)
		local screen = UI.create("ScreenGui", { Name = "EntradaCena", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = O.DisplayOrder, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = parent })
		gui = screen
		local edges = UI.create("Frame", { Name = "Alarme", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Visible = false, Parent = screen })
		for i, side in { { 0, 0, 0.16, 1, 0 }, { 0.84, 0, 0.16, 1, 180 }, { 0, 0, 1, 0.22, 90 }, { 0, 0.78, 1, 0.22, 270 } } do
			UI.create("Frame", { Name = "Borda" .. i, Position = UDim2.fromScale(side[1], side[2]), Size = UDim2.fromScale(side[3], side[4]), BackgroundColor3 = RED, BorderSizePixel = 0, Parent = edges }, {
				UI.create("UIGradient", { Rotation = side[5], Transparency = NumberSequence.new(0, 1) }),
			})
		end
		alarm = edges
		local total = UI.label({
			Name = "Dinheiro", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.79), Size = UDim2.fromOffset(620, 92), Rotation = -2, Text = "$0",
			Font = UI.TitleFont, TextColor3 = UI.Colors.Gold, StrokeThickness = 6, ZIndex = 4, Visible = false, Parent = screen,
		})
		UI.autoScale(total)
		money = total
		flash = UI.create("Frame", { Name = "Clarao", Size = UDim2.fromScale(1, 1), BackgroundColor3 = WHITE, BackgroundTransparency = 1, BorderSizePixel = 0, ZIndex = 9, Parent = screen })
		for _, shot in O.Shots do
			if shot.Take then
				local shops = Workspace:FindFirstChild("Shops")
				local shop = shops and shops:FindFirstChild(shot.Take.Shop)
				table.insert(undo, openDoor(shop))
				table.insert(undo, hideLoot(shop, shot.Take.Slot))
			end
		end
		ZoneLight.Hold(O.Clock)
		scene.Frame(1, 0)
	end

	function scene.Play(done: (string?) -> ())
		local started, over = os.clock(), false
		connection = RunService.RenderStepped:Connect(function()
			if over or cleared then
				return
			end
			local now = os.clock() - started
			local index, t = Rules.At(O.Shots, now)
			local failed: string? = nil
			if index then
				local ok, err = pcall(scene.Frame, index, t, now)
				failed = if ok then nil else tostring(err)
			end
			if failed or not index then
				over = true
				done(failed)
			end
		end)
	end

	function scene.Clear()
		if cleared then
			return
		end
		cleared = true
		if connection then
			connection:Disconnect()
		end
		wail(false)
		for _, back in undo do
			pcall(back)
		end
		pcall(ZoneLight.Hold, nil)
		for _, actor in actors do
			for _, stop in actor.stops do
				pcall(stop)
			end
		end
		local eye = Workspace.CurrentCamera
		if eye then
			eye.FieldOfView = oldFov
		end
		if gui then
			gui:Destroy()
		end
		folder:Destroy()
	end
	return scene
end

return Opening
