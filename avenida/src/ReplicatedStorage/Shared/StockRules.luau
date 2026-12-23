--[[
	StockRules: o estoque das lojas (parte D, Task 1). Puro: sem serviços do Roblox (o Lune testa; o ShopStock do servidor usa).
	- Rodada: o relógio é um só para o servidor inteiro. As rodadas são contadas de 0 em now // round (now em segundos do
	  relógio do servidor, workspace:GetServerTimeNow()); cada uma acaba no começo da seguinte.
	- Estoque: cada loja aguenta perRound roubos por rodada, somando todos os jogadores; sem estoque ela fica FECHADA até a
	  rodada seguinte, que começa cheia.
	- exempt (o tutorial na Pastelaria): nunca bloqueia nem gasta (o tutorial nunca fica sem loja).
	  StockRules.RoundAt(now, round): (index, endsAt)
	  StockRules.New(index, perRound, shopIds, per): State     o estado de uma rodada, com toda loja cheia; per (opcional) = { [loja] =
	                                                           o cheio dela }, para a que não é perRound (as lojinhas: 2)
	  StockRules.Roll(state, now, round, perRound, shopIds, per): (State, boolean)
	                                                           o estado da rodada do instante: o mesmo se ela não mudou;
	                                                           senão um novo, cheio (e true)
	  StockRules.Left(state, shopId): number                   quanto sobra (loja fora da lista: 0)
	  StockRules.CanTake(state, shopId, exempt): boolean
	  StockRules.Take(state, shopId, exempt): boolean          gasta 1 e devolve true; sem estoque, false
	  StockRules.Put(state, shopId, exempt): boolean           devolve 1 (o malote não saiu depois do Take), até o cheio
	  StockRules.Line(left, closed, per, exempt): (string, boolean)
	                                                           o que a linha da loja no chip mostra: (bolinhas, fechada?); o isento
	                                                           (tutorial na Pastelaria) sempre vê aberta e cheia; sem dado (nil) = cheia
	  StockRules.Dots(left, per): string                       as bolinhas do estoque, ex.: "●●○" (o chip do topo da tela e a placa)
]]

local StockRules = {}

export type State = {
	Index: number, -- a rodada
	Per: number, -- roubos por loja nesta rodada
	PerShop: { [string]: number }?, -- o cheio das lojas que têm o próprio
	Left: { [string]: number }, -- quanto sobra em cada loja
}

function StockRules.RoundAt(now: number, round: number): (number, number)
	local index = math.floor(now / round)
	return index, (index + 1) * round
end

function StockRules.New(index: number, perRound: number, shopIds: { string }, per: { [string]: number }?): State
	local left = {}
	for _, id in shopIds do
		left[id] = per and per[id] or perRound
	end
	return { Index = index, Per = perRound, PerShop = per, Left = left }
end

function StockRules.Roll(state: State, now: number, round: number, perRound: number, shopIds: { string }, per: { [string]: number }?): (State, boolean)
	local index = StockRules.RoundAt(now, round)
	if index == state.Index then
		return state, false
	end
	return StockRules.New(index, perRound, shopIds, per), true
end

function StockRules.Left(state: State, shopId: string): number
	return state.Left[shopId] or 0
end

function StockRules.CanTake(state: State, shopId: string, exempt: boolean): boolean
	return exempt or StockRules.Left(state, shopId) > 0
end

function StockRules.Take(state: State, shopId: string, exempt: boolean): boolean
	if exempt then
		return true
	end
	local left = StockRules.Left(state, shopId)
	if left <= 0 then
		return false
	end
	state.Left[shopId] = left - 1
	return true
end

function StockRules.Put(state: State, shopId: string, exempt: boolean): boolean
	local left = state.Left[shopId]
	if exempt or left == nil or left >= (state.PerShop and state.PerShop[shopId] or state.Per) then
		return false
	end
	state.Left[shopId] = left + 1
	return true
end

function StockRules.Dots(left: number, per: number): string
	local full = math.clamp(math.floor(left), 0, math.max(per, 0))
	return string.rep("●", full) .. string.rep("○", math.max(per, 0) - full)
end

function StockRules.Line(left: number?, closed: boolean, per: number, exempt: boolean): (string, boolean)
	if exempt then
		return StockRules.Dots(per, per), false
	end
	if closed or (left or per) <= 0 then
		return StockRules.Dots(0, per), true
	end
	return StockRules.Dots(left or per, per), false
end

return StockRules
