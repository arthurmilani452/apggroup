--[[
	SoundFX (ModuleScript em StarterPlayer > StarterPlayerScripts): os sons de efeito da parte D que não têm efeito visual próprio
	(Task 10b), só na tela de cada jogador, no volume de sempre (Config.Sounds.Volume) e dentro do Config.Sounds.MaxDistance. O
	servidor só sinaliza (atributos que já existem); as regras estão no Shared/SoundRules.
	  • Grab_<raridade>: quando o atributo Taken de um LootItem (Workspace.Shops.<Loja>.LootItems) passa de false a true, no item,
	    para quem estiver perto. Taken voltar a false (a virada da rodada) não toca, nem o valor de quem acabou de entrar;
	  • ShopClosed: quando o Closed da loja passa de false a true (a 3ª roubada da rodada), na placa FECHADA (ou no caixa); não
	    toca ao entrar, nem na virada da rodada (RoundEndsAt do Workspace.Shops mudou há pouco), nem quando a loja reabre;
	  • Treadmill: um laço (FX.Loop) na lona (Workspace.Plots.<Terreno>.Built.Treadmill.Belt) enquanto ela anda (o servidor põe a
	    AssemblyLinearVelocity só com o dono correndo nela) e a câmera está perto; para quando a lona para, o dono sai ou a câmera
	    se afasta.
	  • SoundFX.Start()
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local SoundRules = require(Shared:WaitForChild("SoundRules"))
local FX = require(script.Parent:WaitForChild("FX"))

local SoundFX = {}

local CHECK = 0.5 -- s entre as conferências da esteira
local started = false
local lastRound = -math.huge -- o os.clock() da última virada de rodada vista (a primeira leitura não conta)
local loops: { [BasePart]: Sound } = setmetatable({}, { __mode = "k" }) :: any

local function watchItem(item: Instance)
	if not item:IsA("Model") then
		return
	end
	local anchor = item:FindFirstChild("Anchor") or item:FindFirstChildWhichIsA("BasePart", true)
	if not (anchor and anchor:IsA("BasePart")) then
		return
	end
	item:GetAttributeChangedSignal("Taken"):Connect(function()
		if item:GetAttribute("Taken") == true and anchor.Parent then
			local name = SoundRules.Grab(if item:GetAttribute("Shine") then "Lendario" else item:GetAttribute("Rarity")) -- dourado e arco-íris: o som melhor
			if name then
				FX.Sound(name, anchor.Position)
			end
		end
	end)
end

local function watchShop(shop: Instance)
	if not shop:IsA("Model") then
		return
	end
	local was: boolean? = if type(shop:GetAttribute("Closed")) == "boolean" then shop:GetAttribute("Closed") else nil
	shop:GetAttributeChangedSignal("Closed"):Connect(function()
		local now = shop:GetAttribute("Closed")
		if type(now) ~= "boolean" then
			return
		end
		local before = was
		was = now
		local sign = shop:FindFirstChild("FechadoSign") or shop:FindFirstChild("Register")
		if sign and sign:IsA("BasePart") and SoundRules.ShopClosed(before, now, os.clock() - lastRound) then
			FX.Sound("ShopClosed", sign.Position)
		end
	end)
	local items = shop:FindFirstChild("LootItems")
	if items then
		for _, item in items:GetChildren() do
			watchItem(item)
		end
	end
end

local function beltOf(plot: Instance): BasePart?
	local built = plot:FindFirstChild("Built")
	local model = built and built:FindFirstChild("Treadmill")
	local belt = model and model:FindFirstChild("Belt")
	return if belt and belt:IsA("BasePart") then belt else nil
end

local function checkBelts()
	local plots = workspace:FindFirstChild("Plots")
	local camera = workspace.CurrentCamera
	if not (plots and camera) then
		return
	end
	local eye = camera.CFrame.Position
	local seen: { [BasePart]: boolean } = {}
	for _, plot in plots:GetChildren() do
		local belt = beltOf(plot)
		if belt then
			seen[belt] = true
			local playing = loops[belt]
			local want = SoundRules.BeltRunning(if (belt.Parent :: Instance):GetAttribute("Running") == true then SoundRules.BeltMinSpeed else 0, (belt.Position - eye).Magnitude, Config.Sounds.MaxDistance)
			if want and not playing then
				local sound = FX.Loop("Treadmill", belt)
				if sound then
					loops[belt] = sound
				end
			elseif not want and playing then
				playing:Destroy()
				loops[belt] = nil
			end
		end
	end
	for belt, sound in loops do
		if not seen[belt] or not belt.Parent then
			sound:Destroy()
			loops[belt] = nil
		end
	end
end

function SoundFX.Start()
	if started then
		return
	end
	started = true
	local shops = workspace:WaitForChild("Shops", 30)
	if shops then
		shops:GetAttributeChangedSignal("RoundEndsAt"):Connect(function()
			lastRound = os.clock()
		end)
		for _, place in { shops, workspace:WaitForChild("SmallShops", 10) } :: { Instance? } do -- as lojas e as lojinhas
			for _, shop in if place then place:GetChildren() else {} do
				watchShop(shop)
			end
		end
	else
		warn("[SoundFX] Workspace.Shops não existe")
	end
	task.spawn(function()
		while true do
			local ok, err = pcall(checkBelts)
			if not ok then
				warn("[SoundFX]", err)
			end
			task.wait(CHECK)
		end
	end)
end

return SoundFX
