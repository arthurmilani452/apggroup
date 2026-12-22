--[[
	Cutscenes (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Cutscenes do GDD 13.5, todas com a câmera em Scriptable, faixas pretas (letterbox) e botão Pular:
	  • Cutscenes.Title(onPlay)       - tela de título: câmera voando pela avenida atrás do logo + botão JOGAR.
	      Primeira vez (atributo Tutorial = 0): voo longo, praça -> zona 5 -> volta -> desce até o terreno do jogador (~9 s).
	      Depois: voo curto (vai e volta devagar pela avenida). JOGAR / Pular funcionam a qualquer momento.
	      onPlay() é chamado UMA vez ao sair (o ClientMain manda o TitleDone ao servidor). Se algo falhar, ou se passar
	      Config.Cutscenes.Title.Timeout sem clique, sai sozinho: o jogador nunca fica preso no título.
	  • Cutscenes.Orbit(plot, seconds) - gira em volta da casa (primeira entrega); plot = Model, índice ou nil (o seu)
	  • Cutscenes.Heist(seconds)      - volta rápida em volta do jogador no primeiro roubo de uma loja (com o malote na mão)
	  • Cutscenes.Show(shopId, seconds) - mostra o estabelecimento novo (só se o jogador está na praça)
	  Orbit e Show devolvem true se vão rodar. Nenhuma roda com o jogador nocauteado, perseguido (Chased), carregando malote (menos a Heist) ou com alarme,
	  e param sozinhas se uma dessas coisas começar no meio. Sempre devolvem a câmera ao jogador (CameraType Custom +
	  CameraSubject no Humanoid); um vigia (watchdog) também devolve se a câmera ficar Scriptable sem cutscene.
]]

local Players = game:GetService("Players")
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

-- botão "Pular ›" pequeno (cinza), no canto de baixo à direita (dentro da faixa preta)
local function skipButton(parent: Instance, onClick: () -> ()): TextButton
	local button = UI.button({
		Name = "Skip",
		AnchorPoint = Vector2.new(1, 1),
		Position = UDim2.new(1, -20, 1, -10),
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

-- roda seconds s: frameAt(alpha, câmera inicial) dá o CFrame de cada instante; a primeira parte mistura da câmera do jogador
-- A montagem (tela, faixas, Pular) também fica dentro do pcall: um erro nela não pode deixar cinemaActive ligado
-- (senão nenhuma cutscene rodaria mais nesta sessão)
local function runCinema(seconds: number, frameAt: (number, CFrame) -> CFrame, caption: string?, stillOk: (() -> boolean)?)
	cinemaActive = true
	local gui: ScreenGui? = nil
	local top: Frame?, bottom: Frame? = nil, nil
	local skipped = false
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
		top, bottom = buildBars(screen)
		skipButton(screen, function()
			skipped = true
		end)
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
		camera.CameraType = Enum.CameraType.Scriptable
		local t0 = os.clock()
		while not skipped do
			local elapsed = os.clock() - t0
			if elapsed >= seconds or not (stillOk or calm)() then
				break
			end
			camera = workspace.CurrentCamera
			if not camera then
				break
			end
			hold()
			local blend = math.clamp(elapsed / CC.Blend, 0, 1)
			camera.CFrame = startCF:Lerp(frameAt(elapsed / seconds, startCF), blend)
			RunService.RenderStepped:Wait()
		end
	end)
	if not ok then
		warn("[Cutscenes] cutscene falhou:", err)
	end
	-- sempre devolve a câmera, mesmo com erro
	pcall(restoreCamera)
	cinemaActive = false
	if top and bottom then
		pcall(hideBars, top, bottom)
	end
	task.delay(CC.BarTime + 0.1, function()
		if gui then
			gui:Destroy()
		end
	end)
end

local function smooth(alpha: number): number
	return alpha * alpha * (3 - 2 * alpha)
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
-- Tela de título
---------------------------------------------------------------------

function Cutscenes.Title(onPlay: () -> ())
	if titleActive then
		return
	end
	titleActive = true
	startWatchdog()

	local finished = false
	local flightToken = 0
	local currentTween: Tween? = nil
	local gui: ScreenGui? = nil
	local content: CanvasGroup? = nil
	local bars: { Frame }? = nil
	local hidden: { [ScreenGui]: boolean } = {}
	local conns: { RBXScriptConnection } = {}

	local function stopFlight()
		flightToken += 1
		if currentTween then
			currentTween:Cancel()
			currentTween = nil
		end
	end

	-- espera o personagem e só então devolve a câmera (o servidor cria o personagem depois do TitleDone)
	local function releaseCamera()
		task.spawn(function()
			local started = os.clock()
			while os.clock() - started < TC.CharWait and not hasCharacter() do
				hold()
				task.wait(0.1)
			end
			pcall(restoreCamera)
			for _, c in conns do
				c:Disconnect()
			end
			table.clear(conns)
			titleActive = false
		end)
	end

	local function finish()
		if finished then
			return
		end
		finished = true
		stopFlight()
		local ok, err = pcall(onPlay)
		if not ok then
			warn("[Cutscenes] onPlay falhou:", err)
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
			-- devolve só o que o título escondeu (e que ainda existe)
			for other in hidden do
				if other.Parent and not other.Enabled then
					other.Enabled = true
				end
			end
			table.clear(hidden)
		end)
		releaseCamera()
	end

	-- segura a câmera enquanto o título existe (o vigia não mexe) e esconde as outras telas
	table.insert(
		conns,
		RunService.Heartbeat:Connect(function()
			hold()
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

		-- logo: GAME_NAME dividido na primeira palavra ("AVENIDA" / "DO ASSALTO")
		local name = Locale.T("GAME_NAME")
		local word, rest = string.match(name, "^(%S+)%s+(.+)$")
		local line1, line2 = word or name, rest or ""
		local gold = Color3.fromRGB(TC.Gold[1], TC.Gold[2], TC.Gold[3])
		local logo = UI.create("Frame", {
			Name = "Logo",
			AnchorPoint = Vector2.new(0.5, 0.5),
			BackgroundTransparency = 1,
			Position = UDim2.fromScale(0.5, 0.31),
			Rotation = TC.LogoRotation,
			Size = UDim2.fromOffset(620, 230),
			Parent = group,
		})
		UI.autoScale(logo)
		UI.label({
			Name = "Line1",
			Size = UDim2.fromOffset(620, 120),
			Text = line1,
			TextColor3 = gold,
			StrokeThickness = 8,
			Parent = logo,
		})
		UI.label({
			Name = "Line2",
			Position = UDim2.fromOffset(0, 112),
			Size = UDim2.fromOffset(620, 98),
			Text = line2,
			TextColor3 = gold,
			StrokeThickness = 7,
			Parent = logo,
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
			Size = UDim2.fromOffset(300, 26),
			Text = Locale.T("TITLE_BETA"),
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

	-- segurança: sem clique por Timeout s, sai sozinho (o servidor também libera pelo tempo limite)
	task.delay(TC.Timeout, finish)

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

	-- último trecho do voo longo: sobe até o terreno do jogador (ou olha a praça se ainda não há terreno)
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
			local tutorial = player:GetAttribute("Tutorial")
			if type(tutorial) == "number" and tutorial == 0 then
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
		end
	end)
end

return Cutscenes
