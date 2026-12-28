--[[
	SoundFX (ModuleScript em StarterPlayer > StarterPlayerScripts): os sons de efeito da parte D que não têm efeito visual próprio
	(Task 10b), só na tela de cada jogador, no volume de sempre (Config.Sounds.Volume) e dentro do Config.Sounds.MaxDistance. O
	servidor só sinaliza (atributos que já existem); as regras estão no Shared/SoundRules.
	  • Grab_<raridade>: quando o atributo Taken de um LootItem (Workspace.Shops.<Loja>.LootItems) passa de false a true, no item,
	    para quem estiver perto. Taken voltar a false (a virada da rodada) não toca, nem o valor de quem acabou de entrar;
	  • ShopClosed: quando o Closed da loja passa de false a true (a 3ª roubada da rodada), na placa FECHADA (ou no caixa); não
	    toca ao entrar, nem na virada da rodada (RoundEndsAt do Workspace.Shops mudou há pouco), nem quando a loja reabre;
	  • a esteira NÃO faz barulho (pedido do dono, 27/12: "tira o barulho da esteira"): nem motor, nem lona, para quem corre e para quem passa
	    perto. O que há aqui dela é o contrário: os passos de quem corre em cima (o laço "Running" que o Roblox põe em cada boneco) ficam mudos
	    com a lona ligada e voltam quando ele desce. Quem confere: tests/esteira_muda_spec.
	  • SoundFX.Start()
	  • SoundFX.Hush(som, motivo, ligado)   o único lugar que cala os passos de alguém. Dois podem querer ao mesmo tempo ("esteira", daqui, e "veiculo", do RideFX: quem
	    chega de bicicleta na própria lona): o volume de antes é guardado uma vez, e só volta quando não sobra motivo nenhum
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local SoundRules = require(Shared:WaitForChild("SoundRules"))
local FX = require(script.Parent:WaitForChild("FX"))

local SoundFX = {}

local CHECK = 0.5 -- s entre as conferências de quem está correndo numa esteira
local player = Players.LocalPlayer
local started = false
local lastRound = -math.huge -- o os.clock() da última virada de rodada vista (a primeira leitura não conta)
local hushed: { [Instance]: { Volume: number, Why: { [string]: boolean } } } = {} -- os passos calados: o volume de antes e os motivos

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

-- o som dos passos de alguém (o do Roblox, na raiz do boneco; AudioPlayer no jeito novo dele)
local function stepsOf(who: Player?): any
	local character = who and who.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local steps = root and root:FindFirstChild("Running")
	return if steps and (steps:IsA("Sound") or steps:IsA("AudioPlayer")) then steps else nil
end

function SoundFX.Hush(sound: any, why: string, on: boolean)
	local quiet = hushed[sound]
	if on then
		if not quiet then
			quiet = { Volume = sound.Volume, Why = {} }
			hushed[sound] = quiet
			sound.Volume = 0
		end
		quiet.Why[why] = true
	elseif quiet and quiet.Why[why] then
		quiet.Why[why] = nil
		if next(quiet.Why) == nil then
			hushed[sound] = nil
			sound.Volume = quiet.Volume
		end
	end
end

-- quem corre na esteira corre parado no lugar, e o som do Roblox ligaria e desligaria a cada tranco: mudo enquanto a lona anda com ele em cima. O script
-- do Roblox só mexe no Playing: o volume fica como a gente deixa, e volta ao de antes na descida
local function hushSteps()
	local quiet: { [Instance]: boolean } = {}
	local function hush(who: Player?)
		local steps = stepsOf(who)
		if steps then
			quiet[steps] = true
			SoundFX.Hush(steps, "esteira", true)
		end
	end
	local plots = workspace:FindFirstChild("Plots")
	for _, plot in if plots then plots:GetChildren() else {} do
		local built = plot:FindFirstChild("Built")
		local model = built and built:FindFirstChild("Treadmill")
		local owner = plot:GetAttribute("Owner")
		if model and model:GetAttribute("Running") == true and type(owner) == "number" and owner ~= player.UserId then
			hush(Players:GetPlayerByUserId(owner))
		end
	end
	if player:GetAttribute("Treading") == true then -- a própria pessoa: a tela dela sabe antes do servidor (TreadmillRun)
		hush(player)
	end
	for steps in table.clone(hushed) do
		if not quiet[steps] then
			SoundFX.Hush(steps, "esteira", false)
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
	player:GetAttributeChangedSignal("Treading"):Connect(hushSteps)
	task.spawn(function()
		while true do
			local ok, err = pcall(hushSteps)
			if not ok then
				warn("[SoundFX]", err)
			end
			task.wait(CHECK)
		end
	end)
end

return SoundFX
