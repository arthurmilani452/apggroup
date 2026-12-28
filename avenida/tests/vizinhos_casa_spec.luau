--[[
	A casa de quem está fora do jogo chegando e indo embora, na tela de quem está na praça (StarterPlayerScripts/BaseUp de verdade, em tools/preview/telas): ela cai do
	céu e some numa nuvem, nunca aparece nem some a seco, e a base de quem joga nunca espera. O servidor (Plots.Settle, Unsettle e Rebuild) é imitado na ordem em que
	ele mexe no terreno. O desenho em si é conferido por foto e no servidor do Roblox.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local BIA, LEO, ANA = 11, 12, 1 -- duas vizinhas fora do jogo e a pessoa desta tela
	local UP = 260 -- o salão fica lá no alto (HomeLayout.Up)

	-- opt: Low = gráficos leves; Still = menos movimento; Standing = já há uma casa de vizinho no terreno quando a tela liga
	local function new(opt: any?): any
		local o = opt or {}
		local w = Telas(t.readFile, { lang = "pt" })
		w.puffs, w.thuds = {}, {}
		local effects = w.make("Folder", w.workspace)
		effects.Name = "Effects"
		w.effects = effects
		w.fakes.Cutscenes = { Calm = function() return true end, Busy = function() return false end }
		w.fakes.HomeInside = { Shown = function() return false end }
		w.fakes.HomeScene = { Busy = function() return false end }
		w.fakes.Juice = { Shake = function() end }
		w.fakes.MintFX = { Skin = function() return nil end, Hold = function() end, Free = function() end }
		w.fakes.SceneKit = {
			Low = function() return o.Low == true end, Still = function() return o.Still == true end, Calm = function() return true end,
			Flash = function() end, Ring = function() end, Notes = function() end,
		}
		w.fakes.FX = {
			Folder = function() return effects end, Template = function() return false end,
			Puff = function(at) table.insert(w.puffs, { At = at.Position, T = w.now }) end,
			Sound = function(name) table.insert(w.thuds, { Name = name, T = w.now }) end,
		}
		w.services.Debris = { AddItem = function() end }
		w.services.Workspace.BulkMoveTo = function(_, parts, frames)
			for i, part in parts do
				part.CFrame = frames[i]
			end
		end
		w.services.Workspace.CurrentCamera.CFrame = CFrame.new(o.Eye or Vector3.new(0, 12, 90))
		local plots = w.make("Folder", w.workspace)
		plots.Name = "Plots"
		w.plot = w.make("Model", plots)
		w.plot.Name = "Plot3"
		w.plot:SetAttribute("Index", 3)
		local anchors = w.make("Part", w.plot)
		anchors.Name, anchors.CFrame, anchors.Size = "Anchors", CFrame.new(0, 0, 0), Vector3.one

		local function part(name: string, parent: any, x: number, y: number, z: number)
			local p = w.make("Part", parent)
			p.Name, p.CFrame, p.Size, p.Transparency, p.LocalTransparencyModifier = name, CFrame.new(x, y, z), Vector3.new(4, 4, 4), 0, 0
			return p
		end
		-- a casa: as paredes, o portão, a esteira, e a máquina de dinheiro lá no salão. whole = false: as peças chegam depois da pasta
		local function house(whole: boolean?): (any, () -> ())
			local built = w.make("Folder")
			built.Name = "Built"
			local function fill()
				for name, at in { House = { 0, 2, 0 }, Gate = { 0, 2, 34 }, Treadmill = { 17, 2, 55 }, Mint = { 18, UP, -5 } } do
					local m = w.make("Model", built)
					m.Name = name
					local p = part(name .. "Wall", m, at[1], at[2], at[3])
					if whole == false then
						built.DescendantAdded:Fire(m)
						built.DescendantAdded:Fire(p)
						m.DescendantAdded:Fire(p)
					end
				end
			end
			if whole ~= false then
				fill()
			end
			return built, fill
		end
		local function born(built: any)
			built.Parent = w.plot
			w.plot.ChildAdded:Fire(built)
		end
		local function dies()
			local built = w.plot:FindFirstChild("Built")
			built.Parent = nil
			w.plot.ChildRemoved:Fire(built)
		end
		-- Plots.Settle: a casa, o Away e por fim o dono
		function w.settle(id: number, whole: boolean?)
			local built, fill = house(whole)
			born(built)
			if whole == false then
				w.step(1 / 30) -- a pasta chegou num quadro, e as peças no outro
				w.peek = w.shown()
				fill()
				w.peek = math.max(w.peek, w.shown())
				w.step(1 / 30)
				w.peek = math.max(w.peek, w.shown())
			end
			w.plot:SetAttribute("Away", true)
			w.plot:SetAttribute("Owner", id)
		end
		-- Plots.Unsettle: os atributos e a casa
		function w.unsettle()
			w.plot:SetAttribute("Owner", nil)
			w.plot:SetAttribute("Away", nil)
			dies()
		end
		-- Plots.Settle outra vez, com um modelo que chegou depois: o dono é o mesmo
		function w.again()
			dies()
			born((house()))
		end
		-- Plots.Rebuild: a base de quem joga (nova, ou refeita numa compra)
		function w.rebuild(id: number)
			if w.plot:FindFirstChild("Built") then
				dies()
			end
			born((house()))
			w.plot:SetAttribute("Owner", id)
		end
		-- Plots.Release: ela saiu do jogo
		function w.release()
			w.plot:SetAttribute("Owner", nil)
			dies()
		end
		-- quantas peças da casa de verdade esta tela mostra
		function w.shown(): number
			local n = 0
			local built = w.plot:FindFirstChild("Built")
			for _, d in if built then built:GetDescendants() else {} do
				n += if d:IsA("BasePart") and d.LocalTransparencyModifier < 1 then 1 else 0
			end
			return n
		end
		-- as cópias que se mexem agora
		function w.rig(): any
			return effects:FindFirstChild("BaseUpRig")
		end
		-- a altura da parede da cópia, contada do lugar dela (nil: não há cópia)
		function w.high(): number?
			local wall = w.rig() and w.rig():FindFirstChild("HouseWall")
			return if wall then wall.CFrame.Y - 2 else nil
		end
		-- anda quadro a quadro: o que se viu
		function w.film(seconds: number): any
			local seen = { copy = 0, both = 0, none = 0, top = -math.huge, first = nil }
			local t0 = w.now
			while w.now - t0 < seconds do
				w.step(1 / 60)
				local rig, real = w.rig(), w.shown()
				local up = w.high()
				seen.copy += if rig then 1 else 0
				seen.both += if rig and real > 0 then 1 else 0
				seen.none += if not rig and real == 0 then 1 else 0
				seen.top = math.max(seen.top, if up and up > -400 then up else -math.huge)
				seen.first = seen.first or (if real > 0 then w.now - t0 else nil)
			end
			return seen
		end
		function w.heard(name: string): number
			local n = 0
			for _, one in w.thuds do
				n += if one.Name == name then 1 else 0
			end
			return n
		end
		if o.Standing then
			w.settle(BIA)
		end
		w.shared("Config").Neighbors.On = o.Off ~= true -- desligadas no jogo (dono, 28/12: "Tirar essas casas"): aqui ligam, para a chegada continuar inteira se um dia voltarem
		w.BaseUp = w.client("BaseUp")
		w.BaseUp.Start()
		w.run(0.2)
		return w
	end

	-- o Roblox entrega os sinais um a um, no meio da mudança, ou todos juntos no fim dela (Workspace.SignalBehavior): o roteiro é o mesmo nos dois
	local w: any = nil
	for _, late in { false, true } do
		w = new()
		function w.act(change: (...any) -> (), ...: any)
			if late then
				w.hold()
			end
			change(...)
			if late then
				w.flush()
			end
		end
		t.eq(#w.warns, 0, tostring(w.warns[1]))

		------------------------------------------------ ela chega: a casa de verdade só aparece depois que a cópia caiu do céu e assentou
		w.act(w.settle, BIA)
		t.eq(w.shown(), 0, "no quadro em que ela chega, nada aparece a seco")
		local seen = w.film(2.5)
		t.check(seen.copy > 30 and seen.top > 40, `cai do alto (a cópia em {seen.copy} quadros, de {seen.top} studs)`)
		t.eq(seen.both, 0, "nunca as duas ao mesmo tempo")
		t.eq(w.rig(), nil, "a cópia sai no fim")
		t.eq(w.shown(), 4, "e fica a de verdade, inteira")
		t.check(seen.first < 2, `em menos de 2 s ({seen.first})`)
		t.eq(w.heard("Boing"), 1, "um baque só")
		for _, puff in w.puffs do
			t.check(puff.At.Y < 40, `a poeira é na casa, e não no salão lá no alto ({puff.At.Y})`)
		end

		------------------------------------------------ ela vai embora: treme e some numa nuvem, e o terreno fica livre para a próxima
		table.clear(w.puffs)
		w.act(w.unsettle)
		seen = w.film(1.6)
		t.check(seen.copy > 15 and seen.copy < 60, `treme um pouco e some ({seen.copy} quadros)`)
		t.check(#w.puffs >= 10, `na nuvem ({#w.puffs})`)
		for _, puff in w.puffs do
			t.check(puff.At.Y < 40, `a nuvem é na casa ({puff.At.Y})`)
		end
		t.eq(w.rig(), nil, "e nada sobra no terreno")
		w.act(w.settle, LEO)
		t.eq(w.shown(), 0)
		t.check(w.film(2.5).top > 40, "a próxima cai do céu do mesmo jeito")
		t.eq(w.shown(), 4)

		------------------------------------------------ a vaga foi cedida: a casa do vizinho some na nuvem, e a de quem chegou aparece dentro dela
		table.clear(w.puffs)
		w.act(function()
			w.unsettle()
			w.rebuild(ANA)
		end)
		t.eq(w.shown(), 0, "a base nova espera a nuvem")
		seen = w.film(1.5)
		t.check(seen.copy > 15 and seen.both == 0, "a antiga treme sozinha na tela")
		t.eq(seen.none, 0, "e em nenhum quadro o terreno fica vazio")
		t.check(seen.first < 0.75, `e a de quem chegou já está lá ({seen.first} s)`)
		t.check(#w.puffs >= 10, "trocaram dentro da nuvem")
		t.eq(w.shown(), 4)

		------------------------------------------------ a base de quem joga nunca espera: nem numa compra, nem ao chegar numa vaga
		w.act(w.rebuild, ANA)
		t.eq(w.shown(), 4, "a compra refaz a base: aparece na hora")
		t.eq(w.film(1).copy, 0, "sem efeito nenhum daqui")
		w.act(w.release)
		w.run(0.2)
		w.act(w.rebuild, ANA)
		t.eq(w.shown(), 4, "numa vaga também")
		t.eq(w.film(1).copy, 0)
		w.act(w.release)
		w.run(0.2)
		w.act(w.settle, BIA)
		t.check(w.film(2.5).top > 40, "e quando ela sai, a vaga volta a esperar um vizinho")

		------------------------------------------------ um vizinho dá o lugar a outro no mesmo quadro: um some na nuvem e o outro cai
		w.act(function()
			w.unsettle()
			w.settle(LEO)
		end)
		seen = w.film(2.5)
		t.check(seen.top > 40 and seen.both == 0, "a de quem invadiu cai do céu no lugar da outra")
		t.eq(w.shown(), 4)
		t.eq(w.rig(), nil)

		------------------------------------------------ a mesma casa refeita (um modelo que chegou depois): troca sem cena nenhuma
		table.clear(w.thuds)
		w.act(w.again)
		t.eq(w.shown(), 4, "a mesma casa não some")
		t.eq(w.film(1.5).copy, 0, "nem cai de novo")
		t.eq(#w.thuds, 0)
		w.act(w.unsettle)
		t.check(w.film(1.5).copy > 15, "e a saída dela continua armada")
		t.eq(#w.warns, 0, tostring(w.warns[1]))
	end

	------------------------------------------------ a casa pode chegar aos pedaços pela rede: nada dela aparece antes da hora
	w = new()
	w.settle(BIA, false)
	t.eq(w.peek, 0, "as peças que chegam depois também esperam")
	t.check(w.film(2.5).top > 40)
	t.eq(w.shown(), 4)
	t.eq(#w.warns, 0, tostring(w.warns[1]))

	------------------------------------------------ o cachorro e as luzes da esteira, que outras telas desenham, chegam com a casa
	w = new()
	w.settle(BIA)
	for _, one in { { "Cao3", 18, 22 }, { "TreadmillView", 17, 55 }, { "TreadmillView", 17, 155 } } do
		local view = w.make("Model", w.effects)
		view.Name = one[1]
		local p = w.make("Part", view)
		p.CFrame, p.Size, p.LocalTransparencyModifier = CFrame.new(one[2] :: number, 1, one[3] :: number), Vector3.one, 0
	end
	w.film(0.3)
	local function view(i: number): number
		local list = {}
		for _, one in w.effects:GetChildren() do
			if one.Name ~= "BaseUpRig" then
				table.insert(list, one)
			end
		end
		return list[i]:FindFirstChildWhichIsA("BasePart").LocalTransparencyModifier
	end
	t.eq(view(1), 1, "o cachorro não fica sozinho no terreno vazio")
	t.eq(view(2), 1, "nem as luzes da esteira")
	t.eq(view(3), 0, "as de outro terreno não têm nada com isso")
	w.film(2.5)
	t.check(view(1) == 0 and view(2) == 0, "a casa assentou: aparecem com ela")

	------------------------------------------------ o miúdo das peças, que o BaseNear apaga de longe, continua apagado depois que a casa assenta
	for _, z in { 260, 90 } do
		w = new({ Eye = Vector3.new(0, 12, z) })
		local Near = w.client("BaseNear")
		w.settle(BIA)
		local skin = w.make("Model", w.plot:FindFirstChild("Built"):FindFirstChild("Treadmill"))
		skin.Name, skin.WorldPivot = "Esteira3", CFrame.new(17, 2, 55)
		skin:SetAttribute("Stage", 3)
		local bolt = w.make("Part", skin)
		bolt.Name, bolt.CFrame, bolt.Size, bolt.LocalTransparencyModifier = "PertoParafuso", CFrame.new(17, 2, 55), Vector3.one, 0
		w.plot:FindFirstChild("Built").DescendantAdded:Fire(bolt)
		for _ = 1, 12 do -- o laço dele, com a casa ainda caindo e depois
			Near.Scan()
			w.film(0.2)
		end
		t.eq(w.rig(), nil)
		t.eq(bolt.LocalTransparencyModifier, if z > 200 then 1 else 0, `a {z} studs`)
	end

	------------------------------------------------ quem entra com a casa já de pé não a vê cair, mas a vê ir embora
	w = new({ Standing = true })
	t.eq(w.shown(), 4, "já estava lá")
	t.eq(w.film(1).copy, 0)
	w.unsettle()
	t.check(w.film(1.5).copy > 15, "sai na nuvem")

	------------------------------------------------ nada fica escondido para sempre: chegou uma base e ninguém disse de quem é
	w = new()
	local built = w.make("Folder")
	built.Name = "Built"
	local wall = w.make("Part", built)
	wall.CFrame, wall.Size, wall.LocalTransparencyModifier = CFrame.new(0, 2, 0), Vector3.one, 0
	built.Parent = w.plot
	w.plot.ChildAdded:Fire(built)
	w.film(3)
	t.eq(w.shown(), 1, "em pouco tempo ela aparece")

	------------------------------------------------ gráficos leves: sem a cópia, só a nuvem; menos movimento e de muito longe: só aparece
	w = new({ Low = true })
	w.settle(BIA)
	t.eq(w.shown(), 4, "gráficos leves: a casa já está lá")
	t.check(#w.puffs >= 10 and w.rig() == nil, "dentro da nuvem, sem cópia nenhuma")
	w.run(1)
	table.clear(w.puffs)
	w.unsettle()
	t.check(#w.puffs >= 10 and w.rig() == nil, "e sai do mesmo jeito")
	for _, opt in { { Still = true }, { Still = true, Low = true }, { Eye = Vector3.new(0, 12, 600) }, { Eye = Vector3.new(0, 12, 600), Low = true } } do
		w = new(opt)
		w.settle(BIA)
		t.eq(w.shown(), 4, "só aparece")
		w.run(2)
		w.unsettle()
		t.eq(w.film(1).copy, 0, "e só some")
		t.eq(#w.puffs, 0, "sem nuvem")
	end
	-- a casa chegou com a pessoa longe, e vai embora com ela perto
	w = new({ Eye = Vector3.new(0, 12, 600) })
	w.settle(BIA)
	w.run(2)
	w.services.Workspace.CurrentCamera.CFrame = CFrame.new(0, 12, 90)
	w.unsettle()
	t.check(w.film(1.5).copy > 15, "a saída olha onde ela está agora")
	t.eq(#w.warns, 0, tostring(w.warns[1]))

	-- desligadas, como no jogo de hoje: a tela nem olha para os terrenos
	local off = new({ Off = true })
	off.settle(BIA)
	local quiet = off.film(1)
	t.check(quiet.copy == 0 and #off.puffs == 0 and #off.thuds == 0, "desligada: nenhuma cena")
end
