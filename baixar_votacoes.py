"""
Democracia Simples 1.0 - votações do plenário da Câmara

Gera em dados/:
  votacoes.json    -> cada votação do plenário (data, descrição, resultado, totais, por partido, orientações)
  votos.json       -> {idVotacao: {idDeputado: "S"/"N"/"A"/"O"/"P"}}  (só votações nominais)
  pauta.json       -> sessões do plenário dos próximos dias e os itens da pauta
  proposicoes.json -> (opcional) projetos de cada deputado {idDeputado: [...]}

Uso:
    python baixar_votacoes.py                      # últimos 60 dias + pauta
    python baixar_votacoes.py --dias 180           # mais histórico
    python baixar_votacoes.py --proposicoes        # também baixa projetos por deputado (demora alguns minutos)
    python baixar_votacoes.py --proposicoes --desde 2025-01-01

Roda de forma incremental: votações já baixadas não são baixadas de novo.
Antes, rode baixar_parlamentares.py (precisa de dados/deputados.json para --proposicoes).
"""

import argparse
import json
import time
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

import requests

BASE = "https://dadosabertos.camara.leg.br/api/v2"
PASTA = Path("dados")
PASTA.mkdir(exist_ok=True)
HEADERS = {"Accept": "application/json", "User-Agent": "democracia-simples-pessoal"}
TIMEOUT = 40
PAUSA = 0.1
SESSAO = requests.Session()

CODIGO_VOTO = {"Sim": "S", "Não": "N", "Abstenção": "A", "Obstrução": "O", "Art. 17": "P"}


def get(path, params=None, tentativas=4):
    url = path if path.startswith("http") else BASE + path
    for i in range(tentativas):
        try:
            r = SESSAO.get(url, params=params, headers=HEADERS, timeout=TIMEOUT)
            if r.status_code == 404:
                return None
            if 400 <= r.status_code < 500:
                print(f"  ! erro {r.status_code}: {r.url}")
                return None
            r.raise_for_status()
            time.sleep(PAUSA)
            return r.json()
        except requests.RequestException as e:
            if i == tentativas - 1:
                print(f"  ! falhou: {url} ({e})")
                return None
            time.sleep(1.5 * (i + 1))


def get_all(path, params=None, paginar=True):
    """Percorre todas as páginas de um endpoint de lista.
    paginar=False: endpoints como /votacoes/{id}/votos rejeitam itens/pagina (erro 400)."""
    params = dict(params or {})
    if not paginar:
        j = get(path, params or None)
        return j.get("dados", []) if j else []
    params.setdefault("itens", 100)
    params["pagina"] = 1
    saida = []
    while True:
        j = get(path, params)
        if not j:
            break
        dados = j.get("dados", [])
        saida.extend(dados)
        tem_proxima = any(l.get("rel") == "next" for l in j.get("links", []))
        if not tem_proxima or not dados:
            break
        params["pagina"] += 1
    return saida


def ler(nome, padrao):
    caminho = PASTA / nome
    if caminho.exists():
        with open(caminho, encoding="utf-8") as f:
            return json.load(f)
    return padrao


def salvar(nome, conteudo):
    with open(PASTA / nome, "w", encoding="utf-8") as f:
        json.dump(conteudo, f, ensure_ascii=False)
    print(f"  salvo: dados/{nome}")


# ---------------------------------------------------------------- votações
_cache_ementa = {}


def buscar_ementa(uri):
    """Texto (ementa) da proposição votada: diz do que o projeto trata."""
    if not uri:
        return None
    if uri not in _cache_ementa:
        j = get(uri)
        _cache_ementa[uri] = ((j or {}).get("dados") or {}).get("ementa")
    return _cache_ementa[uri]


def processar_votacao(v):
    vid = v["id"]
    votos_brutos = get_all(f"/votacoes/{vid}/votos", paginar=False)

    votos = {}
    totais = Counter()
    por_partido = defaultdict(Counter)
    for x in votos_brutos:
        dep = x.get("deputado_", {})
        cod = CODIGO_VOTO.get(x.get("tipoVoto"), "?")
        votos[str(dep.get("id"))] = cod
        totais[cod] += 1
        por_partido[dep.get("siglaPartido") or "S/P"][cod] += 1

    orient = {}
    j = get(f"/votacoes/{vid}/orientacoes")
    if j:
        for o in j.get("dados", []):
            orient[o.get("siglaPartidoBloco")] = o.get("orientacaoVoto")

    registro = {
        "id": vid,
        "data": v.get("data"),
        "dataHoraRegistro": v.get("dataHoraRegistro"),
        "descricao": v.get("descricao"),
        "aprovacao": v.get("aprovacao"),  # 1 aprovada, 0 rejeitada, None sem resultado
        "proposicao": v.get("proposicaoObjeto"),
        "uriProposicao": v.get("uriProposicaoObjeto"),
        "ementa": buscar_ementa(v.get("uriProposicaoObjeto")),
        "nominal": len(votos) > 0,
        "totais": dict(totais),
        "por_partido": {p: dict(c) for p, c in por_partido.items()},
        "orientacoes": orient,
    }
    return registro, votos


