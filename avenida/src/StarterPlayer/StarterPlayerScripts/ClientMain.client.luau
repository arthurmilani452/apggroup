--[[
	ClientMain (LocalScript em StarterPlayer > StarterPlayerScripts)
	Liga a tela do jogador: HUD, avisos curtos (Notify), entrega do malote (Event "Delivered") e os prompts.
	A tela só mostra e pede; quem decide é sempre o servidor. Textos pelo Locale (PT/EN).
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local StarterGui = game:GetService("StarterGui")
local TweenService = game:GetService("TweenService")

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Format = require(Shared:WaitForChild("Format"))
local Locale = require(Shared:WaitForChild("Locale"))
local Remotes = ReplicatedStorage:WaitForChild("Remotes")

local UI = require(script.Parent:WaitForChild("UIKit"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local PromptFilter = require(script.Parent:WaitForChild("PromptFilter"))
local AttackInput = require(script.Parent:WaitForChild("AttackInput"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local BasePanel = require(script.Parent:WaitForChild("BasePanel"))
local JunkShop = require(script.Parent:WaitForChild("JunkShop"))
local SettingsPanel = require(script.Parent:WaitForChild("SettingsPanel"))
local WorldSigns = require(script.Parent:WaitForChild("WorldSigns"))
local Highlights = require(script.Parent:WaitForChild("Highlights"))
local ZoneLight = require(script.Parent:WaitForChild("ZoneLight"))
local FX = require(script.Parent:WaitForChild("FX"))
local Alarm = require(script.Parent:WaitForChild("Alarm"))

local C = UI.Colors
local T = Config.UI.Toast

-- Sem botão de Reset: o jogador não "foge" do malote ou do nocaute. O SetCore falha até o núcleo da tela carregar,
-- então tenta de novo até dar certo.
task.spawn(function()
	while true do
		local ok = pcall(function()
			StarterGui:SetCore("ResetButtonCallback", false)
		end)
		if ok then
			break
		end
		task.wait(0.5)
	end
end)

-- IgnoreGuiInset: o HUD calcula a margem do topo sozinho (UI.TOP_INSET)
local gui = UI.create("ScreenGui", {
	Name = "AvenidaHud",
	ResetOnSpawn = false,
	IgnoreGuiInset = true,
	ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
	Parent = playerGui,
})

-- 1) escuta o State (guarda o último, mesmo com o HUD ainda não montado); 2) libera o personagem; 3) monta o HUD.
-- Assim um erro no HUD não prende o jogador na espera do título, e o primeiro State nunca se perde.
local latestState: any = nil
local pendingOpen: { Which: string, At: number }? = nil
local requestOpen: (string) -> () = function() end
local hudReady = false
Remotes:WaitForChild("State").OnClientEvent:Connect(function(snapshot: any)
	latestState = snapshot
	-- os painéis (Base e Ferro-Velho) guardam o último State e recalculam os botões se estiverem abertos
	local ok, err = pcall(function()
		BasePanel.Update(snapshot)
		JunkShop.Update(snapshot)
	end)
	if not ok then
		warn("[ClientMain] painel falhou:", err)
	end
	WorldSigns.SetSnapshot(snapshot) -- só guarda o State (o "Reabre em" lê o Cooldowns)
	local pending = pendingOpen
	if pending then
		pendingOpen = nil
		if os.clock() - pending.At <= Config.UI.Panel.PendingOpenWindow then
			requestOpen(pending.Which)
		end
	end
	if hudReady then
		Hud.Update(snapshot)
		PromptFilter.SetSnapshot(snapshot)
	end
end)

-- a tela de título (Tarefa 16) vai assumir isto; por enquanto libera o personagem assim que o State está ligado
Remotes:WaitForChild("TitleDone"):FireServer()

local mounted, mountErr = pcall(function()
	Hud.Mount(gui)
	PromptFilter.Start()
end)
if mounted then
	hudReady = true
	if latestState ~= nil then
		Hud.Update(latestState)
		PromptFilter.SetSnapshot(latestState)
	end
else
	warn("[ClientMain] HUD falhou:", mountErr)
end

-- ataque (clique, ferramenta ou botão ATACAR no celular); se falhar, o resto da tela continua
local attackOk, attackErr = pcall(AttackInput.Start, gui)
if not attackOk then
	warn("[ClientMain] AttackInput falhou:", attackErr)
end

---------------------------------------------------------------------
-- Avisos curtos no meio do topo (empilhados)
---------------------------------------------------------------------
local toastColors: { [string]: Color3 } = { good = C.Green, bad = C.Red, info = C.Blue }

-- avisos num ScreenGui próprio, acima dos painéis (senão ficam escondidos atrás do fundo escuro)
local toastGui = UI.create("ScreenGui", {
	Name = "AvenidaToasts",
	ResetOnSpawn = false,
	IgnoreGuiInset = true,
	DisplayOrder = Config.UI.Panel.ToastDisplayOrder,
	ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
	Parent = playerGui,
})

local toastHost = UI.create("Frame", {
	Name = "Toasts",
	AnchorPoint = Vector2.new(0.5, 0),
	BackgroundTransparency = 1,
	Position = UDim2.new(0.5, 0, 0, UI.TOP_INSET + T.Margin),
	Size = UDim2.fromOffset(T.Width, (T.Height + T.Gap) * T.Max),
	Parent = toastGui,
}, {
	UI.create("UIListLayout", {
		Padding = UDim.new(0, T.Gap),
		SortOrder = Enum.SortOrder.LayoutOrder,
		HorizontalAlignment = Enum.HorizontalAlignment.Center,
	}),
})
UI.autoScale(toastHost)

local toastCount = 0
local function toast(text: string, kind: string?)
	toastCount += 1
	local color = toastColors[kind or "info"] or C.Blue
	local box = UI.create("Frame", {
		Name = "Toast",
		LayoutOrder = toastCount,
		Size = UDim2.fromOffset(T.Width, T.Height),
		BackgroundColor3 = C.Panel,
		Parent = toastHost,
	}, { UI.corner(10), UI.border(color, 3) })
	local label = UI.label({
		Size = UDim2.new(1, -20, 1, -10),
		Position = UDim2.fromOffset(10, 5),
		Text = text,
		Parent = box,
	})
	UI.popIn(box)
	-- passou do limite: o mais antigo sai
	local boxes = {}
	for _, child in toastHost:GetChildren() do
		if child.Name == "Toast" then
			table.insert(boxes, child)
		end
	end
	table.sort(boxes, function(a: any, b: any)
		return a.LayoutOrder < b.LayoutOrder
	end)
	while #boxes > T.Max do
		table.remove(boxes, 1):Destroy()
	end
	task.delay(T.Duration, function()
		if not box.Parent then
			return
		end
		local info = TweenInfo.new(T.Fade)
		TweenService:Create(box, info, { BackgroundTransparency = 1 }):Play()
		TweenService:Create(label, info, { TextTransparency = 1 }):Play()
		for _, d in box:GetDescendants() do
			if d:IsA("UIStroke") then
				TweenService:Create(d, info, { Transparency = 1 }):Play()
			end
		end
		task.delay(T.Fade, function()
			box:Destroy()
		end)
	end)
end

Remotes:WaitForChild("Notify").OnClientEvent:Connect(function(key: any, args: any, kind: any)
	if type(key) ~= "string" then
		return
	end
	toast(Locale.T(key, if type(args) == "table" then args else nil), if type(kind) == "string" then kind else "info")
end)

---------------------------------------------------------------------
-- Eventos: entrega do malote
---------------------------------------------------------------------
local function moneyText(amount: number): string
	return Format.Number(amount, 0, if Locale.Language() == "pt" then "." else ",")
end

local function toastDrops(drops: any)
	if type(drops) ~= "table" then
		return
	end
	for id, count in drops.Decoders or {} do
		toast(Locale.T("DROP_Decoder", { name = Locale.T("HUD_DEC_" .. id), count = count }), "info")
	end
	for id, count in drops.Pistons or {} do
		toast(Locale.T("DROP_Piston", { name = Locale.T("HUD_PIS_" .. id), count = count }), "info")
	end
	if type(drops.Parts) == "number" and drops.Parts > 0 then
		toast(Locale.T("DROP_Parts", { count = drops.Parts }), "info")
	end
	for id in drops.Blueprints or {} do
		toast(Locale.T("DROP_Blueprint", { name = Locale.T("WEAPON_" .. id) }), "good")
	end
end

Remotes:WaitForChild("Event").OnClientEvent:Connect(function(kind: any, data: any)
	if kind == "Delivered" and type(data) == "table" then
		local amount = tonumber(data.amount) or 0
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		if root and root:IsA("BasePart") then
			Juice.MoneyPop(root, "+$" .. moneyText(amount), C.Green)
		end
		Juice.Confetti(gui)
		toast(Locale.T("DELIVERED_TOAST", { amount = moneyText(amount) }), "good")
		toastDrops(data.drops)
	end
end)

---------------------------------------------------------------------
-- Painéis: botão Base (só dentro do próprio terreno) e balcão do Ferro-Velho (ProximityPrompt)
---------------------------------------------------------------------
-- abrir painel antes do primeiro State: avisa "Carregando…" e abre quando o State chegar (se foi há pouco)

requestOpen = function(which: string)
	if latestState == nil then
		pendingOpen = { Which = which, At = os.clock() }
		toast(Locale.T("LOADING"), "info")
		return
	end
	if which == "Base" then
		BasePanel.Open(latestState)
	else
		JunkShop.Open(latestState)
	end
end

local panelsOk, panelsErr = pcall(function()
	PanelKit.Init(playerGui, toast)
	BasePanel.Update(latestState)
	JunkShop.Update(latestState)
	Hud.OnBase = function()
		requestOpen("Base")
	end
	Hud.OnSettings = SettingsPanel.Open
	JunkShop.Start(function()
		requestOpen("Shop")
	end)
end)
if not panelsOk then
	warn("[ClientMain] painéis falharam:", panelsErr)
end

---------------------------------------------------------------------
-- Mundo na tela: placas, contornos, luz por zona, efeitos e alarme (cada um sozinho: um que falha não derruba os outros)
---------------------------------------------------------------------
for name, start in
	{
		WorldSigns = WorldSigns.Start,
		Highlights = Highlights.Start,
		ZoneLight = ZoneLight.Start,
		FX = FX.Start,
	}
do
	task.spawn(function()
		local ok, err = pcall(start)
		if not ok then
			warn("[ClientMain] " .. name .. " falhou:", err)
		end
	end)
end

-- a faixa do alarme fica no topo: os avisos descem para baixo dela enquanto ela está na tela
local alarmOk, alarmErr = pcall(Alarm.Start, gui, function(visible: boolean, height: number)
	toastHost.Position = UDim2.new(0.5, 0, 0, UI.TOP_INSET + T.Margin + (if visible then height * UI.currentScale() else 0))
end)
if not alarmOk then
	warn("[ClientMain] Alarm falhou:", alarmErr)
end
