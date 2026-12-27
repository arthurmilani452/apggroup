--[[
	O jeito de andar do rolimã, do carrinho a jato e da capivara (Shared/RideMoves e RideMovesB): o pé, a mão e os pulos conferidos no boneco montado
	(veiculo_prova.luau), e o que é só deles. Usa o CFrame do @lune/roblox: não roda dentro do game_check.
]]
local luau = require("@lune/luau")

return function(t)
	local prova = luau.load(t.readFile("avenida/tests/veiculo_prova.luau"), { debugName = "veiculo_prova" })()
	local report, rigOf = prova(t, { "Rolima", "Carrinho", "Capivara" })
	for id, w in report do
		print(string.format("     %s: pé %.3f, mão %.3f, maior passo num quadro %.2f, pé no chão %.3f  (%s)", id, w.foot, w.hand, w.step, w.under, w.where))
	end

	local Vector3 = t.env.Vector3
	local R = t.require("ReplicatedStorage/Shared/RideMoves")
	local X = t.require("ReplicatedStorage/Shared/Config").FX.Rides
	local Shapes = t.require("ReplicatedStorage/Shared/RideShapesB")
	local rig = rigOf(1, 1)
	-- anda um tempo numa velocidade só; look(pose, segundo) vê cada quadro; devolve quantas vezes aconteceu cada coisa
	local function go(r, seconds: number, speed: number, look: ((any, number) -> ())?): { [string]: number }
		local seen = setmetatable({}, { __index = function() return 0 end }) :: any
		for i = 1, math.floor(seconds * 60 + 0.5) do
			R.Step(r, { Speed = speed, Turn = 0, Rise = 0, Ground = true, Height = 0 }, 1 / 60, X)
			for name in r.Events do
				seen[name] += 1
			end
			local pose = R.Solve(rig, r)
			if look then
				look(pose, i / 60)
			end
		end
		return seen
	end
	-- um lugar do desenho, com a peça dele como está agora, visto do chão
	local function place(pose, label: string, at: any): any
		return pose.Moves[label] * (at - Vector3.new(0, rig.Feet, 0)) + Vector3.new(0, rig.Feet, 0)
	end
	local function point(pose, id: string, name: string): any
		local q = Shapes[id].Points[name]
		return place(pose, q.On, Vector3.new(q.At[1], q.At[2], q.At[3]))
	end
	local function palm(pose): any
		return pose.Hands.Right + Vector3.new(0, rig.Feet, 0)
	end

	-- o rolimã: a saída é com os pés no asfalto; com os pés no eixo não tem mais empurrão; quem freia é a mão direita na alavanca
	local r = R.New("Rolima", 0.3)
	t.eq(go(r, 1, 0).Step, 0, "rolimã parado: nenhum empurrão")
	t.check(go(r, 1, 40).Step >= 2, "rolimã: a saída é empurrando com os pés")
	t.eq(go(r, 3, 40).Step, 0, "rolimã: com os pés no eixo, nenhum empurrão")
	local reached = 9
	go(r, 0.7, 0, function(pose)
		reached = math.min(reached, (palm(pose) - point(pose, "Rolima", "Alavanca")).Magnitude)
	end)
	t.check(reached < 0.05, "rolimã: a mão chega na alavanca do freio")

	-- o carrinho: corre empurrando, o extintor dispara uma vez por arrancada, a fumaça some quando para; na reta a pessoa voa atrás dele; a mão nunca larga
	r = R.New("Carrinho", 0.3)
	go(r, 1, 0)
	local seen = go(r, 0.6, 40)
	t.check(seen.Step >= 2 and seen.Jet == 0 and r.own.jet < 0.05, "carrinho: primeiro empurra, na corrida")
	local flew = false
	seen = go(r, 6, 40, function()
		flew = flew or r.own.flag > 0.95
		t.check(r.plan.RightGrip == 1 and r.plan.LeftGrip == 1, "carrinho: a mão largou o punho")
	end)
	t.eq(seen.Jet, 1, "carrinho: o extintor dispara uma vez só por arrancada"); t.check(r.own.jet > 0.95 and flew, "carrinho: vai no jato, e na reta a pessoa voa atrás")
	go(r, 2, 0)
	t.check(r.own.jet < 0.05, "carrinho: parou, a fumaça acaba"); t.eq(go(r, 2, 40).Jet, 1, "carrinho: arrancou de novo, dispara de novo")

	-- a capivara: as quatro patas pisam de verdade, no galope cada uma sai do chão e volta, e nenhuma fura o asfalto
	local PAWS = {}
	for _, j in Shapes.Capivara.Joints do
		if string.sub(j.Label, 1, 4) == "Pata" then
			PAWS[j.Label] = { Heel = Vector3.new(j.At[1], 0, j.At[3] + 0.3), Toe = Vector3.new(j.At[1], 0, j.At[3] - (if string.sub(j.Label, 5, 5) == "F" then 0.6 else 0.75)), Low = 9, High = -9 }
		end
	end
	local function paws(pose): (number, number)
		local low, high = 9, -9
		for label, paw in PAWS do
			local y = math.min(place(pose, label, paw.Heel).Y, place(pose, label, paw.Toe).Y)
			paw.Low, paw.High = math.min(paw.Low, y), math.max(paw.High, y)
			low, high = math.min(low, y), math.max(high, y)
		end
		return low, high
	end
	-- os óculos, vistos da cabeça: 0 = na testa
	local function lens(pose): number
		local look = pose.Moves.Cabeca:ToObjectSpace(pose.Moves.Oculos).LookVector
		return math.deg(math.asin(math.clamp(-look.Y, -1, 1)))
	end
	r = R.New("Capivara", 0.3)
	go(r, 1.5, 0, function(pose, time)
		local low, high = paws(pose)
		t.check(low > -0.05 and high < 0.05, string.format("capivara parada aos %.2f s: as patas no chão (%.3f a %.3f)", time, low, high))
		t.check(math.abs(lens(pose)) < 2, "capivara parada: os óculos na testa")
	end)
	local pats = 9
	go(r, 3, 0, function(pose)
		pats = math.min(pats, (palm(pose) - place(pose, "Cabeca", Vector3.new(0.36, 4.7, -1.42))).Magnitude)
	end)
	t.check(pats < 0.2, "capivara parada um tempo: ganha carinho na cabeça")
	local nose, dip, rear = -9, 9, -9
	go(r, 1, 40, function(pose)
		rear = math.max(rear, pose.Base.LookVector.Y)
	end)
	t.check(rear > 0.4, "capivara: empina na arrancada")
	for _, paw in PAWS do
		paw.Low, paw.High = 9, -9
	end
	seen = go(r, 3, 40, function(pose, time)
		local low = paws(pose)
		t.check(low > -0.08, string.format("capivara aos %.2f s de galope: a pata fura o chão em %.3f", time, -low))
		nose, dip = math.max(nose, pose.Base.LookVector.Y), math.min(dip, pose.Base.LookVector.Y)
		t.check(lens(pose) > 50, "capivara correndo: os óculos nos olhos")
	end)
	for label, paw in PAWS do
		t.check(paw.Low < 0.06 and paw.High > 0.35, string.format("capivara: a %s pisa e sai do chão (%.2f a %.2f)", label, paw.Low, paw.High))
	end
	t.check(nose - dip > 0.18, "capivara: o galope balança o corpo")
	t.check(seen.Step >= 12 and seen.Step <= 18, "capivara: duas batidas por passada, " .. seen.Step .. " em 3 s")
end
