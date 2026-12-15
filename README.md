# ARA 606 — Monitor de Mudanças

![Demonstração do Monitor de Mudanças](assets/demo.gif)

<img src="assets/logo.svg" width="96" align="left" alt="Logo do ARA 606">

**A vitrine vigiada: quando o preço muda, o sino toca.**

O Monitor de Mudanças compara duas capturas de uma página (HTML ou texto)
guardadas **na sua máquina**: extrai os produtos e preços em formato
brasileiro (`R$ 1.899,90`), calcula a variação percentual de cada um, mostra
o diff de linhas do texto limpo e toca o sino quando a variação passa do
limiar que você definir — ou quando o estoque muda, um produto entra ou sai
da vitrine.

> **Rede, só quando você manda.** A única hora em que esta ferramenta acessa
> a rede é no comando `verificar`, com a URL que **você** indicar — uma
> busca, daquela página, comparada com o seu arquivo-base local. Demo,
> testes, comparação e extração são 100% offline (simulação local rotulada
> como tal). Credenciais em URL são sempre mascaradas na saída
> (`••••1234`), nunca gravadas.

![Interface do Monitor de Mudanças](assets/print.png)

## O que ele vigia

- **Produtos e preços** de blocos `<article class="produto">` (nome, preço,
  estoque), com parser de preço brasileiro com milhar e centavos.
- **Variação percentual** por produto e **limiar de alerta** configurável.
- **Estoque** que muda (“últimas unidades” → “esgotado” também toca o sino).
- **Diff de linhas** do texto limpo (sem scripts/estilos) e **SHA-256** de
  cada captura para provar se algo mudou.

## Exemplos reais (demo offline, valores conferidos)

A demo compara `exemplo/vitrine-antes.html` com `exemplo/vitrine-depois.html`
(limiar de 5%):

| Produto | Antes | Depois | Variação | Sino |
|---|---|---|---|---|
| Bicicleta Urbana Aro 29 | R$ 1.899,90 | R$ 1.699,90 | −10,53% | 🔔 |
| Cadeira Ergonômica | R$ 999,90 | R$ 899,90 | −10,00% | 🔔 |
| Cafeteira Espresso 15 bar | R$ 749,00 | R$ 749,00 | 0,00% | — |
| Monitor 27 polegadas QHD | R$ 1.449,99 | R$ 1.529,99 | +5,52% | 🔔 |

Total: **3 alertas**, sino tocou, **+4 / −4 linhas** de texto — e o monitor
ainda esgotou no estoque.

![Gráfico de preços antes × depois](assets/grafico.svg)

## Como rodar

Só Python 3.10+ da biblioteca padrão — nenhuma dependência.

```bash
./bin/ara606 demo                                   # demonstração offline
./bin/ara606 comparar antes.html depois.html        # compara dois arquivos locais
./bin/ara606 comparar antes.html depois.html --limiar 2 --json
./bin/ara606 extrair pagina.html                    # produtos e preços do arquivo
./bin/ara606 verificar https://loja.exemplo/item base.html   # busca a URL indicada por você
./bin/ara606 grafico assets/grafico.svg             # regenera o gráfico
./bin/ara606 serve                                  # http://127.0.0.1:6060
```

## Interface web

Em `http://127.0.0.1:6060` (só localhost) fica a vitrine vigiada: toldo
listrado, vidro com reflexo, produtos com etiqueta de preço amarela, a lupa
passeando e o sino de diferença no canto — ele balança quando há alerta.
No balcão, você cola duas capturas, ajusta o limiar e olha pela lupa sem
sair da máquina.

## API JSON

| Rota | O que faz |
|---|---|
| `GET /api/health` | saúde do agente |
| `GET /api/demo` | resultado da demo offline (JSON) |
| `POST /api/comparar` | `{antes, depois, limiar_pct}` → itens, alertas, diff |

## Testes

```bash
make test    # unittest: núcleo, demo, segredos mascarados e servidor
make check   # testes + gráfico byte a byte
```

## Privacidade

Local e privado por desenho: sem nuvem, sem CDN, sem telemetria. Nada sai
da máquina, exceto a busca da URL que você mesmo indicar no `verificar`.

## Licença

MIT — veja [LICENSE](LICENSE). Copyright (c) 2026 allyxzs.
