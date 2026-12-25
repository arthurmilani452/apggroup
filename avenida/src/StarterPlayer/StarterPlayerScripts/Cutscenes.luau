--[[
	Cutscenes (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Cutscenes do GDD 13.5, todas com a câmera em Scriptable, faixas pretas (letterbox) e botão Pular:
	  • Cutscenes.Title(onPlay)       - tela de título: câmera voando pela avenida atrás do logo + botão JOGAR.
	      Primeira vez (atributo Tutorial = 0): a cena de abertura (o Opening, 15 s, com o Pular), que acaba na base do jogador com a câmera
	      já na do jogo: sem JOGAR, o tutorial começa ali. O boneco de verdade nasce atrás dela, escondido e parado, até ela dar a vez.
	      Se ela parar no meio: o logo com o JOGAR em cima da base (sai sozinho em Config.Opening.TitleStay s). Se não der para montar:
	      voo longo, praça -> fim da avenida -> volta -> desce até o terreno (~9 s).
	      Depois: voo curto (vai e volta devagar pela avenida). JOGAR / Pular funcionam a qualquer momento.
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
local OpeningRules = require(Shared:WaitForChild("OpeningRules"))
-- a cena de abertura é um extra: se o módulo dela falhar, o título segue com o voo de antes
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

local function enumItem(enum: any, name: string?, default: any): any
	if not name then
		return default
	end
	local ok, value = pcall(function()
		return enum[name]
	end)
	return if ok and value then value else default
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
local function buildBars(gui: Instance): (Frame, Frame)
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
		TweenService:Create(bar, info, { Size = UDim2.new(1, 0, CC.BarFrac, 0) }):Play()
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

local function plazaCenter(): Vector3
	local map = Workspace:FindFirstChild("Map")
	local plaza = map and map:FindFirstChild("Plaza")
	if plaza and plaza:IsA("BasePart") then
		return Vector3.new(plaza.Position.X, 0, plaza.Position.Z)
	end
	return Vector3.zero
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
local function glideBack(last: CFrame, lastLens: number, before: CFrame, lens: number, seconds: number)
	local t0, own = os.clock(), before
	local function finish()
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
	bare: boolean?, -- só a câmera, sem as faixas e sem o Pular (a fuga da cadeia: a tela inteira é o botão)
}
local function runCinema(seconds: number, frameAt: (number, CFrame) -> (CFrame, number?), caption: string?, stillOk: (() -> boolean)?, extra: Extra?)
	cinemaActive = true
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
			if alpha >= 1 or not (stillOk or calm)() then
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
	if camera and before and extra and extra.out then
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
		end, nil)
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
		undisturbed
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
	local plaza = plazaCenter()
	local flat = Vector3.new(root.Position.X - plaza.X, 0, root.Position.Z - plaza.Z)
	if flat.Magnitude > Config.Map.PlazaRadius then
		return false
	end
	local S = CC.Show
	-- mira o caixa (se não houver, o centro da loja); o recuo vai sempre para o lado da pista (as lojas de z > 0 olham
	-- para -Z e as de z < 0 para +Z), senão a câmera mostraria os fundos
	local register = shop:FindFirstChild("Register")
	local target = if register and register:IsA("BasePart") then register.Position else shop:GetPivot().Position
	local roadSide = if target.Z > 0 then -1 else 1
	local offset = Vector3.new(S.Offset[1], S.Offset[2], roadSide * S.Offset[3]) * (S.Near[shopId] or 1)
	local caption = if S.Caption then Locale.T("CUT_UNLOCKED", { name = Locale.T("SHOP_" .. shopId) }) else nil
	startWatchdog()
	task.spawn(
		runCinema,
		seconds or S.Seconds,
		function(alpha: number): CFrame
			local position = (target + offset):Lerp(target, S.Push * smooth(alpha))
			return CFrame.lookAt(position, target + Vector3.new(0, S.LookUp, 0))
		end,
		caption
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

-- o letreiro grande; devolve a função que o tira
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
	local _, fade = UI.burst(screen, "Banner", text, cfg.Size, cfg.Y)
	task.delay(math.max(0.1, seconds - cfg.Fade), function()
		if screen.Parent then
			fade(cfg.Fade)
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
	Here: () -> boolean, -- já está na base dele?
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
			local root, plot = rootPart(), plotModel(nil)
			return root ~= nil and plot ~= nil and (root.Position - plotCenter(plot)).Magnitude < 14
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
	local flightToken = 0
	local currentTween: Tween? = nil
	local gui: ScreenGui? = nil
	local content: CanvasGroup? = nil
	local bars: { Frame }? = nil
	local hidden: { [ScreenGui]: boolean } = {}
	local conns: { RBXScriptConnection } = {}
	local scene: any = nil -- a cena de abertura, enquanto existe
	local double: Double? = nil -- e o boneco de verdade, atrás dela
	local deadline = os.clock() + TC.Timeout

	-- a câmera está no lugar e a tela montada: a tela de carregamento pode sair
	local function ready()
		player:SetAttribute("TitleStage", "Pronto")
	end

	local function stopFlight()
		flightToken += 1
		if currentTween then
			currentTween:Cancel()
			currentTween = nil
		end
	end

	-- a vista da base: o terreno do jogador (ou a praça, se ainda não há terreno)
	local function landing(): CFrame
		local model = plotModel(nil)
		if model then
			local at = plotCenter(model)
			local toPlaza = Vector3.new(-at.X, 0, -at.Z)
			local back = if toPlaza.Magnitude > 1 then toPlaza.Unit else Vector3.new(1, 0, 0)
			local L = TC.LongLand
			return CFrame.lookAt(at + back * L.Back + Vector3.new(0, L.Up, 0), at + Vector3.new(0, 4, 0))
		end
		return CFrame.lookAt(v3(TC.LongNoPlot.Pos), v3(TC.LongNoPlot.Look))
	end

	-- tira a cena de abertura e deixa a câmera na base (stay: onde a cena a deixou, que já é a do jogo)
	local function endScene(stay: boolean?)
		if scene then
			local old = scene
			scene = nil
			pcall(old.Clear)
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

	-- espera o personagem e só então devolve a câmera (o servidor cria o personagem depois do TitleDone); from = de onde a cena a entrega
	local function releaseCamera(from: CFrame?)
		task.spawn(function()
			local started = os.clock()
			while os.clock() - started < TC.CharWait and not hasCharacter() do
				hold()
				task.wait(0.1)
			end
			pcall(restoreCamera)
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
		stopFlight()
		local camera = workspace.CurrentCamera
		local from = if landed and camera then camera.CFrame else nil
		pcall(endScene, landed)
		ready()
		tell()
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
			if not finished and camera and camera.CameraType ~= Enum.CameraType.Scriptable then
				camera.CameraType = Enum.CameraType.Scriptable
			end
		end)
	)

	local setupOk, setupErr = pcall(function()
		local pg = playerGui()
		local camera = workspace.CurrentCamera
		local first = TC.Long[1]
		if camera then
			camera.CameraType = Enum.CameraType.Scriptable
			camera.CFrame = CFrame.lookAt(v3(first.Pos), v3(first.Look))
		end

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

		local topBar, bottomBar = buildBars(screen)
		bars = { topBar, bottomBar }

		local group = UI.create("CanvasGroup", {
			Name = "Content",
			BackgroundTransparency = 1,
			Size = UDim2.fromScale(1, 1),
			Parent = screen,
		})
		content = group

		-- logo: a última palavra do GAME_NAME fica sozinha embaixo ("ROUBE A" / "AVENIDA")
		local name = Locale.T("GAME_NAME")
		local word, rest = string.match(name, "^(.+)%s+(%S+)$")
		local line1, line2 = word or name, rest or ""
		local gold = Color3.fromRGB(TC.Gold[1], TC.Gold[2], TC.Gold[3])
		local logo = UI.create("Frame", {
			Name = "Logo",
			AnchorPoint = Vector2.new(0.5, 0.5),
			BackgroundTransparency = 1,
			Position = UDim2.fromScale(0.5, TC.LogoY),
			Rotation = TC.LogoRotation,
			Size = UDim2.fromOffset(620, 230),
			Parent = group,
		})
		UI.autoScale(logo)
		local function line(id: string, at: any, down: number, said: string, color: Color3, thickness: number)
			UI.label({
				Name = id,
				Position = UDim2.fromOffset(at.X, at.Y + down),
				Size = UDim2.fromOffset(at.W, at.H),
				Text = said,
				TextColor3 = color,
				StrokeThickness = thickness,
				Parent = logo,
			})
		end
		line("Line1", TC.Line1, 0, line1, gold, 8)
		line("Line2Back", TC.Line2, 0, line2, C.Red, 8)
		line("Line2Side", TC.Line2, TC.Side, line2, C.Red, 8)
		line("Line2", TC.Line2, 0, line2, Color3.new(1, 1, 1), 0)
		local K = TC.Stamp
		local stamp = UI.create("Frame", {
			Name = "Stamp",
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromOffset(K.X, K.Y),
			Size = UDim2.fromOffset(K.W, K.H),
			Rotation = K.Rotation,
			BackgroundColor3 = C.Red,
			ZIndex = 2,
			Skin = false,
			Parent = logo,
		}, { UI.corner(14), UI.border(C.Dark, 5) })
		UI.label({
			Name = "Text",
			Position = UDim2.fromOffset(8, 4),
			Size = UDim2.new(1, -16, 1, -8),
			Text = Locale.T("TITLE_STAMP"),
			Font = UI.TitleFont,
			StrokeThickness = 3,
			ZIndex = 3,
			Parent = stamp,
		})
		local tagline = UI.label({
			Name = "Tagline",
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(0.5, 0.53),
			Size = UDim2.fromOffset(520, 36),
			Text = Locale.T("TITLE_TAGLINE"),
			StrokeThickness = 2.5,
			Parent = group,
		})
		UI.autoScale(tagline)

		local playButton = UI.button({
			Name = "Play",
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(0.5, 0.69),
			Size = UDim2.fromOffset(320, 88),
			BackgroundColor3 = C.Green,
			Parent = group,
		}, Locale.T("PLAY"), finish)
		UI.autoScale(playButton)

		skipButton(group, finish)
		local beta = UI.label({
			Name = "Beta",
			AnchorPoint = Vector2.new(0, 1),
			Position = UDim2.new(0, 20, 1, -14),
			Size = UDim2.fromOffset(300, 52), -- duas linhas: no celular em pé, uma só passaria por baixo do Pular
			Text = Locale.T("TITLE_BETA"),
			TextWrapped = true,
			TextYAlignment = Enum.TextYAlignment.Bottom,
			TextColor3 = C.TextSoft,
			StrokeThickness = 1.5,
			TextXAlignment = Enum.TextXAlignment.Left,
			Parent = group,
		})
		UI.autoScale(beta)

		UI.popIn(logo)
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

	-- o voo (em outra thread; JOGAR cancela a qualquer momento)
	local function flyTo(token: number, target: CFrame, time: number, style: string?, dir: string?): boolean
		local camera = workspace.CurrentCamera
		if finished or token ~= flightToken or not camera then
			return false
		end
		local info = TweenInfo.new(
			time,
			enumItem(Enum.EasingStyle, style, Enum.EasingStyle.Sine),
			enumItem(Enum.EasingDirection, dir, Enum.EasingDirection.InOut)
		)
		local tween = TweenService:Create(camera, info, { CFrame = target })
		currentTween = tween
		tween:Play()
		local state = tween.Completed:Wait()
		if currentTween == tween then
			currentTween = nil
		end
		return state == Enum.PlaybackState.Completed and not finished and token == flightToken
	end

	-- vai e volta devagar entre dois CFrames até alguém chamar stopFlight
	local function loop(token: number, from: CFrame, to: CFrame, time: number)
		local camera = workspace.CurrentCamera
		if finished or token ~= flightToken or not camera then
			return
		end
		camera.CFrame = from
		local tween = TweenService:Create(camera, TweenInfo.new(time, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true), { CFrame = to })
		currentTween = tween
		tween:Play()
	end

	-- a primeira vez: a cena de abertura, que acaba na base com a câmera do jogo. false = não deu para montar
	local function playOpening(token: number): boolean
		if not openingLoaded or not content or not gui then
			return false
		end
		local O = Config.Opening
		local group, screen = content, gui :: ScreenGui
		local ok, made = pcall(Opening.Prepare, O.Prepare)
		if not ok then
			warn("[Cutscenes] a abertura não montou:", made)
		end
		if not ok or not made then
			return false
		end
		if finished or token ~= flightToken then
			pcall(made.Clear)
			return true
		end
		scene = made
		local mounted, mountErr = pcall(made.Mount, playerGui())
		if not mounted then
			warn("[Cutscenes] a abertura não montou:", mountErr)
			endScene()
			return false
		end
		local behind = backstage()
		double = behind

		-- por cima da cena, só o logo na hora dele: menor, no alto, com a frase da base embaixo (e faixas mais finas que as do título)
		local logo = group:FindFirstChild("Logo") :: Frame
		local line = UI.label({
			Name = "Base",
			Position = UDim2.fromOffset(0, 222),
			Size = UDim2.fromOffset(620, 58),
			Text = Locale.T("OPENING_BASE"),
			Font = UI.TitleFont,
			StrokeThickness = 5,
			Parent = logo,
		})
		local fading: Tween? = nil -- o logo saindo
		local function look(filming: boolean)
			if fading then
				fading:Cancel()
			end
			group.Visible, group.GroupTransparency, line.Visible = not filming, 0, filming
			for _, child in group:GetChildren() do
				if child:IsA("GuiObject") and child ~= logo then
					child.Visible = not filming
				end
			end
			logo.AnchorPoint = Vector2.new(0.5, if filming then 0 else 0.5)
			logo.Position = if filming then UDim2.new(0.5, 0, O.Bar, 4) else UDim2.fromScale(0.5, TC.LogoY)
			local view = UI.viewport()
			UI.autoScale(logo, if not filming then 1 elseif view.X > view.Y then O.Mark.Wide else O.Mark.Tall)
			for _, bar in bars or {} do
				TweenService:Create(bar, TweenInfo.new(CC.BarTime), { Size = UDim2.new(1, 0, if filming then O.Bar else CC.BarFrac, 0) }):Play()
			end
		end
		look(true)
		local skip = skipButton(screen, finish)
		ready()
		-- o relógio só anda com a tela de carregamento saindo da frente
		local waited = 0
		while playerGui():FindFirstChild("EntradaCarregando") and player:GetAttribute("LoadingGone") ~= true and waited < 2 and not finished do
			waited += task.wait()
		end
		if finished then
			return true
		end
		deadline = os.clock() + OpeningRules.Total(O.Shots) + O.Late + 2
		made.Play({
			Base = function()
				behind.Hold()
				tell()
			end,
			Logo = function(on: boolean)
				if on then
					group.Visible = true
					UI.popIn(logo)
				else
					local out = TweenService:Create(group, TweenInfo.new(0.3), { GroupTransparency = 1 })
					fading = out
					out:Play()
				end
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
				look(false)
				UI.popIn(logo)
				deadline = os.clock() + O.TitleStay
				local land = landing()
				loop(token, land, land * CFrame.new(8, 2, 0), TC.Short.Time / 2)
			end,
		})
		return true
	end

	task.spawn(function()
		local ok, err = pcall(function()
			local token = flightToken
			local waited = 0
			while player:GetAttribute("Loaded") ~= true and waited < TC.LoadWait and not finished do
				waited += task.wait(0.1)
			end
			if finished or token ~= flightToken then
				return
			end
			local first = OpeningRules.Wants(player:GetAttribute("Loaded"), player:GetAttribute("Tutorial"))
			if first and playOpening(token) then
				return
			end
			ready()
			if finished or token ~= flightToken then
				return
			end
			if first then
				for i = 2, #TC.Long do
					local p = TC.Long[i]
					if not flyTo(token, CFrame.lookAt(v3(p.Pos), v3(p.Look)), p.Time, p.Style, p.Dir) then
						return
					end
				end
				local land = landing()
				if not flyTo(token, land, TC.LongLand.Time, "Sine", "InOut") then
					return
				end
				-- chegou na base: fica pairando de leve até o jogador clicar
				loop(token, land, land * CFrame.new(8, 2, 0), TC.Short.Time / 2)
			else
				local S = TC.Short
				loop(
					token,
					CFrame.lookAt(v3(S.From.Pos), v3(S.From.Look)),
					CFrame.lookAt(v3(S.To.Pos), v3(S.To.Look)),
					S.Time
				)
			end
		end)
		if not ok then
			warn("[Cutscenes] voo falhou:", err)
			endScene()
			if content and not finished then
				content.Visible = true
			end
			ready()
		end
	end)
end

return Cutscenes
