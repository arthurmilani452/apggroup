--[[
	SignRules (puro, testado no Lune): qual idioma uma peça de placa em 3D mostra.
	Os nomes em letras 3D (arcos das zonas e letreiros das lojas, art/blender/Letras3D.py) vêm com uma malha por idioma: o rótulo
	da peça termina em Pt ou En (NomePt_FFC83D, NomeEn_FFC83D). A tela de cada pessoa (WorldSigns, localizeMesh) deixa só a do
	idioma dela; no servidor a âncora leva Alpha_NomeEn = 1, então sem a tela vale o português.
	O prédio que já estava no jogo só com a letra em português ganha uma âncora irmã com o nome em inglês (builder/nomes_ingles.py). O
	atributo Covers dela ("Fachada:Letra,Coco") diz que letra antiga some para quem lê em inglês, e só depois que a nova chegou.
]]
local SignRules = {}

local LANGUAGES = { Pt = "pt", En = "en" }

-- o rótulo da peça de um modelo (o que vem antes do primeiro "_"), ou nil
function SignRules.Label(partName: string): string?
	return string.match(partName, "^([%a%d]+)_%x%x%x%x%x%x")
end

-- o idioma da peça ("pt" ou "en"), pelo rótulo; nil: a peça é de todo mundo
function SignRules.Language(partName: string): string?
	local label = SignRules.Label(partName)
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

-- o que o atributo Covers manda esconder: o nome do Model irmão e os rótulos ({ Letra = true }); nil: nada
function SignRules.Covers(value: any): (string?, { [string]: boolean }?)
	if type(value) ~= "string" then
		return nil, nil
	end
	local sibling, list = string.match(value, "^([%a%d]+):([%a%d,]+)$")
	if not sibling then
		return nil, nil
	end
	local labels = {}
	for label in string.gmatch(list :: string, "[%a%d]+") do
		labels[label] = true
	end
	return sibling, labels
end

return SignRules
