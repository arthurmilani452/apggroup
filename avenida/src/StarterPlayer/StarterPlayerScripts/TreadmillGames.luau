--[[
	TreadmillGames (ModuleScript em StarterPlayer > StarterPlayerScripts): os mini-jogos da esteira, em 3D, em cima da lona.
	O servidor (Game/TreadmillReferee) decide quando vem um e confere cada toque; aqui a tela monta o MESMO jogo com a mesma semente
	(Shared/TreadmillPlay) e desenha: o atributo Game do modelo da esteira diz qual é. Os números são do Config.TreadmillPlay e do Config.FX.TreadmillPlay.
	  • PULA!: cone, chinelo gigante, casca de banana e o caramelo dormindo vêm quicando pela lona. Pisou na faixa de pedestre, pula: barra de
	    espaço, A do controle, o botão de pular ou um toque em qualquer lugar livre da tela. Errou, o cone vira chapéu, o chinelo dá na cara, a casca
	    escorrega e o caramelo, que dormia, acorda e sai pulando. Ninguém perde nada e a corrida continua;
	  • PEGA!: notas, coxinhas e moedas em três faixas, e o boleto para desviar: A e D ou as setas, o direcional ou a alavanca do controle, tocar (ou
	    arrastar o dedo) para um lado. Aqui o lado não sai da esteira; puxar para trás por um instante sai;
	  • LASER!: feixes de museu: o de baixo pula (metade de cima da tela, W, seta, espaço, alavanca), o de cima abaixa (metade de baixo, S, Ctrl);
	  • COFRE!: o cofre sobe na frente dele e o ponteiro roda: um toque no verde abre cada trava;
	  • CHINELADA!: os guardas põem a cabeça para fora dos bueiros do palco: tocar neles (ou apontar com a alavanca e A) joga a chinela;
	  • PILHA!: o guindaste balança a sacola em cima do caminhãozinho: um toque solta, e a câmera sobe junto com a pilha.
	    O cenário destes quatro é do TreadmillStage; aqui ficam o placar, a câmera e os toques dos seis;
	  • quem está perto vê tudo na esteira do vizinho, um tiquinho atrasado (Late), com o boneco dele pulando na hora certa (atributo Act).
	O que se escreve fica todo no placar da própria esteira, em 3D (Toys.Board): ele sobe num poste, vira de frente para quem olha, mostra
	o nome do jogo com o 3, 2, 1, conta os acertos (3/6) e, no fim, diz PERFEITO! ou RECORDE!, com a medalha do lado. Em volta do corredor não tem texto
	nenhum: o resto é o boneco, as coisas, as faíscas e o som. O som é só resposta a ele, curto e baixo: nada toca sozinho nem fica tocando. Nada aqui
	decide prêmio: quem enche a barra é o servidor.
	  TreadmillGames.Start(screenGui)
	  TreadmillGames.Busy(model) -> boolean          tem um jogo nessa esteira agora (o quadro dos jogos desce)
	  TreadmillGames.Hold(model) -> (busy, x?, z?)   para a TreadmillRun: busy = o pulo agora é do jogo, não de sair; x e z = onde segurar o corredor,
	                                                 no frame da esteira (nil: no meio da lona)
]]