def baixar_votacoes(dias):
    print(f"Baixando votações do plenário (últimos {dias} dias)...")
    votacoes = {v["id"]: v for v in ler("votacoes.json", [])}
    votos_all = ler("votos.json", {})

    hoje = date.today()
    cur = hoje - timedelta(days=dias)
    candidatas = {}
    while cur <= hoje:
        fim = min(cur + timedelta(days=29), hoje)
        lista = get_all(
            "/votacoes",
            {
                "dataInicio": cur.isoformat(),
                "dataFim": fim.isoformat(),
                "ordem": "DESC",
                "ordenarPor": "dataHoraRegistro",
            },
        )
        for v in lista:
            if v.get("siglaOrgao") == "PLEN":
                candidatas[v["id"]] = v
        cur = fim + timedelta(days=1)

    novas = [v for vid, v in candidatas.items() if vid not in votacoes]
    print(f"  {len(candidatas)} votações no plenário no período, {len(novas)} novas")

    for i, v in enumerate(novas, 1):
        registro, votos = processar_votacao(v)
        votacoes[registro["id"]] = registro
        if votos:
            votos_all[registro["id"]] = votos
        if i % 10 == 0 or i == len(novas):
            print(f"  processadas {i}/{len(novas)}")

    # completa a ementa das votações baixadas antes desta versão
    faltando = [r for r in votacoes.values() if "ementa" not in r]
    if faltando:
        print(f"  buscando ementa de {len(faltando)} votações já salvas...")
    for i, r in enumerate(faltando, 1):
        r["ementa"] = buscar_ementa(r.get("uriProposicao"))
        if i % 25 == 0 or i == len(faltando):
            print(f"  ementas {i}/{len(faltando)}")

    ordenadas = sorted(votacoes.values(), key=lambda r: r.get("dataHoraRegistro") or "", reverse=True)
    salvar("votacoes.json", ordenadas)
    salvar("votos.json", votos_all)


# ------------------------------------------------------------------- pauta
def baixar_pauta(dias_frente=14):
    print("Baixando pauta do plenário...")
    hoje = date.today()
    eventos = get_all(
        "/eventos",
        {
            "idOrgao": 180,  # 180 = Plenário
            "dataInicio": hoje.isoformat(),
            "dataFim": (hoje + timedelta(days=dias_frente)).isoformat(),
            "ordem": "ASC",
            "ordenarPor": "dataHoraInicio",
        },
    )
    saida = []
    for e in eventos:
        itens = []
        for it in get_all(f"/eventos/{e['id']}/pauta", paginar=False):
            prop = it.get("proposicao_") or it.get("proposicaoRelacionada_") or {}
            itens.append(
                {
                    "ordem": it.get("ordem"),
                    "regime": it.get("regime") or it.get("descricaoRegime"),
                    "titulo": it.get("titulo"),
                    "proposicao_id": prop.get("id"),
                    "proposicao": f"{prop.get('siglaTipo', '')} {prop.get('numero', '')}/{prop.get('ano', '')}".strip(" /"),
                    "ementa": prop.get("ementa"),
                    "relator": (it.get("relator") or {}).get("nome") if isinstance(it.get("relator"), dict) else None,
                }
            )
        saida.append(
            {
                "id": e["id"],
                "inicio": e.get("dataHoraInicio"),
                "descricao": e.get("descricao"),
                "situacao": e.get("situacao"),
                "itens": itens,
            }
        )
    print(f"  {len(saida)} sessões encontradas")
    salvar("pauta.json", saida)


# ------------------------------------------------------------- proposições
def baixar_proposicoes(desde):
    print(f"Baixando projetos por deputado (desde {desde})... isso demora alguns minutos")
    deputados = ler("deputados.json", [])
    if not deputados:
        print("  dados/deputados.json não encontrado. Rode baixar_parlamentares.py primeiro.")
        return
    saida = ler("proposicoes.json", {})
    for i, d in enumerate(deputados, 1):
        lista = get_all(
            "/proposicoes",
            {
                "idDeputadoAutor": d["id"],  # inclui projetos em que ele é autor ou coautor
                "siglaTipo": "PL,PLP,PEC,PDL",
                "dataApresentacaoInicio": desde,
                "ordem": "DESC",
                "ordenarPor": "id",
            },
        )
        saida[str(d["id"])] = [
            {
                "id": p["id"],
                "tipo": p.get("siglaTipo"),
                "numero": p.get("numero"),
                "ano": p.get("ano"),
                "ementa": p.get("ementa"),
            }
            for p in lista
        ]
        if i % 25 == 0 or i == len(deputados):
            print(f"  {i}/{len(deputados)} deputados")
            salvar("proposicoes.json", saida)  # salva no caminho, se travar não perde tudo


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dias", type=int, default=60, help="quantos dias para trás buscar votações")
    ap.add_argument("--proposicoes", action="store_true", help="baixar também projetos por deputado")
    ap.add_argument("--desde", default="2025-01-01", help="data inicial das proposições (AAAA-MM-DD)")
    args = ap.parse_args()

    baixar_votacoes(args.dias)
    baixar_pauta()
    if args.proposicoes:
        baixar_proposicoes(args.desde)
    print("\nPronto.")


if __name__ == "__main__":
    main()
