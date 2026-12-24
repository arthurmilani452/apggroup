"""
A tela de quem a polícia persegue (ChaseScreen e PoliceFX), no Roblox de verdade: usada pelo police_moves_check.py --tela.

O cliente falso é o do screens_check (o jogador, o RenderStepped tocado na mão, o kit vestido com o Skin.Enable). A câmera é uma mesa: diz se o
policial está na tela pelo ângulo, e guarda o FieldOfView. Não exercitado: o som, o balão em cima da cabeça e o desenho 3D.
"""
import game_check
import museum_check
import screens_check

MINE = ("PoliceFX", "ChaseScreen")


def source(name):
    text = screens_check.client_source(name)
    if name in MINE + ("Juice",):
        for word in ("Workspace.CurrentCamera", "workspace.CurrentCamera"):
            text = text.replace(word, "(_G.Tela.Camera :: any)")
    if name == "Juice":  # o soco de câmera: o TweenService não anima uma mesa
        for who in ("camera", "cam"):
            text = screens_check.swap(text, f"TweenService:Create({who}, ", f"_G.Tela.CamTween({who}, ", name)
    if name == "PoliceFX":
        for need in ("FX", "BodyAnim"):
            text = screens_check.swap(text, f'require(script.Parent:WaitForChild("{need}"))', f"_G.Tela.{need}", name)
        # a palavra e a cor da câmera lenta vão para um objeto de verdade (a câmera do check é uma mesa)
        text = screens_check.swap(text, "effect.Parent = camera", "effect.Parent = _G.Tela.Lens", name)
    return text


def build_script():
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in ("Models", "Registry")]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, source(n)) for n in screens_check.MODULES + MINE]),
        "local ICONS_WITHOUT_ID = { " + ", ".join(f'"{n}"' for n in screens_check.icons_without_id()) + " }",
        "local WEAPONS = {" + ", ".join(f'"{w}"' for w in screens_check.WEAPONS) + "}",
        museum_check.HEAD, screens_check.PRELUDE, BODY,
    ])


