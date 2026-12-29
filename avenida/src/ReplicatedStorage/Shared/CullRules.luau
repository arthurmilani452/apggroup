--[[
	CullRules: as contas puras do corte de modelos 3D com "gráficos baixos" (StarterPlayerScripts/ModelCull, Config.LowGfx). Sem
	serviços do Roblox: o Lune testa (cull_spec).
	  • Cullable(attrs)                 -> a âncora pode sumir da tela? Tem o atributo Model3D (o nome do modelo) e nenhuma peça
	                                       que se mexe (Pivot_<Rótulo>: a roda-gigante, o relógio, o semáforo, a lona do
	                                       trampolim, os itens das vitrines...). Essas ficam sempre: a Vida no mapa e o FX guardam
	                                       o pivô parado delas. Só com o atributo CullMoves a que se mexe também some: quem a anima
	                                       guarda as peças, e acha de novo as que voltarem (o Barão Toucinho, CodePig; o
	                                       holograma e o holofote no telhado de um prédio, que sem ele ficariam no ar).
	  • Range(size, cfg)                -> até onde a âncora aparece: cfg.ModelCullRange, ou cfg.SizeFactor vezes o tamanho do
	                                       modelo (o maior lado, em studs; nil se o modelo ainda não chegou), o que for maior.
	                                       O atributo CullSize da âncora faz as vezes do tamanho, se for maior que ele: as torres
	                                       da tirolesa, que seguram um cabo de 220 studs (o cabo nunca some).
	  • Rule(size, low, at, crowd)      -> com que números esta âncora some agora: o miúdo (até Config.Details.Size), sempre os do
	                                       Config.Details; o resto, os do Config.LowGfx com gráficos baixos, e nil (nunca some)
	                                       com os normais. O modelo que ainda não chegou (size nil) não é miúdo. `at` = o atributo
	                                       CullAt da âncora, do que fica DENTRO de uma loja ou de um vagão: aparece só a até `at`
	                                       studs da câmera, com qualquer gráfico e qualquer tamanho. `crowd` = um grandão está na
	                                       rua (ModelCull.Crowd): o miúdo some mais perto, a Config.Details.Crowd. `low` também
	                                       pode ser a tabela a usar no lugar do Config.LowGfx (o segundo degrau dele, ou a
	                                       distância que ainda está fechando).
	  • Hidden(dx, dz, size, was, cfg, lead, keep) -> a âncora fica escondida agora? (dx, dz) vai da câmera até a âncora, no chão;
	                                       was = escondida antes. Com histerese: aparece a até Range, some só passando de
	                                       Range + cfg.CullMargin; entre os dois fica como estava (não pisca na borda). lead =
	                                       aparece esses studs antes (Lead); keep = e some esses studs depois (o maior lead que
	                                       há: quem corre e para bem na beira não faz ninguém piscar).
	  • Lead(dx, dz, vx, vz, cfg)       -> quantos studs antes ela aparece para quem corre a (vx, vz) studs/s: o que ele vai andar
	                                       na direção dela em cfg.Lead segundos, no máximo cfg.LeadMax (Config.CullSmooth).
	  • Low(touch, more)                -> a tabela dos gráficos leves deste aparelho: a do celular (Config.LowGfx) ou a do
	                                       computador (Config.LowGfxDesk), ou o segundo degrau dela.
	  • See(p, steps)                   -> quanto aparece (0 a 1) quem está em p (0 a 1) do caminho de acender, em steps passos,
	                                       saindo e chegando devagar.
	  • Near(distance, was, cfg, low)   -> o miúdo de uma base (as peças Perto_ das esteiras e das máquinas de dinheiro) aparece agora? Até
	                                       cfg.Far studs da câmera (cfg.LowFar com gráficos baixos); was = aparecia antes, com a folga cfg.Margin.
	  • Shell(p)                        -> a peça em blocos é a casca quase invisível que colide (as paredes, o piso e o telhado
	                                       das lojas e a folha da porta, em Config.Combat.WallModelAlpha)? p = { Name,
	                                       CanCollide, Transparency }. A tela só a apaga para si (LocalTransparencyModifier): a
	                                       colisão e o tiro (no servidor) não mudam.
	  • Leftover(p)                     -> a peça da versão em blocos sobrou depois da troca pelo modelo 3D? Escondida, ela só
	                                       ocupa memória no celular (eram 6.400 no mapa): o Swaps (servidor) a apaga. Fica a que
	                                       ainda faz alguma coisa: colide, sente toque, tem atributo do jogo, segura letreiro, luz
	                                       ou ponto, ou é procurada pelo nome (KEEP). p = { Name, CanCollide, CanTouch,
	                                       Attributes = GetAttributes(), Children = { ClassName... } }.
]]