local ContextActionService = game:GetService("ContextActionService")
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BeltClips = require(Shared:WaitForChild("BeltClips"))
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local Config = require(Shared:WaitForChild("Config"))
local HudLayout = require(Shared:WaitForChild("HudLayout"))
local Locale = require(Shared:WaitForChild("Locale"))
local Play = require(Shared:WaitForChild("TreadmillPlay"))
local Sets = require(Shared:WaitForChild("TreadmillSets"))
local Toys = require(Shared:WaitForChild("TreadmillToys"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local FX = require(script.Parent:WaitForChild("FX"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local TreadmillFX = require(script.Parent:WaitForChild("TreadmillFX"))
local TreadmillParts = require(script.Parent:WaitForChild("TreadmillParts"))
local TreadmillStage = require(script.Parent:WaitForChild("TreadmillStage"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local TreadmillGames = {}

for name, clip in BeltClips do -- o pulinho, o tropeço e a troca de faixa entram no BodyClips: o BodyAnim acha pelo nome
	BodyClips.Clips[name] = clip
end

local P, V = Config.TreadmillPlay, Config.FX.TreadmillPlay
local CUES = Config.FX.TreadmillSets.Cues
local BELT = Config.PlotLook.Treadmill.Belt
local BAR = Config.FX.Treadmill.Bar
local C = UI.Colors
local LENS = 70 -- a lente de sempre do Roblox
local JUMP, KEYS, LENS_STEP = "AvenidaEsteiraPulo", "AvenidaEsteiraTeclas", "AvenidaEsteiraCamera"
local WORDS = {
	Hop = "TREAD_PLAY_HOP", Catch = "TREAD_PLAY_CATCH", Laser = "TREAD_PLAY_LASER", Safe = "TREAD_PLAY_SAFE", Slap = "TREAD_PLAY_SLAP", Stack = "TREAD_PLAY_STACK",
}
-- a plaquinha de como joga: { teclado e mouse, com o dedo, com o controle }; o que falta é igual ao primeiro
local TIPS: { [string]: { string } } = {
	Hop = { "TREAD_TIP_HOP", "TREAD_TIP_HOP_TOUCH" },
	Catch = { "TREAD_TIP_CATCH", "TREAD_TIP_CATCH_TOUCH", "TREAD_TIP_CATCH_PAD" },
	Laser = { "TREAD_TIP_LASER", "TREAD_TIP_LASER_TOUCH", "TREAD_TIP_LASER_PAD" },
	Safe = { "TREAD_TIP_SAFE" }, Slap = { "TREAD_TIP_SLAP" }, Stack = { "TREAD_TIP_STACK" },
}
-- para onde cada tecla aponta na tela: { lado (-1 esquerda), altura (1 = em cima) }
local WAYS: { [Enum.KeyCode]: { number } } = {
	[Enum.KeyCode.A] = { -1, 0 }, [Enum.KeyCode.Left] = { -1, 0 }, [Enum.KeyCode.DPadLeft] = { -1, 0 },
	[Enum.KeyCode.D] = { 1, 0 }, [Enum.KeyCode.Right] = { 1, 0 }, [Enum.KeyCode.DPadRight] = { 1, 0 },
	[Enum.KeyCode.W] = { 0, 1 }, [Enum.KeyCode.Up] = { 0, 1 }, [Enum.KeyCode.DPadUp] = { 0, 1 },
	[Enum.KeyCode.S] = { 0, -1 }, [Enum.KeyCode.Down] = { 0, -1 }, [Enum.KeyCode.DPadDown] = { 0, -1 },
	[Enum.KeyCode.LeftControl] = { 0, -1 }, [Enum.KeyCode.C] = { 0, -1 }, [Enum.KeyCode.ButtonB] = { 0, -1 },
}
local BACK = { [Enum.KeyCode.S] = true, [Enum.KeyCode.Down] = true, [Enum.KeyCode.DPadDown] = true }
local turnBy, fromRows, make = TreadmillParts.Turn, TreadmillParts.FromRows, TreadmillParts.Make

type Piece = {
	item: any, body: Model, lift: number, scale: number, shadow: BasePart, landed: number,
	grown: boolean, taken: number?, worn: number?, from: CFrame,
}
-- um texto no placar: x = onde fica o meio dele, fit = quanto encolheu para caber
type Sign = { glyphs: any, spec: any, x: number, fit: number, born: number, till: number, made: { [number]: Model }, sizes: { [number]: number } }
type Board = { plate: Model, bulbs: { BasePart }, post: BasePart, elbow: BasePart, arm: BasePart, size: number, beat: number, lit: { number }?, flash: number, tone: { number }? }
type Show = {
	model: Model, frame: CFrame, id: number, game: any, start: number, mine: boolean, runner: Player?, folder: Folder,
	presses: { any }, played: number, pieces: { [number]: Piece }, used: { [number]: boolean }, judged: number, hits: number, combo: number,
	signs: { Sign }, board: Board?, beside: number, marks: { BasePart }, count: number?, went: boolean, cheered: boolean, look: number, -- beside: o lugar do 3, 2, 1
	best: number, stage: TreadmillStage.Stage?, act: any, -- best: o recorde de antes; stage: o cenário, nos quatro novos; act: os toques do vizinho, como vieram
}
-- a câmera do jogo: yaw, lift = de que lado do centro at ela fica (radianos, no frame da esteira); home = de onde a pessoa olhava; w = quanto já é nossa
type Ride = {
	frame: CFrame, yaw: number, lift: number, far: number, lens: number, at: Vector3, home: { number }?, w: number, goal: number, rate: number, last: Vector3?, center: Vector3, dist: number,
	up: number, -- up: quanto o centro já subiu com a pilha
}

local player = Players.LocalPlayer
local gui: ScreenGui? = nil
local tip: TextLabel? = nil
local shield: TextButton? = nil -- com o dedo, nos que têm lado: segura o toque para a câmera não girar junto (a área do direcional fica livre)
local remote: RemoteEvent? = nil
local shows: { [Model]: Show } = {}
local ended: { [Model]: number } = {} -- o jogo que já acabou de desenhar: não volta enquanto o atributo não muda
local runaways: { { body: Model, from: Vector3, side: Vector3, t0: number, low: { number } } } = {}
local ghosts: { [Model]: { [any]: number } } = {} -- quem está quase transparente e como cada peça dele era
local own: Show? = nil
local pulled = 0
local quietTill = 0
local holding = false -- o pulo do Roblox está preso
local backSince: number? = nil -- a tecla de voltar está apertada desde (no LASER! e na CHINELADA! ela é do jogo: só sai quem segura)
local jumpGone: GuiObject? = nil -- o botão de pular do celular, escondido
local askedAt = 0
local seen: { [string]: number } = {}
local tipTill = 0
local ride: Ride? = nil
local fingers: { [any]: { x: number, y: number, at: number, stick: boolean, done: boolean } } = {}
local stick = { dir = 0, again = 0, row = 0 }
local aimed: { side: number, row: number, ring: BasePart }? = nil -- CHINELADA! no controle e nas teclas: o bueiro da vez
local random = Random.new()

local function clockNow(): number
	return workspace:GetServerTimeNow()
end

local function lowGfx(): boolean
	return player:GetAttribute("LowGfx") == true
end

local function color(rgb: { number }): Color3
	return Color3.fromRGB(rgb[1], rgb[2], rgb[3])
end

local function smooth(u: number): number
	return u * u * (3 - 2 * u)
end

-- passa um pouco do tamanho e volta
local function spring(u: number): number
	local k = u - 1
	return if u >= 1 then 1 else 1 + 2.7 * k * k * k + 1.7 * k * k
end

local function bodyOf(show: Show): (Model?, BasePart?, BasePart?)
	local character = show.runner and show.runner.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local head = character and character:FindFirstChild("Head")
	return character, if root and root:IsA("BasePart") then root else nil, if head and head:IsA("BasePart") then head else nil
end

---------------------------------------------------------------------
-- O que tem em volta: a esteira mora do lado de fora da base, com muro, chão de outra altura e gente passando
---------------------------------------------------------------------

local function personOf(part: Instance): Model?
	local model = part:FindFirstAncestorOfClass("Model")
	while model and not model:FindFirstChildOfClass("Humanoid") do
		model = model:FindFirstAncestorOfClass("Model")
	end
	return model
end

-- onde a linha bate em coisa firme: a mesma regra do golpe e do tiro (o que colide e não é invisível). A esteira, o que o jogo desenha, gente e o
-- que anda solto não contam: quem passa na rua não mexe na câmera de ninguém
local function firm(show: Show, from: Vector3, ray: Vector3): Vector3?
	local params = RaycastParams.new()
	params.RespectCanCollide = true
	local skip: { Instance } = { show.model, show.folder }
	for _ = 1, 12 do
		params.FilterDescendantsInstances = skip
		local hit = workspace:Raycast(from, ray, params)
		if not hit then
			return nil
		end
		local part = hit.Instance :: BasePart
		local who = personOf(part)
		if not who and part.Anchored and part.Transparency < Config.Combat.SeeThrough then
			return hit.Position
		end
		table.insert(skip, who or part)
	end
	return nil
end

-- a altura do chão embaixo de um ponto; sem chão nenhum, a do pé da esteira
local function ground(show: Show, at: Vector3): number
	local hit = firm(show, at + Vector3.new(0, 3, 0), Vector3.new(0, -16, 0))
	return if hit then hit.Y else show.frame.Position.Y
end

local function ghost(who: Model, on: boolean)
	local old, alpha = ghosts[who], V.Crowd.Alpha
	if on and not old then
		local list: { [any]: number } = {}
		for _, d in who:GetDescendants() do
			if (d:IsA("BasePart") or d:IsA("Decal")) and d.LocalTransparencyModifier < alpha then
				list[d], d.LocalTransparencyModifier = d.LocalTransparencyModifier, alpha
			end
		end
		ghosts[who] = list
	elseif old and not on then
		ghosts[who] = nil
		for d, was in old do
			if d.LocalTransparencyModifier == alpha then -- outra coisa mexeu nele no meio: fica como ela deixou
				d.LocalTransparencyModifier = was
			end
		end
	end
end

-- quem para entre a câmera e a lona de quem está jogando
local function clearCrowd(show: Show?, camera: Camera)
	local aspect = camera.ViewportSize.X / math.max(1, camera.ViewportSize.Y)
	local near: { [Model]: boolean } = {}
	for _, other in if show then Players:GetPlayers() else {} do
		local who = if other ~= player then other.Character else nil
		local root = who and who:FindFirstChild("HumanoidRootPart")
		if show and who and root and root:IsA("BasePart") then
			local at = show.frame:PointToObjectSpace(root.Position)
			near[who] = math.abs(at.Y) < 12 and Play.InTheWay(show.game.Kind, aspect, show.look, at.X, at.Z)
			ghost(who, near[who])
		end
	end
	for who in table.clone(ghosts) do
		if not near[who] then
			ghost(who, false)
		end
	end
end

---------------------------------------------------------------------
-- As peças: o que vem pela lona e as letras do placar
---------------------------------------------------------------------

local function newPiece(show: Show, item: any): Piece
	local body, lift, scale = make(item.Thing)
	body.Name = "Coisa" .. item.Thing
	body.Parent = show.folder
	local shadow = FX.Block(show.folder, Vector3.new(0.03, 1, 1), { 14, 14, 22 }, Enum.PartType.Cylinder)
	shadow.Name = "Sombra"
	shadow.Transparency = 1
	return {
		item = item, body = body, lift = lift, scale = scale, shadow = shadow, landed = 0, grown = false, taken = nil, worn = nil, from = show.frame,
	}
end

local function dropPiece(show: Show, n: number, keep: boolean?)
	local piece = show.pieces[n]
	if piece then
		show.pieces[n] = nil
		show.used[n] = true
		piece.shadow:Destroy()
		if not keep then
			piece.body:Destroy()
		end
	end
end

local function up(at: Vector3): CFrame
	return CFrame.new(at) * CFrame.Angles(math.pi / 2, 0, 0)
end

-- joga a coisa para longe (fora da lona), rodando
local function toss(show: Show, n: number, velocity: Vector3, spin: number)
	local piece = show.pieces[n]
	if piece then
		dropPiece(show, n, true)
		local from, way = piece.body:GetPivot(), show.frame:VectorToWorldSpace(velocity)
		local low = ground(show, from.Position + Vector3.new(way.X, 0, way.Z) * 0.8) -- onde ela vai cair
		FX.Toss(piece.body, from, way, Vector3.new(random:NextNumber(-spin, spin), random:NextNumber(-spin, spin), random:NextNumber(-spin, spin)), 1.1, low + 0.2)
	end
end

-- o caramelo levanta e vai embora pulando para o lado da câmera (ahead: um pouco para a frente, < 0, ou para trás da esteira)
local function runAway(show: Show, n: number, ahead: number)
	local piece = show.pieces[n]
	if piece then
		dropPiece(show, n, true)
		local side = show.frame:VectorToWorldSpace(Vector3.new(ahead, 0, show.look)).Unit * 8.5
		local from = piece.body:GetPivot().Position - Vector3.new(0, piece.lift, 0)
		table.insert(runaways, { body = piece.body, from = from, side = side, t0 = os.clock(), low = { from.Y, ground(show, from + side / 2), ground(show, from + side) } })
	end
end

local function stepRunaways()
	for i = #runaways, 1, -1 do
		local dog = runaways[i]
		local u = (os.clock() - dog.t0) / 1.1
		if u >= 1 or not dog.body.Parent then
			if dog.body.Parent then
				FX.Puff(up(dog.body:GetPivot().Position), V.Dust)
			end
			dog.body:Destroy()
			table.remove(runaways, i)
		else
			local leg, hop = if u < 0.5 then 1 else 2, (u * 2) % 1 -- dois pulos compridos: o primeiro passa por cima da beirada
			local flat = dog.from + dog.side * u
			local y = dog.low[leg] + (dog.low[leg + 1] - dog.low[leg]) * hop + math.sin(hop * math.pi) * (if leg == 1 then 2.6 else 1.4)
			local at = Vector3.new(flat.X, y, flat.Z)
			dog.body:PivotTo(CFrame.lookAt(at, at + dog.side) * CFrame.Angles(math.rad(20) * math.cos(hop * math.pi), 0, 0))
		end
	end
end

-- escreve no placar, com o meio em x; medal (1 a 3) = com a medalha do lado
local function write(show: Show, text: string, spec: any, tone: { number }, born: number, till: number, x: number, medal: number?)
	local look = table.clone(spec)
	look.Color = tone
	local shape = Toys.Text(UI.upper(text), look)
	if medal and medal > 0 then
		shape = Toys.WithMedal(shape, medal, spec.Tall)
	end
	table.insert(show.signs, { glyphs = shape.Glyphs, spec = spec, x = x, fit = math.min(1, V.Board.Room / shape.Width), born = born, till = till, made = {}, sizes = {} })
end

-- até quando o que está escrito fica: o placar desce no fim do jogo
local function lastLook(show: Show): number
	return Play.EndsAt(show.game, show.presses) - V.Board.Rise
end

local function wipe(show: Show, t: number)
	for _, sign in show.signs do
		sign.till = math.min(sign.till, t - 1)
	end
end

local function blink(show: Show, t: number, tone: { number })
	if show.board then
		show.board.flash, show.board.tone = t, tone
	end
end

-- quantos já foram: o número pula a cada acerto
local function tally(show: Show, t: number, tone: { number }?)
	wipe(show, t)
	write(show, show.hits .. "/" .. show.game.Good, V.Score, V.Score.Color, t, lastLook(show), 0)
	if tone then
		blink(show, t, tone)
	end
end

local function buildBoard(show: Show)
	local B, L = V.Board, V.Lamp
	local rows, lights = Toys.Board(B)
	local plate, bulbs = fromRows(rows), {}
	plate.Name = "Placar"
	for _, row in if lowGfx() then {} else lights do
		local bulb = FX.Block(plate, Vector3.new(row.Size[1], row.Size[2], row.Size[3]), row.Color, Enum.PartType.Ball)
		bulb.Name, bulb.Material = "Lampada", Enum.Material.Neon
		bulb.CFrame = CFrame.new(row.At[1], row.At[2], row.At[3])
		table.insert(bulbs, bulb)
	end
	plate.Parent = show.folder
	local fat = B.Post[3]
	local post, arm = FX.Block(show.folder, Vector3.new(1, fat, fat), B.Frame, Enum.PartType.Cylinder), FX.Block(show.folder, Vector3.new(1, fat, fat), B.Frame, Enum.PartType.Cylinder)
	local elbow = FX.Block(show.folder, Vector3.new(fat, fat, fat) * 1.25, B.Frame, Enum.PartType.Ball)
	post.Name, elbow.Name, arm.Name = "Poste", "Poste", "Poste"
	show.board = { plate = plate, bulbs = bulbs, post = post, elbow = elbow, arm = arm, size = 1, beat = -1, lit = nil, flash = -math.huge, tone = nil }
	if not lowGfx() then -- a luz do jogo, em cima da lona: de noite dá para ver o que vem e o placar
		local lamp = FX.Block(show.folder, Vector3.new(0.2, 0.2, 0.2), L.Color)
		lamp.Name, lamp.Transparency = "Luz", 1
		local over = L.Over[show.game.Kind]
		lamp.CFrame = show.frame * CFrame.new(over[1], over[2], over[3] * show.look)
		local light = Instance.new("PointLight")
		light.Name, light.Color, light.Brightness, light.Range, light.Parent = "Luz", color(L.Color), L.Bright, L.Range, lamp
	end
end

-- um cano de um ponto ao outro
local function pipe(part: BasePart, from: Vector3, to: Vector3, side: Vector3)
	local way = to - from
	part.Size = Vector3.new(math.max(0.05, way.Magnitude), part.Size.Y, part.Size.Z)
	part.CFrame = CFrame.lookAt(from + way / 2, to, side) * CFrame.Angles(0, math.pi / 2, 0)
end

-- o placar neste instante: sobe no poste, vira de frente para quem olha e no fim desce. Devolve onde ele está e o tamanho dele
local function drawBoard(show: Show, t: number, camera: Camera): (CFrame, number)
	local B, still = V.Board, UI.lessMotion()
	local board = show.board :: Board
	local eye, aspect = camera.CFrame, camera.ViewportSize.X / math.max(1, camera.ViewportSize.Y)
	local spot = Sets.Board(show.game, show.presses, t, aspect, show.look)
	local stem = spot.StemX
	local out = math.min(spring(math.clamp((t + P.Lead) / B.Rise, 0, 1)), smooth(math.clamp((Play.EndsAt(show.game, show.presses) - t) / B.Rise, 0, 1)))
	local s = if still or not stem then 1 else math.max(out, 0.04)
	local here = show.frame * Vector3.new(spot.X, spot.Y, spot.Z)
	local foot, elbow = here, here
	if stem and spot.StemZ then -- no poste, na beirada do palco; sem ele, pendurado no guindaste
		foot = show.frame * Vector3.new(stem, 0, spot.StemZ)
		local top = show.frame * Vector3.new(stem, spot.Y - 0.6, spot.StemZ)
		elbow = foot:Lerp(top, s)
		here = elbow + (here - top) * s
	end
	local fit = math.min(spot.K, Play.Fit(B.W, (here - eye.Position):Dot(eye.LookVector), camera.FieldOfView, aspect))
	local k = math.max(1, math.floor(fit * s * 50 + 0.5)) / 50
	local face = CFrame.lookAt(here, eye.Position, eye.UpVector) * CFrame.Angles(0, math.pi, 0)
	if math.abs(board.size - k) > 0.01 then
		board.size = k
		board.plate:ScaleTo(k)
	end
	board.plate:PivotTo(face)
	if stem then
		pipe(board.post, foot, elbow, show.frame.XVector)
		local grip = Sets.Grip(k, if (here - elbow).Magnitude > 0.01 then (here - elbow).Unit:Dot(face.LookVector) else 1)
		pipe(board.arm, elbow, (face * CFrame.new(0, 0, grip)).Position, Vector3.yAxis)
		board.elbow.CFrame = CFrame.new(elbow)
	elseif board.post.Parent then
		board.post.Parent, board.arm.Parent, board.elbow.Parent = nil, nil, nil
	end
	-- as lâmpadas correm em volta e piscam a cada acerto (ou tropeço); no PERFEITO!, em verde
	local lit = if t < board.flash + B.Flash then board.tone elseif show.cheered and show.hits >= show.game.Good then B.Good else nil
	local beat = if still then 0 else math.floor(t * B.Pace) % 2
	if beat ~= board.beat or lit ~= board.lit then
		local flash = t < board.flash + B.Flash
		board.beat, board.lit = beat, lit
		for n, bulb in board.bulbs do
			bulb.Color = color(if (n + beat) % 2 == 0 or flash then lit or B.On else (if lit then B.On else B.Off))
		end
	end
	return face, k
end

-- as letras, uma por uma: pulam para fora do placar, balançam em onda e somem encolhendo; a conta dos acertos já nasce grande e assenta
local function drawSign(show: Show, sign: Sign, t: number, face: CFrame, k: number): boolean
	local spec, still = sign.spec, UI.lessMotion()
	local each, alive = spec.Each or 0, false
	for n, glyph in sign.glyphs do
		local age, left = t - sign.born - (n - 1) * each, sign.till + (n - 1) * each * 0.5 - t
		local u = math.clamp(age / V.Word.Pop, 0, 1)
		local size = if left <= 0 or age < 0 then 0 elseif still then 1 elseif spec == V.Score then 1 + 0.35 * (1 - u) ^ 2 else math.min(spring(u), math.clamp(left / 0.14, 0, 1))
		alive = alive or left > 0
		local model = sign.made[n]
		if size <= 0.02 then
			if model then
				model:Destroy()
				sign.made[n] = nil
			end
			continue
		end
		if not model then
			model = fromRows(glyph.Rows)
			model.Name = "Letra"
			model.Parent = show.folder
			sign.made[n], sign.sizes[n] = model, 1
		end
		size = math.max(0.05, size * sign.fit * k)
		if math.abs(sign.sizes[n] - size) > 0.01 then
			model:ScaleTo(size)
			sign.sizes[n] = size
		end
		local wave = if still then 0 else 0.05 * math.sin(t * 7 - n * 0.9)
		model:PivotTo(face * CFrame.new((sign.x + glyph.X * sign.fit) * k, wave - spec.Tall / 2 * size, 0) * CFrame.Angles(0, 0, math.rad(3 * math.sin(n * 1.9 + 0.6))))
	end
	return alive
end

-- os toques do jogo: curtos e baixos (até metade do volume de um efeito), e só para quem joga. A esteira em si não faz barulho nenhum (SoundFX)
local function sound(show: Show, name: string, volume: number, speed: number?)
	if show.mine then
		FX.Sound(name, nil, volume, speed)
	end
end

local function clip(show: Show, name: string)
	local character = bodyOf(show)
	if character then
		BodyAnim.Play(character, name)
	end
end

---------------------------------------------------------------------
-- O jogo na lona
---------------------------------------------------------------------

local function laneNow(show: Show): number
	local last = show.presses[#show.presses]
	return if show.game.Kind == "Catch" and last then last.V else 0
end

local function buildMarks(show: Show)
	local function mark(name: string, size: Vector3, at: CFrame, tone: { number }): BasePart
		local p = FX.Block(show.folder, size, tone)
		p.Name = name
		p.CFrame = show.frame * at
		p.Transparency = 1
		table.insert(show.marks, p)
		return p
	end
	if show.game.Kind == "Hop" then
		local a, b = Play.Zone(show.game)
		local X = V.Cross
		for n = 1, X.Bars do
			mark("Faixa", Vector3.new(b - a, X.High, X.Width), CFrame.new((a + b) / 2, BELT.Top + X.High / 2, (n - (X.Bars + 1) / 2) * X.Step), X.Color)
		end
	else
		local S = V.Strip
		for lane = -1, 1 do
			mark("Pista", Vector3.new(S.X1 - S.X0, 0.04, S.Width), CFrame.new((S.X0 + S.X1) / 2, BELT.Top + 0.03, lane * P.Catch.Lane), S.Color).Material = Enum.Material.Neon
		end
	end
end

local function drawMarks(show: Show, t: number)
	local showing = math.clamp((t + P.Lead) / 0.4, 0, 1) * math.clamp((show.game.Last + 0.5 - t) / 0.3, 0, 1)
	if show.game.Kind == "Hop" then
		local near = false
		for _, item in show.game.Items do
			near = near or (t >= item.At - P.Hop.Early and t <= item.At + P.Hop.Late)
		end
		for _, bar in show.marks do
			bar.Transparency = 1 - showing * (1 - (if near then V.Cross.Fade else 0))
			bar.Color = color(if near then V.Cross.Now else V.Cross.Color)
			bar.Material = if near then Enum.Material.Neon else Enum.Material.SmoothPlastic
		end
	else
		local lane = laneNow(show)
		for n, strip in show.marks do
			strip.Transparency = 1 - showing * (1 - (if n - 2 == lane then V.Strip.On else V.Strip.Off))
		end
	end
end

-- errou: cada coisa do seu jeito
local function stumble(show: Show, n: number, item: any)
	local _, _, head = bodyOf(show)
	local thing, piece = item.Thing, show.pieces[n]
	clip(show, "BeltTrip")
	if head then
		FX.Puff(up(head.Position), V.Spark, 0.7)
	end
	if thing == "Caramelo" then
		sound(show, "Boing", 0.2, 1.35)
		runAway(show, n, -0.7)
	elseif thing == "Banana" then
		sound(show, "Slip", 0.3)
		toss(show, n, Vector3.new(-4, 30, 5 * show.look), 9)
	elseif thing == "Chinelo" then
		sound(show, "Hit_Chinelo", 0.32)
		toss(show, n, Vector3.new(9, 28, 6 * show.look), 14)
	elseif thing == "Pneu" then -- borracha: quica nele e sai rolando pelo ar
		sound(show, "Boing", 0.22, 0.8)
		toss(show, n, Vector3.new(3, 34, 7 * show.look), 7)
	elseif thing == "Siri" then -- beliscou e foi embora de costas
		sound(show, "RivalUi", 0.22, 1.1)
		toss(show, n, Vector3.new(6, 24, 8 * show.look), 10)
	elseif piece then -- o cone vira chapéu e o boleto monta nas costas
		sound(show, if thing == "Cone" then "Hit_TacoMadeira" else "Hit_Chinelo", 0.28, 1.2)
		piece.worn = clockNow()
	end
end

local function react(show: Show, n: number, item: any, result: string, t: number)
	show.hits = Sets.Score(show.game, show.presses, t)
	if result == "Hit" then
		show.combo += 1
		local pitch = 1 + math.min(show.combo, 12) * 0.05
		local piece = show.pieces[n]
		if show.game.Kind == "Catch" then
			if piece then
				piece.taken = clockNow()
			end
			if item.Thing ~= "Moeda" or show.combo % P.Catch.Line == 1 then
				clip(show, "BeltGrab")
			end
			sound(show, if item.Thing == "Nota" then "Notas" else "Grab_Comum", 0.24, pitch)
		else
			sound(show, "Grab_Comum", 0.26, pitch)
			FX.Puff(up((show.frame * CFrame.new(show.game.RunX, BELT.Top + 0.4, 0)).Position), V.Spark)
		end
		tally(show, t, V.Board.Good)
	elseif result == "Miss" then
		show.combo = 0
		if show.game.Kind == "Hop" or item.Bad then
			stumble(show, n, item)
			tally(show, t, V.Board.Bad)
		end
	end
end

local function cheer(show: Show, t: number)
	show.cheered = true
	local medal = Play.Medal(show.game.Kind, show.hits)
	local perfect, record = show.hits >= show.game.Good, show.hits > show.best and (show.best > 0 or medal > 0)
	wipe(show, t)
	if not perfect then -- a conta final (ou o recorde), com a medalha que deu
		local text = if record then Locale.T("TREAD_PLAY_RECORD") else show.hits .. "/" .. show.game.Good
		write(show, text, if record then V.Word else V.Score, if record then V.Word.Color else V.Score.Color, t, lastLook(show), 0, medal)
		if medal > 0 then
			clip(show, "BeltYes")
			sound(show, "Grab_Raro", 0.28)
		end
		return
	end
	write(show, Locale.T("TREAD_PLAY_PERFECT"), V.Word, V.Word.Color, t, lastLook(show), 0, medal)
	clip(show, "Escaped")
	sound(show, "Grab_Lendario", 0.36)
	for _, side in { -1, 1 } do
		FX.Puff(show.frame * CFrame.new(show.game.RunX, BELT.Top + 0.6, side * 2) * CFrame.Angles(math.pi / 2, 0, 0), V.Spark, 1.6)
	end
	if show.mine and gui then
		Juice.Confetti(gui, 70)
	end
end

local function drawPiece(show: Show, n: number, piece: Piece, way: any, t: number)
	local item = piece.item
	if piece.taken then -- voa para a mão e some
		local _, root = bodyOf(show)
		local u = (clockNow() - piece.taken) / 0.14
		if u >= 1 or not root then
			FX.Puff(up(piece.from.Position), V.Spark, 0.5)
			dropPiece(show, n)
		else
			piece.body:ScaleTo(piece.scale * (1 - 0.75 * u))
			piece.body:PivotTo(piece.from:Lerp(root.CFrame * CFrame.new(0, 0.8, -0.6), u))
		end
		return
	elseif piece.worn then
		local character, _, head = bodyOf(show)
		local age = clockNow() - piece.worn
		piece.shadow.Transparency = 1
		if not head or age > 1 then
			toss(show, n, Vector3.new(8, 24, 5 * show.look), 8)
		elseif item.Thing == "Cone" then
			piece.body:PivotTo(head.CFrame * CFrame.new(0, head.Size.Y * 0.4, 0) * CFrame.Angles(math.rad(-7), 0, math.rad(9 * math.sin(age * 16))))
		else -- nas costas: é o que a câmera do PEGA! vê
			local torso = (character and character:FindFirstChild("UpperTorso") or head) :: BasePart
			piece.body:ScaleTo(piece.scale * 0.78)
			piece.body:PivotTo(torso.CFrame * CFrame.new(0, -1.15, torso.Size.Z / 2 + 0.2) * CFrame.Angles(0, 0, math.rad(8 * math.sin(age * 18))))
		end
		return
	end
	local at = Toys.Place(item, way, n, t, show.look)
	if not piece.grown then -- sai do painel crescendo
		local u = math.clamp(way.S / 0.12, 0, 1)
		piece.grown = u >= 1
		piece.body:ScaleTo(piece.scale * (0.35 + 0.65 * spring(u)))
	end
	local spot = show.frame * CFrame.new(at[1], BELT.Top, at[3])
	piece.from = spot * CFrame.new(0, at[2], 0) * turnBy(at[4], at[5], at[6]) * CFrame.new(0, piece.lift, 0)
	piece.body:PivotTo(piece.from)
	local wide = (if show.game.Kind == "Hop" then 1.9 else 1.25) * (1 - 0.1 * math.min(at[2], 4))
	piece.shadow.Size = Vector3.new(0.03, wide, wide)
	piece.shadow.CFrame = spot * CFrame.new(0, 0.05, 0) * CFrame.Angles(0, 0, math.pi / 2)
	piece.shadow.Transparency = if at[1] > BELT.X0 + 0.2 and at[1] < BELT.X1 then 0.55 else 1
	if way.Landed > piece.landed then
		piece.landed = way.Landed
		if show.game.Kind == "Hop" and item.Thing ~= "Caramelo" and at[1] < BELT.X1 then
			FX.Puff(up(spot.Position + Vector3.new(0, 0.2, 0)), V.Dust)
		end
	end
	if way.X >= (if item.Thing == "Caramelo" then BELT.X1 - 0.7 else V.Out) then
		if item.Thing == "Caramelo" then
			runAway(show, n, 0.9)
		else
			toss(show, n, Vector3.new(7, 11, 0), 5)
		end
	end
end

local function press(show: Show, value: number): boolean
	local t = clockNow() - show.start
	if not Play.Accept(show.game, show.presses, t, value) then
		return false
	end
	if remote then
		remote:FireServer(show.id, show.start + t, value)
	end
	return true
end

-- quanto tempo depois da última coisa vem a festa: no COFRE! a porta tem de abrir antes, e na PILHA! a sacola tem de cair
local PARTY = { Hop = 0.3, Catch = 0.35, Laser = 0.3, Safe = Config.FX.TreadmillSets.Safe.OpenAt + 0.25, Slap = 0.35, Stack = Config.FX.TreadmillSets.Stack.Fall + 0.35 }

local function draw(show: Show, camera: Camera)
	local t = clockNow() - show.start - (if show.mine then 0 else V.Late)
	local kind, game_, stage = show.game.Kind, show.game, show.stage
	-- os toques do PULA! e do PEGA!: o pulinho ou a troca de faixa do boneco (os dos outros são do TreadmillStage). Sem som: ele é do acerto
	while show.played < #show.presses and show.presses[show.played + 1].T <= t do
		show.played += 1
		local before = if show.played > 1 then show.presses[show.played - 1].V else 0
		if kind == "Hop" then
			clip(show, "BeltHop")
		elseif kind == "Catch" then
			clip(show, if show.presses[show.played].V > before then "BeltLeft" else "BeltRight") -- a faixa 1 é a esquerda dele
		end
	end
	-- 3, 2, 1
	local count = Play.Count(t)
	if count ~= show.count then
		show.count = count
		if count then
			write(show, tostring(count), V.Digit, V.Digit.Colors[count], t, (4 - count) * P.Beat - 0.02, show.beside)
		elseif t >= P.Beat * 3 and not show.went then
			show.went = true
			tally(show, t)
		end
	end
	local face, k = drawBoard(show, t, camera)
	for i = #show.signs, 1, -1 do
		if not drawSign(show, show.signs[i], t, face, k) then
			table.remove(show.signs, i)
		end
	end
	if stage then -- os quatro novos: o cenário anda, e o que aconteceu mexe no placar
		for _, cue in stage.Step(show.presses, t, UI.lessMotion()) do
			local what = CUES[kind][cue.What]
			if what.Tally then
				show.hits = Sets.Score(game_, show.presses, t)
				tally(show, t, V.Board[what.Flash])
			end
		end
	else
		drawMarks(show, t)
		for n, item in game_.Items do
			local way = Play.Way(t, item, game_.RunX)
			if way.S > 0 and not show.used[n] then
				local piece = show.pieces[n]
				if not piece then
					piece = newPiece(show, item)
					show.pieces[n] = piece
				end
				drawPiece(show, n, piece, way, t)
			end
		end
		while show.judged < #game_.Items and t >= Play.JudgeAt(game_, game_.Items[show.judged + 1]) do
			show.judged += 1
			local item = game_.Items[show.judged]
			react(show, show.judged, item, Play.Judge(game_, item, show.presses), t)
		end
	end
	if show.mine and ride and ride.goal == 1 then -- a câmera sobe com a pilha
		ride.up = Sets.Lift(game_, show.presses, t)
	end
	if not show.cheered and #show.presses > 0 and t >= Play.OverAt(game_, show.presses) + PARTY[kind] then
		show.hits = Sets.Score(game_, show.presses, t)
		cheer(show, t)
	end
end

---------------------------------------------------------------------
-- A câmera: vira macio para um lugar de onde se vê a lona, e volta
---------------------------------------------------------------------

-- de que lado do centro está quem olha para lá: o giro (0 = atrás do corredor) e a subida
local function sideOf(frame: CFrame, look: Vector3): (number, number)
	local back = frame:VectorToObjectSpace(-look)
	return math.atan2(back.Z, back.X), math.asin(math.clamp(back.Y, -1, 1))
end

-- roda logo depois da câmera do Roblox, por cima dela: w vai de 0 (a da pessoa) a 1 (a do jogo) e volta
local function steer(dt: number)
	local r, camera = ride, workspace.CurrentCamera
	if not (r and camera) then
		return
	end
	if camera.CameraType ~= Enum.CameraType.Custom then -- uma cena no meio: a volta (e a lente) continua quando ela acabar
		r.last = nil
		return
	end
	r.w = if r.goal > r.w then math.min(1, r.w + dt * r.rate) else math.max(0, r.w - dt * r.rate)
	local u = smooth(r.w)
	local look, focus = camera.CFrame.LookVector, camera.Focus.Position
	local yaw, lift = sideOf(r.frame, look)
	if r.home and (not r.last or look:Dot(r.last) > 0.999) then -- a câmera do Roblox continuou da nossa: a volta é para onde a pessoa olhava
		yaw, lift = r.home[1], r.home[2]
	end
	yaw += ((r.yaw - yaw + math.pi) % (2 * math.pi) - math.pi) * u
	lift += (r.lift - lift) * u
	local far = (camera.CFrame.Position - focus).Magnitude
	r.center, r.dist = focus:Lerp(r.at + Vector3.new(0, r.up, 0), u), far + (r.far - far) * u
	local back = r.frame:VectorToWorldSpace(Vector3.new(math.cos(lift) * math.cos(yaw), math.sin(lift), math.cos(lift) * math.sin(yaw)))
	camera.CFrame = CFrame.lookAt(r.center + back * r.dist, r.center)
	camera.FieldOfView = LENS + (r.lens - LENS) * u
	r.last = camera.CFrame.LookVector
	if r.goal == 0 and r.w <= 0 then
		ride = nil
		RunService:UnbindFromRenderStep(LENS_STEP)
	end
end

-- quanto a câmera pode se afastar do centro da tela, até a distância que ela quer
local function room(show: Show, view: any): number
	local rp, ry, skin = math.rad(-view.Pitch), math.rad(view.Yaw), V.Camera.Skin
	local from = (show.frame * CFrame.new(view.X, BELT.Top + view.Y, view.Z)).Position
	local back = show.frame:VectorToWorldSpace(Vector3.new(math.cos(rp) * math.cos(ry), math.sin(rp), math.cos(rp) * math.sin(ry)))
	local hit = firm(show, from, back * (view.Far + skin))
	return if hit then math.min(view.Far, (hit - from).Magnitude - skin) else view.Far
end

local function aim(show: Show)
	local camera, still = workspace.CurrentCamera, UI.lessMotion()
	if not camera or (still and not show.stage) or camera.CameraType ~= Enum.CameraType.Custom or UserInputService.MouseBehavior == Enum.MouseBehavior.LockCenter then
		return -- com a trava de mira o boneco vira junto com a câmera: nela ninguém mexe
	end
	local fixed = Play.Spot(show.game.Kind, 2).Fixed == true
	if fixed then -- o caminhão da PILHA! só tem um lado
		show.look = 1
	end
	local eye, screen = camera.ViewportSize, Hud.Screen(Vector2.new(BAR.W, BAR.H))
	local pile = HudLayout.Of(screen)
	local ledge = (pile.Ledge or pile.Breath.Y + pile.Breath.H) / screen.H -- a barra da esteira e o que mora em cima dela: daí para baixo a tela é deles
	local far = (camera.CFrame.Position - camera.Focus.Position).Magnitude
	local function from(side: number): (any, number)
		local seat = Play.View(show.game.Kind, far, side, eye.X / math.max(1, eye.Y), ledge)
		return seat, if seat then room(show, seat) else 0
	end
	local view, free = from(show.look)
	if view and view.Yaw ~= 0 and not fixed and free < view.Far then -- tem muro desse lado
		local twin, more = from(-show.look)
		if more > free then
			view, free, show.look = twin, more, -show.look
		end
	end
	if not view or free < V.Camera.Least then
		return
	end
	view.Far = free
	local old = ride
	local yaw, lift = sideOf(show.frame, camera.CFrame.LookVector)
	local wide = math.abs((math.rad(view.Yaw) - yaw + math.pi) % (2 * math.pi) - math.pi)
	ride = {
		frame = show.frame, yaw = math.rad(view.Yaw), lift = math.rad(-view.Pitch), far = view.Far, lens = view.Fov, at = (show.frame * CFrame.new(view.X, BELT.Top + view.Y, view.Z)).Position,
		home = if old then old.home else { yaw, lift }, w = if old then old.w else 0, goal = 1, last = nil, center = Vector3.zero, dist = 0, up = 0,
		rate = if still then 1e3 else 1 / (V.Camera.Turn * (0.6 + wide / 2.6)), -- com "menos movimento", os que precisam da câmera cortam em vez de virar
	}
	if not old then
		RunService:BindToRenderStep(LENS_STEP, Enum.RenderPriority.Camera.Value + 1, steer)
	end
end

local function aimBack()
	if ride then
		ride.goal = 0
	end
end

-- a pessoa mexeu na câmera: ela é dela, sem tranco
local function letGo()
	local r, camera = ride, workspace.CurrentCamera
	if r and camera and r.home and r.last then
		r.yaw, r.lift = sideOf(r.frame, r.last)
		r.at, r.far, r.lens, r.up = r.center, r.dist, camera.FieldOfView, 0
		r.home, r.w, r.goal, r.rate = nil, 1, 0, 1 / V.Camera.Let
	end
end

---------------------------------------------------------------------
-- Os toques de quem joga
---------------------------------------------------------------------

local function shift(show: Show, lanes: number)
	press(show, math.clamp(laneNow(show) + lanes, -1, 1))
end

-- para um lado da TELA (-1 esquerda, 1 direita): qual faixa é essa depende de onde a câmera está
local function shiftOnScreen(show: Show, side: number)
	local camera = workspace.CurrentCamera
	local right = if camera then camera.CFrame.RightVector:Dot(show.frame:VectorToWorldSpace(Vector3.zAxis)) else -1
	shift(show, if right > 0 then side else -side)
end

-- CHINELADA! no controle e nas teclas: o anel de ouro diz para qual bueiro a chinela vai
local function point(show: Show, side: number, row: number)
	local hole = Sets.Toward(row, side)
	local at = aimed
	if not at then
		at = { side = side, row = row, ring = FX.Block(show.folder, Vector3.new(0.08, 3.5, 3.5), V.Aim, Enum.PartType.Cylinder) }
		at.ring.Name, at.ring.Material = "Mira", Enum.Material.Neon
		aimed = at
	end
	local x, z = Sets.Hole(hole)
	at.side, at.row = side, row
	at.ring.CFrame = show.frame * CFrame.new(x, 0.05, z) * CFrame.Angles(0, 0, math.pi / 2)
end

local function unpoint()
	if aimed then
		aimed.ring:Destroy()
		aimed = nil
	end
end

-- o botão de pular (a barra de espaço, o A, o do celular): no que tem um toque só, é ele; no LASER!, pula; na CHINELADA!, joga onde está o anel
local function hop()
	local now = os.clock()
	local fresh, show = now - askedAt > 0.1, own -- segurar conta uma vez só
	askedAt = now
	if not (fresh and show) then
		return
	elseif show.game.Kind == "Laser" then
		press(show, 1)
	elseif show.game.Kind == "Slap" then
		if aimed then
			press(show, Sets.Toward(aimed.row, aimed.side))
		else
			point(show, 1, 0)
		end
	elseif show.game.Kind ~= "Catch" then
		press(show, 0)
	end
end

-- logo depois do controle do Roblox: o pulo de verdade não sai, vira o toque do jogo
local function holdJump()
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if humanoid and humanoid.Jump then
		humanoid.Jump = false
		hop()
	end
	if not own and os.clock() > quietTill - 0.25 then
		holding = false
		RunService:UnbindFromRenderStep(JUMP)
	end
end

-- o que está embaixo do dedo: um botão? a área do direcional?
local function under(x: number, y: number): (boolean, boolean, boolean)
	local list = player:FindFirstChildOfClass("PlayerGui")
	local thumb, mine = false, false
	for _, object in if list then list:GetGuiObjectsAtPosition(x, y) else {} do
		if object == shield then
			mine = true
		elseif object:IsA("GuiButton") then
			return true, false, false
		elseif string.find(object.Name, "Thumbstick") then
			thumb = true
		end
	end
	return false, thumb, mine
end

local function halfOf(x: number): number
	local camera = workspace.CurrentCamera
	return if x < (if camera then camera.ViewportSize.X else 0) / 2 then -1 else 1
end

-- LASER!: a metade de cima da tela pula (1), a de baixo abaixa (-1). O toque vem sem a faixa de cima do Roblox
local function levelOf(y: number): number
	local camera = workspace.CurrentCamera
	local inset = GuiService:GetGuiInset()
	return if y + inset.Y < (if camera then camera.ViewportSize.Y else 0) / 2 then 1 else -1
end

-- CHINELADA!: o bueiro mais perto do dedo, contando do buraco ao alto da cabeça (nil = longe de todos)
local function holeAt(show: Show, x: number, y: number): number?
	local camera = workspace.CurrentCamera
	if not camera then
		return nil
	end
	local spots, finger = {}, Vector2.new(x, y)
	for h = 1, P.Slap.Holes do
		local hx, hz = Sets.Hole(h)
		local low, high = camera:WorldToScreenPoint(show.frame * Vector3.new(hx, 0, hz)), camera:WorldToScreenPoint(show.frame * Vector3.new(hx, V.Head, hz))
		local a, way = Vector2.new(low.X, low.Y), Vector2.new(high.X - low.X, high.Y - low.Y)
		local at = a + way * math.clamp((finger - a):Dot(way) / math.max(1, way:Dot(way)), 0, 1)
		spots[h] = if low.Z > 0 then { X = at.X, Y = at.Y } else { X = -1e4, Y = -1e4 }
	end
	return Sets.Aim(x, y, spots, math.max(V.Tap.Reach, camera.ViewportSize.Y * 0.16))
end

-- um toque (ou clique) num lugar da tela: o que ele é em cada jogo. O PEGA! com o dedo espera para saber se é arrasto
local function touched(show: Show, x: number, y: number, finger: boolean)
	local kind = show.game.Kind
	if kind == "Laser" then
		press(show, levelOf(y))
	elseif kind == "Slap" then
		local hole = holeAt(show, x, y)
		unpoint()
		if hole then
			press(show, hole)
		end
	elseif kind == "Catch" then
		if not finger then
			shiftOnScreen(show, halfOf(x))
		end
	else
		press(show, 0)
	end
end

local function free(kind: string): boolean -- nestes a câmera continua dela: arrastar gira
	return kind ~= "Catch" and kind ~= "Laser" and kind ~= "Slap"
end

local function began(input: InputObject, processed: boolean)
	local show = own
	local touch = input.UserInputType == Enum.UserInputType.Touch
	if show and free(show.game.Kind) and (input.KeyCode == Enum.KeyCode.Left or input.KeyCode == Enum.KeyCode.Right) then
		letGo() -- as setas giram a câmera do Roblox
	end
	if not show or not (touch or input.UserInputType == Enum.UserInputType.MouseButton1) then
		return
	end
	local x, y = input.Position.X, input.Position.Y
	local button, thumb, mine = under(x, y)
	if button or (processed and not thumb and not mine) then
		return
	end
	touched(show, x, y, touch)
	if touch then
		fingers[input] = { x = x, y = y, at = os.clock(), stick = thumb and not mine, done = false }
	end
end

local function moved(input: InputObject)
	local finger, show = fingers[input], own
	if not show then
		return
	elseif finger and not finger.done and not finger.stick then
		local dx, dy = input.Position.X - finger.x, input.Position.Y - finger.y
		if free(show.game.Kind) then
			if math.sqrt(dx * dx + dy * dy) > V.Tap.Swipe * 1.5 then -- arrastou: está girando a câmera
				finger.done = true
				letGo()
			end
		elseif show.game.Kind == "Catch" and math.abs(dx) > V.Tap.Swipe and math.abs(dx) > math.abs(dy) then
			finger.done = true
			shiftOnScreen(show, math.sign(dx))
		end
	elseif
		(input.UserInputType == Enum.UserInputType.MouseMovement and UserInputService:IsMouseButtonPressed(Enum.UserInputType.MouseButton2))
		or (input.KeyCode == Enum.KeyCode.Thumbstick2 and input.Position.Magnitude > 0.3)
	then
		letGo()
	end
end

local function lifted(input: InputObject)
	local finger, show = fingers[input], own
	fingers[input] = nil
	if finger and show and show.game.Kind == "Catch" and not finger.done and os.clock() - finger.at <= V.Tap.Quick then
		local dx, dy = input.Position.X - finger.x, input.Position.Y - finger.y
		if math.sqrt(dx * dx + dy * dy) <= V.Tap.Swipe then
			shiftOnScreen(show, halfOf(finger.x))
		end
	end
end

-- a cada quadro: o dedo parado vira toque, a alavanca vira o que o jogo pede, e puxar para trás sai
local function watchInput(show: Show, dt: number)
	local kind = show.game.Kind
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local move = if humanoid then humanoid.MoveDirection else Vector3.zero
	local camera, now = workspace.CurrentCamera, os.clock()
	local flat = if camera then camera.CFrame.LookVector * Vector3.new(1, 0, 1) else -show.frame.RightVector
	local ahead = if flat.Magnitude > 0.05 then flat.Unit else -show.frame.RightVector
	local fore, right = move:Dot(ahead), move:Dot(ahead:Cross(Vector3.yAxis))
	local pad = string.find(UserInputService:GetLastInputType().Name, "Gamepad") ~= nil
	-- para trás é a tecla S, o direcional para baixo: na direção de quem olha. Onde "para baixo" é do jogo, sai quem segura mais
	local long = kind == "Laser" or kind == "Slap"
	pulled = if -fore > V.Stick.On and math.abs(right) < 0.6 then pulled + dt / (if long then V.Stick.Long else V.Stick.Back) else 0
	if backSince and now - backSince >= V.Stick.Long then
		pulled = 1
	end
	if long then
		if not pad then
			return -- com o dedo e com o teclado, quem manda é o toque e a tecla
		elseif kind == "Laser" then
			local row = if math.abs(fore) >= V.Stick.On then math.sign(fore) elseif math.abs(fore) < V.Stick.Off then 0 else stick.row
			if row ~= stick.row then
				stick.row = row
				if row ~= 0 then
					press(show, row)
				end
			end
		elseif move.Magnitude >= V.Stick.On then
			local old = aimed
			point(show, if math.abs(right) > 0.25 then -math.sign(right) elseif old then old.side else 1, if fore > 0.42 then -1 elseif fore < -0.42 then 1 else 0)
		end
		return
	elseif kind ~= "Catch" then
		return
	end
	for _, finger in fingers do
		if not finger.done and not finger.stick and now - finger.at >= V.Tap.Hold then
			finger.done = true
			shiftOnScreen(show, halfOf(finger.x))
		end
	end
	local side = move:Dot(show.frame:VectorToWorldSpace(Vector3.zAxis))
	if math.abs(side) < V.Stick.Off then
		stick.dir = 0
	elseif math.abs(side) >= V.Stick.On then
		local dir = math.sign(side)
		if stick.dir ~= dir then
			stick.dir, stick.again = dir, now + V.Stick.Again * 1.5
			shift(show, dir)
		elseif now >= stick.again then
			stick.again = now + V.Stick.Again
			shift(show, dir)
		end
	end
end

-- as teclas que durante o jogo são dele
local function keysOf(kind: string): { Enum.KeyCode }
	local list = {}
	for key, way in WAYS do
		local only = key == Enum.KeyCode.LeftControl or key == Enum.KeyCode.C or key == Enum.KeyCode.ButtonB -- só abaixam
		if (kind == "Catch" and way[1] ~= 0) or (kind == "Laser" and way[2] ~= 0) or (kind == "Slap" and not only) then
			table.insert(list, key)
		end
	end
	return list
end

local function onKey(_, state: Enum.UserInputState, input: InputObject): Enum.ContextActionResult
	local key = input.KeyCode
	if state ~= Enum.UserInputState.Begin then
		if BACK[key] then
			backSince = nil
		end
		return Enum.ContextActionResult.Pass -- soltou: o andar do Roblox precisa saber (a tecla podia estar apertada desde antes)
	end
	local show, way = own, WAYS[key]
	if show and way then
		if BACK[key] then
			backSince = os.clock()
		end
		if show.game.Kind == "Catch" then
			shiftOnScreen(show, way[1])
		elseif show.game.Kind == "Laser" then
			press(show, way[2])
		elseif show.game.Kind == "Slap" then
			local old = aimed
			point(show, if way[1] ~= 0 then -way[1] elseif old then old.side else 1, if way[1] ~= 0 then (if old then old.row else 0) else math.clamp((if old then old.row else 0) - way[2], -1, 1))
		end
	end
	return Enum.ContextActionResult.Sink
end

---------------------------------------------------------------------
-- Começa, acaba
---------------------------------------------------------------------

local function placeTip()
	if tip then
		local at = HudLayout.Of(Hud.Screen(Vector2.new(BAR.W, BAR.H))).Dock
		tip.Position = UDim2.fromOffset(at.X + at.W / 2, at.Y - 4)
	end
end

local function explain(kind: string)
	local label = tip
	seen[kind] = (seen[kind] or 0) + 1
	if not label or seen[kind] > V.Tips then
		return
	end
	local last, tips = UserInputService:GetLastInputType(), TIPS[kind]
	local key = (if last == Enum.UserInputType.Touch then tips[2] elseif string.find(last.Name, "Gamepad") then tips[3] else nil) or tips[1]
	label.Text = Locale.T(key)
	label.Visible = true
	tipTill = os.clock() + V.TipTime
	placeTip()
	if not UI.lessMotion() then
		UI.popIn(label)
	end
end

-- no celular, o botão de pular do Roblox mora em cima de onde se toca no LASER! e na CHINELADA!: sai durante o jogo
local function hideJump()
	local list = player:FindFirstChildOfClass("PlayerGui")
	local touch = list and list:FindFirstChild("TouchGui")
	local button = touch and touch:FindFirstChild("JumpButton", true)
	if button and button:IsA("GuiObject") and button.Visible then
		button.Visible = false
		jumpGone = button
	end
end

local function takeOver(show: Show)
	local kind = show.game.Kind
	own, pulled, backSince = show, 0, nil
	table.clear(fingers)
	stick.dir, stick.row = 0, 0
	if not holding then
		holding = true
		RunService:BindToRenderStep(JUMP, Enum.RenderPriority.Input.Value + 1, holdJump)
	end
	if not free(kind) then
		ContextActionService:BindActionAtPriority(KEYS, onKey, false, Enum.ContextActionPriority.High.Value + 10, table.unpack(keysOf(kind)))
		if shield then
			shield.Visible = UserInputService.TouchEnabled
		end
		if kind ~= "Catch" then
			hideJump()
		end
	end
	aim(show)
	explain(kind)
end

local function giveBack()
	own = nil
	quietTill = os.clock() + V.After
	backSince = nil
	ContextActionService:UnbindAction(KEYS)
	table.clear(fingers)
	unpoint()
	if shield then
		shield.Visible = false
	end
	if jumpGone then
		jumpGone.Visible = true
		jumpGone = nil
	end
	if tip then
		tip.Visible = false
	end
	aimBack()
end

local function close(show: Show)
	shows[show.model] = nil
	ended[show.model] = show.id
	if show.stage then
		show.stage.Drop()
	end
	show.folder:Destroy()
	if own == show then
		giveBack()
	end
end

local function open(model: Model, belt: BasePart, call: any, runner: Player?)
	local folder = Instance.new("Folder")
	folder.Name = "TreadmillGame"
	folder.Parent = FX.Folder()
	local frame = TreadmillFX.FrameOf(belt)
	local camera = workspace.CurrentCamera
	local mine = runner == player
	local game_ = Play.Make(call.Kind, call.Seed)
	local show: Show = {
		model = model, frame = frame, id = call.Id, game = game_, start = call.Start, mine = mine, runner = runner, folder = folder,
		presses = {}, played = 0, pieces = {}, used = {}, judged = 0, hits = 0, combo = 0, signs = {}, board = nil, beside = 0, marks = {}, count = nil, went = false, cheered = false,
		look = if camera and frame:PointToObjectSpace(camera.CFrame.Position).Z < 0 then -1 else 1,
		best = Play.DecodeToys(model:GetAttribute("Toys")).Best[call.Kind] or 0, stage = nil, act = nil,
	}
	shows[model] = show
	if call.Kind == "Hop" or call.Kind == "Catch" then
		buildMarks(show)
	else
		show.stage = TreadmillStage.New({
			Frame = frame, Folder = folder, Game = game_, Mine = mine,
			Body = function(): Model?
				return (bodyOf(show))
			end,
		})
	end
	buildBoard(show)
	local word = Locale.T(WORDS[call.Kind])
	local at, beside = Toys.Beside(Toys.Text(UI.upper(word), V.Word).Width, Toys.Text("3", V.Digit).Width, V.Digit.Space)
	show.beside = beside
	write(show, word, V.Word, V.Word.Color, V.Board.Rise * 0.6 - P.Lead, P.Beat * 3, at)
	if mine then
		takeOver(show)
	else -- quem chega no meio do jogo do vizinho vê dali para a frente: o que já passou não acontece de novo
		show.presses = Play.DecodePresses(model:GetAttribute("Act"))
		local t = clockNow() - show.start - V.Late
		while show.played < #show.presses and show.presses[show.played + 1].T < t - 0.2 do
			show.played += 1
		end
		while not show.stage and show.judged < #game_.Items and Play.JudgeAt(game_, game_.Items[show.judged + 1]) < t - 0.2 do
			show.judged += 1
			show.used[show.judged] = true
		end
		show.hits = Sets.Score(game_, show.presses, t)
	end
end

-- os toques que o servidor aceitou, na esteira dos outros
local function follow(show: Show)
	local act = show.model:GetAttribute("Act")
	if act ~= show.act then
		show.act = act
		show.presses = Play.DecodePresses(act)
	end
end

local function scan()
	local plots, camera = workspace:FindFirstChild("Plots"), workspace.CurrentCamera
	if not (plots and camera) then
		return
	end
	local eye, far = camera.CFrame.Position, if lowGfx() then V.LowFar else V.Far
	local alive: { [Model]: boolean } = {}
	for _, plot in plots:GetChildren() do
		local built = plot:FindFirstChild("Built")
		local model = built and built:FindFirstChild("Treadmill")
		local belt = model and model:FindFirstChild("Belt")
		local call = if model then Play.Decode(model:GetAttribute("Game")) else nil
		if not (call and model and model:IsA("Model") and belt and belt:IsA("BasePart")) then
			continue
		end
		local runner = Players:GetPlayerByUserId(tonumber(plot:GetAttribute("Owner")) or 0)
		local show = shows[model]
		if show and show.id ~= call.Id then
			close(show)
			show = nil :: any
		end
		if runner ~= player and (belt.Position - eye).Magnitude > far then
			continue
		end
		alive[model] = true
		if show then
			if clockNow() - show.start - V.Late > Play.EndsAt(show.game, show.presses) then
				close(show)
			end
		elseif ended[model] ~= call.Id and (runner ~= player or clockNow() - call.Start < P.Beat * 3) then
			open(model, belt, call, runner)
		end
	end
	for model, show in shows do
		if not alive[model] then
			close(show)
		end
	end
end

function TreadmillGames.Busy(model: Model): boolean
	return shows[model] ~= nil
end

function TreadmillGames.Hold(model: Model?): (boolean, number?, number?)
	local show = own
	if show and show.model == model then
		local over = clockNow() - show.start > show.game.Last + 0.5
		return true, show.game.RunX, if over then 0 else laneNow(show) * P.Catch.Lane
	end
	return os.clock() < quietTill, nil, nil
end

local function step(dt: number)
	local camera = workspace.CurrentCamera
	if not camera then
		return
	end
	for _, show in table.clone(shows) do
		if show.mine then
			watchInput(show, dt)
			if pulled >= 1 then -- puxou para trás um instante: saiu do jogo, e a lona solta
				close(show)
				continue
			end
		else
			follow(show)
		end
		draw(show, camera)
	end
	stepRunaways()
	clearCrowd(own, camera)
	if tip and tip.Visible and os.clock() > tipTill then
		tip.Visible = false
	end
end

function TreadmillGames.Start(screen: ScreenGui)
	gui = screen
	remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("TreadmillPlay", 20) :: any
	local label = UI.label({
		Name = "TreadmillTip", AnchorPoint = Vector2.new(0.5, 1), Size = UDim2.fromOffset(BAR.W + 60, 34), Text = "", Font = UI.TitleFont, TextColor3 = C.White, StrokeThickness = 4, Visible = false, Parent = screen,
	})
	UI.autoScale(label)
	tip = label
	screen:GetPropertyChangedSignal("AbsoluteSize"):Connect(placeTip)
	shield = UI.create("TextButton", {
		Name = "TreadmillShield", Position = UDim2.fromScale(0.4, 0), Size = UDim2.fromScale(0.6, 1), BackgroundTransparency = 1, Text = "", AutoButtonColor = false, Selectable = false, ZIndex = -10, Visible = false, Skin = false, Parent = screen,
	})
	UserInputService.JumpRequest:Connect(hop)
	UserInputService.InputBegan:Connect(began)
	UserInputService.InputChanged:Connect(moved)
	UserInputService.InputEnded:Connect(lifted)
	local broken = 0
	RunService.PreRender:Connect(function(dt: number)
		local ok, err = pcall(step, dt)
		if not ok and broken < 5 then -- um erro no desenho não pode prender ninguém no jogo
			broken += 1
			warn("[TreadmillGames]", err)
			for _, show in shows do
				close(show)
			end
		end
	end)
	while true do
		local ok, err = pcall(scan)
		if not ok then
			warn("[TreadmillGames]", err)
		end
		task.wait(0.1)
	end
end

return TreadmillGames
