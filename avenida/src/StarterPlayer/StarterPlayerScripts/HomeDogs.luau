--[[
	HomeDogs (ModuleScript em StarterPlayer > StarterPlayerScripts): os cachorros das casas, na tela de cada um (Config.HomeGuards). O servidor só diz onde
	cada um está e o que está fazendo (Workspace.HomeGuards.Cao<N>: uma caixa invisível, com os atributos Level, Skin, State, Since, Prey, New e Turn; quem
	decide é o Game/HomeGuards). Aqui ele ganha corpo (o modelo do Blender, com as juntas do Shared/DogLook) e vida (Shared/DogMoves):
	  • anda, corre, late, rosna, dorme e cai tonto; na mordida fica pendurado na calça da pessoa (que corre de braços para cima, o clipe Panic), e sai
	    com um pedaço dela na boca
	  • a chegada de um cachorro novo: a caixa que cai do céu (Shared/DogBox), com a câmera só para o dono
	  • o carinho: o dono ajoelha do lado dele (o clipe PetDog) e ele vira de barriga para cima
	  • o visual raro (Skin): trocou, ele abocanha um biscoito de ouro, sobe girando e cai transformado (Shared/DogChange), com a câmera só para o dono
	  HomeDogs.Start(open)   liga; open() = apertou o botão da casinha vazia (o GuardPanel)
	  HomeDogs.Stage()       o cachorro desta pessoa pode se transformar agora, com a câmera? (o GuardPanel sai da frente)
	  HomeDogs.Step()        um quadro (o PreRender chama; a conferência ao vivo, sem tela, chama daqui)
	Ele não fala com texto: só o desenhinho (Mood), corações e o sono. "Menos movimento": sem câmera e sem a caixa; gráficos baixos: sem poeira.
]]

local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local DogBox = require(Shared:WaitForChild("DogBox"))
local DogChange = require(Shared:WaitForChild("DogChange"))
local DogLook = require(Shared:WaitForChild("DogLook"))
local DogMoves = require(Shared:WaitForChild("DogMoves"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))
local Rivals = require(script.Parent:WaitForChild("Rivals"))
local Mood = require(script.Parent:WaitForChild("Mood"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))

local HomeDogs = {}

local D = Config.HomeGuards.Dog
local S = D.Show
local KEEP = { AvenidaCinema = true }
local AWAY = CFrame.new(0, 4000, 0)
local GOLD = 0xFFC634
local player = Players.LocalPlayer

-- as peças simples de quem ainda não tem o modelo no jogo: os cachorros (DogLook), a caixa e o pano (DogBox), o biscoito (DogChange)
local LOOKS = {
	Get = function(name: string): any
		return DogLook.Get(name) or DogBox.Get(name) or DogChange.Get(name)
	end,
}

type Spot = { T: number, At: Vector3, Yaw: number }
type Show = { T0: number, Rig: MalaModel.Rig?, Frame: CFrame, Said: number, Mine: boolean }
type Turn = { T0: number, To: number, New: MalaModel.Rig, Biscuit: MalaModel.Rig?, Light: MalaModel.Drawer, Frame: CFrame, Was: DogMoves.Pose, Said: number }
type Dog = { -- Level: o desenho dele (o número no DogLook): o do nível ou o do visual raro
	Body: Model, Level: number, Rig: MalaModel.Rig, Folder: Model, Head: BasePart, Born: number,
	Path: { Spot }, At: Vector3, Yaw: number, Speed: number, Phase: number,
	State: string, Act: string, Pose: DogMoves.Pose, Old: DogMoves.Pose, Mixed: number,
	Barks: number, Drawn: number, Paws: number, Bubble: number, Voice: number, Health: number, Hurt: number,
	Prey: Model?, Cloth: MalaModel.Rig?, Drop: number, New: any, Show: Show?, Turn: Turn?,
}

local dogs: { [Model]: Dog } = {}
HomeDogs.Dogs = dogs
local patches: { [Model]: MalaModel.Rig } = {} -- quem está com a calça rasgada
local openPanel: () -> () = function() end
local started, petting = false, false
local warned: { [string]: boolean } = {}

local function now(): number
	return Workspace:GetServerTimeNow()
end

local function ramp(t: number, a: number, b: number): number
	local u = math.clamp((t - a) / math.max(1e-4, b - a), 0, 1)
	return u * u * (3 - 2 * u)
end

local function turnOf(from: number, to: number): number -- pelo lado mais curto
	return math.atan2(math.sin(to - from), math.cos(to - from))
end

local function yawOf(look: Vector3): number
	return math.atan2(-look.X, -look.Z)
end

local function frameOf(dog: Dog): CFrame
	return CFrame.new(dog.At) * CFrame.Angles(0, dog.Yaw, 0)