local Config = require(script.Parent.Config)

local CullRules = {}

-- peças em blocos que o jogo procura pelo nome: a Hitbox e a Anchor de toda âncora, a dobradiça e a folha da porta (ShopDoors), a tampa redonda do
-- asfalto (Tunnel e Jail: quem sai do túnel no Bairro ou da cadeia aparece nela) e a caixa da cerca falsa do labirinto (MazeFX)
local KEEP = { Hitbox = true, Anchor = true, Hinge = true, Panel = true, Manhole = true, Passagem = true }
-- atributos que só servem à versão em blocos (à noite quem acende é o clone, pelo NightGlow da âncora)
local BLOCK_ONLY = { NightGlow = true }
-- a forma da peça: vai embora com ela
local SHAPES = { SpecialMesh = true, BlockMesh = true, CylinderMesh = true }

function CullRules.Cullable(attrs: { [string]: any }): boolean
	if type(attrs.Model3D) ~= "string" then
		return false
	end
	if attrs.CullMoves == true then
		return true
	end
	for key in attrs do
		if string.sub(key, 1, 6) == "Pivot_" then
			return false
		end
	end
	return true
end

function CullRules.Range(size: number?, cfg: any): number
	local s = if type(size) == "number" and size == size and size > 0 then size else 0
	return math.max(cfg.ModelCullRange, s * cfg.SizeFactor)
end

-- a regra de cada distância de CullAt, guardada: o laço do ModelCull pergunta por ela o tempo todo
local rooms: { [number]: any } = {}
-- o miúdo enquanto um grandão está na rua
local CROWD = { ModelCullRange = Config.Details.Crowd, SizeFactor = Config.Details.SizeFactor, CullMargin = Config.Details.CullMargin }

function CullRules.Rule(size: number?, low: any, at: number?, crowd: boolean?): any?
	if type(at) == "number" and at > 0 then -- (NaN não é maior que zero)
		local room = rooms[at]
		if room == nil then
			room = { ModelCullRange = at, SizeFactor = 0, CullMargin = Config.Details.CullMargin }
			rooms[at] = room
		end
		return room
	end
	if type(size) == "number" and size > 0 and size <= Config.Details.Size then
		return if crowd then CROWD else Config.Details
	end
	return if low == true then Config.LowGfx elseif low then low else nil
end

function CullRules.Hidden(dx: number, dz: number, size: number?, was: boolean, cfg: any, lead: number?, keep: number?): boolean
	local far = CullRules.Range(size, cfg) + (if was then lead or 0 else cfg.CullMargin + (keep or 0))
	return dx * dx + dz * dz > far * far
end

function CullRules.Lead(dx: number, dz: number, vx: number, vz: number, cfg: any): number
	local far = math.sqrt(dx * dx + dz * dz)
	if not (far > 0) then
		return 0
	end
	return math.clamp((dx * vx + dz * vz) / far * cfg.Lead, 0, cfg.LeadMax)
end

function CullRules.Low(touch: boolean, more: boolean): any
	local own = if touch then Config.LowGfx else Config.LowGfxDesk
	return if more then own.More else own
end

function CullRules.See(p: number, steps: number): number
	local k = math.clamp(math.floor(p * steps + 1e-6) / steps, 0, 1)
	return k * k * (3 - 2 * k)
end

function CullRules.Near(distance: number, was: boolean, cfg: any, low: boolean?): boolean
	return distance <= (if low then cfg.LowFar else cfg.Far) + (if was then cfg.Margin else 0)
end

function CullRules.Shell(p: { Name: string, CanCollide: boolean, Transparency: number }): boolean
	if not p.CanCollide or p.Name == "Hitbox" or p.Name == "Anchor" then
		return false
	end
	return math.abs(p.Transparency - Config.Combat.WallModelAlpha) < 1e-3
end

export type Block = { Name: string, CanCollide: boolean, CanTouch: boolean, Attributes: { [string]: any }, Children: { string } }

function CullRules.Leftover(p: Block): boolean
	if KEEP[p.Name] or p.CanCollide or p.CanTouch then
		return false
	end
	for key in p.Attributes do
		if not BLOCK_ONLY[key] then
			return false
		end
	end
	for _, class in p.Children do
		if not SHAPES[class] then
			return false
		end
	end
	return true
end

return CullRules
