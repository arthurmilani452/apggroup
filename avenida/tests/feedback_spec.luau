-- Botão de opinião: regras puras e o servidor com um DataStore falso
return function(t)
	local Rules = t.require("ReplicatedStorage/Shared/FeedbackRules")
	local Feedback = t.require("ServerScriptService/Game/Feedback")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")

	-- Validate: estrelas inteiras de 1 a 5, texto até 300 letras (pode ser vazio)
	t.check(Rules.Validate(1, ""), "1 estrela, texto vazio")
	t.check(Rules.Validate(5, "bom demais"), "5 estrelas")
	t.eq(select(2, Rules.Validate(0, "x")), "FEEDBACK_STARS", "0 estrelas")
	t.eq(select(2, Rules.Validate(6, "x")), "FEEDBACK_STARS", "6 estrelas")
	t.eq(select(2, Rules.Validate(2.5, "x")), "FEEDBACK_STARS", "meia estrela")
	t.eq(select(2, Rules.Validate("5", "x")), "FEEDBACK_STARS", "estrela em texto")
	t.eq(select(2, Rules.Validate(nil, "x")), "FEEDBACK_STARS", "sem estrela")
	t.eq(select(2, Rules.Validate(0 / 0, "x")), "FEEDBACK_STARS", "NaN")
	t.check(Rules.Validate(3, string.rep("a", 300)), "300 letras passa")
	t.eq(select(2, Rules.Validate(3, string.rep("a", 301))), "FEEDBACK_TEXT", "301 letras")
	t.check(Rules.Validate(3, "  " .. string.rep("a", 300) .. "  "), "espaços das pontas não contam")
	t.eq(select(2, Rules.Validate(3, 42)), "FEEDBACK_TEXT", "texto que não é texto")
	t.check(Rules.Validate(3, string.rep("é", 300)), "300 letras acentuadas passam (conta letras, não bytes)")
	t.eq(select(2, Rules.Validate(3, string.rep("é", 301))), "FEEDBACK_TEXT", "301 acentuadas")
	t.eq(Rules.Clean("  oi  \n"), "oi", "Clean apara as pontas")
	t.eq(Rules.Clean(nil), "", "Clean de nada")

	-- CanSend: uma a cada 600 s
	-- texto enorme é recusado depressa, sem aparar (o gsub de espaços seria quadrático)
	local started = os.clock()
	t.eq(select(2, Rules.Validate(3, string.rep(" ", 100000) .. "x")), "FEEDBACK_TEXT", "100k espaços recusa")
	t.check(os.clock() - started < 0.5, "recusa de 100k espaços é rápida")

	t.check(Rules.CanSend(nil, 1000), "primeira vez")
	t.check(not Rules.CanSend(1000, 1599), "antes de 600 s")
	t.check(Rules.CanSend(1000, 1600), "600 s depois")
	t.eq(Rules.Key(1700000000, 42), "1700000000_42", "chave")

	-- servidor com DataStore falso
	local writes = {}
	local fail = false
	local store = {
		SetAsync = function(_, key, value)
			if fail then
				error("503 DataStore fora do ar")
			end
			writes[key] = value
		end,
	}
	local now = 1700000000
	local sys = Feedback.Make({ Store = store, Now = function() return now end, PlaceVersion = 7, Log = function() end })
	local p1 = { UserId = 11 }
	local p2 = { UserId = 22 }

	t.eq(select(2, sys.Submit(p1, 0, "x")), "FEEDBACK_STARS", "0 estrelas recusa")
	t.eq(select(2, sys.Submit(p1, 6, "x")), "FEEDBACK_STARS", "6 estrelas recusa")
	t.eq(select(2, sys.Submit(p1, 3, string.rep("a", 301))), "FEEDBACK_TEXT", "301 letras recusa")
	t.check(next(writes) == nil, "recusas não gravam nada")

	local ok, why = sys.Submit(p1, 4, "  curti o jogo  ")
	t.check(ok, "opinião válida grava: " .. tostring(why))
	local entry = writes["1700000000_11"]
	t.check(entry ~= nil, "chave unix_userId")
	if entry then
		t.eq(entry.stars, 4); t.eq(entry.text, "curti o jogo"); t.eq(entry.userId, 11)
		t.eq(entry.placeVersion, 7); t.eq(entry.at, now)
	end

	now += 599
	local ok2, why2 = sys.Submit(p1, 5, "de novo")
	t.check(not ok2 and why2 == "FEEDBACK_WAIT", "segunda opinião antes de 600 s recusa")
	t.check(sys.Submit(p2, 5, ""), "outro jogador não é afetado")
	now += 1
	t.check(sys.Submit(p1, 5, "de novo"), "depois de 600 s passa")

	-- DataStore fora do ar: devolve o motivo, não dá erro, e deixa tentar de novo
	fail = true
	local ok3, why3 = sys.Submit({ UserId = 33 }, 5, "oi")
	t.check(not ok3 and why3 == "FEEDBACK_FAIL", "falha do DataStore vira motivo")
	fail = false
	t.check(sys.Submit({ UserId = 33 }, 5, "oi"), "depois da falha pode tentar de novo")

	-- sem DataStore (Studio sem acesso à API)
	local offline = Feedback.Make({ Store = nil, Now = function() return now end, PlaceVersion = 0 })
	local ok4, why4 = offline.Submit({ UserId = 44 }, 5, "oi")
	t.check(not ok4 and why4 == "FEEDBACK_FAIL", "sem DataStore devolve motivo")

	-- entrada do cliente com tipo errado
	t.eq(select(2, sys.Submit(nil, 5, "x")), "FEEDBACK_FAIL", "sem jogador")

	-- todo motivo e texto da janela existe em PT e EN
	for _, key in { "FEEDBACK_STARS", "FEEDBACK_TEXT", "FEEDBACK_WAIT", "FEEDBACK_FAIL", "FEEDBACK_THANKS", "HUD_FEEDBACK", "HUD_ICON_Feedback", "FEEDBACK_TITLE", "FEEDBACK_HINT", "FEEDBACK_PLACEHOLDER", "FEEDBACK_SEND", "FEEDBACK_NEED_STARS" } do
		t.check(Strings.pt[key] ~= nil, "Strings.pt." .. key)
		t.check(Strings.en[key] ~= nil, "Strings.en." .. key)
	end
end
