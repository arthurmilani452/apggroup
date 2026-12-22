return function(t)
	local rules = t.require("ReplicatedStorage/Shared/MotionRules")
	local config = t.require("ReplicatedStorage/Shared/Config")
	for _, system in { true, false } do
		t.eq(rules.Reduced(nil, system), system, "segue a preferência inicial do sistema")
		t.eq(rules.Reduced(not system, system), not system, "escolha da sessão tem prioridade")
	end
	t.eq(rules.PressSound(false, false), "UiPress", "normal")
	t.eq(rules.PressSound(false, true, "UiTab"), "UiDeny", "indisponível")
	t.eq(rules.PressSound(true, true), nil, "pendente ignora outro toque")
	t.eq(rules.PressSound(false, false, "UiTab"), "UiTab", "som da aba")
	local gap = config.UI.Motion.SoundGap
	t.check(rules.Allowed(0, nil, gap), "primeiro toque")
	t.check(not rules.Allowed(1.049, 1, gap), "não repete antes de 50 ms")
	t.check(rules.Allowed(1.05, 1, gap), "limite inclusivo")
end
