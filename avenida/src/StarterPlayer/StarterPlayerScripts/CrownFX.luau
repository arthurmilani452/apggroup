--[[
	CrownFX (ModuleScript em StarterPlayer > StarterPlayerScripts): a COROA DA AVENIDA em cada tela (Config.Crown e Config.CrownLook). Quem está com ela
	é o servidor que diz (Game/Crown), nos atributos de ReplicatedStorage.Dispute; aqui só se mostra:
	  • a coroa grande em cima do telhado: gira devagar, sobe e desce um pouco e solta um brilho de vez em quando
	  • trocou de dono: ela se agacha, pula, voa em arco até o outro telhado por cima da praça e assenta. Ninguém perde a câmera por isso
	  • quem ganhou vê o voo de trás dela (Cutscenes.Film, com o PULAR); com "menos movimento", um cartão parado no lugar
	  • a coroinha na cabeça do dono, por cima do cabelo ou do gorro
	  • na hora de ouro, as notas da máquina dele saem douradas (só a cor: quem as faz voar é o MintFX)
	Antes da poeira do pouso, procura o efeito do dono em ReplicatedStorage/VFX, CoroaPousa (docs/animacoes-do-dono.md): com ele, a nossa não sai.
	  CrownFX.Start()                      liga tudo (ClientMain)
	  CrownFX.Won(dados) -> boolean        a entrega que trouxe a coroa ({ From, Count }): a cena. false = agora não dá, fica só o aviso
	  CrownFX.Seat(terreno) -> (CFrame?, número)   onde ela pousa ali, com a frente (+Z) para a praça, e o tamanho
	  CrownFX.Card(parent) -> Frame        o cartão parado (as fotos de conferência usam)
	Sem o modelo (ID 0), a coroa é montada em peças redondas (Shared/DisputeLook).
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local CrownRules = require(Shared:WaitForChild("CrownRules"))
local DisputeLook = require(Shared:WaitForChild("DisputeLook"))
local Locale = require(Shared:WaitForChild("Locale"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local CrownFX = {}

local C, L = Config.Crown, Config.CrownLook
local BIG, SMALL = "CoroaAvenida", "CoroaCabeca"
local TITLE = { Size = 66, Y = 0.8 } -- "A COROA É SUA!": o tamanho e a altura na tela
local POP = 0.4 -- nasce ou muda de lugar sem voar (s)
local PATIENCE = 0.8 -- a entrega e a troca podem chegar uma antes da outra: espera até isto (s)
local FAR = 600 -- com a câmera mais longe que isto (outro bairro, o salão da casa) ela não se mexe (studs)
local localPlayer = Players.LocalPlayer
local random = Random.new()

type Flight = { T0: number, From: Vector3, To: Vector3, Yaw: number, Turn: number, Size: number, Grow: number, Lean: Vector3, Front: Vector3, Landed: boolean }

local folder: Instance? = nil -- ReplicatedStorage.Dispute
local rig: any = nil -- a coroa grande
local dust: ParticleEmitter? = nil
local plot = 0 -- o terreno em que ela está
local foot: Vector3? = nil -- onde o pé dela está agora, sem o balanço
local goal: Vector3?, goalSize = nil, 1 -- onde devia estar, e de que tamanho: a casa que sobe de nível muda os dois
local yaw, size, since, born, sparkAt = 0, 1, 0, 0, 0
local flight: Flight? = nil
local hat: { Rig: any, Head: BasePart, Top: number, User: number }? = nil
local painted: { [BasePart]: Color3 } = setmetatable({}, { __mode = "k" }) :: any -- as notas douradas, com a cor de sempre
local started = false

local function number(name: string): number
	return if folder then tonumber(folder:GetAttribute(name)) or 0 else 0
end

-- um som novo que ainda não subiu toca um parecido que já está no jogo
local function sound(name: string, other: string, at: Vector3?, volume: number?, speed: number?)
	local id = (Config.Sounds :: any)[name]
	FX.Sound(if type(id) == "string" and id ~= "" then name else other, at, volume, speed)
end

---------------------------------------------------------------------
-- Onde ela pousa
---------------------------------------------------------------------

local function plotOf(index: number): Instance?
	local plots = Workspace:FindFirstChild("Plots")
	return if plots then plots:FindFirstChild("Plot" .. index) else nil
end

-- o nível da casa: a que está de pé no terreno (Casa1 a Casa4); sem ela, o do salão
local function levelOf(index: number, at: Instance): number
	local made = at:FindFirstChild("Built")
	for level = #C.Seat, 1, -1 do
		if made and made:FindFirstChild("Casa" .. level) then
			return level
		end
	end
	local homes = Workspace:FindFirstChild("Homes")
	local home = homes and homes:FindFirstChild("Home" .. index)
	return math.clamp(tonumber(home and home:GetAttribute("Level")) or 1, 1, #C.Seat)
end

function CrownFX.Seat(index: number): (CFrame?, number)
	local at = plotOf(index)
	local anchors = at and at:FindFirstChild("Anchors")
	local door = anchors and anchors:FindFirstChild("Door")
	if not (at and anchors and anchors:IsA("BasePart") and door and door:IsA("Attachment")) then
		return nil, 1
	end
	local seat = C.Seat[levelOf(index, at)]
	return anchors.CFrame * CFrame.new(door.Position.X, seat[1], door.Position.Z + seat[2]), seat[3]
end

-- a frente do modelo é -Z: virada para a praça, que é o +Z do terreno
local function yawOf(seat: CFrame): number
	local front = seat.LookVector
	return math.atan2(front.X, front.Z)
end

---------------------------------------------------------------------
-- A coroa grande
---------------------------------------------------------------------

-- achatada: mais baixa e mais larga, do mesmo tanto de ouro. As peças do modelo não têm giro próprio, então cada uma estica direito; as da reserva
-- (que são giradas) só mudam de lugar
local function put(at: CFrame, scale: number, squash: number)
	if math.abs(squash - 1) < 0.004 then
		MalaModel.Put(rig, at, nil, scale)
		MalaModel.Flush()
		return
	end
	local wide = scale / math.sqrt(squash)
	local stretch = Vector3.new(wide, scale * squash, wide)
	local frames = table.create(#rig.Parts)
	for i, part in rig.Parts do
		local rest: CFrame = rig.Rest[i]
		part.Size = if rig.Made then rig.Sizes[i] * stretch else rig.Sizes[i] * scale
		frames[i] = at * CFrame.new(rest.Position * stretch) * rest.Rotation
	end
	rig.Scale = -1 -- o próximo Put acerta os tamanhos de volta
	Workspace:BulkMoveTo(rig.Parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
end

local function build()
	rig = MalaModel.New(BIG, FX.Folder(), DisputeLook)
	if not rig then
		return
	end
	local cloud = FX.Block(FX.Folder(), Vector3.new(11, 8, 11), { 255, 255, 255 })
	cloud.Name, cloud.Transparency = "CrownDust", 1
	local S = L.Spark
	local e = Instance.new("ParticleEmitter")
	e.Texture, e.Rate, e.LightEmission = S.Texture, 0, 1
	e.Lifetime, e.Speed = NumberRange.new(S.Life[1], S.Life[2]), NumberRange.new(S.Speed[1], S.Speed[2])
	e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.35, S.Size), NumberSequenceKeypoint.new(1, 0) })
	e.Color, e.ZOffset = ColorSequence.new(Color3.new(1, 1, 1), SceneKit.Color(S.Color)), 1
	e.Shape, e.ShapeStyle = Enum.ParticleEmitterShape.Box, Enum.ParticleEmitterShapeStyle.Surface
	e.Parent = cloud
	dust = e
end

local function drop()
	MalaModel.Drop(rig)
	if dust and dust.Parent then
		dust.Parent:Destroy()
	end
	rig, dust, foot, goal, flight, plot = nil, nil, nil, nil, nil, 0
end

local function land(f: Flight)
	f.Landed = true
	local at = CFrame.new(f.To + Vector3.new(0, 0.6 * f.Grow, 0))
	if not FX.Template("CoroaPousa", at) then
		FX.Puff(at * CFrame.Angles(math.pi / 2, 0, 0), L.Land)
	end
	sound("CrownLand", "Grab_Lendario", f.To, 0.8)
end

-- a cada quadro: onde ela está, de que tamanho e quanto achatada
local function step(dt: number)
	local camera = Workspace.CurrentCamera
	if not (rig and foot and camera) then
		return
	end
	local now, still = os.clock(), SceneKit.Still()
	local at, scale, squash, turn, lean = foot, size, 1, yaw, CFrame.identity
	local f = flight
	if f then
		local t = now - f.T0
		local u, flat, spun = CrownRules.Fly(t)
		local x, y, z = CrownRules.Arc(f.From.X, f.From.Y, f.From.Z, f.To.X, f.To.Y, f.To.Z, u)
		at, squash = Vector3.new(x, y, z), flat
		scale = f.Size + (f.Grow - f.Size) * spun
		turn = f.Yaw + f.Turn * spun
		lean = CFrame.fromAxisAngle(f.Lean, math.rad(L.Lean) * math.sin(math.pi * u))
		if dust then
			dust.Rate = if u > 0 and u < 1 then (if SceneKit.Low() then L.Trail.Low else L.Trail.Rate) else 0
		end
		if u >= 1 and not f.Landed then
			land(f)
		end
		foot, size = at, scale
		if t >= C.Fly then
			flight, since, sparkAt = nil, now, now + L.Spark.Every
			foot, yaw, size = f.To, f.Yaw + f.Turn, f.Grow
		end
	elseif (at - camera.CFrame.Position).Magnitude > FAR then
		return
	else
		-- a casa subiu de nível: a coroa vai para o telhado novo sem pressa
		if goal then
			local k = 1 - math.exp(-5 * dt)
			foot, size = at:Lerp(goal, k), size + (goalSize - size) * k
			at, scale = foot :: Vector3, size
		end
		if not still then
			at += Vector3.new(0, L.Bob[1] * math.sin((now - since) * 2 * math.pi / L.Bob[2]), 0)
			turn += (now - since) * L.Spin
		end
		if dust and now > sparkAt then
			sparkAt = now + L.Spark.Every * random:NextNumber(0.6, 1.4)
			if not (still or SceneKit.Low()) then
				dust:Emit(1)
			end
		end
	end
	local k = math.clamp((now - born) / POP, 0, 1)
	if k < 1 and not still then -- nasce crescendo e passa um pouco do tamanho
		scale *= math.max(0.02, 1 + 2.7 * (k - 1) ^ 3 + 1.7 * (k - 1) ^ 2)
	end
	put(CFrame.new(at) * lean * CFrame.Angles(0, turn, 0), scale, squash)
	if dust and dust.Parent then
		(dust.Parent :: BasePart).CFrame = CFrame.new(at + Vector3.new(0, 4.4 * scale, 0))
	end
end

-- a coroa mudou de telhado. first = a pessoa acabou de entrar: ela já está lá
local function moved(first: boolean?)
	local to = number("Crown")
	local seat, grow = CrownFX.Seat(to)
	if to <= 0 or not seat then
		if to <= 0 then
			drop()
		end
		return
	end
	if not rig then
		build()
	end
	if not rig then
		return
	end
	local now, from = os.clock(), if plot > 0 then plot else number("CrownFrom")
	local start, was = CrownFX.Seat(from)
	plot, goal, goalSize = to, seat.Position, grow
	if first or from <= 0 or from == to or not start or SceneKit.Still() then
		flight, foot, size, yaw, since, born = nil, seat.Position, grow, yawOf(seat), now, now
		if dust then
			dust.Rate = 0
		end
		return
	end
	local a, b = foot or start.Position, seat.Position
	local way = Vector3.new(b.X - a.X, 0, b.Z - a.Z)
	way = if way.Magnitude > 1 then way.Unit else -seat.LookVector
	local here = yaw + (now - since) * L.Spin
	local left = (yawOf(seat) - here) % (2 * math.pi) -- acaba com uma das máscaras para a praça
	flight = {
		T0 = now, From = a, To = b, Yaw = here, Turn = left + 2 * math.pi * L.Turns, Size = if foot then size else was, Grow = grow,
		Lean = Vector3.yAxis:Cross(way), Front = -seat.LookVector, Landed = false,
	}
	born = 0
	sound("CrownFly", "Flight", a, 0.8)
end

---------------------------------------------------------------------
-- A cena de quem ganhou
---------------------------------------------------------------------

local function title(screen: ScreenGui)
	local holder = UI.create("Frame", {
		Name = "CrownTitle", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, TITLE.Y), Size = UDim2.fromOffset(TITLE.Size * 13, TITLE.Size * 1.9), BackgroundTransparency = 1,
		ZIndex = 6, Parent = screen,
	})
	for i, key in { "CROWN_MINE", "CROWN_MINE_WHY" } do
		UI.label({
			Name = if i == 1 then "Big" else "Why", AnchorPoint = Vector2.new(0.5, i - 1), Position = UDim2.fromScale(0.5, i - 1), Size = UDim2.fromScale(1, if i == 1 then 0.64 else 0.32), Text = Locale.T(key),
			Font = UI.TitleFont, TextColor3 = if i == 1 then UI.Colors.Gold else Color3.new(1, 1, 1), StrokeThickness = if i == 1 then 5 else 3.5, TextScaled = true, Parent = holder,
		})
	end
	local scale, camera = UI.autoScale(holder), Workspace.CurrentCamera
	if camera then -- na tela em pé ele cabe inteiro
		holder.Size = UDim2.fromOffset(math.min(TITLE.Size * 13, 0.94 * camera.ViewportSize.X / math.max(0.1, scale.Scale)), TITLE.Size * 1.9)
	end
	UI.popIn(holder)
end

-- "menos movimento": a coroa parada num cartão, no meio da tela
function CrownFX.Card(parent: Instance): Frame
	local K = L.Card
	local card = UI.create("Frame", {
		Name = "CrownCard", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(K.W, K.H), BackgroundColor3 = Color3.fromHex("#181E3E"), Active = true, Parent = parent,
	}, { UI.corner(34), UI.border(UI.Colors.Gold, 6) })
	UI.autoScale(card)
	MalaModel.Picture(card, BIG, { AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0.03), Size = UDim2.fromOffset(K.W * 0.6, K.H * 0.6), ZIndex = 2 }, nil, DisputeLook, CFrame.lookAt(Vector3.zero, Vector3.new(0.25, -0.2, 1)))
	for i, key in { "CROWN_MINE", "CROWN_MINE_WHY" } do
		UI.label({
			Name = if i == 1 then "Big" else "Why", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, if i == 1 then 0.64 else 0.83), Size = UDim2.fromScale(0.9, if i == 1 then 0.19 else 0.12), Text = Locale.T(key),
			Font = UI.TitleFont, TextColor3 = if i == 1 then UI.Colors.Gold else Color3.new(1, 1, 1), StrokeThickness = 3, TextScaled = true, ZIndex = 3, Parent = card,
		})
	end
	return card
end

local function still(): boolean
	local gui = UI.create("ScreenGui", { Name = "SceneCrown", DisplayOrder = Config.Cutscenes.DisplayOrder, IgnoreGuiInset = true, ResetOnSpawn = false, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = localPlayer:WaitForChild("PlayerGui") })
	CrownFX.Card(gui)
	local t0, gone = os.clock(), false
	local link = UserInputService.InputBegan:Connect(function(input)
		local kind = input.UserInputType
		gone = gone or (os.clock() - t0 > 0.5 and (kind == Enum.UserInputType.Touch or kind == Enum.UserInputType.MouseButton1 or input.KeyCode == Enum.KeyCode.ButtonB))
	end)
	task.spawn(function()
		while not gone and os.clock() - t0 < L.Card.Stay do
			task.wait()
		end
		link:Disconnect()
		gui:Destroy()
	end)
	return true
end

function CrownFX.Won(_: any): boolean
	local t0 = os.clock()
	-- o malote ainda está saindo das costas, e a troca pode chegar logo depois da entrega
	while os.clock() - t0 < PATIENCE and not (SceneKit.Calm() and (flight or SceneKit.Still())) do
		task.wait()
	end
	if not SceneKit.Calm() or SceneKit.Busy() then
		return false
	elseif SceneKit.Still() then
		return still()
	end
	local f = flight
	if not f then
		return false
	end
	local from, to, front = { f.From.X, f.From.Y, f.From.Z }, { f.To.X, f.To.Y, f.To.Z }, { f.Front.X, f.Front.Z }
	return Cutscenes.Film(function()
		local t = os.clock() - f.T0
		if t >= C.Scene or (flight ~= f and not f.Landed) then
			return nil
		end
		local x, y, z, lx, ly, lz, lens = CrownRules.Chase(from, to, front, t)
		return CFrame.lookAt(Vector3.new(x, y, z), Vector3.new(lx, ly, lz)), lens
	end, { blend = 0, out = L.Out, setup = title, keep = { AvenidaCinema = true } })
end

---------------------------------------------------------------------
-- A coroinha na cabeça
---------------------------------------------------------------------

-- a altura do que está na cabeça (cabelo, gorro, chapéu), a partir do meio dela. Asa, brinco e mochila não contam
local function topOf(character: Model, head: BasePart): number
	local bare = head.Size.Y / 2
	local top = bare
	for _, thing in character:GetChildren() do
		local handle = if thing:IsA("Accessory") then thing:FindFirstChild("Handle") else nil
		if handle and handle:IsA("BasePart") and handle.Transparency < 0.9 then
			local at = head.CFrame:PointToObjectSpace(handle.Position)
			if math.abs(at.X) < head.Size.X * 0.45 and math.abs(at.Z) < head.Size.Z * 0.75 and at.Y > -0.35 * head.Size.Y then
				top = math.max(top, at.Y + handle.Size.Y / 2)
			end
		end
	end
	return math.min(top, bare + L.Head.Tall)
end

local function undress()
	if hat then
		MalaModel.Drop(hat.Rig)
		hat = nil
	end
end

local function wear()
	local id = number("CrownUser")
	local who = if id > 0 and not flight and rig then Players:GetPlayerByUserId(id) else nil
	local character, _, humanoid = SceneKit.Body(who or nil)
	local head = if who and character and humanoid then character:FindFirstChild("Head") else nil
	if not (who and character and head and head:IsA("BasePart")) then
		undress()
		return
	end
	local top = topOf(character, head)
	local now = hat
	if now and (now.Head ~= head or now.User ~= id or math.abs(now.Top - top) > 0.06 or not now.Rig.Model.Parent) then
		undress()
		now = nil
	end
	if not now then
		local new = MalaModel.New(SMALL, FX.Folder(), DisputeLook)
		if not new then
			return
		end
		local scale = L.Head.Scale * math.clamp(math.max(head.Size.X, head.Size.Z) / L.Head.Base, 0.7, 2)
		MalaModel.Weld(new, head, CFrame.new(0, top - L.Head.Sink * scale, 0) * CFrame.Angles(0, 0, math.rad(L.Head.Tilt)), scale)
		now = { Rig = new, Head = head, Top = top, User = id }
		hat = now
	end
	-- escondida a pessoa (a caixa, a lixeira, a câmera dentro da cabeça), a coroa some junto
	local gone = head.Transparency > 0.9 or character:GetAttribute("Hidden") == true
	local veil = if gone then 1 else head.LocalTransparencyModifier
	for _, part in (now :: any).Rig.Parts do
		part.LocalTransparencyModifier = veil
	end
end

---------------------------------------------------------------------
-- As notas de ouro
---------------------------------------------------------------------

-- a mesma cor, em ouro: o claro continua claro e o escuro continua escuro
local function golden(color: Color3): Color3
	local _, s, v = color:ToHSV()
	return Color3.fromHSV(L.Gold[1], math.max(s, L.Gold[2]), math.max(v, L.Gold[3]))
end

local function gild()
	local want: { [BasePart]: Color3 } = {} -- com a cor de sempre de cada uma
	local at = if plot > 0 and number("CrownGold") > Workspace:GetServerTimeNow() then plotOf(plot) else nil
	local made = at and at:FindFirstChild("Built")
	local mint = made and made:FindFirstChild("Mint")
	local anchor = mint and mint:FindFirstChild("Anchor")
	local back: { [string]: Color3 } = {} -- [o ouro] = a cor de onde ele veio: a cópia feita de uma nota já dourada nasce dourada
	if mint and anchor and anchor:IsA("BasePart") then
		for _, part in mint:GetDescendants() do
			if part:IsA("BasePart") and string.sub(part.Name, 1, 5) == "Nota_" then
				local plain = painted[part] or part.Color
				want[part], back[golden(plain):ToHex()] = plain, plain
			end
		end
		-- as cópias que voam ficam na pasta de cada máquina (MintView): a desta é a que está em cima dela
		for _, view in FX.Folder():GetChildren() do
			local shine = if view.Name == "MintView" then view:FindFirstChild("Shine") else nil
			if shine and shine:IsA("BasePart") and (shine.Position - anchor.Position).Magnitude < 16 then
				for _, part in view:GetChildren() do
					if part:IsA("BasePart") and part.Name == "Bill" then
						want[part] = painted[part] or back[part.Color:ToHex()] or part.Color
					end
				end
			end
		end
	end
	for part, color in painted do
		if not want[part] then
			part.Color = color
			painted[part] = nil
		end
	end
	for part, plain in want do
		if not painted[part] then
			painted[part], part.Color = plain, golden(plain)
		end
	end
end

---------------------------------------------------------------------

function CrownFX.Start()
	if started or not C.On then
		return
	end
	started = true
	folder = ReplicatedStorage:WaitForChild("Dispute", 60)
	if not folder then
		return
	end
	Workspace:WaitForChild("Plots", 60)
	local function guard(name: string, what: () -> ())
		local ok, err = pcall(what)
		if not ok then
			warn("[CrownFX]", name, err)
		end
	end
	guard("primeira", function()
		moved(true)
	end);
	(folder :: Instance):GetAttributeChangedSignal("CrownAt"):Connect(function() -- o último que o servidor escreve: os outros já chegaram
		guard("troca", moved)
	end)
	RunService.PreRender:Connect(function(dt)
		if rig then
			local ok, err = pcall(step, dt)
			if not ok then
				warn("[CrownFX]", err)
				drop() -- a volta de baixo monta de novo, sem repetir o erro a cada quadro
			end
		end
	end)
	while true do
		guard("telhado", function()
			local seat, want = CrownFX.Seat(plot)
			if seat then
				goal, goalSize = seat.Position, want
			end
		end)
		guard("cabeça", wear)
		guard("notas", gild)
		if number("Crown") > 0 and not rig then
			guard("de novo", function()
				moved(true)
			end)
		end
		task.wait(L.Head.Check)
	end
end

return CrownFX
