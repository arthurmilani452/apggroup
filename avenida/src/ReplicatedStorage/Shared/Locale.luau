-- Locale: escolhe português ou inglês pelo idioma do jogador e monta os textos.
local Players = game:GetService("Players")
local LocalizationService = game:GetService("LocalizationService")
local RunService = game:GetService("RunService")

local Strings = require(script.Parent.Strings)

local Locale = {}

-- "pt-br" -> "pt"; qualquer outro idioma do Roblox vê o jogo em inglês
local function languageOf(code: string): string
	return if string.sub(string.lower(code), 1, 2) == "pt" then "pt" else "en"
end

local lang = "en"
if RunService:IsClient() then
	local code = ""
	pcall(function()
		code = LocalizationService.RobloxLocaleId
	end)
	if code == "" then
		local player = Players.LocalPlayer
		code = if player then player.LocaleId else ""
	end
	lang = languageOf(code)
end

function Locale.Language(): string
	return lang
end

local function fill(language: string, key: string, args: { [string]: any }?): string
	local text = Strings[language][key] or Strings.en[key] or key
	if args then
		text = string.gsub(text, "{(%w+)}", function(name)
			local value = args[name]
			return if value ~= nil then tostring(value) else "{" .. name .. "}"
		end)
	end
	return text
end

function Locale.T(key: string, args: { [string]: any }?): string
	return fill(lang, key, args)
end

-- (servidor) o texto no idioma de um jogador: só para o que o Roblox mostra fora da nossa tela (o aviso de quem saiu do servidor). O resto o
-- servidor manda como chave, e cada tela traduz
function Locale.For(player: Player, key: string, args: { [string]: any }?): string
	return fill(languageOf(player.LocaleId or ""), key, args)
end

-- Segundos em "1:05"
function Locale.Time(seconds: number): string
	seconds = math.max(0, math.ceil(seconds))
	return string.format("%d:%02d", seconds // 60, seconds % 60)
end

return Locale
