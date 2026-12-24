--[[
	SignRules (puro, testado no Lune): qual idioma uma peça de placa em 3D mostra.
	Os nomes em letras 3D (arcos das zonas e letreiros das lojas, art/blender/Letras3D.py) vêm com uma malha por idioma: o rótulo
	da peça termina em Pt ou En (NomePt_FFC83D, NomeEn_FFC83D). A tela de cada pessoa (WorldSigns, localizeMesh) deixa só a do
	idioma dela; no servidor a âncora leva Alpha_NomeEn = 1, então sem a tela vale o português.
]]
local SignRules = {}

local LANGUAGES = { Pt = "pt", En = "en" }

-- o idioma da peça ("pt" ou "en"), pelo rótulo (o que vem antes do primeiro "_"); nil: a peça é de todo mundo
function SignRules.Language(partName: string): string?
	local label = string.match(partName, "^([%a%d]+)_%x%x%x%x%x%x")
	return if label then LANGUAGES[string.sub(label, -2)] else nil
end

-- a transparência da peça na tela de quem lê em `language`; nil: não mexe nela
function SignRules.Transparency(partName: string, language: string): number?
	local own = SignRules.Language(partName)
	if own == nil then
		return nil
	end
	return if own == language then 0 else 1
end

return SignRules
