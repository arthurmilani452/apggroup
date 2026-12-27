--[[
	RideRules (ModuleScript em ReplicatedStorage > Shared): os VEÍCULOS DA CORRIDA (Config.Rides), sem serviços do Roblox (testado no Lune: rides_spec).
	Cada corrida dá TAÇAS e as taças abrem veículos. O save guarda só as taças: o que abriu sai delas, nunca duas verdades. O servidor (Game/Rides) decide
	com estas contas, e a garagem (RidePanel) e a cena (RideScene) desenham com as mesmas.
	  As taças:  RideRules.Cups(place)            - quantas vale chegar neste lugar (nil = não chegou: 0)
	             RideRules.Open(cups, id)         - este veículo já abriu?
	             RideRules.Fresh(before, after)   - os que abriram de uma conta à outra, do primeiro ao último
	             RideRules.Next(cups)             - o próximo e quantas faltam (nil, 0 = garagem completa)
	             RideRules.Share(cups)            - 0 a 1: o quanto já andou do último que abriu até o próximo (a barra)
	  O save:    RideRules.Clean(raw)             - { Cups, Using, Seen } sempre inteiro, sem lixo e sem veículo que não existe
	             RideRules.State(save, skate)     - o que a tela recebe (State.Rides); o skate entra na lista como mais um
	             RideRules.Best(cups)             - o melhor que já abriu
	  O andar:   RideRules.Bonus(id)              - studs/s a mais, sempre menos que o skate
	             RideRules.Key(save, skate, bag)  - qual veículo é o da tecla agora (nil = é a vez do skate)
	             RideRules.Refuse(look)           - por que não dá para subir (a chave do aviso) ou nil
	             RideRules.Off(look)              - por que ele some agora: "bag", "down", "in", "busy", "gone" ou nil
	             RideRules.Scale(feet)            - o veículo do tamanho da pessoa; feet = da raiz do boneco até o chão (studs)
	`look` é o que o servidor vê do corpo: { Same = é o mesmo corpo, vivo; Down = tonto; Bag = com o malote; Base = numa base; Inside = numa loja, casa ou
	vagão; Busy = na corrida, na roda, na cadeia, escondido, na tirolesa, na esteira }.
]]
local Config = require(script.Parent.Config)

local RideRules = {}

local C = Config.Rides

export type Save = { Cups: number, Using: string, Seen: { [string]: boolean } }
export type Item = { Id: string, Cups: number, Open: boolean, New: boolean }
export type State = { Cups: number, Using: string, Next: string?, Left: number, Share: number, List: { Item } }
export type Look = { Same: boolean, Down: boolean, Bag: boolean, Base: boolean, Inside: boolean, Busy: boolean }

local MOST = 1e6 -- taças: o save nunca guarda um número absurdo

local function finite(n: any): boolean
	return type(n) == "number" and n == n and math.abs(n) ~= math.huge
end

---------------------------------------------------------------------
-- As taças
---------------------------------------------------------------------

function RideRules.Cups(place: any): number
	if not finite(place) or place < 1 then
		return 0
	end
	return if place == 1 then C.Cups.First elseif place <= 3 then C.Cups.Podium else C.Cups.Finish
end

function RideRules.Open(cups: number, id: string): boolean
	local ride = C.List[id]
	return ride ~= nil and cups >= ride.Cups
end

function RideRules.Fresh(before: number, after: number): { string }
	local list = {}
	for _, id in C.Order do
		if RideRules.Open(after, id) and not RideRules.Open(before, id) then
			table.insert(list, id)
		end
	end
	return list
end

function RideRules.Next(cups: number): (string?, number)
	for _, id in C.Order do
		if not RideRules.Open(cups, id) then
			return id, C.List[id].Cups - cups
		end
	end
	return nil, 0
end

function RideRules.Best(cups: number): string?
	local best = nil
	for _, id in C.Order do
		if RideRules.Open(cups, id) then
			best = id
		end
	end
	return best
end

function RideRules.Share(cups: number): number
	local next = RideRules.Next(cups)
	if not next then
		return 1
	end
	local best = RideRules.Best(cups)
	local from = if best then C.List[best].Cups else 0
	return math.clamp((cups - from) / (C.List[next].Cups - from), 0, 1)
end

---------------------------------------------------------------------
-- O save e a tela
---------------------------------------------------------------------

function RideRules.Clean(raw: any): Save
	local save: Save = { Cups = 0, Using = "", Seen = {} }
	if type(raw) ~= "table" then
		return save
	end
	if finite(raw.Cups) then
		save.Cups = math.clamp(math.floor(raw.Cups), 0, MOST)
	end
	if type(raw.Using) == "string" and (raw.Using == "Skate" or C.List[raw.Using]) then
		save.Using = raw.Using
	end
	for id in if type(raw.Seen) == "table" then raw.Seen else {} do
		if C.List[id] and raw.Seen[id] == true then
			save.Seen[id] = true
		end
	end
	return save
end

function RideRules.State(save: Save, skate: boolean): State
	local list: { Item } = {}
	for _, id in C.Order do
		local open = RideRules.Open(save.Cups, id)
		table.insert(list, { Id = id, Cups = C.List[id].Cups, Open = open, New = open and save.Seen[id] ~= true })
	end
	table.insert(list, { Id = "Skate", Cups = 0, Open = skate, New = false }) -- o skate do Ferro-Velho (ou da loja) é mais um da garagem
	local next, left = RideRules.Next(save.Cups)
	return { Cups = save.Cups, Using = RideRules.Key(save, skate, false) or (if skate then "Skate" else ""), Next = next, Left = left, Share = RideRules.Share(save.Cups), List = list }
end

---------------------------------------------------------------------
-- O andar
---------------------------------------------------------------------

function RideRules.Bonus(id: string?): number
	local ride = if id then C.List[id] else nil
	return if ride then ride.Bonus else 0
end

function RideRules.Key(save: Save, skate: boolean, bag: boolean): string?
	if skate and (bag or save.Using == "Skate" or save.Using == "") then
		return nil -- com o malote só o skate anda: quem tem o skate não o perde por ter escolhido outro
	end
	return if RideRules.Open(save.Cups, save.Using) then save.Using else RideRules.Best(save.Cups)
end

function RideRules.Scale(feet: number): number
	return if finite(feet) then math.clamp(feet / C.Feet, C.Fit[1], C.Fit[2]) else 1
end

function RideRules.Refuse(look: Look): string?
	return if look.Down then "ESCAPE_KNOCKED"
		elseif look.Bag then "RIDE_BAG"
		elseif look.Base or look.Inside then "RIDE_NOT_HERE"
		elseif look.Busy or not look.Same then "RIDE_BUSY"
		else nil
end

function RideRules.Off(look: Look): string?
	return if not look.Same then "gone" elseif look.Down then "down" elseif look.Bag then "bag" elseif look.Base or look.Inside then "in" elseif look.Busy then "busy" else nil
end

return RideRules
