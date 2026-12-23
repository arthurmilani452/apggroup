# Avenida do Assalto: cinco lojinhas (plano curto)

**Objetivo:** cinco lojas pequenas para roubar, uma por zona, mais rápidas e que pagam menos que a loja grande da mesma zona:
Padaria (Bairro), Sorveteria (Praia), Brinquedos (Deserto), Arcade (Cidade Neon) e Relojoaria (Bairro Nobre). As cinco lojas grandes, o
Museu e o tutorial (que começa na Pastelaria) não mudam.

## Decisões

- **Tipo próprio.** `Config.SmallShops` (uma linha por lojinha, no formato de `Config.Shops`) e `Config.SmallShop` (o que é igual nas cinco).
  O prédio fica em `Workspace.SmallShops.<Id>`: quem supõe "uma loja por zona" (HUD, arcos, seguranças, portas, tutorial, cena de loja nova)
  continua lendo só `Config.Shops` e `Workspace.Shops`.
- **Uma porta de entrada para os números:** `Shared/ShopBook.luau` acha a definição, a pasta e o estoque por rodada de qualquer estabelecimento.
  Shops, Loot, ShopStock, Drops, Carry e Police passam a perguntar a ele; o código do assalto é o mesmo para loja grande e lojinha.
- **Estoque:** o relógio de 5 minutos é o mesmo; a lojinha aguenta 2 roubos de caixa por rodada (a grande, 3). `StockRules.New/Roll` ganham um
  último argumento opcional (o "cheio" de cada loja).
- **Itens:** 3 por lojinha (Comum, Raro, Épico). `Shared/SmallLootSpots.luau`, gerado pelo `build.py`, separado do `LootSpots.luau`. Loja sem
  lugar de Lendário não entra no sorteio nem no aviso do Lendário.
- **Alcance do E:** 7 studs dentro da lojinha (10 nas grandes): o prédio é pequeno e ninguém pega nada pela parede.
- **Celular:** `HeistBook.All()` traz as lojinhas; `HeistBook.List()` e a sugestão (`Pick`) continuam só com os golpes de hoje.

## Números (partida, em `Config.SmallShops`)

| Lojinha | Zona | Dinheiro | Segurar | Reabre | Arma | Pode cair |
|---|---|---|---|---|---|---|
| Padaria | 1 | 35 (Pastelaria 60) | 1,8 s (3) | 20 s | Soco | Decodificador Comum 3% (5%) |
| Sorveteria | 2 | 165 (Quiosque 300) | 2,4 s (4) | 40 s | Chinelo | Comum 10% (15%), 1 Peça 50% (100%) |
| Brinquedos | 3 | 800 (Posto 1.500) | 3,6 s (6) | 60 s | Taco de Madeira | Comum 15% (25%), 1 Peça 60% (100%, 2) |
| Arcade | 4 | 4.400 (Eletrônicos 8.000) | 4,8 s (8) | 90 s | Pé de Cabra | Comum 15% (Raro 15%), 2 Peças 60% (100%, 3) |
| Relojoaria | 5 | 22.000 (Joalheria 40.000) | 6 s (10) | 120 s | Estilingue | Comum 20% (Raro 25%) |

Trava (`smallshops_spec`): por minuto, a lojinha nunca paga mais que a grande da zona, em cinco contas: por segundo segurando, um roubo a cada
"reabre", com a corrida até a praça, a rodada inteira de caixa e a rodada inteira de caixa e itens.

## Mapa

Prédio de blocos 36 x 13 x 28, a frente a 28 studs do meio da rua (4 de calçadinha; o toldo não passa por cima da calçada). O lugar é escolhido
onde sai menos enfeite; `builder/small_shops.py` monta depois dos biomas, não sorteia nada e tira só o enfeite da tabela `CLEAR`:

| Lojinha | X (meio) | Lado | Enfeite que sai |
|---|---|---|---|
| Padaria | 113,5 | − | uma casinha com cerca viva e caixa de correio, um banco da calçada |
| Sorveteria | 272 | + | um coqueiro, um guarda-sol com cadeira |
| Brinquedos | 500,5 | − | uma lixeira |
| Arcade | 672 | + | uma barraca de lanche |
| Relojoaria | 980,5 | − | três balaústres, uma fonte, uma palmeira, uma lixeira, um toco |

Modelos do contrato (telhado, fachada, móveis, itens) entram pelo Swaps; sem eles aparece a versão em blocos. Enquanto não chegam, a conta de
triângulos usa o máximo do contrato (6.600 por lojinha).

## Etapas e arquivos

1. **Regras:** Config, `ShopBook`, `StockRules`, `LootRules`, `Drops`, `HeistBook`, `RouteRules`, `Strings`; `tests/smallshops_spec.luau`.
2. **Mapa:** `builder/small_shops.py`, `world.py`, `build.py`, `TerrainPlan`; `tests/test_lojinhas.py` (terreno livre, porta livre, alcance pela
   parede, peças, triângulos, o resto do mapa igual).
3. **Servidor:** Shops, ShopStock, Loot, Carry, Police; `tools/smoke/smallshops_check.py` (roubo até a entrega nas cinco, estoque, recusas).
4. **Telas:** PhonePanel, RouteGuide, Wayfinder, WorldSigns, Hud, RobberyFX, SoundFX.
5. **Fotos e docs:** folhas 78 (rua) e 79 (dentro), LEIA-ME, GDD.
