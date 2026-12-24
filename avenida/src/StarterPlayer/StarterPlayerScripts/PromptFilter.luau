--[[
	PromptFilter (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Cuida dos ProximityPrompt do mapa só na tela deste jogador (o servidor nunca liga/desliga prompt):
	  • textos: ActionText/ObjectText vêm do Locale, pelos atributos ActionKey/ObjectKey do prompt
	    no esconderijo em que este jogador está (atributo HidePlace dele = nome da peça) o texto vira "Sair"
	  • visibilidade (Enabled local), pelo atributo For:
	      "All"     - todo mundo
	      "Owner"   - só o dono do terreno PlotIndex (Workspace.Plots.Plot<N>, atributo Owner = UserId)
	      "Invader" - só quem NÃO é o dono daquele terreno
	    Caixa de loja (Parent com atributo ShopId): some se outro jogador o ocupa (HeldBy), se a loja ainda está
	    fechada para este jogador (Cooldowns do State, em segundos Unix do servidor) ou se ela ficou sem estoque na
	    rodada (atributo Closed do caixa, parte D, Task 1), menos para quem está no tutorial (atributo Tutorial do
	    jogador até Config.Tutorial.Steps) e a loja é a dele (Config.Tutorial.TargetShop): essa nunca fecha para ele.
	  • loja trancada por pistões (atributo local LockedForMe na loja, posto pelo LockFX): o E da porta vira "Fazer gambiarra", e o caixa e as
	    vitrines somem para quem está do lado de fora. PromptFilter.Refresh() refaz tudo quando a tranca muda
	  • um só: PromptFilter.Focus(prompt) deixa ligado só ele, até Focus(nil). Com vários prompts por perto, quem o Roblox mostra depende de para
	    onde a CÂMERA olha: a câmera de uma cena trocaria o prompt que a pessoa está segurando, e o segurar cairia
	  • desenho (Style local): PromptFilter.SetStyle(estilo) vale para todos os prompts de agora e os que chegarem. O PromptUI pede Custom
	    quando está pronto para desenhar o botão, e devolve Default (o botão do Roblox) se algo falhar
	O servidor confere tudo de novo; isto só evita mostrar um botão que não serve.
]]

local Players = game:GetService("Players")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local ShineRules = require(Shared:WaitForChild("ShineRules"))

local PromptFilter = {}

local player = Players.LocalPlayer
local cooldowns: { [string]: number } = {}
local tracked: { [ProximityPrompt]: { RBXScriptConnection } } = {}
local watchedPlots: { [Instance]: boolean } = {}
local style: Enum.ProximityPromptStyle = Enum.ProximityPromptStyle.Default
local focus: ProximityPrompt? = nil
local muted: { [ProximityPrompt]: boolean } = {} -- os sem o atributo For que o Focus desligou

-- Segundos Unix do servidor (o mesmo relógio do os.time() do servidor)
local function serverNow(): number
	return workspace:GetServerTimeNow()
end

-- quem está no tutorial vê o caixa da loja dele mesmo com ela FECHADA (o servidor não barra nem gasta)
local function tutorialShop(shopId: string): boolean
	local step = player:GetAttribute("Tutorial")
	return shopId == Config.Tutorial.TargetShop and type(step) == "number" and step <= Config.Tutorial.Steps
end

local function plotOf(prompt: ProximityPrompt): Instance?
	local index = prompt:GetAttribute("PlotIndex")
	local folder = workspace:FindFirstChild("Plots")
	if type(index) ~= "number" or not folder then
		return nil
	end
	return folder:FindFirstChild("Plot" .. index)
end

-- o prompt fica numa loja trancada, e este jogador está do lado de fora
local function lockedForMe(prompt: ProximityPrompt): boolean
	local shops = workspace:FindFirstChild("Shops")
	local at: Instance? = prompt
	while at and at.Parent ~= shops do
		at = at.Parent
	end
	return shops ~= nil and at ~= nil and at:GetAttribute("LockedForMe") == true
end

local function visibleForMe(prompt: ProximityPrompt): boolean
	if focus and prompt ~= focus then
		return false
	end
	local who = prompt:GetAttribute("For")
	if who == "Owner" or who == "Invader" then
		local plot = plotOf(prompt)
		local isOwner = plot ~= nil and plot:GetAttribute("Owner") == player.UserId
		if who == "Owner" and not isOwner then
			return false
		end
		if who == "Invader" and isOwner then
			return false
		end
	end
	local holder = prompt.Parent
	local item = holder and holder.Parent
	if item and item.Name == "LootItem" and (item:GetAttribute("Taken") == true or item:GetAttribute("Absent") == true) then
		return false -- item já levado na rodada, ou o Lendário que não saiu (parte D, Task 4)
	end
	local shopId = holder and holder:GetAttribute("ShopId")
	if (type(shopId) == "string" or (item and item.Name == "LootItem")) and lockedForMe(prompt) then
		return false
	end
	if type(shopId) == "string" then
		local heldBy = holder:GetAttribute("HeldBy")
		if type(heldBy) == "number" and heldBy ~= 0 and heldBy ~= player.UserId then
			return false
		end
		local reopenAt = cooldowns[shopId]
		if reopenAt and reopenAt > serverNow() then
			return false
		end
		if holder:GetAttribute("Closed") == true and not tutorialShop(shopId) then
			return false -- sem estoque até a rodada seguinte
		end
	end
	return true
end

local function apply(prompt: ProximityPrompt)
	local actionKey = prompt:GetAttribute("ActionKey")
	if type(actionKey) == "string" then
		local holder = prompt.Parent
		if actionKey == "HIDE_PROMPT" and holder and player:GetAttribute("HidePlace") == holder.Name then
			actionKey = "HIDE_LEAVE"
		elseif actionKey == "PROMPT_DOOR_OPEN" and lockedForMe(prompt) then
			actionKey = "PROMPT_HACK"
		end
		prompt.ActionText = Locale.T(actionKey)
	end
	local objectKey = prompt:GetAttribute("ObjectKey")
	if type(objectKey) == "string" then
		local thing = prompt.Parent and prompt.Parent.Parent
		local shine = if thing and thing.Name == "LootItem" then ShineRules.Of(thing:GetAttribute("Shine")) else nil -- "Coxinha de ouro"
		prompt.ObjectText = if thing and shine then ShineRules.Name(Locale.T, thing:GetAttribute("Item"), shine) else Locale.T(objectKey)
	end
	if prompt:GetAttribute("For") ~= nil then
		local visible = visibleForMe(prompt)
		if prompt.Enabled ~= visible then
			prompt.Enabled = visible
		end
	end
end

local function untrack(prompt: ProximityPrompt)
	local conns = tracked[prompt]
	if conns then
		for _, c in conns do
			c:Disconnect()
		end
		tracked[prompt] = nil
	end
end

local function reevaluateAll()
	for prompt in tracked do
		apply(prompt)
	end
end

local function watchPlot(plot: Instance)
	if watchedPlots[plot] then
		return
	end
	watchedPlots[plot] = true
	plot:GetAttributeChangedSignal("Owner"):Connect(reevaluateAll)
end

local function track(prompt: ProximityPrompt)
	if tracked[prompt] or not prompt:IsDescendantOf(workspace) then
		return
	end
	local conns: { RBXScriptConnection } = {}
	tracked[prompt] = conns
	table.insert(
		conns,
		prompt.AttributeChanged:Connect(function()
			apply(prompt)
		end)
	)
	table.insert(
		conns,
		prompt.AncestryChanged:Connect(function(_, parent)
			if parent == nil then
				untrack(prompt)
			end
		end)
	)
	local holder = prompt.Parent
	if holder and holder:GetAttribute("ShopId") ~= nil then
		table.insert(conns, holder:GetAttributeChangedSignal("HeldBy"):Connect(function()
			apply(prompt)
		end))
		table.insert(conns, holder:GetAttributeChangedSignal("Closed"):Connect(function()
			apply(prompt)
		end))
	end
	local plot = plotOf(prompt)
	if plot then
		watchPlot(plot)
	end
	apply(prompt)
	prompt.Style = style
end

-- o que já está na tela pisca: o Roblox só troca de desenho quando o prompt aparece de novo
function PromptFilter.SetStyle(new: Enum.ProximityPromptStyle)
	style = new
	for prompt in tracked do
		if prompt.Style ~= new then
			prompt.Style = new
			if prompt.Enabled then
				prompt.Enabled = false
				task.delay(0.1, function()
					prompt.Enabled = true
					apply(prompt)
				end)
			end
		end
	end
end

function PromptFilter.Focus(prompt: ProximityPrompt?)
	if prompt == focus then
		return
	end
	focus = prompt
	for other in muted do
		other.Enabled = true
	end
	table.clear(muted)
	if prompt then
		for other in tracked do
			if other ~= prompt and other.Enabled and other:GetAttribute("For") == nil then
				other.Enabled = false
				muted[other] = true
			end
		end
	end
	reevaluateAll()
end

PromptFilter.Refresh = reevaluateAll

-- Guarda o último State (só interessam os Cooldowns) e reavalia na hora
function PromptFilter.SetSnapshot(snapshot: { [string]: any })
	local list = if type(snapshot) == "table" then snapshot.Cooldowns else nil
	cooldowns = if type(list) == "table" then list else {}
	reevaluateAll()
end

function PromptFilter.Start()
	for _, descendant in workspace:GetDescendants() do
		if descendant:IsA("ProximityPrompt") then
			track(descendant)
		end
	end
	workspace.DescendantAdded:Connect(function(descendant)
		if descendant:IsA("ProximityPrompt") then
			-- espera um quadro: o servidor define os atributos antes de pôr o Parent, mas por garantia
			task.defer(track, descendant)
		end
	end)
	player:GetAttributeChangedSignal("HidePlace"):Connect(reevaluateAll) -- entrou ou saiu de um esconderijo: "Esconder" ou "Sair"
	player:GetAttributeChangedSignal("Tutorial"):Connect(reevaluateAll) -- terminou o tutorial: a loja dele pode estar FECHADA
	-- a cada segundo: a loja reabre sozinha quando o relógio passa do Cooldown; e terrenos que chegaram depois
	task.spawn(function()
		while true do
			task.wait(1)
			for prompt in tracked do
				local plot = plotOf(prompt)
				if plot then
					watchPlot(plot)
				end
			end
			reevaluateAll()
		end
	end)
end

return PromptFilter
