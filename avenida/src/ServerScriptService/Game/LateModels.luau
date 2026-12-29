--[[
	LateModels (servidor): os modelos do Blender que chegam depois de uma base já estar de pé (o LoadAsset é lento, e são uns mil de uma vez na partida).
	Uma base do nível 30 espera perto de vinte. Refazer a base a cada um deles seria um engasgo atrás do outro, e cada refeita solta o botão de quem estava
	segurando alguma coisa nela: aqui os que chegam juntos valem uma refeita só.
	  LateModels.Make(deps) -> came(nome)    came = chegou um. Espera Quiet s sem chegar mais nenhum que uma base queira, ou Most s desde o primeiro, e
	                                         chama deps.Redo(nomes) uma vez, com todos ({ [nome] = true })
	  deps = { Now, Later(segundos, função), Wanted(nome) = alguma base de pé espera por ele?, Redo(nomes) }
]]

local LateModels = { Quiet = 1, Most = 6, Warn = warn :: (...any) -> () }

export type Deps = { Now: () -> number, Later: (seconds: number, fn: () -> ()) -> (), Wanted: (name: string) -> boolean, Redo: (names: { [string]: boolean }) -> () }

function LateModels.Make(deps: Deps): (name: string) -> ()
	local names: { [string]: boolean } = {}
	local first: number? = nil -- quando chegou o primeiro desta leva (nil = nenhuma leva aberta)
	local last = 0

	local function check()
		local left = math.min(last + LateModels.Quiet, (first :: number) + LateModels.Most) - deps.Now()
		if left > 0.01 then
			deps.Later(left, check)
			return
		end
		local now = names
		names, first = {}, nil -- antes de refazer: o que chegar no meio já é da próxima leva
		local ok, err = pcall(deps.Redo, now)
		if not ok then
			LateModels.Warn("[LateModels] refazer as bases falhou:", err)
		end
	end

	return function(name: string)
		if not deps.Wanted(name) then
			return
		end
		names[name] = true
		last = deps.Now()
		if not first then
			first = last
			deps.Later(LateModels.Quiet, check)
		end
	end
end

return LateModels
