-- os desenhos simples do cartão do ladrão (Shared/CardLook), que aparecem enquanto as imagens Marca<Id> não têm ID: nenhum cartão fica vazio
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local CardLook = t.require("ReplicatedStorage/Shared/CardLook")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")

	-- com o "#" na frente: sem ele a varredura dos textos (test_strings_used) toma a cor por uma chave
	local function hex(color)
		return type(color) == "string" and #color == 7 and string.match(color, "^#%x+$") ~= nil
	end

	local count = 0
	for _ in CardLook.Cards do
		count += 1
	end
	t.eq(count, #Config.Card.Styles, "um desenho para cada cartao, e nenhum sobrando")

	local face = Config.Card.Board.Face
	t.check(math.abs(face[1] / face[2] - CardLook.W / CardLook.H) < 0.01, "a face da plaquinha tem a mesma proporcao do cartao")

	local backs = {}
	for _, style in Config.Card.Styles do
		local id = style.Id
		local look = CardLook.Cards[id]
		t.check(look ~= nil, id .. ": tem desenho")
		if not look then
			continue
		end
		t.check(hex(look.Back[1]) and hex(look.Back[2]), id .. ": as duas cores do fundo")
		local dot = look.Dot or look.Back[2]
		t.check(hex(dot) and not backs[dot], id .. ": a cor dela nas bolinhas do mapa e so dela")
		backs[dot] = true
		t.check(#look.Shapes >= 6 and #look.Shapes <= 50, id .. ": um desenho de verdade, mas leve (" .. #look.Shapes .. " pecas)")
		for i, s in look.Shapes do
			local where = id .. " peca " .. i
			t.check(s[1] == "O" or s[1] == "B", where .. ": forma conhecida")
			t.check(s[2] > 0 and s[2] < CardLook.W and s[3] > 0 and s[3] < CardLook.H, where .. ": o meio dentro do cartao")
			t.check(hex(if s[1] == "O" then s[5] else s[6]), where .. ": cor")
		end
		for _, lang in { "pt", "en" } do
			t.check(type(Strings[lang]["MARK_STYLE_" .. id]) == "string" and type(Strings[lang]["MARK_DEED_" .. id]) == "string", id .. ": nome e feito em " .. lang)
		end
	end
	local n, c = CardLook.Name, CardLook.Close
	t.check(math.abs(c[3] / c[4] - CardLook.W / CardLook.H) < 0.01, "o pedaco de perto tem a proporcao do cartao")
	t.check(c[1] >= 0 and c[2] >= 0 and c[1] + c[3] <= CardLook.W and c[2] + c[4] <= n[2] - 4, "e fica acima do lugar do nome (a etiqueta tem 4 de folga)")
	t.check(n[1] >= CardLook.Rim and n[2] >= CardLook.Rim and n[1] + n[3] <= CardLook.W - CardLook.Rim and n[2] + n[4] <= CardLook.H - CardLook.Rim, "o lugar do nome cabe dentro da beirada")
end
