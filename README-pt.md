# Chess Auto Battle ♞

Duas IAs jogam uma partida completa de xadrez uma contra a outra —
do primeiro lance até o xeque-mate, empate por afogamento ou empate
por regra — usando só a biblioteca padrão do Python e um único
arquivo HTML autocontido.

Assista no terminal, numa janela do computador ou no navegador.
Sem contas, sem servidores, sem som, sem arquivos externos.

## O que ele faz

- **Um motor de xadrez completo escrito do zero** (sem `python-chess`,
  sem bibliotecas externas): lances legais de todas as peças, xeque,
  xeque-mate, afogamento, roque dos dois lados, en passant, promoção
  do peão, regra dos 50 lances, repetição tripla e empate por
  material insuficiente.
- **Uma IA de verdade**: minimax com poda alfa-beta (profundidade
  configurável), avaliação por material e tabelas de posição das
  peças, e desempate aleatório — cada partida é diferente.
- **Três formas de assistir**:
  - Terminal: tabuleiro animado em Unicode (`python main.py`)
  - Janela no computador: GUI em tkinter com play/pause, velocidade
    e passo a passo (`python gui.py`)
  - Navegador: abra o `index.html` — tabuleiro realista de madeira/
    mármore com destaque de lances, pontos de lances legais,
    bandejas de peças capturadas, histórico de lances e banner de
    resultado. Sem build, sem internet.

## Regras cobertas

| Regra | Status |
| --- | --- |
| Lances legais de todas as peças | ✅ |
| Xeque / xeque-mate / afogamento | ✅ |
| Roque (curto e longo, das duas cores) | ✅ |
| En passant | ✅ |
| Promoção do peão (dama, torre, bispo, cavalo) | ✅ |
| Regra dos 50 lances | ✅ |
| Repetição tripla | ✅ |
| Material insuficiente (R vs R, R+B vs R, R+C vs R) | ✅ |
| Notação algébrica (SAN) com `+`, `#`, `O-O`, `x`, `=` | ✅ |

## Como assistir a uma partida

### Terminal (Python)

```bash
python main.py                 # uma partida, profundidade 2, 0,6s por lance
python main.py --depth 3       # jogo mais forte (mais lento)
python main.py --delay 0       # o mais rápido possível
python main.py --games 3       # três partidas seguidas
python main.py --seed 42       # uma partida reproduzível
python main.py --quiet         # só o resultado final
```

### GUI no computador (tkinter, já vem com o Python)

```bash
python gui.py                  # play/pause, controle de velocidade, passo a passo
python gui.py --depth 3
```

Clicar numa casa na GUI mostra os lances legais daquela peça como pontos.

### Navegador

Basta abrir o `index.html` em qualquer navegador — clique duas vezes
ou sirva com:

```bash
python -m http.server 8000
# depois visite http://localhost:8000
```

A partida começa a tocar sozinha. Use **Play/Pause**, **Step**,
**Restart**, o seletor de velocidade e o seletor de profundidade da
IA. Passe o mouse ou clique em qualquer peça para identificá-la e ver
seus lances legais; o último lance fica destacado, as peças capturadas
aparecem nas bandejas e o histórico completo fica listado em notação
algébrica.

## A IA

O `ai.py` implementa minimax com poda alfa-beta, ordenação de lances
(capturas primeiro) e avaliação estática de material mais tabelas de
posição. Na profundidade 2, uma partida completa leva poucos segundos;
na profundidade 3, bem menos de um minuto. Lances empatados em
avaliação são escolhidos ao acaso, e lances que repetiriam uma posição
pela terceira vez (empate) são penalizados, para as partidas ficarem
variadas e decisivas.

## Estrutura do projeto

```
chess-auto-battle/
├── chess.py          # o motor: regras, geração de lances, SAN, status
├── ai.py             # minimax + alfa-beta, avaliação, autoplay
├── main.py           # demo de autoplay no terminal
├── gui.py            # GUI em tkinter (play/pause, velocidade, passo)
├── index.html        # jogo no navegador: motor JS + interface, arquivo único
├── playtest.js       # playtest em Node do motor JS
├── tests/
│   ├── test_chess.py # 55 testes do motor
│   └── test_ai.py    # 13 testes da IA + partidas completas
├── README.md
├── README-pt.md
└── LICENSE
```

O motor JavaScript do `index.html` espelha o motor Python lance a
lance. O `playtest.js` prova isso: as mesmas linhas roteirizadas
(mate do louco, mate do pastor, roque dos dois lados, en passant,
promoção, afogamento) produzem SAN, status e tabuleiro final idênticos
nas duas linguagens, e partidas completas da IA são repetidas lance a
lance para verificar que nenhum lance ilegal é feito.

## Testes

Python (68 testes) e Node (31 verificações):

```bash
python -m unittest discover -s tests -v
node playtest.js
```

A suíte cobre o mate do louco e o mate do pastor, roque dos dois
lados para as duas cores (incluindo bloqueado, passando por xeque e
perda de direito), en passant (incluindo a janela de um lance),
promoção e subpromoção, afogamento, detecção de xeque, peças cravadas,
rejeição de lance ilegal, repetição tripla, regra dos 50 lances,
mate em um resolvido pela IA e partidas completas da IA repetidas do
zero para provar que cada lance foi legal.

## Limitações honestas

- **A promoção no autoplay é sempre para dama** (a IA nunca faz
  subpromoção — nunca é melhor nessas profundidades). A subpromoção
  continua totalmente legal no motor e é testada.
- **Sem oferta de empate, sem desistência, sem relógio.** A partida
  só termina em xeque-mate, afogamento ou regra de empate.
- **Sem modo humano contra IA.** Isto é um espectador: duas IAs
  jogam entre si. O tabuleiro é só para assistir (clicar numa peça
  só mostra seus lances legais).
- **A IA é um motor de hobby**, não um mestre: profundidade 2–3 com
  avaliação simples de material + posição. Ela joga xadrez legal e
  sensato e termina partidas de verdade, mas perde táticas profundas
  e às vezes fica mexendo as peças em posições tranquilas.
- **Sem exportação PGN (ainda).** O histórico aparece na tela e é
  impresso pelo CLI, mas não é salvo em arquivo.

## Requisitos

- Python 3.8+ (só a biblioteca padrão)
- Node.js 14+ (só para o `playtest.js`)
- Um navegador (só para o `index.html`)

## Licença

MIT — veja [LICENSE](LICENSE). Autor: Marcelo Sampaio.
