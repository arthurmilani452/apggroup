--[[
	Confere o TEXTO do Config.luau: nenhuma tabela de topo pode ser definida duas vezes
	(`Config.X = ...` em duas linhas: a segunda apaga a primeira sem aviso — foi assim que o
	Config.Alarm.Duration sumiu e o alarme das lojas quebrou).
]]
return function(t)
	local source = t.readFile("avenida/src/ReplicatedStorage/Shared/Config.luau")
	local seen: { [string]: number } = {}
	local lineNo = 0
	for line in string.gmatch(source .. "\n", "([^\n]*)\n") do
		lineNo += 1
		local name = string.match(line, "^Config%.([%w_]+)%s*=[^=]")
		if name then
			t.check(seen[name] == nil, ("Config.%s definido duas vezes (linhas %s e %d)"):format(name, tostring(seen[name]), lineNo))
			seen[name] = seen[name] or lineNo
		end
	end
	t.check(seen.Alarm ~= nil, "achou Config.Alarm no texto")
end
