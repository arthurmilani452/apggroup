-- Todo código do jogo compila, também sem as otimizações: o Luau aceita no máximo 200 variáveis locais por trecho, e o ClientMain já passa de 190. Passar
-- do limite não aparece no selene nem nas outras regras: o jogo abriria sem tela nenhuma.
local fs = require("@lune/fs")
local luau = require("@lune/luau")

return function(t)
	local count = 0
	local function walk(folder: string)
		for _, name in fs.readDir(folder) do
			local path = folder .. "/" .. name
			if fs.isDir(path) then
				walk(path)
			elseif string.sub(name, -5) == ".luau" then
				count += 1
				local source = fs.readFile(path)
				for level = 0, 2 do
					local ok, why = pcall(function()
						return luau.load(luau.compile(source, { optimizationLevel = level, debugLevel = 1 }), { debugName = name })
					end)
					t.check(ok, `{path} (otimização {level}): {string.sub(tostring(why), 1, 160)}`)
				end
			end
		end
	end
	walk("avenida/src")
	t.check(count > 150, `só {count} arquivos?`)
end
