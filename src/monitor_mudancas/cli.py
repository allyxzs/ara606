"""CLI do ARA 606 — demo/grafico/serve/comparar/extrair/verificar."""
import argparse
import json
import os
import sys
import urllib.request

from . import __version__
from .core import (analisar_pagina, comparar, demo_dados, formatar_preco,
                   grafico_svg, mascarar_url)
from .server import serve


def _imprimir_resultado(r: dict) -> None:
    print(f"Mudou: {'sim' if r['mudou'] else 'não'} · alertas: {r['alertas']} "
          f"· sino: {'🔔 tocou' if r['sino'] else 'silêncio'} "
          f"(limiar {r['limiar_pct']:g}%)")
    print(f"Linhas: +{r['linhas_adicionadas']} / −{r['linhas_removidas']}")
    for i in r["itens"]:
        var = "—" if i["variacao_pct"] is None else f"{i['variacao_pct']:+.2f}%".replace(".", ",")
        antes = formatar_preco(i["antes"]) if i["antes"] is not None else "—"
        depois = formatar_preco(i["depois"]) if i["depois"] is not None else "—"
        print(f"- {i['nome']}: {antes} → {depois} ({var})"
              f"{' [ALERTA]' if i['alerta'] else ''}")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="ara606", description="ARA 606 — Monitor de Mudanças local")
    p.add_argument("--version", action="version", version=f"ara606 {__version__}")
    sub = p.add_subparsers(dest="comando")
    sub.add_parser("demo", help="demonstração offline com as vitrines de exemplo")
    g = sub.add_parser("grafico", help="gera o gráfico SVG antes×depois")
    g.add_argument("arquivo", nargs="?", default="assets/grafico.svg")
    s = sub.add_parser("serve", help="interface web em 127.0.0.1:6060")
    s.add_argument("--porta", type=int, default=6060)
    c = sub.add_parser("comparar", help="compara dois arquivos locais (HTML/texto)")
    c.add_argument("antes"); c.add_argument("depois")
    c.add_argument("--limiar", type=float, default=5.0)
    c.add_argument("--json", action="store_true")
    e = sub.add_parser("extrair", help="extrai produtos/preços de um arquivo local")
    e.add_argument("arquivo")
    v = sub.add_parser("verificar", help="busca a URL indicada por você e compara com um arquivo-base")
    v.add_argument("url"); v.add_argument("base")
    v.add_argument("--limiar", type=float, default=5.0)
    args = p.parse_args(argv)

    if args.comando in (None, "demo"):
        r = demo_dados()
        print("ARA 606 — Monitor de Mudanças (demo offline, simulação local)")
        print(f"Fonte: {r['fonte']}")
        _imprimir_resultado(r)
        return 0
    if args.comando == "grafico":
        pasta = os.path.dirname(os.path.abspath(args.arquivo))
        os.makedirs(pasta, exist_ok=True)
        with open(args.arquivo, "w", encoding="utf-8", newline="\n") as f:
            f.write(grafico_svg())
        print(f"Gráfico gravado em {args.arquivo}")
        return 0
    if args.comando == "serve":
        return serve(args.porta)
    if args.comando == "comparar":
        with open(args.antes, encoding="utf-8") as f:
            antes = f.read()
        with open(args.depois, encoding="utf-8") as f:
            depois = f.read()
        r = comparar(antes, depois, args.limiar)
        print(json.dumps(r, ensure_ascii=False, indent=2) if args.json else "", end="")
        if not args.json:
            _imprimir_resultado(r)
        return 0
    if args.comando == "extrair":
        with open(args.arquivo, encoding="utf-8") as f:
            dados = analisar_pagina(f.read())
        for prod in dados["produtos"]:
            preco = formatar_preco(prod["preco"]) if prod["preco"] is not None else "sem preço"
            print(f"- {prod['nome']}: {preco} ({prod['estoque'] or 'estoque não informado'})")
        print(f"SHA-256: {dados['sha256']}")
        return 0
    if args.comando == "verificar":
        # Única rota de rede: a URL que o próprio usuário indicou neste comando.
        print(f"Buscando (a seu pedido): {mascarar_url(args.url)}")
        with open(args.base, encoding="utf-8") as f:
            base = f.read()
        pedido = urllib.request.Request(args.url, headers={"User-Agent": "ara606/1.0"})
        with urllib.request.urlopen(pedido, timeout=20) as resp:  # noqa: S310 (URL do usuário)
            atual = resp.read().decode("utf-8", errors="replace")
        _imprimir_resultado(comparar(base, atual, args.limiar))
        return 0
    p.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
