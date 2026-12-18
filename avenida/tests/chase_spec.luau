--[[
	chase_spec: a conta do Chased com um dono só (Game/Chase; parte C, Task 2; decisão C-4 do plano
	2026-12-18-avenida-fase3-parteC-policia).
	  - Union: {a} com {b} dá {a, b}; "guards" vazio com "police" ainda com a deixa a na união; tudo vazio dá vazio;
	  - Report / Clear / OnPlayerRemoving com jogadores falsos (tabela com SetAttribute): liga com qualquer fonte, desliga
	    só quando nenhuma persegue, e Report não guarda a tabela da fonte (ela pode limpar a dela).
]]
return function(t)
	local Chase = t.require("ServerScriptService/Game/Chase")

	local function count(set: { [any]: boolean }): number
		local n = 0
		for _ in set do
			n += 1
		end
		return n
	end
	local function fake(name: string)
		local p = { Name = name, attrs = {} }
		function p:SetAttribute(k, v)
			self.attrs[k] = v
		end
		function p:GetAttribute(k)
			return self.attrs[k]
		end
		return p
	end

	local a, b = fake("a"), fake("b")

	-- Union
	local u = Chase.Union({ { [a] = true }, { [b] = true } })
	t.check(u[a] == true and u[b] == true and count(u) == 2, "a união de {a} com {b} é {a, b}")
	u = Chase.Union({ {}, { [a] = true } })
	t.check(u[a] == true and count(u) == 1, "guards vazio e police com a: a continua na união")
	t.eq(count(Chase.Union({ {}, {} })), 0, "tudo vazio dá união vazia")
	t.eq(count(Chase.Union({})), 0, "nenhuma fonte dá união vazia")
	t.eq(count(Chase.Union({ { [a] = false } })), 0, "false não entra na união")

	-- Report / Clear com o atributo
	local set = { [a] = true }
	Chase.Report("guards", set)
	t.eq(a:GetAttribute("Chased"), true, "um segurança persegue a: Chased ligado")
	t.eq(b:GetAttribute("Chased"), nil, "b ninguém persegue: intocado")
	set[a] = nil -- a fonte limpa a tabela dela depois do Report
	Chase.Report("police", { [a] = true, [b] = true })
	t.eq(a:GetAttribute("Chased"), true, "a, com guards (já copiado) e police: ligado")
	Chase.Report("guards", {})
	t.eq(a:GetAttribute("Chased"), true, "guards para, police ainda persegue a: continua ligado")
	t.eq(b:GetAttribute("Chased"), true, "b só da police: ligado")
	Chase.Report("police", { [b] = true })
	t.eq(a:GetAttribute("Chased"), false, "nenhuma fonte persegue a: desligou")
	t.eq(b:GetAttribute("Chased"), true, "b segue ligado")
	Chase.OnPlayerRemoving(b)
	Chase.Report("police", {})
	t.eq(a:GetAttribute("Chased"), false, "tudo vazio: a segue desligado")
	Chase.Report("guards", { [a] = true })
	Chase.Clear("guards")
	t.eq(a:GetAttribute("Chased"), false, "Clear da única fonte desliga")
end
