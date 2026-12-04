"""
Baixa deputados (Câmara) e senadores (Senado) em exercício
e salva em dados/deputados.json, dados/senadores.json e dados/meta.json.

Uso:
    pip install requests
    python baixar_parlamentares.py
"""

import json
from collections import Counter
from datetime import datetime
from pathlib import Path

import requests

PASTA = Path("dados")
PASTA.mkdir(exist_ok=True)

HEADERS = {"Accept": "application/json", "User-Agent": "portal-politica-pessoal"}
TIMEOUT = 30


def salvar(nome_arquivo, conteudo):
    caminho = PASTA / nome_arquivo
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(conteudo, f, ensure_ascii=False, indent=2)
    print(f"  salvo: {caminho} ({len(conteudo) if isinstance(conteudo, list) else 1} registros)")


def baixar_deputados():
    """API de Dados Abertos da Câmara, com paginação."""
    print("Baixando deputados...")
    url = "https://dadosabertos.camara.leg.br/api/v2/deputados"
    params = {"itens": 100, "pagina": 1, "ordem": "ASC", "ordenarPor": "nome"}
    brutos = []

    while True:
        r = requests.get(url, params=params, headers=HEADERS, timeout=TIMEOUT)
        r.raise_for_status()
        dados = r.json().get("dados", [])
        brutos.extend(dados)
        if len(dados) < params["itens"]:
            break
        params["pagina"] += 1

    return [
        {
            "id": d["id"],
            "casa": "Câmara",
            "nome": d.get("nome"),
            "partido": d.get("siglaPartido"),
            "uf": d.get("siglaUf"),
            "foto": d.get("urlFoto"),
            "email": d.get("email"),
            "votos": None,  # será preenchido depois com os dados do TSE
        }
        for d in brutos
    ]


def baixar_senadores():
    """API de Dados Abertos do Senado (lista de senadores em exercício)."""
    print("Baixando senadores...")
    url = "https://legis.senado.leg.br/dadosabertos/senador/lista/atual.json"
    r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    r.raise_for_status()

    parlamentares = (
        r.json()
        .get("ListaParlamentarEmExercicio", {})
        .get("Parlamentares", {})
        .get("Parlamentar", [])
    )

    senadores = []
    for p in parlamentares:
        ident = p.get("IdentificacaoParlamentar", {})
        senadores.append(
            {
                "id": ident.get("CodigoParlamentar"),
                "casa": "Senado",
                "nome": ident.get("NomeParlamentar"),
                "nome_completo": ident.get("NomeCompletoParlamentar"),
                "partido": ident.get("SiglaPartidoParlamentar"),
                "uf": ident.get("UfParlamentar"),
                "foto": ident.get("UrlFotoParlamentar"),
                "email": ident.get("EmailParlamentar"),
                "votos": None,  # será preenchido depois com os dados do TSE
            }
        )
    return senadores


def resumo(nome, lista):
    contagem = Counter(p["partido"] for p in lista)
    print(f"\n{nome}: {len(lista)} parlamentares")
    for partido, qtd in contagem.most_common():
        print(f"  {partido}: {qtd}")


def main():
    deputados = baixar_deputados()
    salvar("deputados.json", deputados)

    senadores = baixar_senadores()
    salvar("senadores.json", senadores)

    salvar_meta = {
        "atualizado_em": datetime.now().isoformat(timespec="seconds"),
        "total_deputados": len(deputados),
        "total_senadores": len(senadores),
    }
    with open(PASTA / "meta.json", "w", encoding="utf-8") as f:
        json.dump(salvar_meta, f, ensure_ascii=False, indent=2)

    resumo("Câmara", deputados)
    resumo("Senado", senadores)


if __name__ == "__main__":
    main()
