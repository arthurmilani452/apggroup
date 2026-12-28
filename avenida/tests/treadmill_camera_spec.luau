--[[
	A câmera dos mini-jogos da esteira (StarterPlayerScripts/TreadmillCamera de verdade, com uma câmera do Roblox de mentira):
	- vai macio para o lugar do jogo e volta para onde a pessoa olhava, com a lente de sempre no fim e o passo de desenho solto;
	- mexeu na câmera no meio: ela é da pessoa, sem tranco;
	- a corrida da avenida leva a pessoa no meio de um jogo: a câmera da esteira solta na hora, e depois da cena da largada ninguém mexe no que a cena
	  deixou (nem com "menos movimento", nem se a pessoa sumir sem aviso, nem se já havia uma cena na hora).
]]
local roblox = require("@lune/roblox")
local CFrame, Vector3, Enum = roblox.CFrame, roblox.Vector3, roblox.Enum

return function(t)
	t.env.CFrame, t.env.Vector3, t.env.Enum = CFrame, Vector3, Enum
	local Rides = t.require("StarterPlayer/StarterPlayerScripts/TreadmillCamera")
	local FPS, LENS = 60, 70
	local HOME = CFrame.new(400, 0.7, -60) -- a esteira: quem corre olha para o -X
	local LINE = Vector3.new(1223, 5, 0) -- a largada da corrida, longe dela

	-- a câmera do Roblox: a cada quadro ela lê para onde a câmera olha, soma o que a pessoa girou, e fica a 12,5 studs da cabeça dela
	local function world(): any
		local w = { head = (HOME * CFrame.new(0.4, 5.3, 0)).Position, turn = 0, bound = nil, binds = 0 }
		w.camera = { CameraType = Enum.CameraType.Custom, FieldOfView = LENS, Focus = CFrame.new(w.head) }
		w.camera.CFrame = CFrame.lookAt(w.head + Vector3.new(11.5, 4.5, 2), w.head)
		w.ride = Rides.Make({
			Camera = function()
				return w.camera
			end,
			Bind = function(step)
				w.bound = step
				w.binds += 1
			end,
			Unbind = function()
				w.bound = nil
			end,
		})
		function w.frame()
			local c = w.camera
			if c.CameraType == Enum.CameraType.Custom then
				local look = (CFrame.Angles(0, w.turn, 0) * (c.CFrame - c.CFrame.Position)).LookVector
				w.turn = 0
				c.CFrame, c.Focus = CFrame.lookAt(w.head - look * 12.5, w.head), CFrame.new(w.head)
			end
			w.left = c.CFrame -- como o Roblox (ou a cena) deixou
			if w.bound then
				w.bound(1 / FPS)
			end
		end
		function w.run(seconds: number, each: (() -> ())?)
			for _ = 1, math.floor(seconds * FPS + 0.5) do
				w.frame()
				if each then
					each()
				end
			end
		end
		return w
	end
	local function seat(rate: number, side: number): any
		return { Frame = HOME, Yaw = math.rad(40 * side), Lift = math.rad(48), Far = 14.5, Lens = 56, At = (HOME * CFrame.new(1, 4.8, 0)).Position, Rate = rate }
	end
	local function angle(a: Vector3, b: Vector3): number
		return math.deg(2 * math.asin(math.min(1, (a - b).Magnitude / 2)))
	end

	---------------------------------------------------------------- vai e volta
	for _, side in { 1, -1 } do
		local w = world()
		local before = w.camera.CFrame
		w.frame()
		local want = seat(1, side)
		w.ride.Take(want)
		t.eq(w.binds, 1, "pega o passo de desenho uma vez")
		local last, worst = w.camera.CFrame, 0
		local function smooth()
			worst = math.max(worst, angle(last.LookVector, w.camera.CFrame.LookVector))
			last = w.camera.CFrame
		end
		w.run(1.2, smooth)
		local back = HOME:VectorToWorldSpace(Vector3.new(math.cos(want.Lift) * math.cos(want.Yaw), math.sin(want.Lift), math.cos(want.Lift) * math.sin(want.Yaw)))
		t.check((w.camera.CFrame.Position - (want.At + back * want.Far)).Magnitude < 0.02 and math.abs(w.camera.FieldOfView - 56) < 1e-6, "chega no lugar do jogo")
		local rest = w.camera.CFrame
		w.run(0.2, function()
			t.check((w.camera.CFrame.Position - rest.Position).Magnitude < 0.01, "e fica parada ali")
		end)
		w.ride.Rise(6)
		w.frame()
		t.check(math.abs(w.camera.CFrame.Position.Y - (want.At + back * want.Far).Y - 6) < 0.02, "sobe com a pilha")
		w.ride.Rise(0)
		w.frame()
		last = w.camera.CFrame
		w.ride.Take(seat(1, side)) -- um jogo atrás do outro: não pega de novo, nem esquece para onde a pessoa olhava
		t.eq(w.binds, 1, "um jogo atrás do outro")
		w.run(0.3, smooth)
		w.ride.Back()
		w.run(1.2, smooth)
		t.check(worst < 3, "sem tranco na ida nem na volta: " .. worst .. " graus num quadro")
		t.check(angle(w.camera.CFrame.LookVector, before.LookVector) < 0.5 and w.camera.FieldOfView == LENS, "volta para onde a pessoa olhava, com a lente de sempre")
		t.check(w.bound == nil and not w.ride.On(), "e solta o passo de desenho")
	end

	---------------------------------------------------------------- a pessoa mexeu na câmera
	do
		local w = world()
		w.frame()
		w.ride.Take(seat(1, 1))
		w.run(1.2)
		local was = w.camera.CFrame
		w.turn = math.rad(2)
		w.ride.Let(1 / 0.3)
		local last, worst = was, 0
		w.run(0.5, function()
			worst = math.max(worst, angle(last.LookVector, w.camera.CFrame.LookVector))
			last = w.camera.CFrame
		end)
		t.check(worst < 4 and w.bound == nil and w.camera.FieldOfView == LENS, "mexeu na câmera: ela é da pessoa, sem tranco (" .. worst .. ")")
	end

	---------------------------------------------------------------- a corrida começa no meio do jogo
	-- told = a tela avisou (o atributo Racing); still = "menos movimento" (a câmera corta em vez de virar, e a corrida não tem cena); busy = já havia uma cena
	local function race(label: string, told: boolean, still: boolean, busy: boolean)
		local w = world()
		w.frame()
		w.ride.Take(seat(if still then 1e3 else 1, 1))
		w.run(1.2)
		w.run(0.2, function()
			t.check(w.camera.FieldOfView == 56, label .. ": o jogo estava com a câmera, parada")
		end)
		if busy then
			w.camera.CameraType = Enum.CameraType.Scriptable
			w.run(0.2)
		end
		w.head = LINE -- o servidor leva o corpo e liga o Racing
		if told then
			w.ride.Drop()
			if not busy then
				t.check(w.camera.FieldOfView == LENS and w.bound == nil and not w.ride.On(), label .. ": solta na hora, com a lente de sempre")
			end
		end
		w.frame()
		local scene = CFrame.lookAt(LINE + Vector3.new(11.5, 4.5, 0), LINE) -- a cena (ou o rosto virado para a pista) deixa a câmera olhando para o -X
		if not still then
			w.camera.CameraType = Enum.CameraType.Scriptable
		end
		w.camera.CFrame = scene
		local moved, wide = 0, 0
		local function watch()
			moved = math.max(moved, (w.camera.CFrame.Position - w.left.Position).Magnitude, angle(w.camera.CFrame.LookVector, w.left.LookVector))
			wide = math.max(wide, math.abs(w.camera.FieldOfView - LENS))
		end
		w.run(0.9, if told and not busy then watch else nil)
		w.ride.Back() -- o servidor fecha o jogo: o atributo Game some
		w.run(2.7, if told and not busy then watch else nil)
		w.camera.CameraType = Enum.CameraType.Custom
		w.run(2, watch)
		t.check(moved < 1e-3, label .. ": ninguém mexe no que a cena deixou (" .. moved .. ")")
		t.check(wide < 1e-6 and w.camera.FieldOfView == LENS, label .. ": a lente é a de sempre (" .. w.camera.FieldOfView .. ")")
		t.check(angle(w.camera.CFrame.LookVector, Vector3.new(-1, 0, 0)) < 25, label .. ": olhando para a pista")
		t.check(w.bound == nil and not w.ride.On(), label .. ": solta o passo de desenho")
	end
	for _, still in { false, true } do
		local how = if still then " (menos movimento)" else ""
		race("a corrida leva" .. how, true, still, false)
		race("some sem aviso" .. how, false, still, false)
	end
	race("a corrida no meio de outra cena", true, false, true)

	---------------------------------------------------------------- e quem avisa é a tela dos jogos
	local games = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/TreadmillGames.luau")
	t.check(string.find(games, 'GetAttributeChangedSignal%("Racing"%):Connect%(function%(%)%s+if player:GetAttribute%("Racing"%) == true then%s+ride%.Drop%(%)') ~= nil, "o Racing solta a câmera na hora")
end
