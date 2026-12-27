--[[
	Gfx (servidor): a lembrança dos GRÁFICOS LEVES QUE LIGAM SOZINHOS (Config.AutoGfx; as contas no Shared/GfxRules). Quem mede e decide é a tela de cada um
	(StarterPlayerScripts/AutoGfx). Aqui só fica guardado em que aparelho foi preciso (save Gfx), para a pessoa já entrar assim, e conta no analytics.
	  Gfx.OnLoaded(player)              - o save chegou: o que a tela precisa saber vai no atributo GfxSaved ("T812x375:1")
	  Gfx.Take(player, key, level, hand) - o recado da tela (Remotes.Gfx): o aparelho, o degrau e se foi a pessoa que escolheu nos Ajustes
	Só muda o que aquela pessoa vê: dinheiro, prêmio e regra nenhuma passam por aqui.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local GfxRules = require(ReplicatedStorage.Shared.GfxRules)
local Registry = require(script.Parent.Registry)

local Gfx = {}

local G = Config.AutoGfx
local counted: { [Player]: boolean } = {} -- quem já engasgou nesta visita (o segundo degrau não conta como outra)

local function dataOf(player: Player): any
	local profile: any = Registry.Data.Get(player)
	return if profile and profile.CanSave == true and profile.Final ~= true then profile.Data else nil
end

function Gfx.OnLoaded(player: Player)
	local data = dataOf(player)
	player:SetAttribute("GfxSaved", if data then GfxRules.Told(GfxRules.Clean(data.Gfx), G) else nil)
end

function Gfx.Take(player: Player, key: any, level: any, hand: any)
	if not Registry.RateLimit.Allow(player, "Gfx", G.Rate) then
		return
	end
	local mine = hand == true
	local data = dataOf(player)
	if not data or not GfxRules.Valid(key, level) or (level == 0 and not mine) then
		return
	end
	data.Gfx = GfxRules.Note(GfxRules.Clean(data.Gfx), key, level, mine, counted[player])
	if not mine then
		counted[player] = true
	end
	if Registry.Analytics then
		Registry.Analytics.Log(player, G.Event, level, { how = if mine then "mao" else "sozinho", screen = if string.sub(key, 1, 1) == "T" then "toque" else "mesa" })
	end
end

function Gfx.OnPlayerRemoving(player: Player)
	counted[player] = nil
end

function Gfx.Init()
	Registry.Remotes.Gfx.OnServerEvent:Connect(Gfx.Take)
end

return Gfx
