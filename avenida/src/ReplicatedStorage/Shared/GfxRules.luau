--[[
	GfxRules: as contas puras dos GRÁFICOS LEVES QUE LIGAM SOZINHOS (Config.AutoGfx; quem mede é a StarterPlayerScripts/AutoGfx, quem guarda é o Game/Gfx). Sem
	serviços do Roblox: o Lune testa (gfx_spec).
	  • Meter() -> Meter                     -> um medidor zerado
	  • Feed(meter, dt, cfg) -> boolean      -> mais um quadro, de dt segundos. true = juntou cfg.Need pontos: o aparelho não está dando conta (e zera para
	                                            medir o degrau seguinte). Janela ruim soma 1 (2 se a média foi péssima), janela boa desconta 1: um soluço
	                                            aqui e outro ali nunca liga nada
	  • Device(cfg, touch) -> cfg            -> os números deste aparelho: os do celular, ou os do computador (o cfg.Desk por cima; sempre a mesma tabela)
	  • Skip(meter)                          -> a janela aberta não vale (entrou numa cena, o app foi para trás); os pontos ficam
	  • Range(elapsed, from, to, seconds)    -> a distância do corte enquanto ela fecha: de `from` até `to` em `seconds`
	  • Unseen(dx, dy, dz, lx, ly, lz, size) -> ninguém vê quem está em (dx, dy, dz) a partir da câmera, que olha para (lx, ly, lz)? Fora do maior quadro que
	                                            um celular deitado mostra (o canto dele fica a uns 60 graus do meio), com o tamanho dele de folga
	  • Key(touch, w, h) -> string           -> o aparelho: tela de toque ou não e o tamanho dela, igual em pé ou deitado ("T812x375")
	  O save (Data.Gfx) = { Key, Level, Times, Hand }: o aparelho, o degrau (0 = normal, só escolhido à mão), em quantas visitas engasgou e se foi à mão.
	  • Clean(save)                          -> o save com o que não presta de fora
	  • Valid(key, level)                    -> o recado da tela faz sentido?
	  • Note(save, key, level, hand, again)  -> o save depois do recado; again = já contou esta visita (subiu o segundo degrau)
	  • Told(save, cfg) -> string?           -> o que a tela precisa saber ao entrar ("T812x375:1"), ou nil: ainda não é certeza
	  • Level(told, key) -> number?          -> o degrau guardado para este aparelho, ou nil (é outro aparelho, ou nada guardado)
]]

local GfxRules = {}

local TOP = 2 -- os degraus: 0 normal, 1 leve, 2 mais leve
local WIDE = math.cos(math.rad(63))

export type Meter = { Time: number, Slow: number, Frames: number, Score: number }
export type Save = { Key: string, Level: number, Times: number, Hand: boolean }

function GfxRules.Meter(): Meter
	return { Time = 0, Slow = 0, Frames = 0, Score = 0 }
end

local desks: { [any]: any } = {}
function GfxRules.Device(cfg: any, touch: boolean): any
	if touch then
		return cfg
	end
	local own = desks[cfg]
	if not own then
		own = table.clone(cfg)
		for key, value in cfg.Desk or {} do
			own[key] = value
		end
		desks[cfg] = own
	end
	return own
end

function GfxRules.Skip(m: Meter)
	m.Time, m.Slow, m.Frames = 0, 0, 0
end

function GfxRules.Feed(m: Meter, dt: number, cfg: any): boolean
	if not (dt > 0) then
		return false -- zero, negativo ou NaN
	elseif dt >= cfg.Gone then
		GfxRules.Skip(m)
		return false
	end
	m.Time += dt
	m.Frames += 1
	if dt > cfg.Slow then
		m.Slow += dt
	end
	if m.Time < cfg.Window then
		return false
	end
	local bad = m.Slow >= m.Time * cfg.Share
	m.Score = math.max(0, m.Score + (if not bad then -1 elseif m.Time >= m.Frames * cfg.Awful then 2 else 1))
	GfxRules.Skip(m)
	if m.Score < cfg.Need then
		return false
	end
	m.Score = 0
	return true
end

function GfxRules.Range(elapsed: number, from: number, to: number, seconds: number): number
	if not (seconds > 0) or elapsed >= seconds then
		return to
	end
	return from + (to - from) * math.max(0, elapsed) / seconds
end

function GfxRules.Unseen(dx: number, dy: number, dz: number, lx: number, ly: number, lz: number, size: number): boolean
	local far = math.sqrt(dx * dx + dy * dy + dz * dz)
	return dx * lx + dy * ly + dz * lz < far * WIDE - size
end

function GfxRules.Key(touch: boolean, w: number, h: number): string
	return string.format("%s%dx%d", if touch then "T" else "M", math.floor(math.max(w, h) + 0.5), math.floor(math.min(w, h) + 0.5))
end

function GfxRules.Valid(key: any, level: any): boolean
	return type(key) == "string" and #key <= 12 and string.match(key, "^[TM]%d+x%d+$") ~= nil and (level == 0 or level == 1 or level == TOP)
end

function GfxRules.Clean(save: any): Save
	local s = if type(save) == "table" then save else {}
	if not GfxRules.Valid(s.Key, s.Level) then
		return { Key = "", Level = 0, Times = 0, Hand = false }
	end
	local times = tonumber(s.Times)
	return { Key = s.Key, Level = s.Level, Times = if times and times >= 0 and times < 1e6 then math.floor(times) else 0, Hand = s.Hand == true }
end

function GfxRules.Note(save: Save, key: string, level: number, hand: boolean, again: boolean?): Save
	if hand then
		return { Key = key, Level = level, Times = 0, Hand = true }
	end
	local same = save.Key == key
	if level == 0 or (same and save.Hand and save.Level == 0) then
		return save -- sozinho, ele nunca desliga; e quem desligou à mão neste aparelho manda
	end
	local times = if same then save.Times else 0
	return { Key = key, Level = level, Times = if again and same then times else times + 1, Hand = same and save.Hand }
end

function GfxRules.Told(save: Save, cfg: any): string?
	if save.Key == "" or not (save.Hand or save.Times >= cfg.Sure) then
		return nil
	end
	return save.Key .. ":" .. save.Level
end

function GfxRules.Level(told: any, key: string): number?
	if type(told) ~= "string" then
		return nil
	end
	local mine, level = string.match(told, "^(.+):(%d)$")
	local n = tonumber(level)
	return if mine == key and GfxRules.Valid(key, n) then n else nil
end

return GfxRules
