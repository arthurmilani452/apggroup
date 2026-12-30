--[[
	ModelStore: onde está um modelo do Blender. O Models (servidor) carrega todos, e só vai para as telas (ReplicatedStorage > Models3D), antes de a
	pessoa entrar, o que ela precisa no começo. O cenário que o servidor já monta no mapa (ModelNames.Scenery) fica só com ele (ServerStorage >
	Models3D), e o que a tela só usa mais tarde (ModelNames.Late) chega com a pessoa já jogando (Game/ModelFeed).
	  ModelStore.Find(nome) -> Instance?    na tela, o que já chegou; no servidor, qualquer um que já carregou
	  ModelStore.Here(nome) -> boolean      já está no ReplicatedStorage (o que o FX.Prop acha)?
	  ModelStore.Stock() -> number          na tela, quantas caixas do ModelFeed já chegaram: quem guarda uma coisa montada refaz se mudou
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ModelStore = {}

function ModelStore.Find(name: string): Instance?
	local shared = ReplicatedStorage:FindFirstChild("Models3D")
	local found = shared and shared:FindFirstChild(name)
	if not found then
		local hidden = game:GetService("ServerStorage"):FindFirstChild("Models3D") -- (na tela de um jogador ele é sempre vazio)
		found = hidden and hidden:FindFirstChild(name)
	end
	return found
end

function ModelStore.Here(name: string): boolean
	local shared = ReplicatedStorage:FindFirstChild("Models3D")
	return shared ~= nil and shared:FindFirstChild(name) ~= nil
end

function ModelStore.Stock(): number
	local shared = ReplicatedStorage:FindFirstChild("Models3D")
	return tonumber(shared and shared:GetAttribute("Stock")) or 0
end

return ModelStore
