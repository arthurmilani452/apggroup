--!strict
--[[
	ClerkClipsNew (ModuleScript em ReplicatedStorage > Shared): o jeito dos atendentes das seis lojas que vieram depois (Pata Suja, Onda Braba, Osso Duro, Pé de Vento,
	Trem Velho e Moeda Forte). É a continuação do ClerkClips, que chama este: ele entrega as contas (Kit: o corpo em pé, as mãos, o susto, o esconderijo, a espiada) e
	recebe { [Id da loja] = { Idle, Greet, Scare, Hide, Peek, Rise, Plan } }. As regras são as de lá: o pé não sai do lugar, o Idle começa e acaba na pose `home`, de onde
	o Greet sai e para onde volta, e as horas dos momentos são as das Props e dos Beats da ficha (Config.ClerkLook): mudou aqui, muda lá.
	Os pontos são do corpo já no tamanho dele: x para fora do lado da mão, y para cima, -z para a frente. O balcão tem 3,1 de altura e fica a 1,6 na frente do pé.
]]

local Rig = require(script.Parent.ClipRig)

type V = { number }
type Body = Rig.Body
type Style = { [string]: any }

local smooth, during, track = Rig.smooth, Rig.during, Rig.track
local hand, touch, head = Rig.hand, Rig.touch, Rig.head

