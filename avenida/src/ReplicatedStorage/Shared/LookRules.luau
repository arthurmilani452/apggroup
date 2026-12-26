--[[
	LookRules: os visuais raros do cachorro da casa (Config.HomeGuards.Dog.Looks), sem Roblox (o Lune testa: gift_spec). Só mudam o jeito dele: a força
	continua a do nível. Custam biscoitos de ouro, que vêm nos presentes por tempo de jogo; o que é da pessoa é dela para sempre, e trocar é de graça.
	Quem confere e cobra é o servidor (Game/HomeGuards).
	  LookRules.Clean(save)        { Cookies, Own = { [visual] = true }, On } sem nada torto (sempre uma tabela nova). On = "" é o de sempre. Um visual que
	                               esta versão não conhece fica guardado (comprado é para sempre), e o cachorro aparece no jeito de sempre
	  LookRules.Def(visual)        a linha dele no Config, ou nil
	  LookRules.Rig(visual)        o número dele no DogLook (os níveis são os primeiros); nil = o do nível
	  LookRules.Skin(save)         o número do que ele está usando agora; 0 = o do nível (sem criar tabela: o servidor pergunta a cada passo do cachorro)
	  LookRules.Buy(save, visual)  -> (levou?, por que não): cobra, guarda e já veste
	  LookRules.Wear(save, visual) -> valeu?   "" volta ao de sempre
	  LookRules.Next(save)         { Kind, Have, Need }: o mais barato que ainda falta; nil = tem todos
]]

local Config = require(script.Parent.Config)

local LookRules = {}

export type Save = { Cookies: number, Own: { [string]: boolean }, On: string }

local D = Config.HomeGuards.Dog
local AT: { [string]: number } = {}
for i, look in D.Looks do
	AT[look.Kind] = i
end

function LookRules.Def(kind: any): any?
	local i = if type(kind) == "string" then AT[kind] else nil
	return if i then D.Looks[i] else nil
end

function LookRules.Rig(kind: any): number?
	local i = if type(kind) == "string" then AT[kind] else nil
	return if i then #D.Levels + i else nil
end

function LookRules.Skin(raw: any): number
	local on = if type(raw) == "table" then raw.On else nil
	return if type(raw) == "table" and type(raw.Own) == "table" and on ~= nil and raw.Own[on] == true then LookRules.Rig(on) or 0 else 0
end

function LookRules.Clean(raw: any): Save
	local box = if type(raw) == "table" then raw else {}
	local n = box.Cookies
	local save: Save = { Cookies = if type(n) == "number" and n == n and n < 1e9 then math.max(0, math.floor(n)) else 0, Own = {}, On = "" }
	if type(box.Own) == "table" then
		for kind, own in box.Own do
			if type(kind) == "string" and own == true then
				save.Own[kind] = true
			end
		end
	end
	if type(box.On) == "string" and save.Own[box.On] then
		save.On = box.On
	end
	return save
end

function LookRules.Buy(save: Save, kind: any): (boolean, string?)
	local look = LookRules.Def(kind)
	if not look then
		return false, "BUY_ERROR"
	elseif save.Own[look.Kind] then
		return false, "LOOK_OWNED"
	elseif save.Cookies < look.Cookies then
		return false, "LOOK_SHORT"
	end
	save.Cookies -= look.Cookies
	save.Own[look.Kind] = true
	save.On = look.Kind
	return true, nil
end

function LookRules.Wear(save: Save, kind: any): boolean
	if kind ~= "" and not (type(kind) == "string" and save.Own[kind]) then
		return false
	end
	save.On = kind
	return true
end

function LookRules.Next(save: Save): { Kind: string, Have: number, Need: number }?
	for _, look in D.Looks do
		if not save.Own[look.Kind] then
			return { Kind = look.Kind, Have = save.Cookies, Need = look.Cookies }
		end
	end
	return nil
end

return LookRules
