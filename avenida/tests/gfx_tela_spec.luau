--[[
	Os gráficos leves que ligam sozinhos, na tela: o AutoGfx DE VERDADE (com o GfxRules e o Config) num mundo de mentira (tools/preview/telacao: o jogador e os
	sinais). Liga só com o aparelho engasgando de verdade, avisa uma vez, conta ao servidor, e a mão da pessoa manda sempre.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local SHARED = "ReplicatedStorage/Shared/"

return function(t)
	local source = luau.compile(t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/AutoGfx.luau"))
	local G = t.require(SHARED .. "Config").AutoGfx
	local CUSTOM, SCENE = roblox.Enum.CameraType.Custom, roblox.Enum.CameraType.Scriptable

	local function World(saved: string?, mouse: boolean?): any
		local kit = luau.load(t.readFile("avenida/tools/preview/telacao.luau"), { debugName = "telacao" })()
		local Instance, signal = kit.Instance, kit.signal
		local w: any = { warns = {}, toasts = {}, told = {}, beat = signal(), out = signal(), back = signal(), menu = { MenuIsOpen = false }, now = 1000, later = {} }
		local me, body = Instance.new("Player"), Instance.new("Model")
		local root = Instance.new("Part")
		root.Name, root.Parent = "HumanoidRootPart", body
		rawset(me, "Character", body)
		w.me, w.body = me, body
		w.camera = { CameraType = CUSTOM, ViewportSize = { X = 812, Y = 375 } }
		if saved then
			me:SetAttribute("GfxSaved", saved)
		end
		-- o servidor de verdade joga fora o recado que chega antes de 1 / G.Rate segundos do último (Game/RateLimit)
		local remote = { FireServer = function(_, key, level, hand)
			if w.now - (w.heard or 0) < 1 / G.Rate then
				w.lost = true
				return
			end
			w.heard = w.now
			table.insert(w.told, { key, level, hand })
		end }
		local remotes = { FindFirstChild = function(_, name) return if name == "Gfx" then remote else nil end }
		local env = setmetatable({
			script = { Parent = { WaitForChild = function(_, k) return k end } },
			game = { GetService = function(_, service)
				return ({
					GuiService = w.menu, Players = { LocalPlayer = me }, RunService = { Heartbeat = w.beat }, Workspace = { CurrentCamera = w.camera },
					UserInputService = { TouchEnabled = not mouse, WindowFocusReleased = w.out, WindowFocused = w.back },
					ReplicatedStorage = {
						WaitForChild = function() return { WaitForChild = function(_, k) return k end } end,
						FindFirstChild = function(_, name) return if name == "Remotes" then remotes else nil end,
					},
				} :: any)[service] or error("a tela pediu o serviço " .. service)
			end },
			Enum = roblox.Enum, Vector2 = roblox.Vector2,
			warn = function(...) table.insert(w.warns, table.concat({ ... } :: any, " ")) end,
			task = {
				spawn = function(f, ...) f(...) end,
				wait = function() error("ninguém espera aqui") end,
				delay = function(seconds, f) table.insert(w.later, { at = w.now + seconds, go = f }) end,
			},
			os = { clock = function() return w.now end },
			require = function(name: string): any
				return if name == "PanelKit" then { Toast = function(key, kind) table.insert(w.toasts, key .. ":" .. tostring(kind)) end } else t.require(SHARED .. name)
			end,
		}, { __index = getfenv() })
		w.Auto = luau.load(source, { debugName = "AutoGfx", environment = env })()
		-- joga `seconds` segundos a `fps` quadros por segundo
		function w.play(seconds: number, fps: number)
			for _ = 1, math.ceil(seconds * fps) do
				w.now += 1 / fps
				w.beat:Fire(1 / fps)
				for k = #w.later, 1, -1 do
					if w.later[k].at <= w.now then
						table.remove(w.later, k).go()
					end
				end
			end
		end
		function w.level(): number
			return if me:GetAttribute("LowGfx") ~= true then 0 elseif me:GetAttribute("LowGfxMore") == true then 2 else 1
		end
		w.Auto.Start()
		return w
	end
	local LONG = G.Settle + 11 -- assentar e os 10 s de prova

	-- quem roda bem nunca muda, e nada é dito
	local w = World()
	w.play(300, 60)
	w.play(300, 30)
	t.check(w.level() == 0 and #w.toasts == 0 and #w.told == 0 and #w.warns == 0, "aparelho que dá conta: nada muda, nem um aviso")

	-- quem engasga: os primeiros segundos não contam, depois liga, avisa uma vez e conta ao servidor
	w = World()
	w.play(G.Settle + 9, 20)
	t.eq(w.level(), 0, "ainda não")
	w.play(2, 20)
	t.eq(w.level(), 1, "uns 10 s de engasgo depois de assentar: liga")
	t.eq(w.me:GetAttribute("LowGfxAuto"), true, "marcado: a troca é aos poucos")
	t.eq(table.concat(w.toasts, " "), "GFX_AUTO:info", "um aviso só")
	t.eq(table.concat(w.told[1], " ", 1, 2) .. tostring(w.told[1][3]), "T812x375 1false", "e o servidor sabe do aparelho")
	-- melhorou: fica nisso
	w.play(300, 40)
	t.check(w.level() == 1 and #w.told == 1, "melhorou: não sobe mais")
	-- não melhorou: o segundo degrau, sem outro aviso, e acabou
	w = World()
	w.play(LONG, 15)
	t.eq(w.level(), 1, "o primeiro degrau")
	w.play(G.Rest + 8, 15)
	t.eq(w.level(), 1, "dá tempo de assentar antes de medir de novo")
	w.play(3, 15)
	t.eq(w.level(), 2, "continuou engasgando: o segundo degrau")
	t.check(#w.toasts == 1 and #w.told == 2 and w.told[2][2] == 2, "sem outro aviso")
	w.play(300, 5)
	t.check(w.level() == 2 and #w.told == 2, "e não há terceiro")

	-- o computador que grava a tela (21 a 27 por segundo) fica como está; o que mal anda recebe a ajuda
	w = World(nil, true)
	w.play(300, 22)
	t.check(w.level() == 0 and #w.toasts == 0 and #w.told == 0, "computador a 22 por segundo: nada muda")
	w.play(12, 16)
	t.check(w.level() == 1 and w.told[1][1] == "M812x375", "computador a 16 por segundo: liga")

	-- cena, menu, sem boneco e outra janela não contam
	for what, set in {
		cena = function(on) w.camera.CameraType = if on then SCENE else CUSTOM end,
		menu = function(on) w.menu.MenuIsOpen = on end,
		boneco = function(on) rawset(w.me, "Character", if on then nil else w.body) end,
		janela = function(on) if on then w.out:Fire() else w.back:Fire() end end,
	} :: { [string]: (boolean) -> () } do
		w = World()
		set(true)
		w.play(120, 10)
		t.eq(w.level(), 0, what .. ": não mede")
		set(false)
		w.play(LONG + G.Back, 20)
		t.eq(w.level(), 1, what .. ": e volta a medir depois")
	end
	-- o app foi para trás e voltou: os primeiros quadros são sempre ruins
	w = World()
	w.play(G.Settle + 1, 60)
	for _ = 1, 40 do
		w.beat:Fire(45)
		w.play(G.Back - 0.5, 8)
		w.play(3, 60)
	end
	t.eq(w.level(), 0, "abrir e fechar o app o dia inteiro não liga nada")

	-- a mão manda: desligou, acabou; a escolha vai para o servidor
	w = World()
	w.play(LONG, 20)
	w.me:SetAttribute("LowGfx", false)
	t.check(w.level() == 0 and w.me:GetAttribute("LowGfxAuto") == nil and w.me:GetAttribute("LowGfxMore") == nil, "desligou nos Ajustes: tudo volta ao normal")
	w.play(3, 6)
	t.check(#w.told == 2 and w.told[2][2] == 0 and w.told[2][3] == true, "e fica guardado que foi a pessoa")
	w.play(300, 6)
	t.check(w.level() == 0 and #w.told == 2 and #w.toasts == 1, "o automático não insiste, por pior que esteja")
	-- ligou à mão: vale na hora, sem a marca de aos poucos nem aviso; se ainda engasgar, o segundo degrau ajuda
	w.me:SetAttribute("LowGfx", true)
	t.check(w.level() == 1 and w.me:GetAttribute("LowGfxAuto") == nil and w.told[3][2] == 1 and w.told[3][3] == true, "ligou de novo à mão")
	w.play(G.Rest + 11, 10)
	t.check(w.level() == 2 and #w.toasts == 1 and w.told[4][2] == 2 and w.told[4][3] == false, "e o segundo degrau chega sem aviso")
	w.me:SetAttribute("LowGfx", false)
	t.check(w.level() == 0 and w.me:GetAttribute("LowGfxMore") == nil, "desligar tira os dois")
	w.play(5, 60)
	t.check(#w.told == 5 and w.told[5][2] == 0 and w.told[5][3] == true, "e o servidor fica sabendo")
	-- ligou, desligou, ligou, desligou: o servidor só ouve um recado a cada 2 s, e o que fica guardado é a última escolha
	w = World()
	for _, on in { true, false, true, false } do
		w.me:SetAttribute("LowGfx", on)
		w.play(0.3, 60)
	end
	t.check(#w.told == 1 and w.told[1][2] == 1, "a primeira vai na hora")
	w.play(5, 60)
	t.check(#w.told == 2 and w.told[2][2] == 0 and w.told[2][3] == true, "depois só a última")
	w.me:SetAttribute("LowGfx", true)
	t.check(#w.told == 3 and w.told[3][2] == 1 and not w.lost, "mais tarde, na hora de novo, e nenhum recado se perdeu")
	-- o automático acabou de ligar e a pessoa desliga na mesma hora: a escolha dela não se perde
	w = World()
	w.play(LONG, 20)
	local before = #w.told
	w.me:SetAttribute("LowGfx", false)
	w.play(5, 60)
	t.check(before == 1 and #w.told == 2 and w.told[2][2] == 0 and w.told[2][3] == true and not w.lost, "desligou logo depois do aviso: fica guardado")

	-- o que o servidor lembra
	w = World("T812x375:1")
	t.check(w.level() == 1 and w.me:GetAttribute("LowGfxAuto") == true and #w.toasts == 0 and #w.told == 0, "aparelho que já precisou: entra leve, sem aviso")
	w.play(LONG, 12)
	t.eq(w.level(), 2, "e ainda pode subir")
	w = World("T812x375:2")
	t.eq(w.level(), 2, "já no segundo degrau")
	w = World("M1920x1080:2")
	t.eq(w.level(), 0, "outro aparelho da mesma pessoa: normal")
	w = World("T812x375:0")
	w.play(300, 8)
	t.check(w.level() == 0 and #w.toasts == 0, "quem desligou à mão numa visita não ouve mais falar disso")
	w.me:SetAttribute("LowGfx", true)
	t.check(w.level() == 1 and w.told[1][2] == 1 and w.told[1][3] == true, "mas pode ligar quando quiser")
	-- o save que chega depois de a tela ligar
	w = World()
	w.play(3, 60)
	w.me:SetAttribute("GfxSaved", "T812x375:2")
	t.check(w.level() == 2 and #w.told == 0, "o save chegou atrasado: vale do mesmo jeito")
	t.eq(#w.warns, 0, "nenhum erro")
end
