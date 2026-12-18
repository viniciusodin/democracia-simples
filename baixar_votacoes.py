"""
Democracia Simples - votações do plenário da Câmara

Gera em dados/:
  votacoes.json    -> cada votação do plenário (data, descrição, resultado, totais, por partido, orientações)
  votos.json       -> {idVotacao: {idDeputado: "S|PARTIDO|UF"}}  (só votações nominais)
                      S/N/A/O/P = Sim/Não/Abstenção/Obstrução/Presidente; partido e UF são os
                      informados pela Câmara no registro do voto (suplentes e trocas de partido incluídos)
  votantes.json    -> {idDeputado: nome} de todo mundo que já votou (inclusive quem já saiu)
  pauta.json       -> sessões do plenário dos próximos dias e os itens da pauta
  proposicoes.json -> (opcional) projetos de cada deputado {idDeputado: [...]}

Uso:
    python baixar_votacoes.py                    # últimos 60 dias + pauta
    python baixar_votacoes.py --dias 180         # mais histórico
    python baixar_votacoes.py --proposicoes      # também baixa projetos por deputado (demora)

Regras de segurança dos dados:
  - Uma falha de rede NUNCA vira "votação simbólica": a votação é pulada e tentada de novo na próxima execução.
  - As votações dos últimos --refazer-dias (padrão 7) são baixadas de novo, para pegar correções da Câmara.
  - Votos salvos no formato antigo (só "S"/"N") são atualizados automaticamente para o formato novo.
  - Os arquivos são gravados de forma atômica (arquivo temporário + troca).
"""

import argparse
import json
import os
import sys
import tempfile
import time
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

import requests

BASE = "https://dadosabertos.camara.leg.br/api/v2"
PASTA = Path("dados")
PASTA.mkdir(exist_ok=True)
HEADERS = {
    "Accept": "application/json",
    "User-Agent": "democracia-simples (projeto aberto de transparencia; dados publicos)",
}
TIMEOUT = 40
PAUSA = 0.1
SESSAO = requests.Session()

CODIGO_VOTO = {"Sim": "S", "Não": "N", "Abstenção": "A", "Obstrução": "O", "Art. 17": "P"}


class FalhaAPI(Exception):
    """Falha de rede ou erro da API (diferente de 'o recurso não existe')."""


def get(path, params=None, tentativas=4):
    """Devolve o JSON. Devolve None SOMENTE quando o recurso não existe (404).
    Qualquer outra falha levanta FalhaAPI (nunca se confunde falha com 'vazio')."""
    url = path if path.startswith("http") else BASE + path
    ultimo = None
    for i in range(tentativas):
        try:
            r = SESSAO.get(url, params=params, headers=HEADERS, timeout=TIMEOUT)
            if r.status_code == 404:
                return None
            if 400 <= r.status_code < 500 and r.status_code != 429:
                raise FalhaAPI(f"erro {r.status_code}: {r.url}")
            r.raise_for_status()
            time.sleep(PAUSA)
            return r.json()
        except FalhaAPI:
            raise
        except (requests.RequestException, ValueError) as e:
            ultimo = e
            time.sleep(1.5 * (i + 1))
    raise FalhaAPI(f"falhou: {url} ({ultimo})")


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
    destino = PASTA / nome
    fd, tmp = tempfile.mkstemp(dir=PASTA, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(conteudo, f, ensure_ascii=False)
        os.replace(tmp, destino)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    print(f"  salvo: dados/{nome}")


# ---------------------------------------------------------------- votos
def extrair_votos(votos_brutos):
    """Converte a resposta de /votacoes/{id}/votos.
    Devolve (votos, nomes, totais, por_partido)."""
    votos, nomes = {}, {}
    totais = Counter()
    por_partido = defaultdict(Counter)
    for x in votos_brutos:
        dep = x.get("deputado_") or {}
        did = dep.get("id")
        if did is None:
            continue
        cod = CODIGO_VOTO.get(x.get("tipoVoto"), "?")
        partido = dep.get("siglaPartido") or "S/P"
        votos[str(did)] = f"{cod}|{partido}|{dep.get('siglaUf') or ''}"
        if dep.get("nome"):
            nomes[str(did)] = dep["nome"]
        totais[cod] += 1
        por_partido[partido][cod] += 1
    return votos, nomes, totais, por_partido


# ---------------------------------------------------------------- votações
_cache_ementa = {}
_FALTOU = object()  # marca "não consegui buscar agora" (diferente de "não tem ementa")


def buscar_ementa(uri):
    """Texto (ementa) da proposição votada: diz do que o projeto trata."""
    if not uri:
        return None
    if uri not in _cache_ementa:
        try:
            j = get(uri)
        except FalhaAPI:
            return _FALTOU
        _cache_ementa[uri] = ((j or {}).get("dados") or {}).get("ementa")
    return _cache_ementa[uri]


def processar_votacao(v):
    """Levanta FalhaAPI se qualquer dado essencial (votos, orientações) não puder ser baixado."""
    vid = v["id"]
    votos, nomes, totais, por_partido = extrair_votos(
        get_all(f"/votacoes/{vid}/votos", paginar=False)
    )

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
        "nominal": len(votos) > 0,
        "totais": dict(totais),
        "por_partido": {p: dict(c) for p, c in por_partido.items()},
        "orientacoes": orient,
    }
    ementa = buscar_ementa(v.get("uriProposicaoObjeto"))
    if ementa is not _FALTOU:  # sem a chave, a próxima execução tenta de novo
        registro["ementa"] = ementa
    return registro, votos, nomes


