"""Núcleo do ARA 606 — Monitor de Mudanças.

Compara duas capturas locais de uma página (HTML ou texto): extrai produtos
e preços em formato brasileiro, calcula variação percentual, diff de linhas
do texto limpo e decide se o sino toca (limiar de alerta). Tudo offline;
buscar uma URL só acontece quando o usuário a indica explicitamente na CLI.
"""
from __future__ import annotations

import difflib
import hashlib
import html as html_mod
import os
import re
from html.parser import HTMLParser
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

PRECO_RE = re.compile(r"R\$\s*(\d{1,3}(?:\.\d{3})*|\d+)(?:,(\d{2}))?")
SENSIVEIS = {"token", "api_key", "apikey", "key", "senha", "password", "secret", "auth"}


def parse_preco_br(texto: str) -> float | None:
    """'R$ 1.899,90' -> 1899.90 ; sem preço -> None."""
    m = PRECO_RE.search(texto or "")
    if not m:
        return None
    inteiro = m.group(1).replace(".", "")
    centavos = m.group(2) or "00"
    return int(inteiro) + int(centavos) / 100.0


def formatar_preco(valor: float) -> str:
    inteiro = int(valor)
    centavos = round((valor - inteiro) * 100)
    if centavos == 100:
        inteiro, centavos = inteiro + 1, 0
    milhar = f"{inteiro:,}".replace(",", ".")
    return f"R$ {milhar},{centavos:02d}"


def mascarar_segredo(segredo: str) -> str:
    s = str(segredo)
    return "••••" + s[-4:] if len(s) >= 8 else "••••"


def mascarar_url(url: str) -> str:
    """Mascara credenciais na URL (userinfo e query sensível) para exibição."""
    partes = urlsplit(url)
    netloc = partes.netloc
    if "@" in netloc:
        _, _, host = netloc.rpartition("@")
        netloc = "••••@" + host
    query = urlencode([
        (k, mascarar_segredo(v) if k.lower() in SENSIVEIS else v)
        for k, v in parse_qsl(partes.query, keep_blank_values=True)
    ])
    return urlunsplit((partes.scheme, netloc, partes.path, query, partes.fragment))


