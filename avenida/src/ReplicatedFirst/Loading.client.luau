--[[
	Loading (LocalScript em ReplicatedFirst): a tela de carregamento do jogo, no lugar da do Roblox. Roda antes de tudo.
	  1. desenha a nossa (LoadingView) e só então tira a do Roblox: nunca aparece uma tela vazia;
	  2. as letras do letreiro acendem com o que já chegou (LoadingRules), cada uma com o seu clique de luz; as dicas trocam sozinhas, no idioma
	     do jogador;
	  3. sai quando o título avisa que está pronto, já com a câmera no lugar: o Cutscenes.Title põe TitleStage = "Pronto" no jogador (só nesta tela).
	Ninguém fica preso: sai sozinha LoadingRules.Limits.AfterLoaded s depois de o jogo carregar, ou em Limits.Hard s de qualquer jeito, e qualquer
	erro aqui tira a tela na hora (volta tudo a ser como era sem ela).
]]

local ContentProvider = game:GetService("ContentProvider")
local GuiService = game:GetService("GuiService")
local LocalizationService = game:GetService("LocalizationService")
local Players = game:GetService("Players")
local ReplicatedFirst = game:GetService("ReplicatedFirst")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")
local Workspace = game:GetService("Workspace")

local folder = script.Parent
local Rules = require(folder:WaitForChild("LoadingRules", 10))
local LoadingView = require(folder:WaitForChild("LoadingView", 10))
local Letters = require(folder:WaitForChild("LoadingLetters", 10))
local L = Rules.Limits

local player = Players.LocalPlayer
local started = os.clock()
local view: any = nil
local click: Sound? = nil -- o clique de luz da letra: um só, tocado de novo a cada uma, um pouquinho mais agudo que o da anterior
local connection: RBXScriptConnection? = nil
local over = false

local function close(seconds: number)
	if over then
		return
	end
	over = true
	player:SetAttribute("LoadingGone", true) -- só nesta tela: a cena de abertura começa quando a frente fica livre
	if connection then
		connection:Disconnect()
	end
	if click then
		task.delay(seconds + 1, click.Destroy, click) -- o da última letra termina de tocar
	end
	if not view then
		return
	end
	if seconds > 0 then
		pcall(view.Fade, seconds)
	end
	task.delay(seconds, view.Destroy)
end

local function screenSize(): Vector2
	local camera = Workspace.CurrentCamera
	local size = if camera then camera.ViewportSize else Vector2.zero
	return if size.X > 1 and size.Y > 1 then size else Vector2.new(1280, 720)
end

local function calm(): boolean
	return GuiService.ReducedMotionEnabled or player:GetAttribute("LessMotion") == true
end

local ok, err = pcall(function()
	local images = {}
	local module = folder:FindFirstChild("LoadingImages") or folder:WaitForChild("LoadingImages", 1)
	if module then
		images = require(module)
	end
	local code = ""
	pcall(function()
		code = LocalizationService.RobloxLocaleId
	end)
	local lang = Rules.Language(code)
	local size = screenSize()
	view = LoadingView.Build(player:WaitForChild("PlayerGui", 10), {
		images = images, letters = Letters, lang = lang, season = Rules.Season(os.time()), size = size, still = calm(),
	})
	ReplicatedFirst:RemoveDefaultLoadingScreen()
	if images[Rules.Click.Name] then
		local sound = Instance.new("Sound")
		sound.Name, sound.SoundId, sound.Volume, sound.Parent = "CliqueDaLetra", images[Rules.Click.Name], Rules.Click.Volume, SoundService
		click = sound
	end
	task.spawn(function()
		-- as nossas imagens primeiro; cada uma entra na tela quando chega (a que falhar fica no desenho simples)
		pcall(ContentProvider.PreloadAsync, ContentProvider, view.Images, function(id: string, status: Enum.AssetFetchStatus)
			if status == Enum.AssetFetchStatus.Success then
				view.Arrived(id)
			end
		end)
	end)

	local count = #(Rules.Text :: any)[lang].TIPS
	local first = os.time() % count
	local shown, last = 0, started
	local loadedAt: number? = nil
	local fullAt: number? = nil -- quando a última letra acendeu
	local peak = 1
	local lit = 0
	connection = RunService.RenderStepped:Connect(function()
		local stepOk, stepErr = pcall(function()
			local now = os.clock()
			local elapsed, dt = now - started, now - last
			last = now
			if not loadedAt and game:IsLoaded() then
				loadedAt = now
				if click and not click.IsLoaded then -- pedido antes de o jogo carregar, o Roblox às vezes nega o som ("does not have permission"): pede de novo, uma vez
					local id = click.SoundId
					click.SoundId = ""
					click.SoundId = id
				end
			end
			local queue = ContentProvider.RequestQueueSize
			peak = math.max(peak, queue)
			local ready = player:GetAttribute("TitleStage") == "Pronto"
			local turned = screenSize() -- o celular girou
			if turned ~= size then
				size = turned
				view.Resize(size)
			end
			shown = Rules.Step(shown, Rules.Goal({ elapsed = elapsed, loaded = loadedAt ~= nil, left = queue / peak, ready = ready }), dt)
			view.Step(elapsed, shown, Rules.Tip(elapsed, count, first), calm())
			local on = Rules.Lit(shown, #Letters[lang])
			if on > lit then
				lit = on
				if click and click.IsLoaded then
					click.PlaybackSpeed = Rules.Pitch(lit, #Letters[lang])
					click.TimePosition = 0
					click:Play()
				end
			end
			if shown >= 1 and not fullAt then
				fullAt = now
			end
			if Rules.Over(elapsed, if loadedAt then now - loadedAt else nil, ready) and (not ready or (fullAt and now - fullAt >= L.Hold)) then
				close(if calm() then 0 else L.Fade)
			end
		end)
		if not stepOk then
			warn("[Loading]", stepErr)
			close(0)
		end
	end)
end)
if not ok then
	warn("[Loading] a tela de carregamento falhou:", err)
	ReplicatedFirst:RemoveDefaultLoadingScreen()
	close(0)
end
-- o prazo de tudo, que não depende de nenhum quadro ser desenhado
task.delay(L.Hard + 1, close, 0)