def baixar_votacoes(dias, refazer_dias):
    print(f"Baixando votações do plenário (últimos {dias} dias)...")
    votacoes = {v["id"]: v for v in ler("votacoes.json", [])}
    votos_all = ler("votos.json", {})
    votantes = ler("votantes.json", {})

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

    limite = (hoje - timedelta(days=refazer_dias)).isoformat()
    novas = [
        v for vid, v in candidatas.items()
        if vid not in votacoes or (v.get("data") or "") >= limite
    ]
    print(f"  {len(candidatas)} votações no plenário no período, {len(novas)} para baixar (novas ou recentes)")

    ok = falhas = 0
    for i, v in enumerate(novas, 1):
        try:
            registro, votos, nomes = processar_votacao(v)
        except FalhaAPI as e:
            falhas += 1
            print(f"  ! pulada (tenta de novo na próxima execução): {e}")
            continue
        votacoes[registro["id"]] = registro
        if votos:
            votos_all[registro["id"]] = votos
        else:
            votos_all.pop(registro["id"], None)
        votantes.update(nomes)
        ok += 1
        if i % 10 == 0 or i == len(novas):
            print(f"  processadas {i}/{len(novas)}")

    f2 = migrar_votos_antigos(votos_all, votantes)
    falhas += f2

    falhas += completar_objeto(votacoes)

    # completa a ementa das votações baixadas antes desta versão
    faltando = [r for r in votacoes.values() if "ementa" not in r]
    if faltando:
        print(f"  buscando ementa de {len(faltando)} votações já salvas...")
    for i, r in enumerate(faltando, 1):
        e = buscar_ementa(r.get("uriProposicao"))
        if e is not _FALTOU:
            r["ementa"] = e
        else:
            falhas += 1
        if i % 25 == 0 or i == len(faltando):
            print(f"  ementas {i}/{len(faltando)}")

    ordenadas = sorted(votacoes.values(), key=lambda r: r.get("dataHoraRegistro") or "", reverse=True)
    salvar("votacoes.json", ordenadas)
    salvar("votos.json", votos_all)
    salvar("votantes.json", votantes)
    return ok, falhas


def migrar_votos_antigos(votos_all, votantes):
    """Votos salvos como "S" (formato antigo) -> "S|PARTIDO|UF" (partido e UF no momento do voto)."""
    antigos = [vid for vid, vs in votos_all.items() if any("|" not in str(x) for x in vs.values())]
    if not antigos:
        return 0
    print(f"  atualizando o formato de {len(antigos)} votações já salvas...")
    falhas = 0
    for i, vid in enumerate(antigos, 1):
        try:
            votos, nomes, _, _ = extrair_votos(get_all(f"/votacoes/{vid}/votos", paginar=False))
        except FalhaAPI as e:
            falhas += 1
            print(f"  ! mantido o formato antigo: {e}")
            continue
        if votos:
            votos_all[vid] = votos
            votantes.update(nomes)
        if i % 25 == 0 or i == len(antigos):
            print(f"  formato atualizado {i}/{len(antigos)}")
    return falhas


def completar_objeto(votacoes):
    """Votações nominais sem proposição vinculada (a maioria das 'Mantido o texto.' etc.):
    tenta descobrir a proposição afetada no detalhe da votação. Tenta uma vez por votação."""
    pendentes = [
        r for r in votacoes.values()
        if r.get("nominal") and not r.get("uriProposicao") and not r.get("detalhe")
    ]
    if not pendentes:
        return 0
    print(f"  buscando a proposição de {len(pendentes)} votações nominais sem proposição vinculada...")
    falhas = 0
    for i, r in enumerate(pendentes, 1):
        try:
            j = get(f"/votacoes/{r['id']}")
        except FalhaAPI as e:
            falhas += 1
            print(f"  ! {e}")
            continue
        d = (j or {}).get("dados") or {}
        obj = None
        for chave in ("objetosPossiveis", "proposicoesAfetadas"):
            lista = d.get(chave) or []
            if lista:
                obj = lista[0]
                break
        if obj:
            sigla = " ".join(
                str(x) for x in (obj.get("siglaTipo"), f"{obj['numero']}/{obj.get('ano')}" if obj.get("numero") else None) if x
            )
            r["proposicao"] = r.get("proposicao") or sigla or None
            r["ementa"] = r.get("ementa") or obj.get("ementa")
            r["uriProposicao"] = r.get("uriProposicao") or obj.get("uri")
        r["detalhe"] = True
        if i % 25 == 0 or i == len(pendentes):
            print(f"  detalhes {i}/{len(pendentes)}")
    return falhas


# ------------------------------------------------------------------- pauta
def baixar_pauta(dias_frente=14):
    print("Baixando pauta do plenário...")
    hoje = date.today()
    try:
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
    except FalhaAPI as e:
        print(f"  ! pauta não atualizada (mantida a anterior): {e}")
        return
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
        try:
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
        except FalhaAPI as e:
            print(f"  ! mantido o anterior para o deputado {d['id']}: {e}")
            continue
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
    ap.add_argument("--refazer-dias", type=int, default=7, help="rebaixar votações dos últimos N dias (correções)")
    ap.add_argument("--proposicoes", action="store_true", help="baixar também projetos por deputado")
    ap.add_argument("--desde", default="2025-01-01", help="data inicial das proposições (AAAA-MM-DD)")
    args = ap.parse_args()

    try:
        ok, falhas = baixar_votacoes(args.dias, args.refazer_dias)
    except FalhaAPI as e:
        print(f"\nERRO: não consegui listar as votações ({e}). Os dados existentes foram mantidos.")
        sys.exit(1)
    baixar_pauta()
    if args.proposicoes:
        baixar_proposicoes(args.desde)

    print(f"\nPronto. {ok} votações baixadas, {falhas} falhas (serão tentadas de novo).")
    if falhas and not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
