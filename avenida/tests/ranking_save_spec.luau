-- O save antigo (sem o Week do ranking) ganha o padrão: roda o defaultData e o fill de verdade do Data.luau (o módulo inteiro usa
-- serviços do Roblox, então só estes pedaços do texto dele; precisa do luau.load do Lune, por isso não vai para o servidor do Roblox)
local luau = require("@lune/luau")

return function(t)
	local text = t.readFile("avenida/src/ServerScriptService/Game/Data.luau")
	local function piece(name)
		local code = string.match(text, "\n(local function " .. name .. "%(.-\nend\n)")
		t.check(code ~= nil, "achou o " .. name)
		return code or ""
	end
	local load = luau.load(piece("defaultData") .. piece("fill") .. "return function(data) fill(data, defaultData()) return data end")
	local reconcile = load()
	local old = reconcile({ Wallet = 700, Vault = 12.5, House = 2 }) -- um save de antes do ranking
	t.eq(type(old.Week), "table", "Week existe")
	t.eq(old.Week.Key, "", "chave vazia")
	t.eq(old.Week.Earned, 0, "nada ganho")
	t.eq(old.Wallet, 700, "a carteira não muda")
	t.eq(old.Vault, 12.5, "o cofre não muda")
	local new = reconcile({ Week = { Key = "2026-52", Earned = 900 } })
	t.eq(new.Week.Key .. ":" .. new.Week.Earned, "2026-52:900", "o ganho salvo não muda")
	t.check(reconcile({}).Week ~= reconcile({}).Week, "cada jogador tem a sua tabela")
end
