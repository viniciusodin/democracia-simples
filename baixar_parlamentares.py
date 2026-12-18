"""
Democracia Simples - deputados (Câmara) e senadores (Senado) em exercício

Gera em dados/:
  deputados.json, senadores.json, meta.json

Segurança dos dados: os arquivos só são trocados se o que foi baixado passar na
validação (quantidade mínima de parlamentares e campos obrigatórios). Se a API
falhar ou vier incompleta, os dados antigos são mantidos e o script termina com erro.

Uso:
    pip install -r requirements.txt
    python baixar_parlamentares.py
"""

import json
import os
import sys
import tempfile
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import requests

PASTA = Path("dados")
PASTA.mkdir(exist_ok=True)

HEADERS = {
    "Accept": "application/json",
    "User-Agent": "democracia-simples (projeto aberto de transparencia; dados publicos)",
}
TIMEOUT = 30
TENTATIVAS = 4

MIN_DEPUTADOS = 500  # a Câmara tem 513 cadeiras
MIN_SENADORES = 70   # o Senado tem 81 cadeiras


def get_json(url, params=None):
    ultimo = None
    for i in range(TENTATIVAS):
        try:
            r = requests.get(url, params=params, headers=HEADERS, timeout=TIMEOUT)
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError) as e:
            ultimo = e
            time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"falhou: {url} ({ultimo})")


def https(url):
    """Fotos do Senado vêm como http://; o site só aceita https."""
    if isinstance(url, str) and url.startswith("http://"):
        return "https://" + url[len("http://"):]
    return url


def salvar(nome_arquivo, conteudo):
    """Escreve num arquivo temporário e só então troca o arquivo final."""
    destino = PASTA / nome_arquivo
    fd, tmp = tempfile.mkstemp(dir=PASTA, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(conteudo, f, ensure_ascii=False, indent=2)
        os.replace(tmp, destino)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    qtd = len(conteudo) if isinstance(conteudo, list) else 1
    print(f"  salvo: {destino} ({qtd} registros)")


def baixar_deputados():
    print("Baixando deputados...")
    url = "https://dadosabertos.camara.leg.br/api/v2/deputados"
    params = {"itens": 100, "pagina": 1, "ordem": "ASC", "ordenarPor": "nome"}
    brutos = []
    while True:
        dados = get_json(url, params).get("dados", [])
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
            "foto": https(d.get("urlFoto")),
            "email": d.get("email"),
        }
        for d in brutos
    ]


def baixar_senadores():
    print("Baixando senadores...")
    url = "https://legis.senado.leg.br/dadosabertos/senador/lista/atual.json"
    j = get_json(url)
    parlamentares = (
        j.get("ListaParlamentarEmExercicio", {}).get("Parlamentares", {}).get("Parlamentar", [])
    )
    if isinstance(parlamentares, dict):  # a API devolve objeto quando há só um
        parlamentares = [parlamentares]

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
                "foto": https(ident.get("UrlFotoParlamentar")),
                "email": ident.get("EmailParlamentar"),
            }
        )
    return senadores


def validar(lista, minimo, nome):
    if len(lista) < minimo:
        raise ValueError(f"{nome}: vieram só {len(lista)} registros (mínimo esperado: {minimo})")
    incompletos = [p for p in lista if not (p.get("id") and p.get("nome") and p.get("uf"))]
    if incompletos:
        raise ValueError(f"{nome}: {len(incompletos)} registros sem id, nome ou UF")


def resumo(nome, lista):
    contagem = Counter(p["partido"] for p in lista)
    print(f"\n{nome}: {len(lista)} parlamentares")
    for partido, qtd in contagem.most_common():
        print(f"  {partido}: {qtd}")


def main():
    try:
        deputados = baixar_deputados()
        senadores = baixar_senadores()
        validar(deputados, MIN_DEPUTADOS, "Câmara")
        validar(senadores, MIN_SENADORES, "Senado")
    except Exception as e:  # noqa: BLE001 - qualquer falha mantém os dados antigos
        print(f"\nERRO: {e}\nOs arquivos existentes em dados/ foram mantidos.")
        sys.exit(1)

    salvar("deputados.json", deputados)
    salvar("senadores.json", senadores)
    salvar(
        "meta.json",
        {
            # UTC, com "Z", para o site mostrar o horário certo em qualquer fuso
            "atualizado_em": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "total_deputados": len(deputados),
            "total_senadores": len(senadores),
        },
    )
    resumo("Câmara", deputados)
    resumo("Senado", senadores)


if __name__ == "__main__":
    main()
