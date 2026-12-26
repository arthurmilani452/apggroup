--[[
	PrizeWords (ModuleScript em StarterPlayer > StarterPlayerScripts): um prêmio em palavras e números, igual no presente do Natal, nas missões
	e no cartão de 7 carimbos. item = o do NatalScreenRules.Items: { Kind = "Money" | "Smoke" | "Banana" | "Parts" | "Decoder" | "Cookie", Amount, Id?, Icon }
	  PrizeWords.Money(n)      "$1.573"; de um milhão para cima, curto ("$1,6M")
	  PrizeWords.Name(item)    "Casca de banana"
	  PrizeWords.Amount(item)  "$1.573", "+10" ou "x2"
	  PrizeWords.Line(items)   tudo numa linha: "$3.000 + 10 Peças + Bomba de fumaça x2"
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Locale = require(Shared:WaitForChild("Locale"))
local Rules = require(Shared:WaitForChild("NatalScreenRules"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))

local PrizeWords = {}

function PrizeWords.Money(n: number): string
	return if n < 1e6 then "$" .. PanelKit.Full(n) else PanelKit.Money(n)
end

function PrizeWords.Name(item: Rules.Item): string
	if item.Kind == "Decoder" then
		return Locale.T("SHOP_DECODER", { name = Locale.T("HUD_DEC_" .. tostring(item.Id)) })
	elseif item.Kind == "Parts" then
		return Locale.T("HUD_PARTS")
	elseif item.Kind == "Smoke" then
		return Locale.T("ESCAPE_Smoke")
	elseif item.Kind == "Cookie" then
		return Locale.T("COOKIE_NAME")
	end
	return Locale.T("ESCAPE_Banana")
end

function PrizeWords.Amount(item: Rules.Item): string
	return if item.Kind == "Money" then PrizeWords.Money(item.Amount) elseif item.Kind == "Parts" then "+" .. item.Amount else "x" .. item.Amount
end

function PrizeWords.Line(items: { Rules.Item }): string
	local words = {}
	for _, item in items do
		if item.Kind == "Money" then
			table.insert(words, PrizeWords.Money(item.Amount))
		elseif item.Kind == "Parts" then
			table.insert(words, item.Amount .. " " .. PrizeWords.Name(item))
		else
			table.insert(words, PrizeWords.Name(item) .. (if item.Amount > 1 then " x" .. item.Amount else ""))
		end
	end
	return table.concat(words, " + ")
end

return PrizeWords
