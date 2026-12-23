--[[
	ShopStock: o estoque das lojas e o relógio do servidor (parte D, Task 1; as contas no Shared/StockRules).
	- Rodada: a cada Config.ShopStock.Round s todas as lojas reabastecem. O relógio é um só para o servidor inteiro, o
	  workspace:GetServerTimeNow() (a tela conta o tempo que falta com o mesmo relógio).
	- Estoque: cada loja ligada (Config.Shops e as lojinhas de Config.SmallShops) aguenta ShopBook.PerRound roubos de caixa por
	  rodada, somando todos os jogadores. Sem estoque ela fica FECHADA até a rodada seguinte: a placa FechadoSign da porta (o
	  gerador põe apagada: invisível, a SurfaceGui e a luz desligadas) aparece com a luz vermelha acesa, e a tela esconde o
	  prompt do caixa (PromptFilter). Os seguranças continuam lá.
	- O tutorial nunca fica sem loja: quem está nele (atributo Tutorial do jogador até Config.Tutorial.Steps) não gasta nem é
	  barrado na loja dele (Config.Tutorial.TargetShop).
	- A rodada vira num laço que acorda no fim dela e, por garantia, em toda consulta (o roubo vale pela rodada do instante:
	  quem começou a segurar E numa rodada e termina na seguinte gasta da seguinte).
	Atributos (o servidor escreve, a tela lê): Workspace.Shops RoundEndsAt (fim da rodada, no relógio do servidor; vale também para as
	lojinhas); em cada loja (Workspace.Shops.<Loja> e Workspace.SmallShops.<Loja>) Stock (quanto sobra) e Closed; no Register dela, o mesmo Closed.
	  ShopStock.Round(): (index, endsAt)
	  ShopStock.CanRob(player, shopId): boolean     o Shops confere ao começar a segurar E
	  ShopStock.Take(player, shopId): boolean       gasta 1 (o Shops chama no Triggered, antes do malote); false = FECHADA
	  ShopStock.Refund(player, shopId)              devolve o que o Take gastou quando o malote não saiu
	  ShopStock.OnRound(callback(index))            chamado a cada rodada nova (os itens das vitrines voltam, Task 4)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local ShopBook = require(ReplicatedStorage.Shared.ShopBook)
local StockRules = require(ReplicatedStorage.Shared.StockRules)

local ShopStock = {}

local WAKE_SLACK = 0.05 -- o laço acorda isto depois do fim da rodada (s), para o relógio já estar na seguinte

local shopIds: { string } = {}
local perShop: { [string]: number } = {} -- o cheio de cada loja (a lojinha aguenta menos)
local models: { [string]: Model } = {}
local folder: Instance? = nil
local state: StockRules.State? = nil
local callbacks: { (number) -> () } = {}

local function now(): number
	return Workspace:GetServerTimeNow()
end

-- quem está no tutorial, na loja dele: sem limite (nunca bloqueia nem gasta)
local function exempt(player: any, shopId: string): boolean
	if shopId ~= Config.Tutorial.TargetShop or typeof(player) ~= "Instance" then
		return false
	end
	local step = player:GetAttribute("Tutorial")
	return type(step) == "number" and step <= Config.Tutorial.Steps
end

-- a placa FECHADA e a luz vermelha da porta; o lugar sem a placa (versão antiga) só não mostra nada
local function showSign(model: Model, closed: boolean)
	local sign = model:FindFirstChild("FechadoSign")
	if not (sign and sign:IsA("BasePart")) then
		return
	end
	sign.Transparency = if closed then 0 else 1
	for _, child in sign:GetChildren() do
		if child:IsA("SurfaceGui") or child:IsA("Light") then
			child.Enabled = closed
		end
	end
end

local function publishShop(s: StockRules.State, shopId: string)
	local model = models[shopId]
	if not model then
		return
	end
	local left = StockRules.Left(s, shopId)
	local closed = left <= 0
	model:SetAttribute("Stock", left)
	model:SetAttribute("Closed", closed)
	local register = model:FindFirstChild("Register")
	if register then
		register:SetAttribute("Closed", closed)
	end
	showSign(model, closed)
end

local function publishAll(s: StockRules.State)
	if folder then
		folder:SetAttribute("RoundEndsAt", (s.Index + 1) * Config.ShopStock.Round)
	end
	for _, id in shopIds do
		publishShop(s, id)
	end
end

-- o estado da rodada do instante: se o relógio já passou do fim da guardada, vira (todas cheias, atributos, OnRound)
local function current(): StockRules.State
	local c = Config.ShopStock
	local s = state
	if s == nil then
		local index = StockRules.RoundAt(now(), c.Round)
		s = StockRules.New(index, c.PerRound, shopIds, perShop)
		state = s
		publishAll(s)
		return s
	end
	local rolled, turned = StockRules.Roll(s, now(), c.Round, c.PerRound, shopIds, perShop)
	if turned then
		state = rolled
		local ok, err = pcall(publishAll, rolled) -- um erro ao publicar não pode segurar os ouvintes (os itens voltariam só na rodada seguinte)
		if not ok then
			warn("[ShopStock] publicar a rodada falhou:", err)
		end
		for _, callback in callbacks do
			task.spawn(callback, rolled.Index) -- um erro num ouvinte não segura a virada
		end
	end
	return rolled
end

function ShopStock.Round(): (number, number)
	local s = current()
	return s.Index, (s.Index + 1) * Config.ShopStock.Round
end

function ShopStock.CanRob(player: Player, shopId: string): boolean
	return StockRules.CanTake(current(), shopId, exempt(player, shopId))
end

function ShopStock.Take(player: Player, shopId: string): boolean
	local free = exempt(player, shopId)
	local s = current()
	local ok = StockRules.Take(s, shopId, free)
	if ok and not free then
		publishShop(s, shopId)
	end
	return ok
end

function ShopStock.Refund(player: Player, shopId: string)
	local s = current()
	if StockRules.Put(s, shopId, exempt(player, shopId)) then
		publishShop(s, shopId)
	end
end

function ShopStock.OnRound(callback: (number) -> ())
	table.insert(callbacks, callback)
end

function ShopStock.Init()
	shopIds = ShopBook.Ids()
	for _, id in shopIds do
		perShop[id] = ShopBook.PerRound(id)
	end
	folder = Workspace:WaitForChild("Shops", 10)
	if not folder then
		warn("[ShopStock] Workspace.Shops não existe")
	end
	for _, place in { folder, Workspace:FindFirstChild("SmallShops") } :: { Instance? } do
		for _, child in if place then place:GetChildren() else {} do
			local id = child:GetAttribute("ShopId")
			if child:IsA("Model") and type(id) == "string" then
				models[id] = child
			end
		end
	end
	current()
	task.spawn(function()
		while true do
			local ok, indexOrErr, endsAt = pcall(ShopStock.Round) -- vira a rodada se o relógio já passou do fim dela
			if not ok then
				warn("[ShopStock] virada da rodada falhou:", indexOrErr)
				endsAt = now() + 1
			end
			task.wait(math.max(0, endsAt - now()) + WAKE_SLACK)
		end
	end)
end

return ShopStock
