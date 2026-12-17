--[[
	ZiplineRules (ModuleScript em ReplicatedStorage > Shared): as contas da tirolesa (Task 28), puras (sem serviços do
	Roblox): o servidor (Game/Zipline) e os testes (zipline_spec.luau, no Lune) usam as mesmas.
	Posições são tabelas com .X/.Y/.Z (um Vector3 também serve).

	ZiplineRules.Ease(u, a) -> fração do cabo andada na fração u (0 a 1) do tempo de deslizar: a parte (1 - a) em
	  velocidade igual e a parte a na curva suave u²(3 - 2u); sai e chega devagar sem parar, e nunca passa de 1 + a/2 vezes
	  a velocidade média.
	ZiplineRules.RootAt(line, elapsed, stand) -> x, y, z: onde fica a raiz de quem desce `elapsed` s depois de começar.
	  line = { Start, Stop, Landing, Hang, Time, Drop, Ease }: a roldana vai de Start a Stop em Time - Drop s (a raiz Hang
	  abaixo dela) e depois quem desce cai em linha reta em Drop s (cada vez mais rápido) até ficar de pé em Landing (o pé
	  na areia; stand = da raiz ao pé).
	ZiplineRules.Refuse(state, cooldown) -> nil (pode descer) ou o motivo, o primeiro que falhar nesta ordem:
	  "character" (sem personagem vivo), "riding" (já descendo), "cooldown" (desceu há menos de `cooldown` s: Since),
	  "knocked" (tonto), "carrying" (com malote: não vira fuga) e "far" (longe do prompt: Distance > Reach).
]]

local ZiplineRules = {}

function ZiplineRules.Ease(u: number, a: number): number
	if u <= 0 then
		return 0
	elseif u >= 1 then
		return 1
	end
	return (1 - a) * u + a * u * u * (3 - 2 * u)
end

function ZiplineRules.RootAt(line: any, elapsed: number, stand: number): (number, number, number)
	local slide = line.Time - line.Drop
	local a, b, land = line.Start, line.Stop, line.Landing
	if elapsed < slide then
		local s = ZiplineRules.Ease(elapsed / slide, line.Ease)
		return a.X + (b.X - a.X) * s, a.Y + (b.Y - a.Y) * s - line.Hang, a.Z + (b.Z - a.Z) * s
	end
	local u = math.clamp((elapsed - slide) / line.Drop, 0, 1)
	local y0, y1 = b.Y - line.Hang, land.Y + stand
	return land.X, y0 + (y1 - y0) * u * u, land.Z
end

export type State = {
	Alive: boolean,
	Riding: boolean,
	Since: number,
	Knocked: boolean,
	Carrying: boolean,
	Distance: number,
	Reach: number,
}

function ZiplineRules.Refuse(state: State, cooldown: number): string?
	if not state.Alive then
		return "character"
	elseif state.Riding then
		return "riding"
	elseif state.Since < cooldown then
		return "cooldown"
	elseif state.Knocked then
		return "knocked"
	elseif state.Carrying then
		return "carrying"
	elseif state.Distance > state.Reach then
		return "far"
	end
	return nil
end

return ZiplineRules