return function(K: any): { [string]: Style }
	local wave, hill, pass, over, spot = K.wave, K.hill, K.pass, K.over, K.spot
	local along, grab, carried = K.along, K.grab, K.carried
	local rest, planted, scare, hidden, peek, rise = K.rest, K.planted, K.scare, K.hidden, K.peek, K.rise
	local styles: { [string]: Style } = {}

	-- de um ponto a outro ({ x, y, z, para trás, girada, para fora }), k = 0 a 1
	local function between(a: V, c: V, k: number): (number, number, number, V)
		local q = {}
		for i = 1, 6 do
			q[i] = a[i] + (c[i] - a[i]) * k
		end
		return q[1], q[2], q[3], { q[4], q[5], q[6] }
	end
	-- a mão na cabeça com a coisa que ela segura caída para fora (o esconderijo de quem não larga o que tem na mão)
	local function onHead(b: Body, side: string, x: number, y: number, z: number, tilt: V)
		local px, py, pz = spot(b, side, { x, y, z }, true)
		grab(b, side, px, py, pz, tilt, { 1, 0.1, 0.1 })
	end

	-- ZECA ESPUMA (Pata Suja): lava o sovaco com a escova dos cachorros, se sacode igual a eles, confere se alguém viu e cutuca com ela o pato que mora na cabeça: fom! fom!
	-- Ombro a 4,0 e pescoço a 4,35; o pato vai de 7,2 a 8,6 (a mão não chega: quem chega é a escova, com a espuma de 1,2 a 1,5 acima da mão)
	do
		local X, OUT = 0.56, 14
		local BRUSH = { 1.4, 3.85, -1.0, 2, 0, 14 }
		local WASH = { -0.02, 3.3, -1.28, -4, 0, -62 } -- a escova deitada, com a espuma no sovaco do outro lado
		local REST, REST_POLE = { 0.95, 2.9, -0.85 }, { 0.7, -0.5, 0.7 } -- a outra mão, no avental
		local function poke(b: Body, k: number) -- a escova no pato; k = 1 com ele espremido
			local x, y, z = spot(b, "Right", { 1.74 - 0.06 * k, 5.56 + 0.1 * k, -0.15 })
			grab(b, "Right", x, y, z, { 0, 0, -26 - 10 * k }, { 1, 0.1, 0.1 })
		end
		local function home(b: Body)
			rest(b, -0.6, X, OUT)
			grab(b, "Right", BRUSH[1], BRUSH[2], BRUSH[3], { BRUSH[4], BRUSH[5], BRUSH[6] })
			touch(b, "Left", REST[1], REST[2], REST[3], REST_POLE)
		end
		local HIDE = {
			X = X, Out = OUT, Low = { -20, -1.32, 1.4, -62, 66 }, High = { -6, -0.66, 0.3, -8, 10 }, Look = 30,
			Hands = function(b: Body, _: number, shake: number) -- a escova por cima da cabeça, feito telhadinho, e a outra mão segura o pato
				onHead(b, "Right", 1.16, 5.6 + 0.04 * shake, -0.5, { 0, 0, -52 + 5 * shake })
				head(b, "Left", 0.86, 6.1 - 0.04 * shake, -0.45, { 1, 0.1, -0.2 })
			end,
		}
		styles.PetShop = {
			Idle = function(b: Body, u: number)
				local t = u * 8
				local wash = during(t, 0.3, 2.2, 0.34)
				local rub = wave(2.4 * (t - 0.6)) * during(t, 0.55, 2.1, 0.15)
				local coil = during(t, 2.14, 2.72, 0.22) -- junta força
				local shake = during(t, 2.58, 4.06, 0.2) * (1 - 0.35 * pass(t, 3.5, 4.0))
				local p = 3.4 * (t - 2.58)
				local freeze = during(t, 3.98, 4.6, 0.12)
				local look = track(t, { { 4.4, 0 }, { 4.62, 1 }, { 4.9, 1 }, { 5.14, -1 }, { 5.42, -1 }, { 5.62, 0 } })
				local duck = during(t, 5.46, 7.14, 0.3)
				local fom = math.max(1 - smooth(math.abs(t - 6.06) / 0.14), 1 - smooth(math.abs(t - 6.5) / 0.14))
				local s = track(t, { { 0, -0.6 }, { 0.6, 0.9 }, { 2.1, 0.9 }, { 2.5, 0 }, { 4.6, 0 }, { 5.4, -0.4 }, { 5.9, 0.8 }, { 6.9, 0.8 }, { 7.5, -0.8 }, { 8, -0.6 } })
				b.pose.Root = { 0, 7 * wave(p) * shake, 2.6 * s + 3 * wave(p + 0.25) * shake, 0.06 * s + 0.05 * wave(p) * shake, -0.05 - 0.02 * math.abs(rub) - 0.14 * coil - 0.1 * shake + 0.05 * freeze + 0.03 * duck - 0.04 * fom, 0 }
				b.pose.Waist = {
					-2 - 14 * coil - 13 * shake + 5 * freeze + 3 * duck - 4 * fom,
					-6 * wash - 19 * wave(p - 0.1) * shake + 5 * look, -3.2 * s - 7 * wash + 3 * rub + 4 * wave(p + 0.15) * shake + 5 * duck,
				}
				b.pose.Neck = {
					2 - 6 * wash + 3 * math.abs(rub) - 10 * coil - 3 * shake + 9 * freeze + 5 * duck - 8 * fom,
					16 * wash + 27 * wave(p - 0.2) * shake + 24 * look, -0.6 + 9 * wash - 2 * rub + 12 * wave(p + 0.05) * shake - 13 * duck + 4 * fom - 3 * look,
				}
				planted(b, X, OUT, 6 * math.abs(rub)) -- a perna treme de gosto, igual a de cachorro coçado
				-- a escova: esfrega o sovaco, vai baixa e solta na sacudida e volta para o lado
				carried(b, "Right", t, {
					{ 0, table.unpack(BRUSH) }, { 0.2, table.unpack(BRUSH) }, { 0.62, table.unpack(WASH) }, { 2.06, table.unpack(WASH) }, { 2.5, 1.36, 3.3, -0.9, 10, 0, 34 }, { 4.1, 1.42, 3.4, -0.85, 10, 0, 40 },
					{ 4.4, 1.36, 3.75, -0.98, 4, 0, 18 }, { 8, table.unpack(BRUSH) },
				})
				over(b, during(t, 0.5, 2.14, 0.12), function(o: Body)
					grab(o, "Right", WASH[1] + 0.1 * rub, WASH[2] + 0.3 * rub, WASH[3], { WASH[4], WASH[5], WASH[6] + 9 * rub })
				end)
				over(b, shake, function(o: Body)
					touch(o, "Right", 1.5 + 0.12 * wave(p), 3.42 + 0.16 * wave(p + 0.2), -0.85, { 1, -0.3, 0.4 }, { 12, 0, 14 * wave(p + 0.1) })
				end)
				-- a outra mão: no avental, o braço para o alto na lavada e solta na sacudida
				touch(b, "Left", REST[1], REST[2], REST[3], REST_POLE)
				over(b, wash, function(o: Body)
					hand(o, "Left", 1.62, 5.55 + 0.06 * rub, -0.3, { 1, 0.1, 0.3 }, { 10, 0, 16 })
				end)
				over(b, during(t, 2.3, 4.2, 0.24), function(o: Body)
					touch(o, "Left", 1.5 - 0.12 * wave(p) * shake, 3.42 - 0.16 * wave(p + 0.2) * shake, -0.85, { 1, -0.3, 0.4 }, { 12, 0, 14 * wave(p + 0.1) * shake })
				end)
				over(b, duck, function(o: Body)
					poke(o, fom)
				end)
			end,
			-- pede biscoito: as duas patinhas na frente do peito e a cabeça de um lado para o outro
			Greet = function(b: Body, u: number)
				local t = u * 1.5
				local k = during(t, 0.03, 1.46, 0.26)
				local tilt = track(t, { { 0.22, 0 }, { 0.46, 1 }, { 0.7, 1 }, { 0.92, -1 }, { 1.16, -1 }, { 1.44, 0 } })
				local hop = hill(t, 0.16, 0.44) + 0.8 * hill(t, 0.66, 0.92)
				rest(b, -0.6 + 0.6 * k, X, OUT)
				b.pose.Root[5] += (-0.06 + 0.1 * hop) * k
				b.pose.Waist = { -2 - 4 * k, 0, 3.2 * 0.6 * (1 - k) - 3 * tilt }
				b.pose.Neck = { 2 + 5 * k, 6 * tilt, -0.6 + 15 * tilt }
				planted(b, X, OUT, 5 * hop * k)
				local paw = 0.1 * wave(3 * (t - 0.2)) * during(t, 0.3, 1.3, 0.2)
				local x, y, z, turn = between(BRUSH, { 0.62, 3.95 + paw, -1.35, -8, 0, 22 }, k)
				grab(b, "Right", x, y, z, turn)
				touch(b, "Left", REST[1], REST[2], REST[3], REST_POLE)
				over(b, k, function(o: Body)
					touch(o, "Left", 0.56, 4.0 - paw, -1.36, { 1, -0.8, 0.2 }, { -46, 0, 0 })
				end)
			end,
			Scare = scare(home, hidden(HIDE), {
				High = 0.46, X = X, Out = OUT,
				Pose = function(b: Body, u: number)
					grab(b, "Right", 1.56, 5.3, -0.55, { 8, 0, 26 + 14 * wave(3 * u) }, { 1, 0, 0.3 })
					hand(b, "Left", 1.5, 5.75, -0.5, { 1, 0, 0.3 }, { 14, 0, 0 })
				end,
			}),
			Hide = hidden(HIDE),
			Peek = peek(HIDE),
			Rise = rise(HIDE, home, function(b: Body) -- o pato no lugar
				poke(b, 0.6)
			end),
			Plan = {
				Idle = { Length = 8, Beats = { { 0.4, 4 }, { 2.2, 21 }, { 2.6, 4 }, { 4.06, 34 }, { 4.6, 4 }, { 5.5, 7 }, { 6.0, 5 }, { 6.7, 6 }, { 8, 5 } } },
				Greet = { Length = 1.5 },
			},
		}
	end

	-- PARAFINA (Onda Braba): passa parafina no balcão, sobe na onda que só ele vê, quase cai, faz de conta que não foi nada e ajeita o cabelo. O olho só abre no tombo.
	-- Ombro a 4,1 e pescoço a 4,5; a boca fica a 5,1 e a barra, até 1,1 acima da mão
	do
		local X, OUT = 0.62, 18
		local WAX = { 1.2, 3.6, -1.3, -66, 0, 10 } -- a barra deitada, com a ponta no balcão
		local SHAKA = { 6, 0, 20 }
		local POLE = { 0.7, -0.7, 0.4 }
		local function home(b: Body)
			rest(b, 0.9, X, OUT)
			b.pose.Waist, b.pose.Neck = { 3, 0, -3 }, { 3, 4, 5 }
			grab(b, "Right", WAX[1], WAX[2], WAX[3], { WAX[4], WAX[5], WAX[6] }, POLE)
			touch(b, "Left", 1.12, 2.8, -0.35, { 1, 0, 0.6 })
		end
		local HIDE = {
			X = X, Out = OUT, Low = { -20, -1.34, 1.4, -37, -3 }, High = { -6, -0.72, 0.36, -8, 10 }, Look = 32,
			Hands = function(b: Body, _: number, shake: number)
				onHead(b, "Right", 1.1, 5.75 + 0.04 * shake, -0.4, { 0, 0, 62 })
				head(b, "Left", 1.02, 5.9 - 0.04 * shake, -0.35, { 1, 0.1, -0.2 })
			end,
		}
		styles.Surf = {
			Idle = function(b: Body, u: number)
				local t = u * 8
				local wax = during(t, 0.12, 1.24, 0.24)
				local rub = wave(1.9 * (t - 0.2)) * wax
				local ride = during(t, 1.2, 5.32, 0.4)
				local swell = wave(0.52 * (t - 1.5)) * during(t, 1.5, 4.3, 0.4)
				local slip = track(t, { { 4.05, 0 }, { 4.34, 1 }, { 4.56, -0.75 }, { 4.8, 0.8 }, { 5.0, -0.3 }, { 5.3, 0 } }) -- vai para trás, para a frente, para trás...
				local panic = during(t, 4.1, 5.2, 0.16)
				local cool = during(t, 5.2, 5.98, 0.24)
				local hair = during(t, 5.86, 7.3, 0.28)
				local s = track(t, { { 0, 0.9 }, { 1.2, 0.7 }, { 1.7, 0 }, { 5.2, 0 }, { 5.6, 1 }, { 6.0, 0.4 }, { 6.5, -0.9 }, { 7.2, -0.9 }, { 8, 0.9 } })
				b.pose.Root = {
					5 * slip, -30 * ride, 2.6 * s + 5 * swell, 0.06 * s + 0.14 * swell - 0.05 * slip, -0.055 - 0.2 * ride + 0.06 * math.abs(swell) + 0.07 * panic - 0.03 * wax, 0.06 * slip,
				}
				b.pose.Waist = {
					3 - 11 * wax - 7 * ride + 17 * slip + 5 * cool + 2 * hair,
					-6 * ride + 5 * rub, -3 * s * (1 - ride) - 9 * swell,
				}
				b.pose.Neck = {
					3 - 3 * wax + 6 * ride - 9 * slip + 4 * cool + 9 * hair,
					4 + 27 * ride + 7 * swell + 14 * hill(t, 5.3, 5.95) - 12 * hair, 5 - 5 * ride + 6 * swell + 7 * cool - 12 * hair,
				}
				planted(b, X, OUT)
				-- a mão da parafina: vai e vem no balcão, e na onda o braço de trás abre
				carried(b, "Right", t, {
					{ 0, table.unpack(WAX) }, { 1.16, table.unpack(WAX) }, { 1.62, 2.0, 4.2, 0.1, 4, 0, 46 }, { 5.1, 2.0, 4.2, 0.1, 4, 0, 46 }, { 5.62, 1.24, 3.5, -1.12, -40, 0, 12 }, { 7.2, 1.22, 3.56, -1.2, -52, 0, 12 }, { 8, table.unpack(WAX) },
				}, POLE)
				over(b, wax, function(o: Body)
					grab(o, "Right", 0.98 + 0.5 * rub, 3.52, -1.36, { -70, 14 * rub, 10 + 16 * rub }, POLE)
				end)
				over(b, ride * (1 - panic), function(o: Body)
					grab(o, "Right", 2.02, 4.3 + 0.5 * swell, 0.12, { 4, 0, 50 - 22 * swell }, { 0.4, -1, 0.3 })
				end)
				-- a outra: na cintura, aberta na onda e, no fim, no cabelo
				touch(b, "Left", 1.12, 2.8, -0.35, { 1, 0, 0.6 })
				over(b, during(t, 1.22, 5.34, 0.34), function(o: Body)
					hand(o, "Left", 2.0, 4.42 - 0.5 * swell, -0.95, { 0.4, -1, 0.3 }, SHAKA)
				end)
				-- o quase tombo: os dois braços rodam feito hélice
				over(b, panic, function(o: Body)
					local a = 2 * math.pi * 1.9 * (t - 4.1)
					grab(o, "Right", 1.72 + 0.26 * math.cos(a), 4.95 + 0.66 * math.sin(a), -0.3 + 0.3 * math.cos(a), { 0, 0, 30 + 26 * math.cos(a) }, { 0.8, -0.8, 0.3 })
					hand(o, "Left", 1.72 + 0.26 * math.cos(a + 2.4), 4.95 + 0.66 * math.sin(a + 2.4), -0.5 + 0.3 * math.cos(a + 2.4), { 0.8, -0.8, 0.3 }, SHAKA)
				end)
				-- joga o cabelo para trás, da franja até a nuca
				over(b, hair, function(o: Body)
					along(o, "Left", t, { { 5.9, 0.5, 6.15, -1.12 }, { 6.24, 0.52, 6.25, -1.1 }, { 6.74, 1.1, 6.35, -0.3 }, { 7.1, 1.2, 5.75, 0.12 } }, head, { 1, 0.2, 0.2 })
				end)
			end,
			-- o hang loose lá no alto, girando o pulso
			Greet = function(b: Body, u: number)
				local t = u * 1.4
				local k, twist = during(t, 0.03, 1.36, 0.26), wave(3.2 * (t - 0.26)) * during(t, 0.26, 1.16, 0.12)
				local chin = track(t, { { 0.1, 0 }, { 0.32, 1 }, { 0.6, 0.3 }, { 1.1, 0.4 }, { 1.36, 0 } })
				rest(b, 0.9 - 1.8 * k, X, OUT)
				b.pose.Waist = { 3 + 4 * chin, 0, -3 + 5 * k }
				b.pose.Neck = { 3 + 11 * chin, 4 - 8 * k, 5 - 15 * k }
				planted(b, X, OUT)
				grab(b, "Right", WAX[1], WAX[2], WAX[3], { WAX[4], WAX[5], WAX[6] }, POLE)
				touch(b, "Left", 1.12, 2.8, -0.35, { 1, 0, 0.6 })
				over(b, k, function(o: Body)
					hand(o, "Left", 1.62, 5.35, -0.85, { 0.6, -1, 0.3 }, { 8, 62 * twist, 0 })
				end)
			end,
			Scare = scare(home, hidden(HIDE), {
				High = 0.46, X = X, Out = OUT,
				Pose = function(b: Body, u: number)
					grab(b, "Right", 1.72, 5.5, -0.4, { 8, 0, 44 + 16 * wave(3 * u) }, { 1, 0, 0.3 })
					hand(b, "Left", 1.72, 5.6, -0.4, { 1, 0, 0.3 }, { 12, 0, 20 * wave(3 * u) })
				end,
			}),
			Hide = hidden(HIDE),
			Peek = peek(HIDE),
			Rise = rise(HIDE, home, function(b: Body) -- os óculos no alto da cabeça
				head(b, "Left", 0.72, 6.7, -0.7, { 1, 0.1, 0 })
			end),
			Plan = {
				Idle = { Length = 8, Beats = { { 0.2, 2 }, { 1.24, 11 }, { 1.7, 6 }, { 4.05, 17 }, { 5.3, 27 }, { 6.0, 7 }, { 7.2, 11 }, { 8, 7 } } },
			},
		}
	end

	-- DRA. POEIRA (Osso Duro): levanta o ossinho, espana três vezes, o pó sobe no nariz, segura... e espirra. Some na nuvem; quando ela passa, disfarça. Ombro a 3,7 e
	-- pescoço a 4,1; o nariz fica a 5,1; o pincel tem 1,5 acima da mão e o osso, 0,9 para cada lado dela
	do
		local X, OUT = 0.52, 12
		local BONE = { 0.92, 3.72, -1.2, -4, 0, 24 }
		local BRUSH = { 1.36, 3.5, -1.0, 0, 0, 22 }
		local POLE = { 0.7, -0.9, 0.35 }
		local function home(b: Body)
			rest(b, 0.5, X, OUT)
			b.pose.Waist = { -4, 0, -1.6 }
			grab(b, "Left", BONE[1], BONE[2], BONE[3], { BONE[4], BONE[5], BONE[6] }, POLE)
			grab(b, "Right", BRUSH[1], BRUSH[2], BRUSH[3], { BRUSH[4], BRUSH[5], BRUSH[6] }, POLE)
		end
		local HIDE = {
			X = X, Out = OUT, Low = { -20, -1.28, 1.5, -48, 32 }, High = { -6, -0.6, 0.3, -8, 10 }, Look = 30,
			Hands = function(b: Body, _: number, shake: number) -- o osso e o pincel em xis em cima do capacete
				onHead(b, "Right", 1.12, 5.4 + 0.04 * shake, -0.55, { 0, 0, -34 })
				onHead(b, "Left", 1.12, 5.4 - 0.04 * shake, -0.55, { 0, 0, -28 })
			end,
		}
		local STROKES = { 1.12, 1.6, 2.08 } -- as três espanadas (s)
		styles.Fosseis = {
			Idle = function(b: Body, u: number)
				local t = u * 7.6
				local study = during(t, 0.16, 2.44, 0.34)
				local sweep = 0 -- -1 = o pincel de um lado do osso, 1 = do outro
				for _, at in STROKES do
					sweep += track(t, { { at - 0.24, 0 }, { at - 0.1, -1 }, { at + 0.1, 1 }, { at + 0.24, 0 } })
				end
				local tickle = track(t, { { 2.34, 0 }, { 2.62, 0.4 }, { 2.74, 0.3 }, { 2.96, 0.72 }, { 3.06, 0.64 }, { 3.3, 1 }, { 3.4, 0 } }) -- a... a...
				local achoo = track(t, { { 3.3, 0 }, { 3.42, 1 }, { 3.62, 0.86 }, { 3.98, 0 } })
				local cough = during(t, 3.86, 4.86, 0.2) -- tosse e abana, dentro da nuvem
				local fake = during(t, 4.84, 6.76, 0.3)
				local look = track(t, { { 4.94, 0 }, { 5.2, 1 }, { 5.54, 1 }, { 5.86, -1 }, { 6.22, -1 }, { 6.5, 0 } })
				local s = track(t, { { 0, 0.5 }, { 0.6, -0.8 }, { 2.3, -0.7 }, { 3.3, 0 }, { 4.8, 0 }, { 5.3, 0.9 }, { 6.0, -0.9 }, { 6.8, 0 }, { 7.6, 0.5 } })
				local fan = wave(2.6 * (t - 3.9)) * cough
				b.pose.Root = { 0, 0, 2.6 * s, 0.06 * s, -0.052 + 0.07 * tickle - 0.12 * achoo - 0.02 * math.abs(fan), 0.05 * tickle - 0.04 * achoo }
				b.pose.Waist = { -4 - 2 * study + 13 * tickle - 30 * achoo - 5 * cough + 5 * fake, 5 * study + 3 * sweep + 4 * look, -3.2 * s + 2 * fan }
				b.pose.Neck = {
					2 - 5 * study - 2 * math.abs(sweep) + 23 * tickle - 14 * achoo - 4 * cough + 5 * math.abs(fan) + 5 * fake,
					12 * study - 3 * sweep + 6 * fan + 25 * look, 0.5 + 9 * study + 6 * tickle + 3 * fan - 4 * look,
				}
				planted(b, X, OUT, 9 * tickle)
				-- o ossinho: sobe até a altura do olho e, no disfarce, some atrás das costas
				carried(b, "Left", t, {
					{ 0, table.unpack(BONE) }, { 0.12, table.unpack(BONE) }, { 0.62, 0.62, 4.36, -1.55, -10, 0, -38 }, { 2.3, 0.62, 4.36, -1.55, -10, 0, -38 }, { 2.8, 1.02, 3.8, -1.25, -4, 0, 10 }, { 3.3, 1.12, 3.95, -1.15, 0, 0, 14 },
					{ 3.46, 1.24, 3.1, -0.7, 0, 0, 40 }, { 4.0, 1.2, 3.4, -0.9, 0, 0, 30 }, { 4.8, 1.2, 3.4, -0.85, 0, 0, 30 }, { 5.14, 1.12, 3.0, -0.3, 10, 0, 34 }, { 6.4, 1.12, 3.0, -0.3, 10, 0, 34 }, { 7.1, 1.0, 3.6, -1.1, 0, 0, 26 },
					{ 7.6, table.unpack(BONE) },
				}, POLE)
				-- o pincel: espana, fica embaixo do nariz na hora do "a... a...", abana a nuvem e disfarça no ombro
				carried(b, "Right", t, {
					{ 0, table.unpack(BRUSH) }, { 0.3, table.unpack(BRUSH) }, { 0.86, 0.86, 3.55, -1.62, -4, 0, -34 }, { 2.32, 0.86, 3.55, -1.62, -4, 0, -34 }, { 2.7, 1.2, 3.6, -1.15, 0, 0, 14 }, { 3.3, 1.3, 3.9, -1.05, 0, 0, 20 },
					{ 3.46, 1.4, 3.0, -0.6, 10, 0, 46 }, { 3.98, 1.34, 3.9, -1.1, 0, 0, 14 }, { 4.84, 1.34, 3.9, -1.1, 0, 0, 14 }, { 5.2, 1.4, 3.35, -0.85, 4, 0, 30 }, { 7.6, table.unpack(BRUSH) },
				}, POLE)
				over(b, during(t, 0.84, 2.36, 0.14), function(o: Body)
					grab(o, "Right", 0.86 - 0.26 * sweep, 3.55 + 0.1 * math.abs(sweep), -1.62, { -4, 0, -34 - 17 * sweep }, POLE)
				end)
				over(b, cough, function(o: Body)
					grab(o, "Right", 1.12 + 0.34 * fan, 4.05, -1.3, { -4, 0, 4 + 34 * fan }, POLE)
				end)
			end,
			-- o osso é a mão que acena, e o pincel bate no capacete
			Greet = function(b: Body, u: number)
				local t = u * 1.4
				local k, w = during(t, 0.03, 1.36, 0.26), wave(2.6 * (t - 0.24)) * during(t, 0.24, 1.14, 0.14)
				rest(b, 0.5 + 0.5 * k, X, OUT)
				b.pose.Waist = { -4 + 5 * k, 0, -1.6 - 2 * k }
				b.pose.Neck = { 2 + track(t, { { 0.3, 0 }, { 0.5, -9 }, { 0.72, 5 }, { 1.1, 4 }, { 1.35, 0 } }), 6 * k, 0.5 - 8 * k }
				planted(b, X, OUT)
				local x, y, z, tilt = between(BONE, { 1.5, 4.85, -0.8, 0, 0, 16 }, k)
				grab(b, "Left", x + 0.14 * w, y, z, { tilt[1], tilt[2], tilt[3] + 30 * w }, POLE)
				x, y, z, tilt = between(BRUSH, { 1.26, 5.3, -0.62, 0, 0, -20 }, k)
				grab(b, "Right", x, y, z, tilt, POLE)
			end,
			Scare = scare(home, hidden(HIDE), {
				High = 0.46, X = X, Out = OUT,
				Pose = function(b: Body, u: number)
					grab(b, "Right", 1.56, 5.05, -0.5, { 8, 0, 34 + 14 * wave(3 * u) }, { 1, 0, 0.3 })
					grab(b, "Left", 1.56, 5.05, -0.5, { 8, 0, 34 - 14 * wave(3 * u) }, { 1, 0, 0.3 })
				end,
			}),
			Hide = hidden(HIDE),
			Peek = peek(HIDE),
			Rise = rise(HIDE, home, function(b: Body) -- o capacete no lugar, com o cabo do pincel
				local x, y, z = spot(b, "Right", { 1.3, 5.75, -0.45 }, true)
				grab(b, "Right", x, y, z, { 0, 0, 30 }, { 1, 0.1, 0 })
			end),
			Plan = {
				Idle = { Length = 7.6, Beats = { { 0.8, 7 }, { 2.36, 25 }, { 3.3, 10 }, { 3.66, 8 }, { 3.98, 3 }, { 4.84, 14 }, { 5.4, 5 }, { 6.5, 9 }, { 7.6, 7 } } },
			},
		}
	end

	-- ROLIMÃ (Pé de Vento): dança no lugar, o tênis de asinha quer ir embora e puxa o braço para o alto; puxa de volta com as duas mãos, dá um laço no ar e mostra para quem
	-- está olhando. Ombro a 4,1 e pescoço a 4,5; o tênis flutua 1 acima da mão e um pouco para fora; o laço fica na frente do peito, a 4,0
	do
		local X, OUT = 0.56, 16
		local LACE = { 1.42, 4.1, -0.95, 0, 0, 8 }
		local BOW = { 4.05, -1.42 } -- a altura e a frente do laço
		local POLE = { 0.8, -0.8, 0.35 }
		local function home(b: Body)
			rest(b, 0.8, X, OUT)
			grab(b, "Left", LACE[1], LACE[2], LACE[3], { LACE[4], LACE[5], LACE[6] }, POLE)
			touch(b, "Right", 1.3, 3.55, -1.05, { 1, -0.6, 0.4 }, { 14, 0, 0 })
		end
		local HIDE = {
			X = X, Out = OUT, Low = { -20, -1.34, 1.4, -54, 30 }, High = { -6, -0.72, 0.36, -8, 10 }, Look = 34,
			Hands = function(b: Body, _: number, shake: number)
				head(b, "Right", 1.12, 5.75 + 0.04 * shake, -0.4, { 1, 0.1, -0.2 })
				onHead(b, "Left", 1.12, 5.7 - 0.04 * shake, -0.35, { 6, 0, 74 }) -- o tênis deitado, para não aparecer por cima do balcão
			end,
		}
		styles.Tenis = {
			Idle = function(b: Body, u: number)
				local t = u * 8
				local dance = during(t, 0.04, 2.5, 0.24) + during(t, 7.1, 7.96, 0.24)
				local beat = wave(1.6 * t) * dance -- o quadril
				local bounce = math.abs(math.cos(math.pi * 3.2 * t)) * dance
				local pull = track(t, { { 2.36, 0 }, { 2.6, 0.62 }, { 2.76, 0.5 }, { 3.02, 1 }, { 3.5, 1 }, { 3.72, 0.55 }, { 3.86, 0.62 }, { 4.12, 0 } }) -- ele puxa, ele puxa mais
				local haul = during(t, 3.36, 4.3, 0.2) -- a outra mão ajuda
				local tie = during(t, 4.24, 5.72, 0.26)
				local a = 2 * math.pi * 1.35 * (t - 4.4) -- uma mão roda em volta da outra
				local tug = track(t, { { 5.36, 0 }, { 5.54, 1 }, { 5.72, 0.7 }, { 5.9, 0 } }) -- aperta o laço
				local show = during(t, 5.7, 7.2, 0.26)
				local s = track(t, { { 0, 0.8 }, { 0.3, 0 }, { 2.3, 0 }, { 2.7, -0.7 }, { 3.6, -0.8 }, { 4.3, 0 }, { 5.6, 0.2 }, { 6.1, 1 }, { 6.6, -1 }, { 7.1, 0.3 }, { 7.6, 0 }, { 8, 0.8 } })
				local lift = 17 * math.min(1, math.max(0, pull - 0.3) / 0.7)
				b.pose.Root = { 0, 5 * beat, 2.6 * s + 4 * beat, 0.06 * s + 0.11 * beat, -0.055 - 0.06 * bounce + 0.09 * pull - 0.05 * tug, 0 }
				b.pose.Waist = {
					-2 + 5 * pull - 8 * haul + 2 * tie + 6 * tug + 6 * show, -7 * beat + 7 * pull - 6 * haul, -3.2 * s - 6 * beat - 6 * pull,
				}
				b.pose.Neck = {
					2 + 6 * bounce - 3 * dance + 11 * pull - 12 * tie + 9 * tug + 3 * show, 4 * beat + 17 * pull + 9 * haul - 4 * show, s + 6 * beat + 5 * pull + 9 * show * wave(0.7 * (t - 5.7)),
				}
				planted(b, X, OUT, lift)
				-- a mão do cadarço: dança junto, é puxada até o alto, desce aos trancos, dá o laço e abre
				carried(b, "Left", t, {
					{ 0, table.unpack(LACE) }, { 2.36, table.unpack(LACE) }, { 2.6, 1.6, 5.1, -0.75, 0, 0, 2 }, { 2.76, 1.58, 4.95, -0.78, 0, 0, 4 }, { 3.02, 1.52, 5.75, -0.6, 0, 0, -4 }, { 3.5, 1.52, 5.75, -0.6, 0, 0, -4 },
					{ 3.72, 1.46, 4.9, -0.85, 0, 0, 6 }, { 3.86, 1.48, 5.02, -0.82, 0, 0, 4 }, { 4.12, 1.2, 4.1, -1.2, 0, 0, 16 }, { 4.4, 0.62, BOW[1], BOW[2], 0, 0, 34 }, { 5.36, 0.62, BOW[1], BOW[2], 0, 0, 34 },
					{ 5.56, 1.3, 4.1, -1.36, 0, 0, 26 }, { 5.76, 1.24, 4.1, -1.36, 0, 0, 26 }, { 6.1, 1.86, 4.6, -0.8, 0, 0, 16 }, { 7.0, 1.86, 4.6, -0.8, 0, 0, 16 }, { 7.6, table.unpack(LACE) }, { 8, table.unpack(LACE) },
				}, POLE)
				over(b, dance, function(o: Body)
					grab(o, "Left", LACE[1] + 0.05 * beat, LACE[2] + 0.2 * bounce, LACE[3], { 0, 0, LACE[6] + 12 * beat }, POLE)
				end)
				over(b, tie * (1 - pass(t, 5.3, 5.42)), function(o: Body)
					grab(o, "Left", 0.62 + 0.14 * math.cos(a), BOW[1] + 0.26 * math.sin(a), BOW[2], { 0, 0, 34 }, POLE)
				end)
				-- a outra mão: estala no ritmo, agarra o cadarço, faz a volta do laço e aponta para ele
				touch(b, "Right", 1.3, 3.55, -1.05, { 1, -0.6, 0.4 }, { 14, 0, 0 })
				over(b, dance, function(o: Body)
					hand(o, "Right", 1.42 - 0.12 * beat, 3.75 + 0.42 * bounce, -1.05, { 0.9, -0.8, 0.3 }, { 14 + 26 * bounce, 0, 0 })
				end)
				over(b, during(t, 2.4, 3.5, 0.24), function(o: Body)
					hand(o, "Right", 1.62, 3.6 + 0.16 * wave(3 * t), -0.8, { 0.8, -0.6, 0.6 }, { 16, 0, 0 })
				end)
				over(b, haul, function(o: Body)
					hand(o, "Right", -1.12, 4.75 - 0.5 * pass(t, 3.5, 3.74) - 0.3 * pass(t, 3.88, 4.14), -1.05, { 0.5, -1, 0.1 })
				end)
				over(b, during(t, 4.2, 5.9, 0.22), function(o: Body)
					along(o, "Right", t, { { 4.4, 0.5, BOW[1], BOW[2] }, { 5.36, 0.5, BOW[1], BOW[2] }, { 5.56, 1.26, 4.1, -1.36 }, { 5.78, 1.2, 4.1, -1.36 } }, hand, { 0.8, -0.9, 0.3 })
				end)
				over(b, tie * (1 - pass(t, 5.3, 5.42)), function(o: Body)
					hand(o, "Right", 0.5 - 0.14 * math.cos(a), BOW[1] - 0.26 * math.sin(a), BOW[2], { 0.8, -0.9, 0.3 })
				end)
				over(b, show, function(o: Body)
					hand(o, "Right", 1.72, 4.35 + 0.12 * wave(1.4 * (t - 5.7)), -1.0, { 0.6, -1, 0.3 }, { 24, 0, 0 })
				end)
			end,
			-- aponta para quem entrou, dá uma giradinha no quadril e o tênis sobe junto
			Greet = function(b: Body, u: number)
				local t = u * 1.4
				local k = during(t, 0.03, 1.36, 0.24)
				local shoot = track(t, { { 0.2, 0 }, { 0.36, 1 }, { 0.54, 0.6 }, { 0.72, 1 }, { 0.9, 0.7 }, { 1.2, 0.6 } })
				rest(b, 0.8 - 1.7 * k, X, OUT)
				b.pose.Root[2] = 9 * k
				b.pose.Waist = { -2 + 3 * k, -12 * k, -3.2 * (0.8 - 1.7 * k) }
				b.pose.Neck = { 2 - 3 * k + 7 * shoot * k, 5 * k, 0.8 + 11 * k }
				planted(b, X, OUT)
				local x, y, z, tilt = between(LACE, { 1.72, 4.95, -0.7, 0, 0, 4 }, k)
				grab(b, "Left", x, y + 0.12 * wave(2 * t) * k, z, tilt, POLE)
				touch(b, "Right", 1.3, 3.55, -1.05, { 1, -0.6, 0.4 }, { 14, 0, 0 })
				over(b, k, function(o: Body)
					hand(o, "Right", 0.72, 4.35 + 0.14 * shoot, -1.55 - 0.4 * shoot, { 1, -0.7, 0.2 }, { -4 + 26 * shoot, 0, 0 })
				end)
			end,
			Scare = scare(home, hidden(HIDE), {
				High = 0.46, X = X, Out = OUT,
				Pose = function(b: Body, u: number)
					hand(b, "Right", 1.62, 5.75, -0.5 + 0.1 * wave(3 * u), { 1, 0, 0.3 }, { 14, 0, 0 })
					grab(b, "Left", 1.62, 5.6, -0.5, { 6, 0, 16 + 14 * wave(3 * u) }, { 1, 0, 0.3 })
				end,
			}),
			Hide = hidden(HIDE),
			Peek = peek(HIDE),
			Rise = rise(HIDE, home, function(b: Body) -- o fone no ouvido
				head(b, "Right", 1.5, 5.6, -0.25, { 1, -0.2, 0.1 })
			end),
			Plan = {
				Idle = { Length = 8, Beats = { { 2.36, 24 }, { 3.1, 9 }, { 3.5, 3 }, { 4.2, 9 }, { 5.36, 16 }, { 5.8, 6 }, { 6.2, 5 }, { 7.2, 7 }, { 8, 10 } } },
			},
		}
	end

	-- SEU FERRUGEM (Trem Velho): espana o próprio monóculo; o olho, enorme atrás do vidro limpo, dá de cara com você e ele leva a mão ao peito; enrola o bigode, dorme em pé
	-- e o espanador continua sozinho, até ele acordar num pulo. Ombro a 3,7 e pescoço a 4,1; o monóculo fica a 5,4 do lado esquerdo; as penas, de 0,7 a 2 acima da mão
	do
		local X, OUT = 0.54, 20
		local DUST = { 1.3, 3.55, -1.05, 2, 0, 16 }
		local GLASS = { 0.34, 3.8, -1.62, -2, 0, -24 } -- a mão com as penas no monóculo
		local POLE = { 0.7, -0.9, 0.35 }
		local function lapel(b: Body) -- a outra mão na gola do roupão
			touch(b, "Left", 0.62, 3.5, -0.92, { 1, -0.4, 0.3 })
		end
		local function home(b: Body)
			rest(b, -0.8, X, OUT)
			b.pose.Waist, b.pose.Neck = { 3, 0, 2.4 }, { 4, -4, -3 }
			grab(b, "Right", DUST[1], DUST[2], DUST[3], { DUST[4], DUST[5], DUST[6] }, POLE)
			lapel(b)
		end
		local HIDE = {
			X = X, Out = OUT, Low = { -20, -1.28, 1.4, -62, 66 }, High = { -6, -0.58, 0.3, -8, 10 }, Look = 28,
			Hands = function(b: Body, _: number, shake: number) -- segura a cartola, e as penas tremem por cima
				onHead(b, "Right", 1.22, 5.3 + 0.04 * shake, -0.5, { 0, 0, 26 + 7 * shake })
				head(b, "Left", 1.0, 5.85 - 0.04 * shake, -0.4, { 1, 0.1, -0.2 })
			end,
		}
		styles.Antiquario = {
			Idle = function(b: Body, u: number)
				local t = u * 8
				local clean = during(t, 0.14, 1.52, 0.3)
				local rub = wave(3 * (t - 0.4)) * during(t, 0.42, 1.36, 0.12)
				local stare = during(t, 1.5, 2.5, 0.26) -- chega perto e examina
				local eek = track(t, { { 2.4, 0 }, { 2.52, 1 }, { 3.0, 0.8 }, { 3.5, 0 } })
				local curl = during(t, 3.4, 4.56, 0.26)
				local nod = track(t, { { 4.4, 0 }, { 5.0, 0.42 }, { 5.12, 0.3 }, { 5.7, 1 }, { 6.72, 1.06 }, { 6.82, 0 } })
				local alone = during(t, 5.1, 6.76, 0.3) -- o braço espana sozinho
				local swing = wave(0.95 * (t - 5.1)) * alone
				local wake = track(t, { { 6.72, 0 }, { 6.84, 1 }, { 7.12, 0.7 }, { 7.6, 0 } })
				local look = track(t, { { 6.9, 0 }, { 7.04, 1 }, { 7.22, 1 }, { 7.4, -0.8 }, { 7.6, 0 } })
				local s = track(t, { { 0, -0.8 }, { 0.5, 0.4 }, { 1.5, 0 }, { 2.4, 0 }, { 3.4, 0.7 }, { 4.5, 0.7 }, { 5.6, -0.9 }, { 6.7, -1 }, { 6.9, 0 }, { 7.5, -0.3 }, { 8, -0.8 } })
				local peer = wave(1.1 * (t - 1.7)) * during(t, 1.7, 2.44, 0.14)
				b.pose.Root = { 0, 0, 2.6 * s - 3 * nod, 0.06 * s, -0.055 - 0.05 * stare + 0.03 * eek - 0.13 * nod + 0.12 * hill(t, 6.74, 7.0), -0.05 * stare + 0.05 * eek }
				b.pose.Waist = {
					3 + 4 * clean - 19 * stare + 13 * eek + 4 * curl - 15 * nod + 9 * wake, -5 * clean + 5 * peer + 3 * swing, -3 * s - 5 * nod + 3 * swing,
				}
				b.pose.Neck = {
					4 + 8 * clean + 7 * stare + 4 * eek + 7 * curl - 25 * nod + 4 * wave(0.95 * (t - 5.1) + 0.2) * alone + 7 * wake,
					-4 + 8 * clean + 3 * rub + 13 * peer + 10 * curl + 4 * nod + 24 * look, -3 - 6 * clean - 13 * peer + 6 * eek + 9 * curl + 13 * nod,
				}
				planted(b, X, OUT)
				local hop = 0.18 * hill(t, 6.74, 7.0)
				if hop > 0 then
					Rig.foot(b, "Right", X, hop * b.tall, -b.toe, -14 * hop / 0.18, OUT)
					Rig.foot(b, "Left", -X, hop * b.tall, -b.toe, -14 * hop / 0.18, OUT)
				end
				-- o espanador: no monóculo, parado no susto, espana o balcão dormindo e voa quando ele acorda
				carried(b, "Right", t, {
					{ 0, table.unpack(DUST) }, { 0.1, table.unpack(DUST) }, { 0.44, table.unpack(GLASS) }, { 1.36, table.unpack(GLASS) }, { 1.76, 1.36, 3.4, -1.1, 4, 0, 28 }, { 2.4, 1.36, 3.4, -1.1, 4, 0, 28 }, { 2.56, 1.62, 4.2, -0.7, 10, 0, 36 },
					{ 3.0, 1.58, 4.1, -0.75, 10, 0, 34 }, { 3.6, table.unpack(DUST) }, { 4.6, table.unpack(DUST) }, { 5.3, 1.02, 3.9, -1.5, -66, 0, 0 }, { 6.72, 1.02, 3.9, -1.5, -66, 0, 0 }, { 6.86, 1.56, 4.75, -0.7, 4, 0, 18 },
					{ 7.2, 1.5, 4.5, -0.8, 4, 0, 18 }, { 7.7, table.unpack(DUST) }, { 8, table.unpack(DUST) },
				}, POLE)
				over(b, during(t, 0.4, 1.4, 0.12), function(o: Body)
					grab(o, "Right", GLASS[1] - 0.07 * rub, GLASS[2] + 0.16 * rub, GLASS[3], { GLASS[4], 0, GLASS[6] - 9 * rub }, POLE)
				end)
				over(b, alone, function(o: Body)
					grab(o, "Right", 0.98 + 0.5 * swing, 3.88, -1.5, { -66, 0, 24 * swing }, POLE)
				end)
				-- a outra: na gola, no coração com o susto, na ponta do bigode, e pendurada no sono
				lapel(b)
				over(b, during(t, 2.4, 3.46, 0.14), function(o: Body)
					touch(o, "Left", 0.2, 3.3 + 0.07 * wave(2.6 * (t - 2.5)), -1.02, { 1, -0.3, 0.2 })
				end)
				over(b, curl, function(o: Body)
					local c = 2 * math.pi * 1.7 * (t - 3.6)
					head(o, "Left", 1.52 + 0.1 * math.cos(c), 4.95 + 0.1 * math.sin(c), -0.98, { 1, -0.5, 0.1 })
				end)
				over(b, during(t, 4.7, 6.8, 0.4), function(o: Body)
					hand(o, "Left", 1.3, 2.72, -0.4, { 1, -0.2, 0.6 })
				end)
				over(b, during(t, 6.72, 7.5, 0.12), function(o: Body)
					hand(o, "Left", 1.72, 4.3, -0.6, { 0.8, -0.8, 0.5 }, { 12, 0, 0 })
				end)
			end,
			-- a reverência de mordomo: o espanador atravessa o peito e a cartola quase cai
			Greet = function(b: Body, u: number)
				local t = u * 1.6
				local bow = track(t, { { 0.06, 0 }, { 0.5, 1 }, { 0.94, 1 }, { 1.4, 0 } })
				local k = during(t, 0.03, 1.56, 0.3)
				rest(b, -0.8 + 0.8 * k, X, OUT)
				b.pose.Root[5] -= 0.05 * bow
				b.pose.Waist = { 3 - 27 * bow, 0, 2.4 * (1 - k) }
				b.pose.Neck = { 4 - 7 * bow + 12 * hill(t, 0.98, 1.5), -4 + 4 * k, -3 + 3 * k + 4 * bow }
				planted(b, X, OUT)
				local x, y, z, tilt = between(DUST, { 0.3, 3.3, -1.5, 0, 0, -52 }, k)
				grab(b, "Right", x, y - 0.3 * bow, z, tilt, POLE)
				lapel(b)
				over(b, k, function(o: Body)
					hand(o, "Left", 1.82, 3.6, 0.1, { 0.7, -0.5, 0.6 }, { 18, 0, 0 })
				end)
			end,
			Scare = scare(home, hidden(HIDE), {
				High = 0.42, X = X, Out = OUT,
				Pose = function(b: Body, u: number)
					grab(b, "Right", 1.66, 4.95, -0.5, { 8, 0, 22 + 14 * wave(3 * u) }, { 1, 0, 0.3 })
					hand(b, "Left", 1.6, 5.2, -0.45, { 1, 0, 0.3 }, { 12, 0, 0 })
				end,
			}),
			Hide = hidden(HIDE),
			Peek = peek(HIDE),
			Rise = rise(HIDE, home, function(b: Body) -- a cartola no lugar (o rato que mora nela não gosta)
				head(b, "Left", 1.02, 5.95, -0.45, { 1, 0.1, 0 })
			end),
			Plan = {
				Idle = { Length = 8, Beats = { { 0.42, 4 }, { 1.4, 21 }, { 1.76, 4 }, { 2.4, 8 }, { 2.6, 3 }, { 3.5, 7 }, { 4.6, 13 }, { 5.2, 5 }, { 6.72, 10 }, { 7.0, 5 }, { 7.6, 6 }, { 8, 3 } } },
				Greet = { Length = 1.6 },
			},
		}
	end

	-- SEU TROCO (Moeda Forte): molha o dedo na língua, conta as notas, molha de novo, conta mais três e... se perde. Olha para o teto fazendo conta, coça a careca, bate o maço
	-- no balcão e começa outra vez. Ombro a 4,1 e pescoço a 4,4; a boca fica a 4,8 e o maço, de 0 a 1 acima da mão
	do
		local X, OUT = 0.5, 10
		local WAD = { 0.56, 3.34, -1.6, -6, 0, 2 } -- longe do queixo, para a nota de cima aparecer inteira
		local READY = { 0.3, 4.28, -1.84 } -- o dedo parado em cima do maço
		local LICK = { 0.12, 4.68, -1.42 }
		local function home(b: Body)
			rest(b, 0.4, X, OUT)
			b.pose.Waist, b.pose.Neck = { -3, 0, -1.4 }, { 6, 6, 2 } -- de queixo em pé: a viseira não pode tampar os óculos de quem olha de cima
			grab(b, "Left", WAD[1], WAD[2], WAD[3], { WAD[4], WAD[5], WAD[6] })
			hand(b, "Right", READY[1], READY[2], READY[3], { 1, -0.6, 0.2 })
		end
		local HIDE = {
			X = X, Out = OUT, Low = { -20, -1.3, 1.4, -34, -6 }, High = { -6, -0.68, 0.36, -8, 10 }, Look = 26,
			Hands = function(b: Body, _: number, shake: number) -- o maço em cima da careca, e a outra mão segura o maço
				onHead(b, "Left", 0.94, 6.0 - 0.04 * shake, -0.5, { 0, 0, -58 })
				head(b, "Right", 0.88, 6.15 + 0.04 * shake, -0.5, { 1, 0.1, -0.2 })
			end,
		}
		local NOTES = { 0.86, 1.12, 1.38, 1.64, 1.9, 2.82, 3.14, 3.5 } -- quando o dedo passa cada nota (s)
		styles.Cambio = {
			Idle = function(b: Body, u: number)
				local t = u * 8
				local lick = during(t, 0.14, 0.72, 0.2) + during(t, 2.06, 2.66, 0.2)
				local flip = 0
				for _, at in NOTES do
					flip = math.max(flip, track(t, { { at - 0.11, 0 }, { at, 1 }, { at + 0.15, 0 } }))
				end
				local lost = during(t, 3.6, 5.5, 0.3) -- "foi sete... ou foi oito?"
				local which = track(t, { { 3.8, 0 }, { 4.05, 1 }, { 4.4, 1 }, { 4.68, -1 }, { 5.02, -1 }, { 5.3, 0 } })
				local scratch = during(t, 4.5, 5.56, 0.22)
				local sigh = during(t, 5.46, 6.4, 0.28)
				local tap = math.max(1 - smooth(math.abs(t - 6.62) / 0.13), 1 - smooth(math.abs(t - 6.94) / 0.13))
				local square = during(t, 6.26, 7.3, 0.24)
				local s = track(t, { { 0, 0.4 }, { 1.4, -0.3 }, { 3.5, 0.2 }, { 4.05, 1 }, { 4.4, 1 }, { 4.7, -1 }, { 5.1, -1 }, { 5.8, 0.2 }, { 7.2, -0.2 }, { 8, 0.4 } })
				b.pose.Root = { 0, 0, 2.6 * s, 0.06 * s, -0.05 - 0.02 * flip + 0.03 * lost - 0.11 * sigh - 0.03 * tap, 0 }
				b.pose.Waist = { -3 - 2 * flip + 5 * lost - 7 * sigh - 5 * square, 4 * which, -3.4 * s }
				b.pose.Neck = {
					6 + 2 * lick - 2 * flip + 10 * lost - 3 * sigh + 3 * square, 6 - 3 * lick + 13 * which - 5 * lost + 17 * wave(1.3 * (t - 5.6)) * during(t, 5.6, 6.36, 0.14), 2 + 4 * lick + 11 * which,
				}
				planted(b, X, OUT)
				-- o maço: perto do peito, abre um pouco a cada nota, desce no suspiro e bate no balcão para acertar
				carried(b, "Left", t, {
					{ 0, table.unpack(WAD) }, { 3.6, table.unpack(WAD) }, { 4.0, 0.7, 3.6, -1.4, 6, 0, 8 }, { 5.4, 0.7, 3.6, -1.4, 6, 0, 8 }, { 5.8, 0.74, 3.36, -1.36, 6, 0, 14 }, { 6.3, 0.6, 3.6, -1.52, 0, 0, 0 }, { 7.1, 0.6, 3.6, -1.52, 0, 0, 0 },
					{ 7.6, table.unpack(WAD) }, { 8, table.unpack(WAD) },
				})
				over(b, tap, function(o: Body)
					grab(o, "Left", 0.6, 3.36, -1.52, { 0, 0, 0 })
				end)
				-- o dedo: na língua, na nota, para o lado; conta no ar, coça a careca e ajuda a acertar o maço
				hand(b, "Right", READY[1] + 0.3 * flip, READY[2] - 0.12 * flip, READY[3] - 0.16 * flip, { 1, -0.6, 0.2 }, { 12 * flip, 0, -26 * flip })
				over(b, math.min(1, lick), function(o: Body)
					hand(o, "Right", LICK[1], LICK[2] + 0.06 * wave(3 * t), LICK[3], { 1, -0.7, 0.1 })
				end)
				over(b, during(t, 3.62, 4.7, 0.24), function(o: Body)
					hand(o, "Right", 1.42, 4.9 + 0.13 * wave(2.6 * (t - 3.7)), -1.05, { 0.8, -1, 0.3 }, { 6, 0, 0 })
				end)
				over(b, scratch, function(o: Body)
					head(o, "Right", 0.66, 6.55 + 0.1 * wave(4.4 * (t - 4.5)), -0.12, { 1, 0.1, 0 })
				end)
				over(b, sigh, function(o: Body)
					touch(o, "Right", 1.24, 2.95, -0.75, { 1, -0.3, 0.5 })
				end)
				over(b, square, function(o: Body)
					hand(o, "Right", -0.16, 4.2 - 0.24 * tap, -1.56, { 1, -0.6, 0.1 })
				end)
			end,
			-- "não, não, não": abraça o maço, vira o ombro e balança o dedo; depois se lembra de que é freguês
			Greet = function(b: Body, u: number)
				local t = u * 1.5
				local k = during(t, 0.03, 1.46, 0.24)
				local no = wave(2.7 * (t - 0.3)) * during(t, 0.3, 1.02, 0.1)
				local ok = hill(t, 1.0, 1.44)
				rest(b, 0.4 - 1.2 * k, X, OUT)
				b.pose.Root[2] = -11 * k
				b.pose.Waist = { -3 + 5 * k, -9 * k, -1.4 + 3 * k }
				b.pose.Neck = { 6 - 3 * k - 6 * ok, 6 + 10 * k + 9 * no, 2 - 6 * k }
				planted(b, X, OUT)
				grab(b, "Left", WAD[1], WAD[2], WAD[3], { WAD[4], WAD[5], WAD[6] })
				over(b, k, function(o: Body)
					local x, y, z = spot(o, "Left", { 0.34, 3.62, -1.0 })
					grab(o, "Left", x, y, z, { 8, 0, -30 })
				end)
				hand(b, "Right", READY[1], READY[2], READY[3], { 1, -0.6, 0.2 })
				over(b, k, function(o: Body)
					hand(o, "Right", 1.3 + 0.16 * no, 4.95, -1.2, { 0.8, -1, 0.3 }, { 4, 0, 24 * no })
				end)
			end,
			Scare = scare(home, hidden(HIDE), {
				High = 0.46, X = X, Out = OUT,
				Pose = function(b: Body, u: number)
					hand(b, "Right", 1.58, 5.7, -0.5 + 0.1 * wave(3 * u), { 1, 0, 0.3 }, { 14, 0, 0 })
					grab(b, "Left", 1.5, 5.4, -0.5, { 6, 0, 30 + 16 * wave(3 * u) }, { 1, 0, 0.3 })
				end,
			}),
			Hide = hidden(HIDE),
			Peek = peek(HIDE),
			Rise = rise(HIDE, home, function(b: Body) -- os óculos no nariz, com o dedo
				head(b, "Right", 0.3, 5.5, -1.5, { 1, -0.5, 0.1 })
			end),
			Plan = {
				Idle = { Length = 8, Beats = { { 0.72, 7 }, { 2.06, 26 }, { 2.66, 6 }, { 3.66, 14 }, { 4.5, 7 }, { 5.56, 12 }, { 6.4, 6 }, { 7.1, 8 }, { 8, 4 } } },
				Greet = { Length = 1.5 },
			},
		}
	end

	return styles
end
