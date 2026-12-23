return function(t)
	local IR = t.require("ReplicatedStorage/Shared/InvasionRules")
	local C = t.require("ReplicatedStorage/Shared/Config").Invasion

	-- PickDecoder
	t.eq(IR.PickDecoder({ Comum = 3, Raro = 1, Epico = 1 }, 2), "Raro", "menor que cobre")
	t.eq(IR.PickDecoder({ Comum = 3, Epico = 1 }, 2), "Epico")
	t.eq(IR.PickDecoder({ Comum = 3 }, 5), "Comum", "nenhum cobre: o maior")
	t.eq(IR.PickDecoder({ Comum = 3, Raro = 1 }, 5), "Raro", "nenhum cobre: o maior que tem")
	t.eq(IR.PickDecoder({}, 1), nil)
	t.eq(IR.PickDecoder({ Comum = 0 }, 1), nil, "contagem zero não conta")

	-- dono sai com a porta aberta depois de um roubo: a proteção vale a partir do fechamento
	do
		local l = IR.new()
		t.eq(IR.ProtectionOnLeave(l, C), nil, "porta fechada: nada a gravar")
		l.Open, l.OpenUntil = true, 100
		t.eq(IR.ProtectionOnLeave(l, C), nil, "aberta sem roubo: nada a gravar")
		l.StoleThisOpening = { A = true }
		t.eq(IR.ProtectionOnLeave(l, C), 100 + C.ProtectAfterSteal, "aberta com roubo: fechamento + proteção")
		l.ProtectedUntil = 999999
		t.eq(IR.ProtectionOnLeave(l, C), 999999, "nunca encurta uma proteção maior")
	end

	-- fluxo principal do GDD 6.2
	local s = IR.new()
	t.check(IR.Start(s, "A", 2, 0), "A começa")
	t.eq(IR.Tick(s, 3, 2.9), nil)
	t.eq(IR.Tick(s, 3, 3.0), nil, "limite inclusivo")
	t.eq(s.Removed, 2)
	t.check(IR.Start(s, "B", 1, 3))
	t.check(IR.VaultLocked(s, 3.5), "cofre trancado com decodificador")
	t.eq(IR.Tick(s, 3, 4.5), "opened")
	t.check(IR.IsOpen(s, 3, 20))
	t.check(IR.VaultLocked(s, 20), "cofre trancado com porta aberta")
	t.eq(IR.TrySteal(s, "A", 1000, 21), 400)
	t.eq(IR.TrySteal(s, "A", 600, 22), 0, "um por abertura")
	t.eq(IR.TrySteal(s, "B", 600, 22), 240)
	t.eq(IR.Tick(s, 3, 4.5 + C.OpenFor), "closed")
	t.check(not IR.IsOpen(s, 3, 30))
	t.check(not IR.VaultLocked(s, 30), "cofre livre depois")
	t.eq(s.Removed, 0)
	t.eq(next(s.Working), nil)
	t.eq(next(s.StoleThisOpening), nil)
	local ok, why = IR.CanStart(s, 3, 31, false, false)
	t.check(not ok); t.eq(why, "PROTECTED")
	t.eq(s.ProtectedUntil, 4.5 + C.OpenFor + C.ProtectAfterSteal)
	t.check(IR.CanStart(s, 3, s.ProtectedUntil, false, false), "protecao acabou")

	-- fechar sem roubo não protege
	local n = IR.new()
	IR.Start(n, "A", 1, 0)
	t.eq(IR.Tick(n, 1, 1.5), "opened")
	t.eq(IR.Tick(n, 1, 1.5 + C.OpenFor), "closed")
	t.eq(n.ProtectedUntil, 0)
	t.check(IR.CanStart(n, 1, 100, false, false))

	-- ordem dos motivos de CanStart
	local c = IR.new()
	local a, r = IR.CanStart(c, 3, 0, true, true); t.check(not a); t.eq(r, "OWNER", "dono vence")
	a, r = IR.CanStart(c, 3, 0, false, true); t.eq(r, "SHIELD")
	c.ProtectedUntil = 50
	a, r = IR.CanStart(c, 3, 10, false, true); t.eq(r, "SHIELD", "escudo antes de proteção")
	a, r = IR.CanStart(c, 3, 10, false, false); t.eq(r, "PROTECTED")
	a, r = IR.CanStart(c, 0, 60, false, false); t.eq(r, "NO_SECURITY")
	c.Open = true; c.OpenUntil = 100
	a, r = IR.CanStart(c, 3, 60, false, false); t.eq(r, "OPEN")
	a, r = IR.CanStart(c, 0, 60, false, false); t.eq(r, "OPEN", "porta aberta antes de sem segurança")
	t.check(IR.CanStart(IR.new(), 3, 0, false, false), "caso feliz")

	-- Start: um decodificador por invasor
	local d = IR.new()
	t.check(IR.Start(d, "A", 1, 0))
	t.check(not IR.Start(d, "A", 4, 0.1), "segundo start do mesmo invasor")
	t.eq(d.Working.A.Points, 1, "nao troca")

	-- cancelar não conta
	local x = IR.new()
	IR.Start(x, "A", 2, 0); IR.Cancel(x, "A")
	t.eq(IR.Tick(x, 2, 10), nil); t.eq(x.Removed, 0)
	t.check(not IR.VaultLocked(x, 10), "cancelado libera o cofre")
	IR.Cancel(x, "ninguem")

	-- 45 s sem completar zera os pontos; quem está trabalhando continua
	local r45 = IR.new()
	IR.Start(r45, "A", 1, 0); IR.Tick(r45, 3, 1.5)
	t.eq(r45.Removed, 1)
	IR.Start(r45, "B", 100, 2)
	t.eq(IR.Tick(r45, 3, 1.5 + C.ResetAfter - 0.1), nil)
	t.eq(r45.Removed, 1)
	t.eq(IR.Tick(r45, 3, 1.5 + C.ResetAfter), "reset")
	t.eq(r45.Removed, 0)
	t.check(r45.Working.B ~= nil, "B segue trabalhando")
	t.eq(IR.Tick(r45, 3, 100), nil, "sem progresso nao reseta de novo")

	-- completar renova o relógio de 45 s
	local rn = IR.new()
	IR.Start(rn, "A", 1, 0); IR.Tick(rn, 5, 1.5)
	IR.Start(rn, "A", 1, 40); IR.Tick(rn, 5, 41.5)
	t.eq(IR.Tick(rn, 5, 1.5 + C.ResetAfter), nil)
	t.eq(rn.Removed, 2)

	-- segurança 0: sempre aberta
	local z = IR.new()
	t.check(IR.IsOpen(z, 0, 0)); t.check(IR.IsOpen(z, 0, 9999))
	t.check(not IR.IsOpen(z, 1, 0))

	-- TrySteal: porta fechada, cofre pequeno
	local ts = IR.new()
	t.eq(IR.TrySteal(ts, "A", 1000, 0), 0, "porta fechada")
	IR.Start(ts, "A", 1, 0); IR.Tick(ts, 1, 1.5)
	t.eq(IR.TrySteal(ts, "A", C.MinVault - 1, 2), 0, "cofre abaixo do minimo")
	t.eq(IR.TrySteal(ts, "A", 1000, 2), 400, "pode tentar de novo se nao pegou nada")
	t.eq(IR.TrySteal(ts, "A", 1000, 1.5 + C.OpenFor), 0, "porta ja fechou no prazo")

	-- OwnerLeft
	local o = IR.new()
	t.eq(next(IR.OwnerLeft(o, 1000, { "A", "B" }, 0)), nil, "sem invasao")
	IR.Start(o, "A", 2, 0)
	local sh = IR.OwnerLeft(o, 1000, { "A", "B" }, 1)
	t.eq(sh.A, 200); t.eq(sh.B, 200)
	t.eq(next(IR.OwnerLeft(o, 1000, {}, 1)), nil, "sem invasores no terreno")
	sh = IR.OwnerLeft(o, 1001, { "A", "B", "C" }, 1)
	t.eq(sh.A, 133, "divide com floor")
	local o2 = IR.new(); o2.Removed = 1
	t.eq(IR.OwnerLeft(o2, 1000, { "A" }, 0).A, 400, "pontos removidos contam como invasao")
	local o3 = IR.new(); o3.Open = true; o3.OpenUntil = 10
	t.eq(IR.OwnerLeft(o3, 1000, { "A" }, 5).A, 400, "porta aberta conta")
	t.eq(next(IR.OwnerLeft(o, 5, { "A" }, 1)), nil, "cofre abaixo do minimo")

	-- as travas que a tela mostra soltando (Invasion: LocksOut no Built): de cima para baixo, com o que o decodificador já trabalhou
	local w = IR.new()
	t.eq(IR.Progress(w, 5), 0, "ninguém trabalhando")
	IR.Start(w, "A", 2, 10)
	t.eq(IR.Progress(w, 10), 0)
	t.eq(IR.Progress(w, 10 + C.SecondsPerPoint), 1, "um ponto depois de SecondsPerPoint")
	t.eq(IR.Progress(w, 999), 2, "nunca passa dos pontos do decodificador")
	t.eq(IR.Progress(w, 3), 0, "relógio para trás: nada")
	w.Removed = 1
	IR.Start(w, "B", 1, 10)
	t.eq(IR.Progress(w, 10 + C.SecondsPerPoint), 3, "soma os que já caíram e os dois que trabalham")
	t.eq(IR.LocksOut({}, 9), 0, "sem trava")
	t.eq(IR.LocksOut({ 3, 2, 1 }, 0), 0)
	t.eq(IR.LocksOut({ 3, 2, 1 }, 0.99), 0)
	t.eq(IR.LocksOut({ 3, 2, 1 }, 1), 1, "a de cima, a mais fraca")
	t.eq(IR.LocksOut({ 3, 2, 1 }, 2.9), 1)
	t.eq(IR.LocksOut({ 3, 2, 1 }, 3), 2)
	t.eq(IR.LocksOut({ 3, 2, 1 }, 5.9), 2)
	t.eq(IR.LocksOut({ 3, 2, 1 }, 6), 3)
	t.eq(IR.LocksOut({ 3, 2, 1 }, 60), 3, "não passa das travas que existem")

	-- cada combinação de travas e decodificadores: nunca volta enquanto trabalha, e a última solta antes de a porta abrir (LocksLead)
	local D = t.require("ReplicatedStorage/Shared/Config")
	t.check(C.LocksLead > 0 and C.LocksLead < 1, "a trava solta um pouco antes, nunca um ponto inteiro")
	for _, points in { { 1 }, { 2 }, { 3 }, { 1, 1 }, { 3, 1 }, { 3, 2, 1 }, { 3, 3, 3, 3 }, { 2, 2, 1, 1 } } do
		local security = 0
		for _, p in points do
			security += p
		end
		for id, dec in D.Decoders do
			local g, now, before, lastOut = IR.new(), 0, 0, nil
			for _ = 1, 4000 do
				if next(g.Working) == nil then
					IR.Start(g, id, dec.Points, now)
				end
				now += 0.05
				local event = IR.Tick(g, security, now)
				local progress = IR.Progress(g, now)
				local outNow = if g.Open then #points elseif progress <= 0 then 0 else IR.LocksOut(points, progress + C.LocksLead)
				t.check(outNow >= before and outNow <= #points, id .. ": as travas só vão soltando")
				if outNow == #points and not lastOut then
					lastOut = now
				end
				before = outNow
				if event == "opened" then
					break
				end
			end
			t.check(g.Open, id .. ": abriu")
			t.check(lastOut and now - lastOut > 0.8 * C.LocksLead * C.SecondsPerPoint and now - lastOut < C.SecondsPerPoint * (dec.Points + C.LocksLead),
				id .. ": a última trava solta um instante antes da porta (" .. tostring(lastOut) .. " e " .. now .. ")")
		end
	end
end
