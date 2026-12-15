-- Todos os textos do jogo, em português e inglês. O servidor manda só a CHAVE; cada tela monta no seu idioma.
-- {nome} é trocado pelo valor (Locale.T("CHAVE", { nome = "Fulano" })). Toda chave existe em pt e en.
return {
	pt = {
		GAME_NAME = "AVENIDA DO ASSALTO",
		PLAY = "JOGAR",
		SKIP = "PULAR",
		SAVE_FAILED_KICK = "Não foi possível carregar seu progresso (os servidores do Roblox estão ocupados). Seu progresso está seguro, entre de novo!",
		SAVE_OTHER_SERVER_KICK = "Seu progresso foi carregado em outro servidor. Entre de novo!",
	},
	en = {
		GAME_NAME = "HEIST AVENUE",
		PLAY = "PLAY",
		SKIP = "SKIP",
		SAVE_FAILED_KICK = "Couldn't load your save (Roblox servers are busy). Your progress is safe, please rejoin!",
		SAVE_OTHER_SERVER_KICK = "Your progress was loaded in another server. Please rejoin!",
	},
}
