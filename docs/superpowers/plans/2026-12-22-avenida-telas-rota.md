# Telas, lote 3: rota, celular, HUD e Ajustes

**Objetivo:** quem joga sempre sabe para onde ir: qual golpe fazer agora e, com o malote, por onde fugir.

**Pedido:** "Começar as telas" (22/12/2026), sobre a proposta "as telas da rota de fuga e do celular do jogo", em cópia separada, publicando só com o "sim" do dono.

## Limites

- Só tela. Nada de prêmio, tempo, distância, polícia, save ou servidor.
- Texto de pelo menos 12 px reais e toque de pelo menos 45 px no celular deitado (750 x 381).
- Português e inglês. "Menos movimento" tira a animação, não a informação.

## Partes

| Parte | Arquivos | Prova |
|---|---|---|
| Regras do caminho e da lista de golpes | `Shared/RouteRules`, `Shared/HeistBook`, `Config.Route` | `tests/route_spec`, `tests/heistbook_spec` |
| Setas e marco, iguais no tutorial e no jogo | `Wayfinder`, `TutorialUI` | `screens_check` |
| Cartão da rota: nome, metros, agulha, malote, polícia, chegada | `RouteGuide` | `screens_check` |
| Celular: seis golpes, Minha base e Ferro-Velho | `PhonePanel`, `PanelKit` (moldura) | `screens_check` |
| Botões do canto com desenho e chaves de deslizar | `Hud`, `SettingsPanel`, `art/icones_base.py` | `screens_check` |

## Antes de publicar (cada um pede um "sim")

1. Enviar os quatro desenhos ao grupo do Roblox e esperar a aprovação.
2. Publicar o lugar e conferir no ar.
3. Enviar o código ao GitHub.