end

local function say(dog: Dog, name: string, volume: number, high: number?)
	FX.Sound(name, dog.At, volume, S.Voice[dog.Level] * (high or 1) * (0.97 + 0.06 * math.random()))
end

local function ownerOf(body: Model): Player?
	local plots = Workspace:FindFirstChild("Plots")
	local plot = plots and plots:FindFirstChild("Plot" .. tostring(body:GetAttribute("HomeDog")))
	return if plot then Players:GetPlayerByUserId(tonumber(plot:GetAttribute("Owner")) or 0) else nil
end

local function characterOf(userId: any): Model?
	if type(userId) == "number" and userId < 0 then
		return Rivals.Body(userId) -- um ladrão rival: o corpo que esta tela desenha
	end
	local who = if type(userId) == "number" then Players:GetPlayerByUserId(userId) else nil
	return if who then who.Character else nil
end

---------------------------------------------------------------------
-- O corpo
---------------------------------------------------------------------

local function modelOf(level: number): string
	return "Cao" .. DogLook.Rigs[level].Kind
end

-- o desenho que ele deve ter agora
local function lookOf(body: Model): number
	local skin = tonumber(body:GetAttribute("Skin")) or 0
	return if skin > 0 and DogLook.Rigs[skin] then skin else tonumber(body:GetAttribute("Level")) or 0
end

local function drop(dog: Dog)
	dogs[dog.Body] = nil
	MalaModel.Drop(dog.Cloth)
	if dog.Show then
		MalaModel.Drop(dog.Show.Rig)
	end
	if dog.Turn then
		dog.Turn.Light.Drop()
	end
	dog.Show, dog.Turn = nil, nil -- a câmera do dono volta para ele
	dog.Folder:Destroy() -- leva junto o boneco e as estrelinhas
end

local function make(body: Model, root: BasePart): Dog?
	local level = lookOf(body)
	if not DogLook.Rigs[level] then
		return nil
	end
	local folder = Instance.new("Model")
	folder.Name = body.Name
	folder.Parent = FX.Folder()
	local rig = MalaModel.New(modelOf(level), folder, LOOKS)
	if not rig then
		folder:Destroy()
		return nil
	end
	for _, part in rig.Parts do
		part.CastShadow = true
	end
	local head = Instance.new("Part") -- em volta dela giram as estrelinhas do tonto (FX.Dizzy)
	head.Name = "Head"
	head.Anchored, head.CanCollide, head.CanTouch, head.CanQuery, head.CastShadow = true, false, false, false, false
	head.Transparency, head.Size, head.CFrame = 1, Vector3.one, AWAY
	head.Parent = folder
	local at = Vector3.new(root.Position.X, root.Position.Y - D.Hit[2] / 2 - S.Sink, root.Position.Z)
	local dog: Dog = {
		Body = body, Level = level, Rig = rig, Folder = folder, Head = head, Born = os.clock(),
		Path = {}, At = at, Yaw = yawOf(root.CFrame.LookVector), Speed = 0, Phase = 0,
		State = "", Act = "", Pose = DogMoves.Keys, Old = DogMoves.Keys, Mixed = -1,
		Barks = 0, Drawn = -1, Paws = 0, Bubble = 0, Voice = 0, Health = tonumber(body:GetAttribute("Health")) or 0, Hurt = -9,
		Prey = nil, Cloth = nil, Drop = 0, New = nil, Show = nil, Turn = nil,
	}
	dogs[body] = dog
	return dog
end

