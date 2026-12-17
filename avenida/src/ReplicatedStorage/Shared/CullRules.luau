--[[
	CullRules: as contas puras do corte de modelos 3D com "gráficos baixos" (StarterPlayerScripts/ModelCull, Config.LowGfx). Sem
	serviços do Roblox: o Lune testa (cull_spec).
	  • Cullable(attrs)                 -> a âncora pode sumir da tela? Tem o atributo Model3D (o nome do modelo) e nenhuma peça
	                                       que se mexe (Pivot_<Rótulo>: a roda-gigante, o relógio, o semáforo, a lona do
	                                       trampolim, os itens das vitrines...). Essas ficam sempre: a Vida no mapa e o FX guardam
	                                       o pivô parado delas.
	  • Range(size, cfg)                -> até onde a âncora aparece: cfg.ModelCullRange, ou cfg.SizeFactor vezes o tamanho do
	                                       modelo (o maior lado, em studs; nil se o modelo ainda não chegou), o que for maior.
	  • Hidden(dx, dz, size, was, cfg)  -> a âncora fica escondida agora? (dx, dz) vai da câmera até a âncora, no chão; was =
	                                       escondida antes. Com histerese: aparece a até Range, some só passando de
	                                       Range + cfg.CullMargin; entre os dois fica como estava (não pisca na borda).
	  • Shell(p)                        -> a peça em blocos é a casca quase invisível que colide (as paredes, o piso e o telhado
	                                       das lojas e a folha da porta, em Config.Combat.WallModelAlpha)? p = { Name,
	                                       CanCollide, Transparency }. A tela só a apaga para si (LocalTransparencyModifier): a
	                                       colisão e o tiro (no servidor) não mudam.
]]

local Config = require(script.Parent.Config)

local CullRules = {}

function CullRules.Cullable(attrs: { [string]: any }): boolean
	if type(attrs.Model3D) ~= "string" then
		return false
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

function CullRules.Hidden(dx: number, dz: number, size: number?, was: boolean, cfg: any): boolean
	local range = CullRules.Range(size, cfg)
	local d2 = dx * dx + dz * dz
	if was then
		return d2 > range * range
	end
	local far = range + cfg.CullMargin
	return d2 > far * far
end

function CullRules.Shell(p: { Name: string, CanCollide: boolean, Transparency: number }): boolean
	if not p.CanCollide or p.Name == "Hitbox" or p.Name == "Anchor" then
		return false
	end
	return math.abs(p.Transparency - Config.Combat.WallModelAlpha) < 1e-3
end

return CullRules
