--!strict
--[[
	Crew (ModuleScript em ReplicatedStorage > Shared): quem é cada policial e cada segurança feito no Blender. Lógica pura, testada no Lune; usam o servidor
	(GuardBody, que monta o corpo; Guards e Police, que mandam nele) e a tela (GuardLife, que o anima).
	Cada turma tem uma ficha no Config (Crew.Looks, no formato do Config.RivalLook) e um módulo com o jeito de cada um (Crew.Clips). Na ficha, Kind diz de quem é o
	corpo: o tipo do segurança no Config.Guards, "Extra" (o reforço da câmera) ou o Id do policial.
	  Crew.For(config, kind, n) -> (nome da ficha, número da pessoa)?   o n-ésimo daquele tipo: quem tem mais de um corpo vai revezando
	  Crew.Find(config, id)     -> (pessoa, nome da ficha)?
	  Crew.Own(person, name)    -> o nome do clipe dela no lugar do que todo mundo usa ("Punch" -> "PolNovatoSwingA"), ou nil
	  Crew.Pick(state)          -> o que o corpo faz agora ("Idle", "Walk", "Run", "Tired") quando nada mais manda nele
	E o tempo no chão, que é o do Config.GuardAI.DownTime (a briga não muda): fica sentado, levanta e volta a pé, sem bater em ninguém.
	  Crew.Down(cfg, total)       -> quantos segundos sentado
	  Crew.Pace(cfg, dist, left)  -> a que velocidade volta, para chegar antes de acabar o tempo
]]

local Crew = {}

Crew.Looks = { "PoliceLook", "StaffLook", "EliteLook" }
Crew.Clips = { PoliceLook = "PoliceClips", StaffLook = "StaffClips", EliteLook = "EliteClips" }

-- o clipe de todo mundo -> o jeito dele (dois = um de cada vez)
local OWN: { [string]: { string } } = {
	Punch = { "SwingA", "SwingB" }, Dizzy = { "Fall" }, Slip = { "Fall" }, Panic = { "Panic" }, Shout = { "Shout" },
	DiveReady = { "Ready" }, Dive = { "Fly" }, DiveDown = { "Down" }, Brace = { "Brace" }, Pant = { "Pant" },
}

export type State = { Speed: number, Chasing: boolean, Tired: boolean, Now: string? }

function Crew.For(config: any, kind: string, n: number): (string?, number?)
	local list: { { any } } = {}
	for _, name in Crew.Looks do
		local look = config[name]
		for k, person in if look then look.People else {} do
			if person.Kind == kind then
				table.insert(list, { name, k })
			end
		end
	end
	local row = list[(n - 1) % math.max(1, #list) + 1]
	if not row then
		return nil, nil
	end
	return row[1], row[2]
end

function Crew.Find(config: any, id: any): (any?, string?)
	for _, name in Crew.Looks do
		local look = config[name]
		for _, person in if look then look.People else {} do
			if person.Id == id then
				return person, name
			end
		end
	end
	return nil, nil
end

-- turn = quantas vezes já bateu (um golpe de cada jeito)
function Crew.Own(kinds: { [string]: any }, name: string, turn: number): string?
	local list = OWN[name]
	local kind = if list then list[(turn - 1) % #list + 1] else nil
	return if kind and kinds[kind] then kind else nil
end

-- studs/s. Entre um e outro há uma folga: a velocidade oscilando em volta de um limite não fica trocando de passo
local MOVE, RUN, SLACK = 0.9, 12.5, 0.5

function Crew.Pick(s: State): string
	local moving = s.Now == "Walk" or s.Now == "Run"
	if s.Speed ~= s.Speed or s.Speed < MOVE + (if moving then -SLACK else SLACK) then
		return if s.Tired then "Tired" else "Idle"
	end
	local fast = RUN + (if s.Now == "Run" then -3 * SLACK else 3 * SLACK)
	return if s.Speed >= fast or (s.Chasing and s.Speed >= RUN - 4) then "Run" else "Walk"
end

function Crew.Down(cfg: any, total: number): number
	return total * cfg.Sit
end

function Crew.Pace(cfg: any, dist: number, left: number): number
	return math.clamp(dist / math.max(0.5, left - cfg.Spare), cfg.Speed, cfg.Fast)
end

return Crew