class _Extrator(HTMLParser):
    """Extrai texto limpo e blocos <article class=produto> (h3 + .preco/.estoque)."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.linhas: list[str] = []
        self.produtos: list[dict] = []
        self._ignorar = 0
        self._atual: dict | None = None
        self._campo: str | None = None

    def handle_starttag(self, tag, attrs):
        at = dict(attrs)
        if tag in ("script", "style"):
            self._ignorar += 1
        if tag == "article" and "produto" in (at.get("class") or ""):
            self._atual = {"nome": "", "preco_texto": "", "estoque": ""}
        elif self._atual is not None:
            if tag in ("h3", "h2"):
                self._campo = "nome"
            elif "preco" in (at.get("class") or ""):
                self._campo = "preco_texto"
            elif "estoque" in (at.get("class") or ""):
                self._campo = "estoque"

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._ignorar:
            self._ignorar -= 1
        if tag == "article" and self._atual is not None:
            p = self._atual
            p["nome"] = " ".join(p["nome"].split())
            p["estoque"] = " ".join(p["estoque"].split())
            p["preco"] = parse_preco_br(p.pop("preco_texto"))
            if p["nome"]:
                self.produtos.append(p)
            self._atual, self._campo = None, None
        elif tag in ("h3", "h2", "p"):
            self._campo = None

    def handle_data(self, data):
        if self._ignorar:
            return
        texto = " ".join(data.split())
        if not texto:
            return
        self.linhas.append(texto)
        if self._atual is not None and self._campo:
            self._atual[self._campo] += " " + texto


def analisar_pagina(conteudo: str) -> dict:
    """HTML ou texto puro -> {produtos, linhas, sha256, precos_soltos}."""
    ext = _Extrator()
    if "<" in conteudo:
        ext.feed(conteudo)
        linhas, produtos = ext.linhas, ext.produtos
    else:
        linhas = [" ".join(l.split()) for l in conteudo.splitlines() if l.strip()]
        produtos = []
    precos = [parse_preco_br(l) for l in linhas]
    return {
        "produtos": produtos,
        "linhas": linhas,
        "sha256": hashlib.sha256(conteudo.encode("utf-8")).hexdigest(),
        "precos_soltos": [p for p in precos if p is not None],
    }


def comparar(antes: str, depois: str, limiar_pct: float = 5.0) -> dict:
    """Compara duas capturas; o sino toca se |variação| >= limiar ou estoque muda."""
    a, d = analisar_pagina(antes), analisar_pagina(depois)
    por_nome_a = {p["nome"]: p for p in a["produtos"]}
    por_nome_d = {p["nome"]: p for p in d["produtos"]}
    itens, alertas = [], 0
    for nome in sorted(set(por_nome_a) | set(por_nome_d)):
        pa, pd = por_nome_a.get(nome), por_nome_d.get(nome)
        if pa is None or pd is None:
            itens.append({"nome": nome, "estado": "entrou" if pa is None else "saiu",
                          "antes": pa["preco"] if pa else None,
                          "depois": pd["preco"] if pd else None,
                          "variacao_pct": None, "alerta": True})
            alertas += 1
            continue
        var = None
        if pa["preco"] and pd["preco"] is not None:
            var = round((pd["preco"] - pa["preco"]) / pa["preco"] * 100, 2)
        estoque_mudou = pa["estoque"] != pd["estoque"]
        alerta = estoque_mudou or (var is not None and abs(var) >= limiar_pct)
        alertas += int(alerta)
        itens.append({"nome": nome, "estado": "mudou" if var or estoque_mudou else "igual",
                      "antes": pa["preco"], "depois": pd["preco"],
                      "variacao_pct": var, "estoque_antes": pa["estoque"],
                      "estoque_depois": pd["estoque"], "alerta": alerta})
    diff = list(difflib.unified_diff(a["linhas"], d["linhas"], lineterm="",
                                     fromfile="antes", tofile="depois"))
    return {
        "mudou": a["sha256"] != d["sha256"],
        "sha256_antes": a["sha256"], "sha256_depois": d["sha256"],
        "limiar_pct": limiar_pct, "itens": itens, "alertas": alertas,
        "sino": alertas > 0,
        "linhas_adicionadas": sum(1 for l in diff if l.startswith("+") and not l.startswith("+++")),
        "linhas_removidas": sum(1 for l in diff if l.startswith("-") and not l.startswith("---")),
        "diff": diff,
    }


def _raiz() -> str:
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def demo_dados() -> dict:
    """Demo determinística e offline: as duas vitrines de exemplo/."""
    with open(os.path.join(_raiz(), "exemplo", "vitrine-antes.html"), encoding="utf-8") as f:
        antes = f.read()
    with open(os.path.join(_raiz(), "exemplo", "vitrine-depois.html"), encoding="utf-8") as f:
        depois = f.read()
    resultado = comparar(antes, depois, limiar_pct=5.0)
    resultado["fonte"] = "exemplo/vitrine-antes.html → exemplo/vitrine-depois.html (simulação local)"
    return resultado


def grafico_svg(dados: dict | None = None) -> str:
    """Barras antes/depois por produto — determinístico byte a byte."""
    dados = dados or demo_dados()
    itens = [i for i in dados["itens"] if i["antes"] and i["depois"]]
    largura, altura = 820, 120 + 64 * len(itens)
    maximo = max(max(i["antes"], i["depois"]) for i in itens)
    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" '
        f'viewBox="0 0 {largura} {altura}" font-family="Georgia,serif">',
        f'<rect width="{largura}" height="{altura}" fill="#fdf6e9"/>',
        '<text x="30" y="42" font-size="24" fill="#5b3a1e">ARA 606 — Preços na vitrine: antes × depois</text>',
        '<rect x="30" y="58" width="18" height="12" fill="#b08968"/>'
        '<text x="54" y="69" font-size="13" fill="#5b3a1e">antes</text>',
        '<rect x="120" y="58" width="18" height="12" fill="#2a7f62"/>'
        '<text x="144" y="69" font-size="13" fill="#5b3a1e">depois</text>',
    ]
    y = 96
    for i in itens:
        nome = html_mod.escape(i["nome"])
        wa = round(i["antes"] / maximo * 430)
        wd = round(i["depois"] / maximo * 430)
        var = i["variacao_pct"]
        sinal = f"{var:+.2f}%".replace(".", ",") if var is not None else "—"
        cor = "#b3402a" if (var or 0) > 0 else "#2a7f62"
        partes += [
            f'<text x="30" y="{y + 14}" font-size="14" fill="#3d2b16">{nome}</text>',
            f'<rect x="30" y="{y + 20}" width="{wa}" height="13" fill="#b08968"/>',
            f'<text x="{38 + wa}" y="{y + 31}" font-size="12" fill="#5b3a1e">{formatar_preco(i["antes"])}</text>',
            f'<rect x="30" y="{y + 37}" width="{wd}" height="13" fill="#2a7f62"/>',
            f'<text x="{38 + wd}" y="{y + 48}" font-size="12" fill="#5b3a1e">{formatar_preco(i["depois"])}'
            f' <tspan fill="{cor}" font-weight="bold">({sinal})</tspan></text>',
        ]
        y += 64
    partes.append("</svg>")
    return "\n".join(partes) + "\n"
