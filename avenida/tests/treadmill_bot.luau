-- Quem joga certinho os seis mini-jogos da esteira, para os testes (o treadmill_referee_spec e o tools/smoke/esteira_jogos_check): não é um spec.
--   local Bot = luau.load(fonte)()(Play)
--   Bot.Next(game, presses) -> press?     o próximo toque ({ T, V }), sabendo os que ele já deu
--   Bot.Plan(game) -> { press }           todos os toques do jogo perfeito, na ordem
return function(Play: any): any
	local Bot = {}

	-- a hora boa de cada coisa: um pouco antes de ela chegar; na CHINELADA!, com a cabeça bem para fora
	local LEAD = { Hop = 0.25, Laser = 0.25, Catch = 0.3 }

	function Bot.Next(game: any, presses: { any }): any
		local last = presses[#presses]
		if game.Kind == "Safe" or game.Kind == "Stack" then
			local run = Play.Run(game, presses)
			local item = game.Items[run.Stage]
			-- o meio do verde, ou a sacola bem em cima da pilha, que está sempre no meio
			return if item then { T = run.Since + (if game.Kind == "Safe" then item.Aim else math.pi / 2) / item.Speed, V = 0 } else nil
		end
		local after, lane = if last then last.T + 1e-3 else 0, if last then last.V else 0
		for _, item in game.Items do
			local at = if game.Kind == "Slap" then item.At + item.Stay * 0.5 else item.At - LEAD[game.Kind]
			if at > after and not item.Bad and (game.Kind ~= "Catch" or item.Lane ~= lane) then
				return { T = at, V = item.Lane }
			end
		end
		return nil
	end

	function Bot.Plan(game: any): { any }
		local presses = {}
		while true do
			local press = Bot.Next(game, presses)
			if not press then
				return presses
			end
			assert(Play.Accept(game, presses, press.T, press.V), "o toque certo tem de valer")
		end
	end

	return Bot
end