-- o servidor manda 10 lugares por segundo; a tela anda S.Late atrás e passa liso de um para o outro
local function follow(dog: Dog, root: BasePart, clock: number): (Vector3, number)
	local path = dog.Path
	local at = Vector3.new(root.Position.X, root.Position.Y - D.Hit[2] / 2 - S.Sink, root.Position.Z)
	local yaw = yawOf(root.CFrame.LookVector)
	local last = path[#path]
	if not last or (last.At - at).Magnitude > 14 then -- acabou de aparecer, ou foi levado: sem correr até lá
		table.clear(path)
		table.insert(path, { T = clock - S.Late, At = at, Yaw = yaw })
	elseif (last.At - at).Magnitude > 0.01 or math.abs(turnOf(last.Yaw, yaw)) > 0.01 then
		if clock - last.T > D.Tick * 1.8 then -- estava parado: sai de onde estava agora, e não de quando chegou lá
			table.insert(path, { T = clock - D.Tick, At = last.At, Yaw = last.Yaw })
		end
		table.insert(path, { T = clock, At = at, Yaw = yaw })
	end
	local t = clock - S.Late
	while #path > 2 and path[2].T <= t do
		table.remove(path, 1)
	end
	local a, b = path[1], path[2]
	if not b then
		return a.At, a.Yaw
	end
	local u = math.clamp((t - a.T) / math.max(1e-3, b.T - a.T), 0, 1)
	return a.At:Lerp(b.At, u), a.Yaw + turnOf(a.Yaw, b.Yaw) * u
end

-- a pessoa em quem ele está pendurado, nesta tela: atrás dela, com a boca na calça
local function grip(dog: Dog, ground: number): (Vector3?, number)
	local root = dog.Prey and dog.Prey:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return nil, 0
	end
	local look = root.CFrame.LookVector * Vector3.new(1, 0, 1)
	look = if look.Magnitude > 0.05 then look.Unit else Vector3.new(0, 0, -1)
	local at = root.Position - look * S.Grip[dog.Level]
	return Vector3.new(at.X, ground, at.Z), yawOf(look)
end

---------------------------------------------------------------------
-- O pedaço da calça
---------------------------------------------------------------------

local function unpatch(character: Model)
	local rig = patches[character]
	patches[character] = nil
	MalaModel.Drop(rig)
end

-- o remendo de quem foi mordido: a cueca de coração aparecendo, por um tempo
local function patch(character: Model?)
	local torso = character and (character:FindFirstChild("LowerTorso") or character:FindFirstChild("Torso"))
	if not character or patches[character] or not torso or not torso:IsA("BasePart") then
		return
	end
	local rig = MalaModel.New("PanoCalca", FX.Folder(), LOOKS)
	if not rig then
		return
	end
	local c = S.Cloth
	patches[character] = rig
	MalaModel.Weld(rig, torso, CFrame.new(c.At[1], c.At[2] * torso.Size.Y, torso.Size.Z / 2 + c.At[3]) * CFrame.Angles(math.rad(c.Tilt), 0, 0), c.Scale)
	task.delay(c.Patch, unpatch, character)
	character.AncestryChanged:Once(function()
		unpatch(character)
	end)
end

---------------------------------------------------------------------
-- O que acontece quando ele muda de jeito
---------------------------------------------------------------------

local function flash(dog: Dog)
	local light = Instance.new("Highlight")
	light.Name = "DogFlash"
	light.DepthMode = Enum.HighlightDepthMode.Occluded
	light.FillColor, light.FillTransparency, light.OutlineTransparency = Color3.fromRGB(255, 252, 240), 0.2, 1
	light.Adornee = dog.Rig.Model
	light.Parent = FX.Folder()
	Debris:AddItem(light, 0.1)
end

local function crownOf(dog: Dog): () -> Vector3?
	return function(): Vector3?
		return if dogs[dog.Body] == dog then dog.Head.Position else nil
	end
end

local function changed(dog: Dog, state: string, was: string, t: number)
	local fresh = t < 1.2 -- entrou agora na tela no meio de uma coisa que já acontecia: sem o som do começo
	local prey = characterOf(dog.Body:GetAttribute("Prey"))
	if prey then
		dog.Prey = prey
	end
	local mine = dog.Prey ~= nil and dog.Prey == player.Character
	dog.Barks = DogMoves.Barks(t)
	if was == "hold" and state ~= "down" and dog.Prey then -- soltou: leva um pedaço da calça na boca
		patch(dog.Prey)
		if not dog.Cloth then
			dog.Cloth = MalaModel.New("PanoCalca", dog.Folder, LOOKS)
		end
		dog.Drop = os.clock() + S.Cloth.Mouth
	end
	if state ~= "hold" and state ~= "chase" and state ~= "warn" then
		dog.Prey = nil
	end
	dog.Folder:SetAttribute("Knocked", state == "down")
	if state == "down" then
		MalaModel.Drop(dog.Cloth)
		dog.Cloth = nil
		if D.Down - t > 2 then
			FX.Play("Dizzy", dog.Folder, { seconds = D.Down - t - 1, body = false })
		end
	end
	if not fresh then
		return
	end
	if state == "warn" then
		say(dog, "DogGrowl", 1)
		Mood.Pop("Bronca", crownOf(dog), 1.5, true, mine)
	elseif state == "chase" then
		say(dog, "DogBark", 0.9)
		dog.Voice = os.clock() + 1.1
	elseif state == "hold" then
		say(dog, "DogBite", 1)
		if dog.Prey and dog.Prey:GetAttribute("Person") == nil then -- (o ladrão rival tem o pulo dele, com o cachorro na calça: Rivals)
			BodyAnim.Play(dog.Prey, "Panic", { seconds = D.Hold - t }) -- só os braços e o tronco: as pernas continuam correndo
		end
		if mine then
			Juice.Shake(0.5, 0.3)
		end
	elseif state == "slip" then
		FX.Sound("Slip", dog.At, 0.8)
		say(dog, "DogWhine", 0.7, 1.2)
	elseif state == "down" then
		say(dog, "DogWhine", 1)
	elseif state == "pet" then
		say(dog, "DogPant", 0.9)
		local owner = ownerOf(dog.Body)
		if owner and owner.Character then
			BodyAnim.Play(owner.Character, "PetDog", { seconds = D.Pet.Seconds })
		end
	end
end

---------------------------------------------------------------------
-- A chegada
---------------------------------------------------------------------

local CUES: { { any } } = { -- { segundo, som, volume, tom, só dele? }
	{ DogBox.Beats.Thud, "DogBox", 1, 1 },
	{ DogBox.Beats.Knocks[1], "DogKnock", 0.8, 1 },
	{ DogBox.Beats.Knocks[1] + 0.12, "DogBark", 0.35, 0.8, true }, -- abafado, lá dentro
	{ DogBox.Beats.Knocks[2], "DogKnock", 0.9, 1.08 },
	{ DogBox.Beats.Knocks[3], "DogKnock", 1, 0.94 },
	{ DogBox.Beats.Knocks[3] + 0.1, "DogBark", 0.45, 0.8, true },
	{ DogBox.Beats.Open, "DogOpen", 1, 1 },
	{ DogBox.Beats.Barks[1], "DogBark", 1, 1, true },
	{ DogBox.Beats.Barks[2], "DogBark", 0.9, 1.06, true },
	{ DogBox.Beats.Barks[3], "DogBark", 1, 1.02, true },
}

-- a caixa se desfaz embaixo dele: pedaços de papelão para todo lado
local function burst(show: Show, scale: number)
	local bits = S.Bits
	local count = if SceneKit.Low() then math.ceil(bits.Count / 2) else bits.Count
	for i = 1, count do
		local angle = (i + math.random() * 0.5) / count * math.pi * 2
		local side = Vector3.new(math.cos(angle), 0, math.sin(angle))
		local bit = FX.Block(FX.Folder(), Vector3.new(bits.Size[1], bits.Size[2], bits.Size[3]) * scale * (0.7 + 0.6 * math.random()), bits.Colors[i % #bits.Colors + 1])
		bit.Name = "DogBit"
		FX.Toss(bit, show.Frame * CFrame.new(side * 1.6 + Vector3.new(0, 1.4 + math.random() * 1.6, 0)) * CFrame.Angles(0, angle, 1), side * bits.Out * (0.7 + 0.5 * math.random()) + Vector3.new(0, bits.Up, 0),
			Vector3.new(math.random() * 12 - 6, math.random() * 10 - 5, math.random() * 12 - 6), bits.Life, show.Frame.Y + 0.12)
	end
	FX.Puff(show.Frame * CFrame.new(0, 1.5, 0) * CFrame.Angles(math.pi / 2, 0, 0), S.Crash)
end

local function endShow(dog: Dog)
	local show = dog.Show
	dog.Show = nil
	if show then
		MalaModel.Drop(show.Rig)
	end
end

local function film(dog: Dog, show: Show)
	Cutscenes.Film(function(): (CFrame?, number?)
		local t = os.clock() - show.T0
		if dog.Show ~= show or t >= DogBox.Length then
			return nil, nil
		end
		local eye, look, lens = DogBox.Cam(dog.Level, t)
		return CFrame.lookAt(show.Frame * eye, show.Frame * look), lens
	end, { blend = 0, out = S.FilmOut, keep = KEEP })
end

local function arrive(dog: Dog)
	local stamp = dog.Body:GetAttribute("New")
	if stamp == dog.New then
		return
	end
	dog.New = stamp
	if type(stamp) ~= "number" or now() - stamp > 1.6 or SceneKit.Still() then
		return
	end
	local mine = ownerOf(dog.Body) == player
	local show: Show = { T0 = os.clock(), Rig = MalaModel.New("CaixaPet", dog.Folder, LOOKS), Frame = frameOf(dog), Said = 0, Mine = mine }
	endShow(dog)
	dog.Show = show
	if mine and SceneKit.Calm() then
		film(dog, show)
	end
end

-- true = a cena está desenhando ele
local function stage(dog: Dog, clock: number): boolean
	local show = dog.Show
	if not show then
		return false
	end
	local t = clock - show.T0
	if t >= DogBox.Length or (dog.State ~= "home" and dog.State ~= "sleep") then -- acabou, ou tem ladrão no quintal
		endShow(dog)
		return false
	end
	while CUES[show.Said + 1] and t >= CUES[show.Said + 1][1] do
		show.Said += 1
		local cue = CUES[show.Said]
		if cue[5] then
			say(dog, cue[2], cue[3], cue[4])
		else
			FX.Sound(cue[2], show.Frame.Position, cue[3], cue[4])
		end
		if cue[2] == "DogBox" then
			FX.Puff(show.Frame * CFrame.new(0, 0.4, 0) * CFrame.Angles(math.pi / 2, 0, 0), S.Crash)
		end
	end
	local row = DogBox.At(dog.Level, t)
	if show.Rig then
		if row.Caixa then
			MalaModel.Put(show.Rig, show.Frame, { Caixa = row.Caixa, TampaE = row.TampaE, TampaD = row.TampaD }, row.Scale)
		else
			MalaModel.Drop(show.Rig)
			show.Rig = nil
			burst(show, row.Scale)
		end
	end
	if row.Dog then
		local at = show.Frame * row.Dog.At
		local frames = DogMoves.Frames(dog.Level, row.Dog.Pose)
		MalaModel.Put(dog.Rig, at, frames)
		dog.Head.CFrame = CFrame.new(at * DogMoves.Crown(dog.Level, frames))
		dog.Pose, dog.Act, dog.Mixed = row.Dog.Pose, "", clock
		if t > DogBox.Beats.Barks[1] and clock > dog.Bubble then
			dog.Bubble = clock + 0.5
			SceneKit.Bubble(dog.Head.Position, "cao_coracao", S.Heart.Size, 1)
		end
	else
		MalaModel.Put(dog.Rig, AWAY)
	end
	return true
end

---------------------------------------------------------------------
-- O visual raro: a transformação
---------------------------------------------------------------------

local TURNS: { { any } } = { -- { segundo, som, volume }
	{ DogChange.Beats.Bite, "FeraCroc", 1 },
	{ DogChange.Beats.Rise, "FeraSobe", 1 },
	{ DogChange.Beats.Born, "FeraNasce", 1 },
	{ DogChange.Beats.Land, "DogBox", 0.5 },
	{ DogChange.Beats.Pose, "DogBark", 1 },
}

local WAKE = 0.3 -- do jeito em que ele estava até o começo da cena (s)

local function calm(dog: Dog): boolean
	return dog.State == "home" or dog.State == "sleep"
end

-- acabou, ou apareceu um ladrão no meio: daqui em diante ele é o novo
local function endTurn(dog: Dog)
	local turn = dog.Turn
	dog.Turn = nil
	if turn then
		turn.Light.Drop()
		MalaModel.Drop(turn.Biscuit)
		MalaModel.Drop(dog.Rig)
		dog.Rig, dog.Level, dog.Born = turn.New, turn.To, os.clock()
		dog.Act = ""
	end
end

local function turnInto(dog: Dog, look: number): boolean
	local new = MalaModel.New(modelOf(look), dog.Folder, LOOKS)
	if not new then
		return false
	end
	for _, part in new.Parts do
		part.CastShadow = true
	end
	local frame = frameOf(dog)
	local from = dog.Level
	local turn: Turn = { T0 = os.clock(), To = look, New = new, Biscuit = MalaModel.New("BiscoitoOuro", dog.Folder, LOOKS), Light = MalaModel.Drawer(dog.Folder, frame), Frame = frame, Was = dog.Pose, Said = 0 }
	dog.Turn = turn
	if ownerOf(dog.Body) == player and SceneKit.Calm() then
		Cutscenes.Film(function(): (CFrame?, number?)
			local t = os.clock() - turn.T0
			if dog.Turn ~= turn or t >= DogChange.Length then
				return nil, nil
			end
			local eye, at, lens = DogChange.Cam(from, look, t)
			return CFrame.lookAt(frame * eye, frame * at), lens
		end, { blend = 0.35, out = S.FilmOut, keep = KEEP })
	end
	return true
end

-- true = a cena está desenhando ele
local function transform(dog: Dog, clock: number): boolean
	local turn = dog.Turn
	if not turn then
		return false
	end
	local t = clock - turn.T0
	if t >= DogChange.Length or not calm(dog) then
		endTurn(dog)
		return false
	end
	local row, frame, light, tint = DogChange.At(dog.Level, turn.To, t), turn.Frame, turn.Light, DogLook.Rigs[turn.To].Tint or GOLD
	while TURNS[turn.Said + 1] and t >= TURNS[turn.Said + 1][1] do
		turn.Said += 1
		local cue = TURNS[turn.Said]
		if cue[2] == "DogBark" then
			FX.Sound(cue[2], dog.At, cue[3], S.Voice[turn.To])
		else
			FX.Sound(cue[2], dog.At, cue[3], 1)
		end
		if cue[2] == "DogBox" then
			FX.Puff(frame * CFrame.new(0, 0.3, 0) * CFrame.Angles(math.pi / 2, 0, 0), S.Crash)
		elseif cue[2] == "FeraNasce" then
			local one = row.New or row.Old
			FX.Template("CaoVisual", frame * (if one then one.At else CFrame.identity) * CFrame.new(0, 1.5, 0), 1.5) -- o do dono, se houver, soma com o nosso clarão
		end
	end
	local function put(rig: MalaModel.Rig, look: number, one: any)
		if one then
			local at, frames = frame * one.At, DogMoves.Frames(look, one.Pose)
			MalaModel.Put(rig, at, frames, one.Scale)
			dog.Head.CFrame = CFrame.new(at * (DogMoves.Crown(look, frames) * one.Scale))
			dog.Pose, dog.Act, dog.Mixed = one.Pose, "", clock
		else
			MalaModel.Put(rig, AWAY)
		end
	end
	if row.Old and t < WAKE then -- estava dormindo, ou no meio de um jeito dele: levanta a cabeça
		row.Old.Pose = DogMoves.Mix(turn.Was, row.Old.Pose, ramp(t, 0, WAKE))
	end
	put(dog.Rig, dog.Level, row.Old)
	put(turn.New, turn.To, row.New)
	if turn.Biscuit then
		MalaModel.Put(turn.Biscuit, if row.Biscuit then frame * row.Biscuit else AWAY)
	end
	if row.Glow then
		local glow = row.Glow
		light.Part("Ball", CFrame.new(glow.At), Vector3.one * glow.Size, tint, "Neon", 1 - glow.Alpha)
		light.Lamp(glow.At, tint, 26, 5 * glow.Alpha)
	end
	if row.Ring then
		light.Part("Cylinder", CFrame.new(0, 0.12, 0) * CFrame.Angles(0, 0, math.pi / 2), Vector3.new(0.08, row.Ring.Size, row.Ring.Size), tint, "Neon", 1 - row.Ring.Alpha)
	end
	-- as faíscas, as migalhas e as línguas de fogo; com os gráficos leves faltam as Extra: sempre as mesmas, para nada piscar
	local low = SceneKit.Low()
	for _, spark in row.Sparks do
		if not (low and spark.Extra) then
			light.Part("Ball", CFrame.new(spark.At), Vector3.one * spark.Size, spark.Color or tint, if spark.Matte then "SmoothPlastic" else "Neon", 1 - spark.Alpha)
		end
	end
	light.Done()
	return true
end

-- o visual mudou (ou o nível): se ele está em casa e tem alguém perto vendo, se transforma; senão, uma nuvem de poeira e pronto
local function redress(dog: Dog, look: number, far: number): boolean
	local stamp = dog.Body:GetAttribute("Turn")
	local fresh = type(stamp) == "number" and now() - stamp < 1.6
	if fresh and calm(dog) and not dog.Show and not dog.Turn and far < S.Full and not SceneKit.Still() and turnInto(dog, look) then
		return true
	end
	if fresh then
		FX.Puff(frameOf(dog) * CFrame.new(0, 1.5, 0) * CFrame.Angles(math.pi / 2, 0, 0), S.Crash)
	end
	return false
end

function HomeDogs.Stage(): boolean
	local camera = Workspace.CurrentCamera
	for body, dog in dogs do
		if ownerOf(body) == player then
			local near = camera ~= nil and (dog.At - camera.CFrame.Position).Magnitude < S.Full -- de longe ele só troca (redress)
			return near and calm(dog) and not dog.Show and not dog.Turn and SceneKit.Calm() and not SceneKit.Still()
		end
	end
	return false
end

---------------------------------------------------------------------
-- Cada quadro
---------------------------------------------------------------------

-- o que ele mostra: quem corre até o portão ainda corre, quem persegue e está parado rosna
local function actOf(dog: Dog, t: number): (string, number, number?)
	local state = dog.State
	if state == "bark" and dog.Speed > 4 then
		return "run", t, -1
	elseif state == "chase" and dog.Speed < 2.5 and t > 0.3 then
		return "warn", 0.6 + t, nil
	elseif state == "back" and dog.Speed < 1 and t > 0.4 then
		return "look", 9 + t, nil
	elseif state == "down" then
		return "down", t, D.Down - t
	elseif state == "pet" then
		return "pet", t, D.Pet.Seconds - t
	end
	return state, t, nil
end

local function draw(dog: Dog, root: BasePart, clock: number, far: number)
	local body = dog.Body
	local t = math.max(0, now() - (tonumber(body:GetAttribute("Since")) or 0))
	local state = tostring(body:GetAttribute("State") or "home")
	if state ~= dog.State then
		local was = dog.State
		dog.State = state
		changed(dog, state, was, t)
	end
	arrive(dog)
	local health = tonumber(body:GetAttribute("Health")) or 0
	if health < dog.Health then
		dog.Hurt = clock
		flash(dog)
	end
	dog.Health = health

	local at, yaw = follow(dog, root, clock)
	local busy = dog.State ~= "home" and dog.State ~= "sleep"
	if dog.Turn then
		dog.Drawn = clock
		if transform(dog, clock) then
			return
		end
	end
	if not dog.Show and far > S.Full and clock - dog.Drawn < S.Slow then
		return -- de longe, ele se mexe em menos quadros
	end
	if not dog.Show and not busy and far > S.Full * 0.5 and clock - dog.Drawn < S.Slow / 2 then
		return
	end
	local dt = math.clamp(clock - dog.Drawn, 1e-3, 0.25)
	if dog.State == "hold" then
		local hang, toward = grip(dog, at.Y)
		if hang then
			local w = ramp(t, 0, 0.14)
			at, yaw = at:Lerp(hang, w), yaw + turnOf(yaw, toward) * w
		end
	end
	local run = ((at - dog.At) * Vector3.new(1, 0, 1)).Magnitude
	if run > 14 then
		run = 0 -- foi levado, não correu
	end
	dog.Speed += (run / dt - dog.Speed) * math.min(1, dt * 14)
	dog.At, dog.Yaw, dog.Drawn = at, yaw, clock
	if stage(dog, clock) then
		return
	end

	local act, when, left = actOf(dog, t)
	dog.Phase += DogMoves.Stride(dog.Level, dog.State, run, dog.Speed)
	if act ~= dog.Act then
		dog.Act, dog.Old, dog.Mixed = act, dog.Pose, clock
	end
	local pose = DogMoves.Pose(dog.Level, if act == "run" then "bark" else act, when, { Clock = clock, Phase = dog.Phase, Left = left })
	local mix = ramp(clock, dog.Mixed, dog.Mixed + (S.Blend[act] or S.Blend.Else))
	if mix < 1 then
		pose = DogMoves.Mix(dog.Old, pose, mix)
	end
	local ache = clock - dog.Hurt
	if ache < 0.6 then -- levou uma: treme de lado
		pose = table.clone(pose)
		pose.Roll += 15 * math.sin(ache * 38) * math.exp(-7 * ache)
	end
	dog.Pose = pose
	local frame = frameOf(dog)
	local frames = DogMoves.Frames(dog.Level, pose)
	MalaModel.Put(dog.Rig, frame, frames)
	local crown = frame * DogMoves.Crown(dog.Level, frames)
	dog.Head.CFrame = CFrame.new(crown)
	if dog.Cloth then
		if clock > dog.Drop or (dog.State == "home" and t > 1) then
			MalaModel.Drop(dog.Cloth)
			dog.Cloth = nil
		else
			MalaModel.Put(dog.Cloth, frame * DogMoves.Mouth(dog.Level, frames) * CFrame.Angles(math.rad(12 * math.sin(dog.Phase) + 8 * math.sin(clock * 7)), 0, math.rad(9 * math.cos(dog.Phase))), nil, S.Cloth.Bite)
		end
	end

	-- os sons e as figurinhas dele
	if dog.State == "bark" and act ~= "run" then
		local barks = DogMoves.Barks(when)
		if barks > dog.Barks then
			say(dog, "DogBark", 1)
		end
		dog.Barks = barks
	elseif dog.State == "chase" and clock > dog.Voice then
		dog.Voice = clock + 1 + math.random() * 0.8
		say(dog, "DogBark", 0.8)
	end
	if far > S.Full then
		return
	end
	if dog.State == "sleep" and clock > dog.Bubble then
		dog.Bubble = clock + S.Zzz.Gap
		SceneKit.Bubble(crown, "cao_zzz", S.Zzz.Size, 1)
	elseif dog.State == "pet" and clock > dog.Bubble and when > 0.4 then
		dog.Bubble = clock + S.Heart.Gap
		SceneKit.Bubble(frame.Position + Vector3.new(0, DogLook.Rigs[dog.Level].Box[2] * 0.7, 0), "cao_coracao", S.Heart.Size, 1)
	end
	if dog.Speed > S.PawsFrom and clock > dog.Paws and not SceneKit.Low() then
		dog.Paws = clock + S.PawsGap
		FX.Puff(frame * CFrame.new(0, 0.25, DogLook.Rigs[dog.Level].Long * 0.4) * CFrame.Angles(math.rad(40), math.pi, 0), S.Paws)
	end
end

function HomeDogs.Step()
	local camera = Workspace.CurrentCamera
	local folder = Workspace:FindFirstChild("HomeGuards")
	for body, dog in dogs do
		if body.Parent == nil or body.Parent ~= folder then
			drop(dog)
		end
	end
	if not folder or not camera then
		return
	end
	local eye, clock = camera.CFrame.Position, os.clock()
	for _, body in folder:GetChildren() do
		local root = body:FindFirstChild("HumanoidRootPart")
		if not (body:IsA("Model") and root and root:IsA("BasePart")) then
			continue
		end
		local far = (root.Position - eye).Magnitude
		local dog: Dog? = dogs[body]
		if dog then
			local late = not dog.Rig.Made and clock - dog.Born > 3 and FX.Prop(modelOf(dog.Level)) -- o modelo chegou depois dele: troca as peças simples
			if late then
				(late :: Model):Destroy()
			end
			dog.Born = if clock - dog.Born > 3 then clock else dog.Born
			local look = lookOf(body)
			local other = look ~= (if dog.Turn then dog.Turn.To else dog.Level) and not redress(dog, look, far)
			if far > S.Far or other or late then
				local new = dog.New
				drop(dog)
				dog = if far > S.Far then nil else make(body, root)
				if dog and late then
					dog.New = new
				end
			end
		elseif far < S.Near then
			dog = make(body, root)
		end
		if dog then
			local ok, err = pcall(draw, dog, root, clock, far)
			if not ok then
				drop(dog)
				if not warned[tostring(err)] then
					warned[tostring(err)] = true
					warn("[HomeDogs]", err)
				end
			end
		end
	end
	MalaModel.Flush()
end

---------------------------------------------------------------------
-- O dono: adotar e fazer carinho
---------------------------------------------------------------------

-- vai para o lado dele mais perto, ajoelha virado para ele e esfrega a barriga; a câmera desce junto, se a rua está calma
local function pet(dog: Dog)
	local _, root, humanoid = SceneKit.Body()
	if petting or not root or not humanoid then
		return
	end
	if dog.State ~= "home" and dog.State ~= "sleep" then -- tem ladrão, ou ele está tonto
		PanelKit.Toast("DOG_BUSY", "bad")
		return
	end
	petting = true
	local frame = frameOf(dog)
	local side = if frame:PointToObjectSpace(root.Position).X >= 0 then 1 else -1
	local goal = frame * Vector3.new(side * S.Pet.Side, 0, S.Pet.Front)
	local t0 = os.clock()
	humanoid:MoveTo(goal)
	while os.clock() - t0 < S.Pet.Walk and root.Parent and ((root.Position - goal) * Vector3.new(1, 0, 1)).Magnitude > 0.7 do
		task.wait()
	end
	local remotes = ReplicatedStorage:FindFirstChild("Remotes")
	local remote = remotes and remotes:FindFirstChild("HomeGuards")
	local done, ok, why = pcall(function(): (boolean, string?)
		return (remote :: any):InvokeServer("Pet")
	end)
	if not done or not ok then
		petting = false
		if done and type(why) == "string" then
			PanelKit.Toast(why, "bad")
		end
		return
	end
	if root.Parent then
		humanoid:MoveTo(root.Position)
		local flat = Vector3.new(dog.At.X, root.Position.Y, dog.At.Z)
		if (flat - root.Position).Magnitude > 0.5 then
			root.CFrame = CFrame.lookAt(root.Position, flat)
		end
	end
	if SceneKit.Calm() and not SceneKit.Still() then
		local begin = os.clock()
		local c = S.Pet
		Cutscenes.Film(function(): (CFrame?, number?)
			local u = (os.clock() - begin) / D.Pet.Seconds
			if u >= 1 or dog.State ~= "pet" and u > 0.25 then
				return nil, nil
			end
			local eye = Vector3.new(-side * c.Eye[1], c.Eye[2], c.Eye[3]) * (1 - c.Push * u)
			return CFrame.lookAt(frame * eye, frame * Vector3.new(side * c.Look[1], c.Look[2], c.Look[3])), c.Lens
		end, { blend = 0.3, out = 0.35, keep = KEEP })
	end
	task.wait(D.Pet.Seconds)
	petting = false
end

function HomeDogs.Start(open: (() -> ())?)
	if started or not Config.HomeGuards.On then
		return
	end
	started = true
	openPanel = open or openPanel
	ProximityPromptService.PromptTriggered:Connect(function(prompt: ProximityPrompt, who: Player)
		if prompt.Name ~= "KennelPrompt" or who ~= player then
			return
		end
		for body, dog in dogs do
			if body:GetAttribute("HomeDog") == prompt:GetAttribute("PlotIndex") then
				pet(dog)
				return
			end
		end
		openPanel() -- a casinha está vazia
	end)
	RunService.PreRender:Connect(HomeDogs.Step)
end

return HomeDogs