BODY = r"""
local P = Config.Police
local S = P.Screen
-- a câmera de mesa: olha para LOOK; na tela = até 50 graus para cada lado
local LOOK = Vector3.new(-1, 0, 0)
local camera = { FieldOfView = 70, ViewportSize = view }
camera.CFrame = CFrame.lookAt(Vector3.new(12, 10, 0), Vector3.new(0, 5, 0))
function camera:WorldToViewportPoint(at)
	local d = at - self.CFrame.Position
	local look = self.CFrame.LookVector
	local flat = Vector3.new(look.X, 0, look.Z).Unit
	local right = Vector3.new(-flat.Z, 0, flat.X)
	local side = math.deg(math.atan2(d:Dot(right), d:Dot(flat)))
	return Vector3.new(view.X * (0.5 + side / 100), view.Y / 2, d:Dot(flat))
end
function camera:GetPropertyChangedSignal() return signal() end
_G.Tela.Camera = camera
_G.Tela.Lens = Instance.new("Folder")
local played, puffs, clips = {}, 0, {}
_G.Tela.FX.Sound = function(name) played[name] = (played[name] or 0) + 1 end
_G.Tela.FX.Puff = function() puffs += 1 end
_G.Tela.FX.Loop = function(name, part) played[name] = (played[name] or 0) + 1 local s = Instance.new("Sound") s.Name = "SirenLoop" s.Parent = part return s end
_G.Tela.BodyAnim = { Play = function(_, clip) clips[clip] = (clips[clip] or 0) + 1 return function() clips["-" .. clip] = (clips["-" .. clip] or 0) + 1 end end }
_G.Tela.Players.GetPlayers = function() return {} end
_G.Tela.Players.PlayerAdded = signal()

local folder = Instance.new("Folder")
folder.Name, folder.Parent = "Police", Workspace
root.CFrame = CFrame.new(0, 5, 0)
local running = Instance.new("Sound")
running.Name, running.PlaybackSpeed, running.Parent = "Running", 1.85, root
local function officer(name)
	local m = Instance.new("Model")
	m.Name = name
	for _, part in { "HumanoidRootPart", "Head" } do
		local p = Instance.new("Part")
		p.Name, p.Anchored, p.CanCollide, p.Size, p.CFrame, p.Parent = part, true, false, Vector3.new(2, 2, 1), CFrame.new(500, 5, 0), m
	end
	m.PrimaryPart = m.HumanoidRootPart
	m:SetAttribute("IsPolice", true)
	m.Parent = folder
	return m
end
local function at(m, x, z) m:PivotTo(CFrame.new(x, 5, z)) end
local cop, other = officer("Officer_3_1"), officer("Officer_3_2")
-- a viatura: duas peças do carro e a Hitbox do servidor
local car = Instance.new("Model")
car.Name = "Viatura_3"
local rest = {}
for i, name in { "Lataria", "Roda", "Hitbox" } do
	local p = Instance.new("Part")
	p.Name, p.Anchored, p.CFrame, p.Parent = name, true, CFrame.new(500 + i, i * 0.7, 14.87) * CFrame.Angles(0, math.rad(90 + i), 0.1 * i), car
	rest[p] = p.CFrame
end
car.Parent = folder

-- o TweenService da câmera de mesa: anda junto com os quadros
local tweens = {}
_G.Tela.CamTween = function(target, info, goals)
	local t = { Completed = signal(), at = 0 }
	function t:Play() t.from = target.FieldOfView table.insert(tweens, t) end
	function t:Step(dt)
		t.at += dt
		local u = math.min(1, t.at / info.Time)
		target.FieldOfView = t.from + (goals.FieldOfView - t.from) * u
		return u >= 1
	end
	return t
end
local function frames(seconds, fps)
	local dt = 1 / (fps or 60)
	for _ = 1, math.ceil(seconds / dt) do
		for _, t in table.clone(tweens) do
			if t:Step(dt) then table.remove(tweens, table.find(tweens, t)) t.Completed:Fire() end
		end
		step:Fire(dt)
	end
end

local ok, err = pcall(function()
	Locale.Set("pt")
	-- o HUD de sempre, para a foto (o mesmo do screens_check)
	local Hud = require(Client.Hud)
	local hudGui = Instance.new("ScreenGui")
	hudGui.Name, hudGui.Parent = "AvenidaHud", playerGui
	for k, v in { MaxStamina = 100, Stamina = 82 } do body:SetAttribute(k, v) end
	player.CharacterAdded = signal()
	Hud.Mount(hudGui)
	Hud.Update(snapshot({ Wallet = 18400, Parts = 14 }))
	local PoliceFX = require(Client.PoliceFX)
	local Chase = require(Client.ChaseScreen)
	task.spawn(PoliceFX.Start)
	task.spawn(Chase.Start)
	task.wait(0.4)
	local gui = playerGui:FindFirstChild("AvenidaChase")
	local badge = gui.Chaser
	r.kit = { image = images[badge.Dish.Image], ring = images[badge.Ring.Image], icon = images[badge.Icon.Image], tip = images[badge.Spin.Tip.Image] }
	local alone = step:Count()
	r.off = gui.Enabled == false
	-- ninguém pega toque
	r.taps = 0
	for _, d in gui:GetDescendants() do if d:IsA("GuiObject") and (d.Active or d:IsA("GuiButton")) then r.taps += 1 end end

	-- 1) um policial vem de trás, chegando perto
	local function chase(m, id) m:SetAttribute("Target", id) task.wait(0.3) end
	at(cop, 34, 0)
	chase(cop, 1)
	r.loop = step:Count() - alone
	frames(1.5)
	r.farTension = { gui.Enabled, gui.Left.BackgroundTransparency, camera.FieldOfView }
	at(cop, 14, 3)
	frames(1)
	r.nearFov = camera.FieldOfView
	r.badge = badge.Visible
	r.turn = badge.Spin.Rotation
	r.badgeAt = { badge.Position.X.Offset, badge.Position.Y.Offset }
	-- uma batida inteira: um lado de cada vez, azul e vermelho
	local low, high, lit, both, beats, last = 1, 0, {}, 0, 0, nil
	local steady = 0
	for _ = 1, 240 do
		step:Fire(1 / 60)
		local l, rr = gui.Left.BackgroundTransparency, gui.Right.BackgroundTransparency
		low, high = math.min(low, l, rr), math.max(high, l, rr)
		local side = if l < rr - 0.05 then "L" elseif rr < l - 0.05 then "R" else nil
		if l < S.Dim - 0.1 and rr < S.Dim - 0.1 then both += 1 end
		if side and side ~= last then beats += 1 last = side lit[side] = true end
	end
	r.beat = { low = low, high = high, left = lit.L, right = lit.R, both = both, beats = beats, colors = { gui.Left.BackgroundColor3:ToHex(), gui.Right.BackgroundColor3:ToHex() } }
	r.steps = running.PlaybackSpeed
	-- 2) na frente dela, à vista: sem sirene; do lado direito e do esquerdo, a seta vira
	at(cop, -14, 0) frames(0.1)
	r.front = badge.Visible
	at(cop, 0, -14) frames(0.1) -- olhando para -X, a direita é -Z
	r.right = { badge.Visible, badge.Spin.Rotation, badge.Position.X.Offset }
	at(cop, 0, 14) frames(0.1)
	r.left = { badge.Visible, badge.Spin.Rotation, badge.Position.X.Offset }
	-- 3) dois: avisa o que vai dar o bote, mesmo se o outro está mais perto
	at(cop, 16, 0) at(other, 4, 24)
	chase(other, 1)
	frames(0.1)
	r.nearest = math.abs(badge.Spin.Rotation) > 150
	r.hints, r.bangs = 0, 0
	for k = 1, 5 do
		other:SetAttribute("ActFor", 1) other:SetAttribute("ActTime", 0.45) other:SetAttribute("Act", "Ready") other:SetAttribute("ActAt", 1000 + k)
		task.wait() frames(0.1)
		if badge.Bang.Visible and not badge.Icon.Visible and math.abs(badge.Spin.Rotation) < 150 then r.bangs += 1 end
		if badge.Hint.Visible then r.hints += 1 end
		other:SetAttribute("Act", nil) other:SetAttribute("ActFor", nil) other:SetAttribute("ActTime", nil) other:SetAttribute("ActAt", 1000.5 + k)
		task.wait() frames(0.1)
	end
	r.bangOff = not badge.Bang.Visible and badge.Icon.Visible
	r.hintText = badge.Hint.Text
	r.clips = { ready = clips.DiveReady, stopped = clips["-DiveReady"], whistle = played.Whistle }
	-- o bote em outra pessoa não vira "!" na minha tela
	other:SetAttribute("ActFor", 77) other:SetAttribute("Act", "Ready") other:SetAttribute("ActAt", 2000)
	task.wait() frames(0.1)
	r.others = badge.Bang.Visible
	other:SetAttribute("Act", nil) other:SetAttribute("ActAt", 2001)
	chase(other, nil)
	-- 4) a fala de quem está fora da tela aparece ao lado, no idioma da pessoa; a de quem não me persegue, não
	at(cop, 14, 3) frames(0.1)
	PoliceFX.On({ Move = "Say", Model = cop, Key = "POLICE_Coxinha_Start_1" })
	frames(0.05)
	r.talk = { badge.Talk.Visible, badge.Talk.Line.Text, Locale.T("POLICE_Coxinha_Start_1") }
	r.longest = 0
	-- 5) a palavra na tela
	PoliceFX.On({ Move = "Almost", Model = cop })
	task.wait()
	local wordGui = playerGui.AvenidaChaseWord
	local w = wordGui:FindFirstChild("ChaseWord", true)
	r.word = w and (w:IsA("TextLabel") and w.Text or (w:FindFirstChildWhichIsA("TextLabel", true) or { Text = "?" }).Text)
	r.tint = #_G.Tela.Lens:GetChildren()
	-- o soco da câmera no meio da perseguição: fecha, volta, e a tela retoma sem ficar presa
	local before = camera.FieldOfView
	local tight = before
	for _ = 1, 40 do frames(1 / 60) tight = math.min(tight, camera.FieldOfView) end
	r.punch = { before, tight, camera.FieldOfView }
	task.wait(P.FX.SlowTime + 0.15)
	r.tintOff = #_G.Tela.Lens:GetChildren()
	task.wait(P.FX.WordHold + 0.4)
	r.wordOff = #wordGui:GetChildren()
	-- 6) uma cena mexe na câmera no meio da perseguição: a tela não briga e volta depois
	frames(1)
	local mine = camera.FieldOfView
	camera.FieldOfView = 38
	frames(0.5)
	r.scene = camera.FieldOfView
	camera.FieldOfView = mine
	frames(0.2)
	r.sceneBack = camera.FieldOfView > 71
	-- 7) despistou: tudo some em Ease s, a câmera volta ao que era e nada fica rodando
	chase(cop, nil)
	frames(S.Ease * 0.5)
	r.easing = gui.Enabled
	frames(S.Ease)
	r.after = { gui.Enabled, camera.FieldOfView, step:Count() - alone, running.PlaybackSpeed, badge.Visible }
	-- e se ele despista bem no meio do soco, em qualquer quadro, a câmera também volta
	r.stuck = 0
	for k = 1, 12 do
		at(cop, 14, 3)
		chase(cop, 1) frames(1)
		PoliceFX.On({ Move = "Almost", Model = cop })
		frames(k / 60 * 2)
		chase(cop, nil)
		frames(S.Ease + 0.8)
		if math.abs(camera.FieldOfView - 70) > 0.01 or gui.Enabled or step:Count() ~= alone then r.stuck += 1 end
	end
	-- 8) gráficos leves: mais fraca e mais calma; menos movimento: parada, sem câmera
	at(cop, 12, 0)
	player:SetAttribute("LowGfx", true)
	chase(cop, 1) frames(1)
	local soft = 1
	for _ = 1, 200 do step:Fire(1 / 60) soft = math.min(soft, gui.Left.BackgroundTransparency) end
	r.lowGfx = soft
	player:SetAttribute("LowGfx", nil)
	player:SetAttribute("LessMotion", true)
	frames(1)
	local a0, b0 = 1, 0
	for _ = 1, 200 do step:Fire(1 / 60) a0, b0 = math.min(a0, gui.Left.BackgroundTransparency), math.max(b0, gui.Left.BackgroundTransparency) end
	r.calm = { a0, b0, camera.FieldOfView, badge.Visible }
	PoliceFX.On({ Move = "Almost", Model = cop })
	task.wait()
	r.calmTint = #_G.Tela.Lens:GetChildren()
	player:SetAttribute("LessMotion", nil)
	-- 9) a viatura: anda pela tela e cada peça volta exatamente para onde estava; a Hitbox não é da tela
	for k, v in { ParkX = 501, ParkZ = 14.87, ParkYaw = 90, RideX = 560, RideZ = -5.5, RideYaw = 0 } do car:SetAttribute(k, v) end
	local PM = require(Shared.PoliceMoves)
	local plan = PM.CarPlan({ X = 501, Z = 14.87, Yaw = 90 }, { X = 560, Z = -5.5, Yaw = 0 })
	local count = step:Count()
	-- chegou no meio da viagem: a saída foi há Arrive + 2 s
	car:SetAttribute("RideAt", Workspace:GetServerTimeNow() - plan.Arrive - 2)
	task.wait()
	step:Fire(1 / 60)
	local shell = car.Lataria
	r.ride = { moved = (shell.Position - Vector3.new(560, shell.Position.Y, -5.5)).Magnitude, hitbox = car.Hitbox.CFrame == rest[car.Hitbox], siren = played.Siren, count = step:Count() - count }
	car:SetAttribute("RideAt", Workspace:GetServerTimeNow() - plan.Home + 0.25)
	task.wait()
	step:Fire(1 / 60)
	local moving = (shell.Position - rest[shell].Position).Magnitude > 0.05
	task.wait(0.35)
	step:Fire(1 / 60)
	r.ride.back, r.ride.moving, r.ride.done = true, moving, step:Count() - count
	for p, cf in rest do if p.CFrame ~= cf then r.ride.back = false end end
	r.ride.sirenOff = car:FindFirstChild("SirenLoop", true) == nil
	-- 10) as frases: a mais comprida de cada idioma cabe nos balões
	r.lines = {}
	for _, lang in { "pt", "en" } do
		local text = require(Shared.Strings)[lang]
		local worst, size = "", 99
		for key, line in text do
			if string.find(key, "^POLICE_%a+_%a+_%d") then
				for name, box in { balao = { P.Say.W - 16, P.Say.H - 10 }, tela = { S.Arrow.Say[1] - 20, S.Arrow.Say[2] - 10 } } do
					local best = 0
					for px = 40, 8, -1 do
						local s = TextService:GetTextSize(line, px, UIKit.TitleFont, Vector2.new(box[1], 1e4))
						local whole = true
						for word in string.gmatch(line, "%S+") do if TextService:GetTextSize(word, px, UIKit.TitleFont, Vector2.new(1e4, 1e4)).X > box[1] then whole = false end end
						if s.Y <= box[2] and whole then best = px break end
					end
					if best < size then size, worst = best, name .. ": " .. line end
				end
			end
		end
		r.lines[lang] = { size, worst }
	end

	-- as fotos: o HUD de sempre com a perseguição por cima
	player:SetAttribute("Tutorial", 6)
	for _, s in { { "celular", 750, 381, "pt" }, { "celular_en", 750, 381, "en" }, { "iphone", 832, 440, "pt" }, { "empe", 390, 844, "pt" }, { "tablet", 1180, 820, "pt" }, { "pc", 1280, 720, "pt" } } do
		view = Vector2.new(s[2], s[3])
		camera.ViewportSize = view
		Locale.Set(s[4])
		for _, d in playerGui:GetDescendants() do if d:IsA("UIScale") and d.Parent:IsA("GuiObject") and d.Parent.Parent:IsA("ScreenGui") then UIKit.autoScale(d.Parent) end end
		Hud.PlaceCounters()
		Hud.Update(snapshot({ Wallet = 18400, Parts = 14 }))
		chase(other, nil)
		at(cop, 13, 4)
		chase(cop, 1)
		for _, pose in { "atras", "bote" } do
			if pose == "bote" then
				cop:SetAttribute("ActFor", 1) cop:SetAttribute("Act", "Ready") cop:SetAttribute("ActAt", 5000 + s[2])
				badge.Hint.Text = Locale.T("POLICE_DODGE")
			else
				PoliceFX.On({ Move = "Say", Model = cop, Key = "POLICE_Coxinha_Start_1" })
			end
			task.wait() frames(0.6)
			for _ = 1, 200 do step:Fire(1 / 120) if gui.Left.BackgroundTransparency < 0.24 then break end end -- no pico da batida
			if pose == "bote" then badge.Hint.Visible = true end
			local tree = round(dump(hudGui))
			for _, c in round(dump(gui)).children do table.insert(tree.children, 1, c) end
			out.shots[s[1] .. "_" .. pose] = { w = s[2], h = s[3], lang = s[4], tree = tree }
		end
		cop:SetAttribute("Act", nil) cop:SetAttribute("ActAt", 6000 + s[2])
	end
end)
r.err = not ok and tostring(err)
return HttpService:JSONEncode(out)
"""


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += not ok
        lines.append(("ok    " if ok else "FALHOU ") + text)

    r = result["r"]

    def f(v, d=2):
        return round(v, d) if isinstance(v, (int, float)) and not isinstance(v, bool) else v

    row(not r.get("err"), f"a cena chegou ao fim ({r.get('err') or 'sem erro'})")
    k = r.get("kit") or {}
    row(k.get("image") == "toy_botao" and k.get("ring") == "toy_anel" and k.get("icon") == "sirene" and k.get("tip") == "toy_seta", f"a sirene é feita das peças do kit ({k})")
    row(r.get("off") is True and r.get("taps") == 0 and r.get("loop") == 1, f"sem perseguição nada existe na tela; ela nunca pega toque ({r.get('taps')}) e só um laço roda durante a perseguição ({r.get('loop')})")
    far, near = r.get("farTension") or [None] * 3, r.get("nearFov") or 0
    row(far[0] is True and 70 < (far[2] or 0) < near <= 76.01, f"quanto mais perto, mais aberta a câmera (longe {f(far[2])}, perto {f(near)} graus)")
    b = r.get("beat") or {}
    row(b.get("left") and b.get("right") and b.get("both") == 0 and b.get("low", 1) < 0.35 and b.get("high", 0) <= 0.9 and 6 <= b.get("beats", 0) <= 12 and b.get("colors", [0, 0])[0] != b.get("colors", [0, 0])[1],
        f"a beirada bate azul de um lado e vermelha do outro, nunca as duas juntas ({b.get('beats')} batidas em 4 s, cores {b.get('colors')})")
    row(1.85 < (r.get("steps") or 0) <= 1.85 * 1.17, f"o passo acelera ({f(r.get('steps'))} contra 1,85)")
    turn = abs(r.get("turn") or 0)
    row(r.get("badge") is True and turn > 150 and r.get("front") is False, f"ele vem de trás e fora da tela: a sirene aparece com a seta para trás ({f(turn, 0)} graus); na frente e à vista, some")
    right, left = r.get("right") or [0, 0, 0], r.get("left") or [0, 0, 0]
    row(right[0] is True and left[0] is True and abs(right[1] - 90) < 20 and abs(abs(left[1]) - 90) < 20 and right[2] > 640 > left[2], f"dos lados ela vai para o lado certo (direita {f(right[1], 0)} graus em x {f(right[2], 0)}, esquerda {f(left[1], 0)} em x {f(left[2], 0)})")
    row(r.get("nearest") is True and r.get("bangs") == 5 and r.get("hints") == 3 and r.get("bangOff") is True and r.get("others") is False,
        f"com dois, mostra o mais perto; quem avisa o bote em mim vira \"!\" ({r.get('bangs')} de 5), {r.get('hintText')} só nas primeiras {r.get('hints')}; bote nos outros não aparece")
    c = r.get("clips") or {}
    row(c.get("ready") == 5 and c.get("stopped") == 5 and c.get("whistle") == 5, f"cada aviso toca a pose e o apito uma vez e para ({c})")
    t = r.get("talk") or [None] * 3
    row(t[0] is True and t[1] == t[2] and bool(t[1]), f"a fala de quem está fora da tela aparece ao lado: {t[1]!r}")
    row(r.get("word") == "QUASE!" and r.get("tint") == 1 and r.get("tintOff") == 0 and r.get("wordOff") == 0, f"{r.get('word')} entra com a câmera lenta e sai sozinho (sobraram {r.get('wordOff')} e {r.get('tintOff')})")
    q = r.get("punch") or [0, 0, 0]
    row(q[1] < q[0] - 2 and abs(q[2] - q[0]) < 0.6 and r.get("stuck") == 0, f"o soco de câmera do QUASE! fecha ({f(q[0])} para {f(q[1])}), volta ({f(q[2])}) e nunca deixa a câmera presa ({r.get('stuck')} de 12)")
    row(r.get("scene") == 38 and r.get("sceneBack") is True, f"uma cena manda na câmera durante a perseguição ({r.get('scene')}) e depois a tela volta ({r.get('sceneBack')})")
    a = r.get("after") or [None] * 5
    row(r.get("easing") is True and a[0] is False and abs((a[1] or 0) - 70) < 0.01 and a[2] == 0 and abs((a[3] or 0) - 1.85) < 0.01 and a[4] is False,
        f"despistou: some aos poucos, a câmera volta a {f(a[1])}, o passo a {f(a[3])} e nenhum laço fica ({a[2]})")
    row((r.get("lowGfx") or 0) >= 0.49, f"gráficos leves: beirada mais fraca (no pico {f(r.get('lowGfx'))} de transparência)")
    m = r.get("calm") or [0, 1, 0, None]
    row(abs(m[0] - m[1]) < 0.001 and abs(m[2] - 70) < 0.01 and m[3] is True and r.get("calmTint") == 0, f"menos movimento: beirada parada ({f(m[0])}), câmera em {f(m[2])}, sem câmera lenta, e a seta continua")
    d = r.get("ride") or {}
    row(d.get("moved", 99) < 4 and d.get("hitbox") is True and d.get("siren", 0) >= 1 and d.get("count") == 1 and d.get("moving") is True and d.get("back") is True and d.get("done") == 0 and d.get("sirenOff") is True,
        f"a viatura: quem chega no meio já a vê atravessada (a {f(d.get('moved'))} studs do ponto), a Hitbox é do servidor ({d.get('hitbox')}), e no fim cada peça volta exatamente ({d.get('back')}), sem laço nem sirene")
    ls = r.get("lines") or {}
    row(all((ls.get(x) or [0])[0] >= 22 for x in ("pt", "en")), f"a fala mais comprida cabe com letra de 22 px ou mais: {ls}")
    errors = [x for x in result["logs"] if x["kind"] == "MessageError" or "[ChaseScreen]" in x["text"] or "[Police" in x["text"]]
    row(not errors, f"o Output fica sem erro ({len(errors)}) " + "; ".join(x["text"][:200] for x in errors[:4]))
    return lines, bad
