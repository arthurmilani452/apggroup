--[[
	Cutscenes (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Cutscenes do GDD 13.5, todas com a câmera em Scriptable, faixas pretas (letterbox) e botão Pular:
	  • Cutscenes.Title(onPlay)       - tela de título: o letreiro da praça aceso no fim de tarde, com o botão JOGAR. É a mesma imagem da tela de
	      carregamento, agora viva: uma vira a outra no lugar. O letreiro é o nome do jogo; não há logo por cima.
	      Primeira vez (atributo Tutorial = 0): dali mesmo começa a cena de abertura (o Opening, com o Pular), que acaba na base do jogador com
	      a câmera já na do jogo: sem JOGAR, o tutorial começa ali. O boneco de verdade nasce atrás dela, escondido e parado, até ela dar a vez.
	      Se ela parar no meio ou não der para montar: o letreiro com o JOGAR (no meio, sai sozinho em Config.Opening.TitleStay s).
	      Depois: o letreiro com o JOGAR; ao apertar, a câmera passa por baixo dele até o boneco nascer.
	      onPlay() é chamado UMA vez, quando o servidor já pode criar o boneco (o ClientMain manda o TitleDone): ao sair ou, na abertura,
	      no primeiro quadro na base. Se algo falhar, ou se passar Config.Cutscenes.Title.Timeout sem clique, sai sozinho: o jogador nunca
	      fica preso no título.
	      A tela de carregamento (ReplicatedFirst/Loading) sai quando o atributo TitleStage do jogador vira "Pronto": o título o põe com a
	      câmera já no lugar, e o ClientMain também, se o título falhar.
	  • Cutscenes.Orbit(plot, seconds) - gira em volta da casa (primeira entrega); plot = Model, índice ou nil (o seu)
	  • Cutscenes.Heist(seconds)      - volta rápida em volta do jogador no primeiro roubo de uma loja (com o malote na mão)
	  • Cutscenes.Film(at, extra)     - a câmera de uma cena de outro módulo: a do roubo (RobberyScene)
	  • Cutscenes.Show(shopId, seconds) - mostra o estabelecimento novo (só se o jogador está na praça)
	  • Cutscenes.Sewer(at, to, seconds) - a viagem pelo bueiro (F-7): mergulha no buraco, túnel escuro, abre na saída. Roda até com a
	      polícia atrás (é a fuga dela), menos com o jogador nocauteado
	  • Cutscenes.Escaped()           - despistou a polícia: o letreiro ESCAPOU! e a câmera se afastando; com "gráficos baixos" ou "menos
	      movimento", só o letreiro
	  • Cutscenes.Face() -> boolean     - vira a câmera e o corpo para onde a pessoa tem de ir agora (Cutscenes.Toward), se isso ficou fora da vista dela
	  • Cutscenes.Toward                - função que diz esse lugar, um ponto do caminho (a lição, TutorialUI), ou nil. As cenas com `lead` já devolvem a
	      câmera olhando para lá: depois do primeiro roubo ela voltava para o caixa vazio, com as notas do caminho nas costas
	  Sewer e Escaped usam o caminho de câmera de ReplicatedStorage/CameraPaths/<Nome>, se existir (docs/animacoes-do-dono.md).
	  Orbit e Show devolvem true se vão rodar. Nenhuma roda com o jogador nocauteado, perseguido (Chased), carregando malote (menos a Heist) ou com alarme,
	  e param sozinhas se uma dessas coisas começar no meio. Sempre devolvem a câmera ao jogador (CameraType Custom +
	  CameraSubject no Humanoid); um vigia (watchdog) também devolve se a câmera ficar Scriptable sem cutscene.
]]

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local Alarm = require(script.Parent:WaitForChild("Alarm"))
local HeistRules = require(Shared:WaitForChild("HeistRules"))
local CutRules = require(Shared:WaitForChild("CutRules"))
local CombatRules = require(Shared:WaitForChild("CombatRules"))
local OpeningRules = require(Shared:WaitForChild("OpeningRules"))
local SpeedGate = require(Shared:WaitForChild("SpeedGate"))
local StartRules = require(Shared:WaitForChild("StartRules"))
local TreadmillRules = require(Shared:WaitForChild("TreadmillRules"))
-- a cena de abertura é um extra: se o módulo dela falhar, o título segue sem ela
local openingLoaded, Opening = pcall(function()
	return require(script.Parent:WaitForChild("Opening")) :: any
end)
if not openingLoaded then
	warn("[Cutscenes] a abertura falhou ao carregar:", Opening)
end

local Cutscenes = {}

local CC = Config.Cutscenes
local TC = CC.Title
local C = UI.Colors
local player = Players.LocalPlayer

local titleActive = false -- do começo do título até a tela sumir
local cinemaActive = false -- uma cutscene curta rodando
local heldAt = 0 -- última vez que uma cutscene segurou a câmera (o vigia confere)
local watchdogOn = false

---------------------------------------------------------------------
-- Ajudantes
---------------------------------------------------------------------

local function v3(t: { number }): Vector3
	return Vector3.new(t[1], t[2], t[3])
end

local function hold()
	heldAt = os.clock()
end

local function playerGui(): PlayerGui
	return player:WaitForChild("PlayerGui") :: PlayerGui
end

-- devolve a câmera ao jogador: Custom + Humanoid como alvo (se ainda não há personagem, o Roblox ajusta quando ele nascer)
local function restoreCamera()
	local camera = workspace.CurrentCamera
	if not camera then
		return
	end
	camera.CameraType = Enum.CameraType.Custom
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if humanoid then
		camera.CameraSubject = humanoid
	end
end

-- vigia: câmera Scriptable sem nenhuma cutscene segurando por 3 s = devolve (nenhum caminho deixa o jogador preso)
local function startWatchdog()
	if watchdogOn then
		return
	end
	watchdogOn = true
	task.spawn(function()
		while true do
			task.wait(TC.Watchdog)
			local camera = workspace.CurrentCamera
			if camera and camera.CameraType == Enum.CameraType.Scriptable and os.clock() - heldAt > 3 then
				pcall(restoreCamera)
			end
		end
	end)
end

local function hasCharacter(): boolean
	local character = player.Character
	return character ~= nil and character:FindFirstChildOfClass("Humanoid") ~= nil and character:FindFirstChild("HumanoidRootPart") ~= nil
end

local function rootPart(): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		return root
	end
	return nil
end

-- o que impede qualquer cutscene: nocauteado, perseguido por segurança (atributo Chased do jogador, posto pelo servidor) ou
-- com o alarme de invasão
local function blockers(character: Model): { chased: boolean, knocked: boolean, invasionAlarm: boolean }
	return {
		chased = player:GetAttribute("Chased") == true,
		knocked = character:GetAttribute("Knocked") == true,
		invasionAlarm = Alarm.IsActive(),
	}
end

-- sem nenhum dos três (a do assalto roda com o malote na mão: só ela usa isto sem o calm)
local function undisturbed(): boolean
	local character = player.Character
	if not (character and rootPart()) then
		return false
	end
	local b = blockers(character)
	return not (b.chased or b.knocked or b.invasionAlarm)
end

-- cutscene curta só com o jogador "em paz": vivo, de pé, sem malote, sem alarme e sem segurança atrás (a de malote espera
-- até Carrying zerar)
local function calm(): boolean
	local character = player.Character
	if not undisturbed() or not character then
		return false
	end
	return (tonumber(character:GetAttribute("Carrying")) or 0) <= 0
end

-- dá para começar uma cena agora? (as cenas curtas do SceneKit perguntam antes de tirar a câmera ou pôr algo na tela)
function Cutscenes.Calm(): boolean
	return not (titleActive or cinemaActive) and calm()
end

-- o título ou outra cena está na tela?
function Cutscenes.Busy(): boolean
	return titleActive or cinemaActive
end

-- faixas pretas em cima e embaixo (entram deslizando)
local function buildBars(gui: Instance, height: number?): (Frame, Frame)
	local info = TweenInfo.new(CC.BarTime, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	local top = UI.create("Frame", {
		Name = "BarTop",
		BackgroundColor3 = Color3.new(0, 0, 0),
		BorderSizePixel = 0,
		Size = UDim2.new(1, 0, 0, 0),
		Parent = gui,
	})
	local bottom = UI.create("Frame", {
		Name = "BarBottom",
		AnchorPoint = Vector2.new(0, 1),
		BackgroundColor3 = Color3.new(0, 0, 0),
		BorderSizePixel = 0,
		Position = UDim2.fromScale(0, 1),
		Size = UDim2.new(1, 0, 0, 0),
		Parent = gui,
	})
	for _, bar in { top, bottom } do
		TweenService:Create(bar, info, { Size = UDim2.new(1, 0, height or CC.BarFrac, 0) }):Play()
	end
	return top, bottom
end

local function hideBars(top: Frame, bottom: Frame)
	local info = TweenInfo.new(CC.BarTime, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
	for _, bar in { top, bottom } do
		if bar.Parent then
			TweenService:Create(bar, info, { Size = UDim2.new(1, 0, 0, 0) }):Play()
		end
	end
end

-- botão "Pular ›" pequeno (cinza), no canto de baixo à direita (dentro da faixa preta); high = no canto de cima (Extra)
local function skipButton(parent: Instance, onClick: () -> (), high: boolean?): TextButton
	local edge = if high then 0 else 1
	local button = UI.button({
		Name = "Skip",
		AnchorPoint = Vector2.new(1, edge),
		Position = UDim2.new(1, -20, edge, if high then 10 else -10),
		Size = UDim2.fromOffset(150, 46),
		BackgroundColor3 = C.Gray,
		ZIndex = 5,
		Parent = parent,
	}, Locale.T("TITLE_SKIP"), onClick)
	UI.autoScale(button, Config.UI.Scale.SkipMul)
	return button
end

---------------------------------------------------------------------
-- Alvos no mundo
---------------------------------------------------------------------

local function plotModel(plot: any): Model?
	if typeof(plot) == "Instance" and plot:IsA("Model") then
		return plot
	end
	local index = if type(plot) == "number" then plot else tonumber(player:GetAttribute("Plot"))
	if not index then
		local character = player.Character
		index = character and tonumber(character:GetAttribute("Plot"))
	end
	local plots = Workspace:FindFirstChild("Plots")
	local model = plots and index and index > 0 and plots:FindFirstChild("Plot" .. index)
	if model and model:IsA("Model") then
		return model
	end
	return nil
end

-- a casa do terreno: o Attachment House (ou o centro do modelo); a órbita da primeira entrega gira em volta dela
local function houseCenter(model: Model): Vector3
	local anchors = model:FindFirstChild("Anchors")
	local house = anchors and anchors:FindFirstChild("House")
	if house and house:IsA("Attachment") then
		return house.WorldPosition
	end
	return model:GetPivot().Position
end

-- o ponto Spawn do terreno (o título pousa olhando para ele), ou o centro do modelo
local function plotCenter(model: Model): Vector3
	local anchors = model:FindFirstChild("Anchors")
	local spawn = anchors and anchors:FindFirstChild("Spawn")
	if spawn and spawn:IsA("Attachment") then
		return spawn.WorldPosition
	end
	return model:GetPivot().Position
end

---------------------------------------------------------------------
-- Cutscenes curtas (Orbit e Show)
---------------------------------------------------------------------

local function smooth(alpha: number): number
	return alpha * alpha * (3 - 2 * alpha)
end

-- esconde as telas do jogo (as de nome Avenida...), menos as de `keep`; devolve a função que as traz de volta
local function hideScreens(keep: { [string]: boolean }): () -> ()
	local hidden: { ScreenGui } = {}
	for _, child in playerGui():GetChildren() do
		if child:IsA("ScreenGui") and child.Enabled and not keep[child.Name] and string.sub(child.Name, 1, #TC.OwnGuiPrefix) == TC.OwnGuiPrefix then
			child.Enabled = false
			table.insert(hidden, child)
		end
	end
	return function()
		for _, child in hidden do
			child.Enabled = true
		end
	end
end

-- a câmera volta deslizando do último quadro da cena (last) para a do jogador, que retoma olhando para onde olhava antes (before). A câmera do
-- Roblox tira a direção dela do CFrame que encontra: por isso, antes de cada passo dela, volta o que ela mesma tinha escrito
local BACK = "AvenidaCinemaBack"
local gliding: number? = nil -- a lente em que o deslize de agora vai acabar
local function glideBack(last: CFrame, lastLens: number, before: CFrame, lens: number, seconds: number)
	local t0, own = os.clock(), before
	if gliding then -- um deslize que ainda não acabou dá a vez a este; e a lente de agora é a do meio dele, não a do jogo
		RunService:UnbindFromRenderStep(BACK .. "1")
		RunService:UnbindFromRenderStep(BACK .. "2")
		if math.abs(lens - lastLens) < 0.01 then
			lens = gliding
		end
	end
	gliding = lens
	local function finish()
		gliding = nil
		RunService:UnbindFromRenderStep(BACK .. "1")
		RunService:UnbindFromRenderStep(BACK .. "2")
		local camera = workspace.CurrentCamera
		if camera then
			camera.FieldOfView = lens
		end
	end
	RunService:BindToRenderStep(BACK .. "1", Enum.RenderPriority.Camera.Value - 1, function()
		local camera = workspace.CurrentCamera
		if camera and not (cinemaActive or titleActive) then
			camera.CFrame = own
		end
	end)
	RunService:BindToRenderStep(BACK .. "2", Enum.RenderPriority.Camera.Value + 2, function()
		local camera = workspace.CurrentCamera
		local u = (os.clock() - t0) / seconds
		if u >= 1 or not camera or cinemaActive or titleActive then
			finish()
			return
		end
		own = camera.CFrame
		camera.CFrame = last:Lerp(own, smooth(u))
		camera.FieldOfView = lastLens + (lens - lastLens) * smooth(u)
	end)
end

-- a câmera do jogador olhando para onde ele tem de ir agora, de trás dele (a distância é a do Roblox: daqui ele só tira a direção)
Cutscenes.Toward = nil :: (() -> Vector3?)?
Cutscenes.Entry = nil :: ((step: string) -> ())? -- quem quer saber que o filme da abertura começou ("Film"), que a pessoa pulou ("Skip") ou que ela saiu do título para o jogo ("Over")
local function toward(): CFrame?
	local ask, root = Cutscenes.Toward, rootPart()
	if not (ask and root) then
		return nil
	end
	local ok, at = pcall(ask)
	if not ok then
		warn("[Cutscenes] Toward falhou:", at)
		return nil
	end
	local E = Config.Route.Eye
	local flat = if at then (at - root.Position) * Vector3.new(1, 0, 1) else Vector3.zero
	if flat.Magnitude < 1 then
		return nil
	end
	local down = math.rad(E.Pitch)
	local look = flat.Unit * math.cos(down) - Vector3.new(0, math.sin(down), 0)
	local eye = root.Position + Vector3.new(0, 1.5, 0)
	return CFrame.lookAt(eye - look * 12, eye)
end

-- o corpo vira junto, se ela está parada no chão: senão ele fica de cara para a câmera, de costas para onde vai
local function turnBody(to: CFrame)
	local root = rootPart()
	local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	if root and humanoid and not root.Anchored and not humanoid.Sit and humanoid.MoveDirection.Magnitude < 0.1 then
		root.CFrame = CFrame.lookAt(root.Position, root.Position + to.LookVector * Vector3.new(1, 0, 1))
	end
end

function Cutscenes.Face(): boolean
	local camera = workspace.CurrentCamera
	if cinemaActive or titleActive or not camera or camera.CameraType ~= Enum.CameraType.Custom then
		return false
	end
	local to = toward()
	if not to then
		return false
	end
	local E, flat = Config.Route.Eye, Vector3.new(1, 0, 1)
	local now, want = camera.CFrame.LookVector * flat, to.LookVector * flat
	if now.Magnitude > 0.05 and now.Unit:Dot(want.Unit) >= math.cos(math.rad(E.Wide)) then
		return false -- já está na vista dela
	end
	turnBody(to)
	glideBack(camera.CFrame, camera.FieldOfView, to, camera.FieldOfView, if UI.lessMotion() then 0.01 else E.Time)
	return true
end

-- roda seconds s: frameAt(alpha, câmera inicial) dá o CFrame (e, se quiser, a lente) de cada instante; a primeira parte mistura da câmera do
-- jogador. A montagem (tela, faixas, Pular) também fica dentro do pcall: um erro nela não pode deixar cinemaActive ligado
-- (senão nenhuma cutscene rodaria mais nesta sessão)
-- extra: setup(tela) monta o que vai por cima; clock(segundos) -> alpha (a cena acaba em 1) no lugar de alpha = segundos/seconds;
-- blend = quanto dura a mistura com a câmera do jogador (s); out = a volta deslizando (s; sem ele, corta); keep = esconde as outras telas do
-- jogo, menos estas; skip() = apertou o Pular; done() = a câmera já é do jogador; high = o Pular no alto: no celular ele fica por cima do
-- botão de pulo do Roblox, e há cena em que a pessoa joga e pode pular (o hacker da vitrine)
type Extra = {
	setup: ((ScreenGui) -> ())?, clock: ((number) -> number)?, blend: number?, out: number?, keep: { [string]: boolean }?, skip: (() -> ())?,
	done: (() -> ())?, high: boolean?,
	lead: boolean?, -- acabou: na lição, a câmera volta olhando para o próximo lugar (Cutscenes.Toward), e não para onde olhava antes
	bare: boolean?, -- só a câmera, sem as faixas e sem o Pular (a fuga da cadeia: a tela inteira é o botão)
}
local function runCinema(seconds: number, frameAt: (number, CFrame) -> (CFrame, number?), caption: string?, stillOk: (() -> boolean)?, extra: Extra?)
	cinemaActive = true
	local body = player.Character -- resetou no meio (Game/Reset): a cena era do corpo antigo e acaba na hora
	local gui: ScreenGui? = nil
	local top: Frame?, bottom: Frame? = nil, nil
	local skipped = false
	local before: CFrame?, lens: number? = nil, nil -- a câmera e a lente de antes da cena
	local showScreens: (() -> ())? = nil
	local ok, err = pcall(function()
		local screen = UI.create("ScreenGui", {
			Name = "AvenidaCinema",
			ResetOnSpawn = false,
			IgnoreGuiInset = true,
			DisplayOrder = CC.DisplayOrder,
			ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
			Parent = playerGui(),
		})
		gui = screen
		if not (extra and extra.bare) then
			top, bottom = buildBars(screen)
			skipButton(screen, function()
				skipped = true
			end, extra and extra.high)
		end
		if extra and extra.keep then
			showScreens = hideScreens(extra.keep)
		end
		if extra and extra.setup then
			extra.setup(screen)
		end
		if caption then
			UI.label({
				Name = "Caption",
				AnchorPoint = Vector2.new(0.5, 1),
				Position = UDim2.new(0.5, 0, 1, -14),
				Size = UDim2.fromOffset(520, 44),
				Text = caption,
				TextColor3 = C.Gold,
				StrokeThickness = 2.5,
				ZIndex = 5,
				Parent = screen,
			})
		end

		local camera = workspace.CurrentCamera
		if not camera then
			return
		end
		local startCF = camera.CFrame
		before = startCF
		camera.CameraType = Enum.CameraType.Scriptable
		local t0 = os.clock()
		while not skipped do
			local elapsed = os.clock() - t0
			local alpha = if extra and extra.clock then extra.clock(elapsed) else elapsed / seconds
			if alpha >= 1 or player.Character ~= body or not (stillOk or calm)() then
				break
			end
			camera = workspace.CurrentCamera
			if not camera then
				break
			end
			hold()
			local blendTime = extra and extra.blend or CC.Blend
			local blend = if blendTime > 0 then math.clamp(elapsed / blendTime, 0, 1) else 1
			local cf, fov = frameAt(alpha, startCF)
			camera.CFrame = startCF:Lerp(cf, blend)
			if fov then
				lens = lens or camera.FieldOfView
				camera.FieldOfView = lens + (fov - lens) * blend
			end
			RunService.RenderStepped:Wait()
		end
	end)
	if not ok then
		warn("[Cutscenes] cutscene falhou:", err)
	end
	-- sempre devolve a câmera (e a lente, e as telas), mesmo com erro
	local camera = workspace.CurrentCamera
	local last, lastLens = if camera then camera.CFrame else nil, if camera then camera.FieldOfView else 70
	pcall(restoreCamera)
	cinemaActive = false
	local ahead = if camera and extra and extra.lead then toward() else nil
	if camera and ahead then
		turnBody(ahead)
		glideBack(last :: CFrame, lastLens, ahead, lens or lastLens, math.max(extra and extra.out or 0, if UI.lessMotion() then 0.01 else Config.Route.Eye.Time))
	elseif camera and before and extra and extra.out then
		glideBack(last :: CFrame, lastLens, before, lens or lastLens, extra.out)
	elseif camera and lens then
		camera.FieldOfView = lens
	end
	if showScreens then
		showScreens()
	end
	if extra and skipped and extra.skip then
		pcall(extra.skip)
	end
	if extra and extra.done then
		pcall(extra.done)
	end
	if top and bottom then
		pcall(hideBars, top, bottom)
	end
	task.delay(CC.BarTime + 0.1, function()
		if gui then
			gui:Destroy()
		end
	end)
end

-- a cena de outro módulo (o roubo, o RobberyScene): at() -> (CFrame, lente) de agora, ou nil quando acabou. Só com a tela livre. Devolve true
-- se vai rodar
function Cutscenes.Film(at: () -> (CFrame?, number?), extra: Extra): boolean
	if titleActive or cinemaActive or not hasCharacter() then
		return false
	end
	startWatchdog()
	local cf: CFrame?, fov: number? = nil, nil
	extra.clock = function()
		cf, fov = at()
		return if cf then 0 else 1
	end
	task.spawn(runCinema, 1, function()
		return cf :: CFrame, fov
	end, nil, function()
		return true
	end, extra)
	return true
end

-- primeira entrega: gira em volta da casa enquanto o dinheiro cai
function Cutscenes.Orbit(plot: any, seconds: number?): boolean
	if titleActive or cinemaActive or not hasCharacter() then
		return false
	end
	local character = player.Character :: Model
	if character:GetAttribute("Knocked") == true or Alarm.IsActive() then
		return false
	end
	local model = plotModel(plot)
	local root = rootPart()
	local center = if model then houseCenter(model) elseif root then root.Position else nil
	if not center then
		return false
	end
	local O = CC.Orbit
	local duration = seconds or O.Seconds
	task.spawn(function()
		-- o atributo Carrying pode chegar logo depois do aviso de entrega: espera um pouco
		local waited = 0
		while not calm() and waited < 0.6 do
			waited += task.wait(0.1)
		end
		if titleActive or cinemaActive or not calm() then
			return
		end
		startWatchdog()
		runCinema(duration, function(alpha: number, startCF: CFrame): CFrame
			local a0 = math.atan2(startCF.Position.Z - center.Z, startCF.Position.X - center.X)
			local angle = a0 + math.rad(O.Turn) * smooth(alpha)
			local position = center + Vector3.new(math.cos(angle) * O.Radius, O.Height, math.sin(angle) * O.Radius)
			return CFrame.lookAt(position, center + Vector3.new(0, O.LookUp, 0))
		end, nil, nil, { lead = true })
	end)
	return true
end

-- primeiro roubo de uma loja: a volta rápida em volta do jogador, com o malote na mão. Só roda se HeistRules.CutsceneAllowed
-- (nem perseguido, nem nocauteado, nem alarme de invasão); para sozinha se um deles começar no meio.
function Cutscenes.Heist(seconds: number?): boolean
	if titleActive or cinemaActive or not hasCharacter() then
		return false
	end
	local character = player.Character :: Model
	local b = blockers(character)
	if not HeistRules.CutsceneAllowed({ chased = b.chased, knocked = b.knocked, invasionAlarm = b.invasionAlarm, first = true }) then
		return false
	end
	local root = rootPart()
	if not root then
		return false
	end
	local H = CC.Heist
	local center = root.Position + Vector3.new(0, 2, 0)
	startWatchdog()
	task.spawn(
		runCinema,
		seconds or H.Seconds,
		function(alpha: number, startCF: CFrame): CFrame
			local angle = math.atan2(startCF.Position.Z - center.Z, startCF.Position.X - center.X) + math.rad(H.Turn) * smooth(alpha)
			local position = center + Vector3.new(math.cos(angle) * H.Radius, H.Height, math.sin(angle) * H.Radius)
			return CFrame.lookAt(position, center)
		end,
		nil,
		undisturbed,
		{ lead = true }
	)
	return true
end

-- estabelecimento novo: a câmera mostra o lugar na avenida, devagar para perto (só com o jogador na praça)
function Cutscenes.Show(shopId: string, seconds: number?): boolean
	if titleActive or cinemaActive or not calm() then
		return false
	end
	local root = rootPart()
	local shops = Workspace:FindFirstChild("Shops")
	local shop = shops and shops:FindFirstChild(shopId)
	if not (root and shop and shop:IsA("Model")) then
		return false
	end
	if not CombatRules.InPlaza(root.Position.X, root.Position.Z) then -- (o balcão do Ferro-Velho, onde a arma se compra, fica na vaga dele, fora do círculo)
		return false
	end
	local S = CC.Show
	-- mira o caixa (se não houver, o centro da loja); o recuo vai sempre para o lado da pista (as lojas de z > 0 olham
	-- para -Z e as de z < 0 para +Z), senão a câmera mostraria os fundos
	local register = shop:FindFirstChild("Register")
	local target = if register and register:IsA("BasePart") then register.Position else shop:GetPivot().Position
	local roadSide = if target.Z > 0 then -1 else 1
	local offset = Vector3.new(S.Offset[1], S.Offset[2], roadSide * S.Offset[3]) * (S.Near[shopId] or 1)
	local legs = player.Character and tonumber(player.Character:GetAttribute("Legs"))
	local slow = legs ~= nil and not SpeedGate.May(shopId, TreadmillRules.Shown(legs, tonumber(player:GetAttribute("BaseLevel")) or 1)) -- a arma nova já dá, mas falta esteira: a legenda diz quanto
	local caption = if S.Caption then Locale.T(if slow then "CUT_UNLOCKED_RUN" else "CUT_UNLOCKED", { name = Locale.T("SHOP_" .. shopId), need = SpeedGate.Need(shopId) }) else nil
	startWatchdog()
	task.spawn(
		runCinema,
		seconds or S.Seconds,
		function(alpha: number): CFrame
			local position = (target + offset):Lerp(target, S.Push * smooth(alpha))
			return CFrame.lookAt(position, target + Vector3.new(0, S.LookUp, 0))
		end,
		caption,
		nil,
		{ lead = true }
	)
	return true
end

---------------------------------------------------------------------
-- As cenas da fuga (F-7)
---------------------------------------------------------------------

-- de pé: a única coisa que impede a cena do bueiro
local function standing(): boolean
	local character = player.Character
	return character ~= nil and rootPart() ~= nil and character:GetAttribute("Knocked") ~= true
end

-- o caminho de câmera que o dono fez (ReplicatedStorage/CameraPaths/<name>): CFrameValues com o número do quadro no nome, soltos ou numa
-- pasta Frames. Vale em volta de Origem (um CFrameValue, se houver) ou do centro do mundo. Devolve a câmera em cada parte e quanto dura
local function cameraPath(name: string): (((number) -> CFrame)?, number)
	local paths = ReplicatedStorage:FindFirstChild("CameraPaths")
	local folder = paths and paths:FindFirstChild(name)
	if not folder then
		return nil, 0
	end
	local origin = folder:FindFirstChild("Origem")
	local back = if origin and origin:IsA("CFrameValue") then origin.Value:Inverse() else CFrame.identity
	local frames: { [number]: CFrame } = {}
	local names: { string } = {}
	for _, d in (folder:FindFirstChild("Frames") or folder):GetChildren() do
		local number = tonumber(d.Name)
		if number and d:IsA("CFrameValue") and not frames[number] then
			frames[number] = back * d.Value
			table.insert(names, d.Name)
		end
	end
	local numbers = CutRules.Numbers(names)
	if #numbers < 2 then
		return nil, 0
	end
	return function(u: number): CFrame
		local a, b, k = CutRules.Pick(numbers, u)
		return frames[a]:Lerp(frames[b], k)
	end, CutRules.PathTime(numbers)
end

-- só para onde o corpo olha, no chão
local function yawOf(cf: CFrame): CFrame
	local _, yaw = cf:ToEulerAnglesYXZ()
	return CFrame.Angles(0, yaw, 0)
end

function Cutscenes.Sewer(at: Vector3, to: Vector3, seconds: number?): boolean
	if titleActive or cinemaActive or not hasCharacter() or not standing() then
		return false
	end
	local root = rootPart() :: BasePart
	local cfg = CC.Sewer
	local duration = math.max(0.5, seconds or 2)
	local still = player:GetAttribute("LessMotion") == true
	local path = if still then nil else cameraPath("Sewer")
	local turn = yawOf(root.CFrame)
	local look = turn.LookVector
	local arrivedAt: number? = nil
	local shade: Frame? = nil
	local rings: { Frame } = {}
	local drops: { Frame } = {}

	local function draw(part: string, u: number, dark: number)
		if shade then
			shade.BackgroundTransparency = 1 - dark
		end
		local show = part == "tunnel" and not still
		for i, ring in rings do
			ring.Visible = show
			if show then
				local k = CutRules.Ring(u, i, #rings)
				ring.Size = UDim2.fromScale(0.05 + k * 1.9, 0.05 + k * 1.9)
				-- o túnel faz uma curva: o fundo vai para o lado
				ring.Position = UDim2.fromScale(0.5 + math.sin(u * 4) * 0.12 * (1 - k), 0.5 + math.cos(u * 3) * 0.06 * (1 - k))
				local stroke = ring:FindFirstChildOfClass("UIStroke")
				if stroke then
					stroke.Thickness = 2 + k * 34
					stroke.Transparency = 0.15 + 0.5 * k
				end
			end
		end
		for i, drop in drops do
			drop.Visible = show
			if show then
				local k = CutRules.Ring(u, i + 0.5, #drops)
				local a = i * 2.4
				drop.Position = UDim2.fromScale(0.5 + math.cos(a) * k * 0.7, 0.5 + math.sin(a) * k * 0.7)
				drop.Size = UDim2.fromScale(0.008 + k * 0.04, 0.008 + k * 0.04)
			end
		end
	end

	local function circle(parent: Instance): Frame
		local frame = UI.create("Frame", {
			AnchorPoint = Vector2.new(0.5, 0.5),
			BackgroundTransparency = 1,
			Position = UDim2.fromScale(0.5, 0.5),
			Visible = false,
			Parent = parent,
		})
		UI.create("UIAspectRatioConstraint", { Parent = frame })
		UI.create("UICorner", { CornerRadius = UDim.new(1, 0), Parent = frame })
		return frame
	end

	startWatchdog()
	task.spawn(runCinema, duration, function(alpha: number, startCF: CFrame): CFrame
		local part, u, dark = CutRules.Sewer(alpha, cfg)
		draw(part, u, dark)
		-- na saída a câmera fica como estava na entrada, só que lá: ao devolver, nada pula
		local home = startCF + (to - at)
		if path then
			return CFrame.new(if part == "dive" or (part == "tunnel" and u < 0.5) then at else to) * turn * path(alpha)
		elseif still then
			return if part == "out" then home else startCF
		elseif part == "dive" then
			local back, height, aim = CutRules.Dive(u, cfg)
			local over = CFrame.lookAt(at + Vector3.new(0, height, 0) - look * back, at + Vector3.new(0, aim, 0), look)
			return startCF:Lerp(over, smooth(math.min(1, u * 2)))
		elseif part == "tunnel" then
			return CFrame.lookAt(at + Vector3.new(0, 1, 0) - look * 0.8, at, look)
		end
		local low = CFrame.lookAt(to + Vector3.new(0, 1.5, 0) - look * 6, to + Vector3.new(0, 2.5, 0))
		return low:Lerp(home, smooth(u))
	end, nil, standing, {
		blend = if path then CC.Blend else 0,
		clock = function(elapsed: number): number
			local now = rootPart()
			if not arrivedAt and now and (now.Position - to).Magnitude < cfg.Near then
				arrivedAt = elapsed
			elseif not arrivedAt and elapsed > duration + cfg.Hold then
				return 1 -- não chegou: devolve a câmera e pronto
			end
			return CutRules.Clock(elapsed, duration, arrivedAt, cfg.Gate)
		end,
		setup = function(screen: ScreenGui)
			local cover = UI.create("Frame", {
				Name = "Tunnel",
				BackgroundColor3 = Color3.new(0, 0, 0),
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				ClipsDescendants = true,
				Size = UDim2.fromScale(1, 1),
				ZIndex = 0,
				Parent = screen,
			})
			shade = cover
			if still then
				return
			end
			for i = 1, cfg.Rings do
				local ring = circle(cover)
				UI.create("UIStroke", { Color = Color3.fromRGB(cfg.Ring[1], cfg.Ring[2], cfg.Ring[3]), Thickness = 2, Parent = ring })
				rings[i] = ring
			end
			for i = 1, if player:GetAttribute("LowGfx") == true then 0 else cfg.Drops do
				local drop = circle(cover)
				drop.BackgroundTransparency = 0.2
				drop.BackgroundColor3 = Color3.fromRGB(cfg.Water[1], cfg.Water[2], cfg.Water[3])
				drops[i] = drop
			end
		end,
	})
	return true
end

-- o aviso do ESCAPOU! (o mesmo saco com a etiqueta do roubo); devolve a função que o tira
local function banner(text: string, seconds: number): () -> ()
	local cfg = CC.Escaped
	local screen = UI.create("ScreenGui", {
		Name = "AvenidaBanner",
		ResetOnSpawn = false,
		IgnoreGuiInset = true,
		DisplayOrder = CC.DisplayOrder + 1,
		ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
		Parent = playerGui(),
	})
	local character = player.Character
	local worth = if character then tonumber(character:GetAttribute("Carrying")) or 0 else 0
	local tag = (require(script.Parent:WaitForChild("LootTag")) :: any).New(screen, { Word = text, Icon = "sirene", Money = if worth > 0 then worth else nil })
	task.delay(math.max(0.1, seconds - cfg.Fade), function()
		if screen.Parent then
			tag.Fade(cfg.Fade)
		end
	end)
	task.delay(seconds + 0.1, function()
		screen:Destroy()
	end)
	return function()
		screen:Destroy()
	end
end

function Cutscenes.Escaped(): boolean
	-- com o malote na mão pode; perseguido de novo, nocauteado ou com alarme em casa, não
	if titleActive or cinemaActive or not undisturbed() then
		return false
	end
	local cfg = CC.Escaped
	local root = rootPart() :: BasePart
	local calmed = player:GetAttribute("LessMotion") == true or player:GetAttribute("LowGfx") == true
	local path, pathTime = nil, 0
	if not calmed then
		path, pathTime = cameraPath("Escaped")
	end
	local seconds = if path then pathTime else cfg.Seconds
	local hideBanner = banner(Locale.T("ESCAPED_BANNER"), seconds)
	if calmed then
		return true
	end
	startWatchdog()
	local turn = yawOf(root.CFrame)
	local humanoid = root.Parent and root.Parent:FindFirstChildOfClass("Humanoid")
	local feet = Vector3.new(0, root.Size.Y / 2 + (if humanoid then humanoid.HipHeight else 2), 0)
	local origin = root.Position
	task.spawn(function()
		-- o jogador continua andando: a câmera vai junto, olhando para o mesmo lado
		runCinema(seconds, function(alpha: number, startCF: CFrame): CFrame
			local now = rootPart()
			local at = if now then now.Position else origin
			if path then
				return CFrame.new(at - feet) * turn * path(alpha)
			end
			local k = CutRules.Pull(alpha)
			return startCF + (at - origin) + (startCF.Position - origin) * (cfg.Pull * k) + Vector3.new(0, cfg.Up * k, 0)
		end, nil, undisturbed)
		hideBanner()
	end)
	return true
end

---------------------------------------------------------------------
-- Tela de título
---------------------------------------------------------------------

-- o boneco de verdade durante a cena de abertura: nasce atrás dela, invisível e parado, sem o direcional nem os botões de ação na tela
type Double = {
	Hold: () -> (), -- prende os controles (de novo, se eles só chegaram agora)
	Here: () -> boolean, -- já está na frente do caixa?
	Eye: () -> CFrame?, -- a câmera do Roblox atrás dele, como quando se nasce
	Show: () -> (), -- aparece
	Free: () -> (), -- aparece e anda
}
local function backstage(): Double
	local shown = false
	local shades: { [BasePart]: boolean } = {} -- as peças que faziam sombra: a de alguém invisível também some
	local function veil(amount: number)
		local character = player.Character
		for _, d in if character then character:GetDescendants() else {} do
			if d:IsA("BasePart") or d:IsA("Decal") then
				d.LocalTransparencyModifier = amount
			end
			if amount == 1 and d:IsA("BasePart") and d.CastShadow then
				shades[d] = true
				d.CastShadow = false
			end
		end
	end
	local function controls(on: boolean)
		pcall(function()
			GuiService.TouchControlsEnabled = on
		end)
		pcall(function()
			ProximityPromptService.Enabled = on
		end)
		pcall(function()
			local module = player:WaitForChild("PlayerScripts"):FindFirstChild("PlayerModule")
			local keys = module and (require(module) :: any):GetControls()
			if keys then
				(if on then keys.Enable else keys.Disable)(keys)
			end
		end)
	end
	controls(false)
	local beat = RunService.RenderStepped:Connect(function()
		if not shown then
			veil(1)
		end
	end)
	local function show()
		if not shown then
			shown = true
			player:SetAttribute("Landed", true) -- ele apareceu: as notas do caminho acendem (o StartTrail)
			beat:Disconnect()
			veil(0)
			for part in shades do
				part.CastShadow = true
			end
		end
	end
	return {
		Hold = function()
			controls(false)
		end,
		Here = function()
			local root, at = rootPart(), StartRules.Born()
			return root ~= nil and (root.Position - Vector3.new(at.X, root.Position.Y, at.Z)).Magnitude < 14
		end,
		Eye = function()
			local root = rootPart()
			local face = if root then root.CFrame.LookVector * Vector3.new(1, 0, 1) else Vector3.zero
			if not root or face.Magnitude < 0.1 then
				return nil
			end
			local E = Config.Opening.Eye
			local at = root.Position + Vector3.new(0, E.Up, 0)
			return CFrame.lookAt(at, at + face) * CFrame.Angles(-math.rad(E.Tilt), 0, 0) * CFrame.new(0, 0, E.Back)
		end,
		Show = show,
		Free = function()
			show()
			controls(true)
		end,
	}
end

-- a câmera do Roblox assume de onde a cena de abertura parou: a diferença que sobrar some aos poucos
local function settle(from: CFrame)
	if UI.lessMotion() then
		return
	end
	local name, started = "AvenidaPouso", os.clock()
	RunService:BindToRenderStep(name, Enum.RenderPriority.Camera.Value + 1, function()
		local camera = workspace.CurrentCamera
		local k = (os.clock() - started) / CC.Blend
		if k >= 1 or not camera or camera.CameraType ~= Enum.CameraType.Custom or (camera.CFrame.Position - from.Position).Magnitude > 30 then
			RunService:UnbindFromRenderStep(name)
			return
		end
		camera.CFrame = from:Lerp(camera.CFrame, k * k * (3 - 2 * k))
	end)
end

function Cutscenes.Title(onPlay: () -> ())
	if titleActive then
		return
	end
	titleActive = true
	startWatchdog()

	local finished = false
	local told = false -- o servidor já sabe que pode criar o boneco
	local gui: ScreenGui? = nil
	local content: CanvasGroup? = nil
	local bars: { Frame }? = nil
	local hidden: { [ScreenGui]: boolean } = {}
	local conns: { RBXScriptConnection } = {}
	local scene: any = nil -- a cena de abertura, enquanto existe
	local double: Double? = nil -- e o boneco de verdade, atrás dela
	local deadline = os.clock() + TC.Timeout
	local lens = if workspace.CurrentCamera then workspace.CurrentCamera.FieldOfView else 70 -- a lente do jogo, devolvida na saída
	local signAt: number? = nil -- a vista do letreiro está no ar desde quando (nil: quem manda na câmera é a cena)
	local divedAt: number? = nil -- quando o JOGAR a mandou passar por baixo dele

	-- a câmera está no lugar e a tela montada: a tela de carregamento pode sair
	local function ready()
		player:SetAttribute("TitleStage", "Pronto")
	end

	-- a tela de carregamento ainda está na frente
	local function curtain(): boolean
		return playerGui():FindFirstChild("EntradaCarregando") ~= nil and player:GetAttribute("LoadingGone") ~= true
	end

	-- a vista do título é a foto da tela de carregamento, viva (o primeiro quadro da abertura: o letreiro aceso no fim de tarde). Ela respira de
	-- leve e, no JOGAR, passa por baixo do letreiro e segue pela avenida até o boneco nascer
	local function sign()
		local camera = workspace.CurrentCamera
		if not signAt or not camera then
			return
		end
		if curtain() then
			signAt = os.clock() -- atrás da foto fica parada, igual a ela
		end
		local shot, D = Config.Opening.Shots[1], TC.Drift
		local now, still = os.clock(), UI.lessMotion()
		local from, to, wide = OpeningRules.Camera(shot, 0)
		local k = if still then 0 else 0.5 - 0.5 * math.cos((now - signAt) / D.Every * math.pi * 2)
		local at, look = v3(from):Lerp(v3(D.Pos), k), v3(to):Lerp(v3(D.Look), k)
		if divedAt and not still then
			local under, ahead, open = OpeningRules.Camera(shot, TC.Dive.From + now - divedAt)
			local by = math.min(1, (now - divedAt) / TC.Dive.Blend)
			by = by * by * (3 - 2 * by)
			at, look, wide = at:Lerp(v3(under), by), look:Lerp(v3(ahead), by), wide + (open - wide) * by
		end
		local size = UI.viewport()
		camera.CFrame = CFrame.lookAt(at, look)
		camera.FieldOfView = OpeningRules.Fov(wide, if size.Y > 0 then size.X / size.Y else 16 / 9)
	end

	local function showSign()
		if openingLoaded then
			Opening.Dusk(true)
		end
		signAt = os.clock()
		sign()
	end

	-- quem pula a abertura no meio: a fachada da loja em que ele vai nascer, até o boneco chegar. Quem já entregou nasce em casa: a base vista de cima
	-- (ou a praça, se ainda não há terreno)
	local function landing(): CFrame
		if OpeningRules.Wants(true, player:GetAttribute("Tutorial")) then
			local at, side = StartRules.Born()
			local L = TC.Shop
			return CFrame.lookAt(Vector3.new(at.X, L.Up, at.Z - side * L.Back), Vector3.new(at.X, L.Look, at.Z))
		end
		local model = plotModel(nil)
		if model then
			local at = plotCenter(model)
			local toPlaza = Vector3.new(-at.X, 0, -at.Z)
			local back = if toPlaza.Magnitude > 1 then toPlaza.Unit else Vector3.new(1, 0, 0)
			return CFrame.lookAt(at + back * TC.Land.Back + Vector3.new(0, TC.Land.Up, 0), at + Vector3.new(0, 4, 0))
		end
		return CFrame.lookAt(v3(TC.NoPlot.Pos), v3(TC.NoPlot.Look))
	end

	-- tira a cena de abertura e deixa a câmera na base (stay: onde a cena a deixou, que já é a do jogo; a luz volta à hora dele aos poucos)
	local function endScene(stay: boolean?)
		if scene then
			local old = scene
			scene = nil
			pcall(old.Clear, if stay then Config.Opening.Ease else nil)
			local camera = workspace.CurrentCamera
			if camera and not stay then
				camera.CFrame = landing()
			end
		end
	end

	local function tell()
		if told then
			return
		end
		told = true
		local ok, err = pcall(onPlay)
		if not ok then
			warn("[Cutscenes] onPlay falhou:", err)
		end
	end

	-- devolve só o que o título escondeu (e que ainda existe)
	local function showScreens()
		for other in hidden do
			if other.Parent and not other.Enabled then
				other.Enabled = true
			end
		end
		table.clear(hidden)
	end

	-- espera o personagem (e a câmera passar por baixo do letreiro) e só então a devolve: o servidor cria o personagem depois do TitleDone;
	-- from = de onde a cena a entrega
	local function releaseCamera(from: CFrame?)
		task.spawn(function()
			local started = os.clock()
			local least = if divedAt and not UI.lessMotion() then TC.Dive.Least else 0
			while os.clock() - started < TC.CharWait and (os.clock() - started < least or not hasCharacter()) do
				hold()
				task.wait()
			end
			signAt = nil
			if not from and openingLoaded then
				Opening.Dusk(false) -- num corte, a luz troca junto com a imagem
			end
			pcall(restoreCamera)
			local camera = workspace.CurrentCamera
			if camera then
				camera.FieldOfView = lens
			end
			if double then
				double.Free()
			end
			if from then
				pcall(settle, from)
			end
			for _, c in conns do
				c:Disconnect()
			end
			table.clear(conns)
			titleActive = false
		end)
	end

	-- sai do título, uma vez só. landed = a cena de abertura acabou, com a câmera já na do jogo: as telas do jogo entram na hora
	local function leave(landed: boolean)
		if finished then
			return
		end
		finished = true
		local camera = workspace.CurrentCamera
		local from = if landed and camera then camera.CFrame else nil
		if signAt then
			divedAt = os.clock()
		end
		pcall(endScene, landed)
		ready()
		tell()
		if Cutscenes.Entry then
			pcall(Cutscenes.Entry, "Over")
		end
		local info = TweenInfo.new(TC.Fade, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
		pcall(function()
			if content then
				TweenService:Create(content, info, { GroupTransparency = 1 }):Play()
			end
			if bars then
				for _, bar in bars do
					TweenService:Create(bar, info, { Size = UDim2.new(1, 0, 0, 0) }):Play()
				end
			end
		end)
		task.delay(TC.Fade + 0.05, function()
			if gui then
				gui:Destroy()
			end
			showScreens()
		end)
		if landed then
			showScreens()
		end
		releaseCamera(from)
	end

	local function finish()
		leave(false)
	end

	-- segura a câmera enquanto o título existe (o vigia não mexe; se o personagem nascer pelo tempo limite do servidor, o Roblox solta a
	-- câmera e aqui ela volta) e esconde as outras telas
	table.insert(
		conns,
		RunService.Heartbeat:Connect(function()
			hold()
			local camera = workspace.CurrentCamera
			if (not finished or divedAt) and camera and camera.CameraType ~= Enum.CameraType.Scriptable then
				camera.CameraType = Enum.CameraType.Scriptable
			end
		end)
	)

	local setupOk, setupErr = pcall(function()
		local pg = playerGui()
		local camera = workspace.CurrentCamera
		if camera then
			camera.CameraType = Enum.CameraType.Scriptable
		end
		showSign()
		table.insert(conns, RunService.RenderStepped:Connect(sign))

		local screen = UI.create("ScreenGui", {
			Name = "AvenidaTitle",
			ResetOnSpawn = false,
			IgnoreGuiInset = true,
			DisplayOrder = TC.DisplayOrder,
			ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
			Parent = pg,
		})
		gui = screen

		-- só as telas do jogo (nome Avenida...): as do Roblox (TouchGui do analógico, chat...) são de quem as criou,
		-- que liga e desliga sozinho; mexer nelas deixaria o analógico do celular escondido ou aparecendo fora de hora
		local function hideOther(child: Instance)
			if not finished and child:IsA("ScreenGui") and child ~= screen and child.Enabled and string.sub(child.Name, 1, #TC.OwnGuiPrefix) == TC.OwnGuiPrefix then
				child.Enabled = false
				hidden[child] = true
			end
		end
		for _, child in pg:GetChildren() do
			hideOther(child)
		end
		table.insert(conns, pg.ChildAdded:Connect(hideOther))

		local topBar, bottomBar = buildBars(screen, 0)
		bars = { topBar, bottomBar }

		-- o nome do jogo é o letreiro: por cima dele, só o JOGAR
		local group = UI.create("CanvasGroup", {
			Name = "Content",
			BackgroundTransparency = 1,
			Size = UDim2.fromScale(1, 1),
			Parent = screen,
		})
		content = group
		local playButton = UI.button({
			Name = "Play",
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(0.5, TC.Play.Y),
			Size = UDim2.fromOffset(TC.Play.W, TC.Play.H),
			BackgroundColor3 = C.Green,
			Parent = group,
		}, Locale.T("PLAY"), finish)
		UI.autoScale(playButton)

		task.spawn(function()
			while not finished and playButton.Parent do
				UI.pulse(playButton, TC.PulseAmount)
				task.wait(TC.PulseEvery)
			end
		end)
	end)
	if not setupOk then
		warn("[Cutscenes] título falhou:", setupErr)
		finish()
		return
	end

	-- segurança: sem clique até o prazo, sai sozinho (o servidor também libera pelo tempo limite)
	task.spawn(function()
		while not finished and os.clock() < deadline do
			task.wait(0.2)
		end
		finish()
	end)

	-- a primeira vez: a cena de abertura, que acaba na frente do caixa da Pastelaria com a câmera do jogo. false = não deu para montar
	local function playOpening(): boolean
		if not openingLoaded or not content or not gui then
			return false
		end
		local O = Config.Opening
		local group, screen = content, gui :: ScreenGui
		local ok, made = pcall(Opening.Prepare, O.Prepare, lens)
		if not ok then
			warn("[Cutscenes] a abertura não montou:", made)
		end
		if not ok or not made then
			return false
		end
		if finished then
			pcall(made.Clear)
			return true
		end
		scene = made
		signAt = nil
		local mounted, mountErr = pcall(made.Mount, playerGui())
		if not mounted then
			warn("[Cutscenes] a abertura não montou:", mountErr)
			endScene()
			showSign()
			return false
		end
		local behind = backstage()
		double = behind

		-- na cena não há nada por cima: só as faixas, o Pular e, no fim, a legenda
		local function film(on: boolean)
			group.Visible = not on
			for _, bar in bars or {} do
				TweenService:Create(bar, TweenInfo.new(CC.BarTime), { Size = UDim2.new(1, 0, if on then O.Bar else 0, 0) }):Play()
			end
		end
		group.Visible = false
		local K = O.Caption
		local caption = UI.create("CanvasGroup", {
			Name = "Legenda",
			AnchorPoint = Vector2.new(0.5, 1),
			Position = UDim2.new(0.5, 0, 1 - O.Bar, -6),
			Size = UDim2.fromOffset(640, K.Size + 24),
			BackgroundTransparency = 1,
			GroupTransparency = 1,
			ZIndex = 4,
			Parent = screen,
		}, {
			UI.label({ Name = "Texto", Size = UDim2.fromScale(1, 1), Text = Locale.T("OPENING_LAST"), TextScaled = false, TextSize = K.Size, StrokeThickness = 2.5 }),
		})
		UI.autoScale(caption)
		local function count(step: string)
			if Cutscenes.Entry then
				pcall(Cutscenes.Entry, step)
			end
		end
		local skip = skipButton(screen, function()
			count("Skip")
			finish()
		end)
		ready()
		-- o relógio só anda com a tela de carregamento saindo da frente
		local waited = 0
		while curtain() and waited < 2 and not finished do
			waited += task.wait()
		end
		if finished then
			return true
		end
		film(true)
		deadline = os.clock() + OpeningRules.Total(O.Shots) + O.Late + 2
		-- o boneco nasce já, na frente do caixa e escondido atrás da cena: quando ela chega lá, ninguém espera por ele
		behind.Hold()
		tell()
		count("Film")
		made.Play({
			Base = behind.Hold,
			Caption = function(on: boolean)
				TweenService:Create(caption, TweenInfo.new(K.Fade), { GroupTransparency = if on then 0 else 1 }):Play()
			end,
			Here = behind.Here,
			Reveal = behind.Show,
			Eye = behind.Eye,
			Wait = function(over: number)
				return over < O.Late and not behind.Here()
			end,
			Done = function(failed: string?)
				skip:Destroy()
				if finished then
					return
				elseif not failed then
					leave(true)
					return
				end
				warn("[Cutscenes] a abertura parou:", failed)
				endScene()
				caption:Destroy()
				film(false)
				showSign()
				deadline = os.clock() + O.TitleStay
			end,
		})
		return true
	end

	task.spawn(function()
		local ok, err = pcall(function()
			local waited = 0
			while player:GetAttribute("Loaded") ~= true and waited < TC.LoadWait and not finished do
				waited += task.wait(0.1)
			end
			if finished then
				return
			end
			if OpeningRules.Wants(player:GetAttribute("Loaded"), player:GetAttribute("Tutorial")) and playOpening() then
				return
			end
			ready()
		end)
		if not ok then
			warn("[Cutscenes] a abertura falhou:", err)
			endScene()
			if content and not finished then
				content.Visible = true
				showSign()
			end
			ready()
		end
	end)
end

return Cutscenes
