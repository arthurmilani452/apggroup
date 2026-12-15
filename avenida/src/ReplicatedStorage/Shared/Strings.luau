-- Todos os textos do jogo, em português e inglês. O servidor manda só a CHAVE; cada tela monta no seu idioma.
-- {nome} é trocado pelo valor (Locale.T("CHAVE", { nome = "Fulano" })). Toda chave existe em pt e en.
return {
	pt = {
		GAME_NAME = "AVENIDA DO ASSALTO",
		PLAY = "JOGAR",
		SKIP = "PULAR",
		SAVE_FAILED_KICK = "Não foi possível carregar seu progresso (os servidores do Roblox estão ocupados). Seu progresso está seguro, entre de novo!",
		SAVE_OTHER_SERVER_KICK = "Seu progresso foi carregado em outro servidor. Entre de novo!",
		DISABLED = "Ainda não disponível",
		NOT_FOR_SALE = "Não está à venda",
		OWNED = "Você já tem",
		NOT_OWNED = "Você ainda não tem essa arma",
		MAX_LEVEL = "Nível máximo",
		NEED_BLUEPRINT = "Precisa da Planta",
		NO_MONEY = "Dinheiro insuficiente",
		NO_PARTS = "Peças insuficientes",
	},
	en = {
		GAME_NAME = "HEIST AVENUE",
		PLAY = "PLAY",
		SKIP = "SKIP",
		SAVE_FAILED_KICK = "Couldn't load your save (Roblox servers are busy). Your progress is safe, please rejoin!",
		SAVE_OTHER_SERVER_KICK = "Your progress was loaded in another server. Please rejoin!",
		DISABLED = "Not available yet",
		NOT_FOR_SALE = "Not for sale",
		OWNED = "You already own this",
		NOT_OWNED = "You don't own this weapon yet",
		MAX_LEVEL = "Max level",
		NEED_BLUEPRINT = "Blueprint needed",
		NO_MONEY = "Not enough money",
		NO_PARTS = "Not enough parts",
	},
}
