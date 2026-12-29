--[[
	AutoGfx (ModuleScript em StarterPlayer > StarterPlayerScripts): os GRÁFICOS LEVES QUE LIGAM SOZINHOS (Config.AutoGfx; as contas no Shared/GfxRules).
	  • mede quanto dura cada quadro enquanto a pessoa joga de verdade: o boneco e a câmera na mão dela, sem cena, sem o menu do Roblox aberto e com o jogo na
	    frente. Passou uns 10 s abaixo de 25 quadros por segundo: liga o LowGfx, o mesmo da tela de Ajustes. Continuou assim: sobe o segundo degrau
	    (LowGfxMore), que só existe aqui. No computador, só abaixo de 20 (Config.AutoGfx.Desk);
	  • a marca LowGfxAuto diz a quem escuta o LowGfx para trocar aos poucos: nada some na frente da pessoa (ModelCull, Pedestrians, Critters, WorldLife,
	    ZoneLight e NightLights);
	  • avisa uma vez, no canto, e nunca desliga nada sozinho;
	  • a escolha à mão nos Ajustes manda: desligou, aqui nada mais mexe; ligou, só falta o segundo degrau, se precisar;
	  • o servidor guarda (Game/Gfx): o aparelho que engasgou em Config.AutoGfx.Sure visitas, ou em que a pessoa escolheu, já entra assim (atributo GfxSaved).
	  AutoGfx.Start()
]]

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local GfxRules = require(Shared:WaitForChild("GfxRules"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))

local AutoGfx = {}

local G = Config.AutoGfx
local player = Players.LocalPlayer

local meter = GfxRules.Meter()
local level = 0 -- o degrau de agora (0 normal, 1 leve, 2 mais leve)
local hold = G.Settle -- os segundos de jogo que ainda não contam
local away = false -- o jogo não está na frente (outra janela)
local link: RBXScriptConnection? = nil
local started = false
local turn = 0 -- quantas vezes a pessoa mexeu na chave
local free = 0 -- quando o servidor volta a ouvir (ele aceita um recado a cada 1 / G.Rate segundos)

-- este aparelho (nil: a tela ainda não tem tamanho)
local function device(): string?
	local camera = Workspace.CurrentCamera
	local size = if camera then camera.ViewportSize else Vector2.zero
	return if size.X > 1 and size.Y > 1 then GfxRules.Key(UserInputService.TouchEnabled, size.X, size.Y) else nil
end

local function tell(hand: boolean)
	local remotes = ReplicatedStorage:FindFirstChild("Remotes")
	local remote, key = remotes and remotes:FindFirstChild("Gfx"), device()
	if remote and key then
		free = os.clock() + 1 / G.Rate + 0.5;
		(remote :: any):FireServer(key, level, hand)
	end
end

-- a pessoa mexeu na chave: conta na hora; ligou, desligou e ligou de novo, vai só a última, quando o servidor puder ouvir
local function tellHand()
	turn += 1
	local mine, wait = turn, free - os.clock()
	if wait <= 0 then
		tell(true)
		return
	end
	task.delay(wait, function()
		if mine == turn then
			tell(true)
		end
	end)
end

local function playing(): boolean
	local camera, character = Workspace.CurrentCamera, player.Character
	return not away
		and not GuiService.MenuIsOpen
		and camera ~= nil
		and camera.CameraType ~= Enum.CameraType.Scriptable -- uma cena, o título ou a abertura
		and character ~= nil
		and character:FindFirstChild("HumanoidRootPart") ~= nil
end

local function stop()
	local c = link
	link = nil
	if c then
		c:Disconnect()
	end
end

-- sobe para o degrau n
local function climb(n: number)
	level = n
	player:SetAttribute("LowGfxAuto", true) -- antes: quem escuta o LowGfx lê esta marca
	player:SetAttribute("LowGfxMore", if n >= G.Top then true else nil)
	player:SetAttribute("LowGfx", true)
	if n >= G.Top then
		stop() -- não há mais o que tirar
	end
end

local function step(dt: number)
	if not playing() then
		GfxRules.Skip(meter)
	elseif dt >= G.Gone then
		GfxRules.Skip(meter)
		hold = math.max(hold, G.Back) -- o app voltou agora: os primeiros quadros não contam
	elseif hold > 0 then
		hold -= dt
	elseif GfxRules.Feed(meter, dt, GfxRules.Device(G, UserInputService.TouchEnabled)) then
		local first = level == 0
		climb(level + 1)
		hold = G.Rest
		tell(false)
		if first then
			PanelKit.Toast("GFX_AUTO", "info")
		end
	end
end

local function run()
	if link or level >= G.Top then
		return
	end
	link = RunService.Heartbeat:Connect(function(dt)
		local ok, err = pcall(step, dt)
		if not ok then
			warn("[AutoGfx] parou:", err)
			stop()
		end
	end)
end

-- o que o servidor lembra deste aparelho
local function recall()
	local told = player:GetAttribute("GfxSaved")
	if type(told) ~= "string" then
		return
	end
	local key = device()
	while not key do
		task.wait(0.1)
		key = device()
	end
	local saved = GfxRules.Level(told, key)
	if saved == 0 then
		stop() -- a pessoa já disse que não quer
	elseif saved and saved > level then
		climb(saved)
	end
end

function AutoGfx.Start()
	if started or not G.Enabled then
		return
	end
	started = true
	level = if player:GetAttribute("LowGfx") == true then 1 else 0
	player:GetAttributeChangedSignal("LowGfx"):Connect(function()
		local on = player:GetAttribute("LowGfx") == true
		if on == (level > 0) then
			return -- foi daqui
		end
		-- a chave dos Ajustes
		level = if on then 1 else 0
		player:SetAttribute("LowGfxAuto", nil)
		player:SetAttribute("LowGfxMore", nil)
		meter, hold = GfxRules.Meter(), G.Rest
		if on then
			run()
		else
			stop()
		end
		tellHand()
	end)
	UserInputService.WindowFocusReleased:Connect(function()
		away = true
	end)
	UserInputService.WindowFocused:Connect(function()
		away = false
		hold = math.max(hold, G.Back)
	end)
	run()
	player:GetAttributeChangedSignal("GfxSaved"):Connect(recall)
	task.spawn(recall)
end

return AutoGfx
