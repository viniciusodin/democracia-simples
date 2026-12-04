"""
Preenche dados/indicadores.csv a partir de um CSV baixado do Atlas da Violência (IPEA)
no nível "Estados" (colunas: Período, Região ID, Valor).

Uso:
    py importar_indicador.py Taxa_de_homicidios_registrados_estados_dados.csv --indicador "Homicídios por 100 mil hab."
    py importar_indicador.py arquivo.csv --indicador "Feminicídios por 100 mil mulheres" --ano 2023

Opções:
    --ano      ano a importar (padrão: o mais recente do arquivo)
    --unidade, --fonte   usados só se o indicador ainda não existir em indicadores.csv
"""

import argparse
import csv
import sys
from pathlib import Path

DESTINO = Path("dados") / "indicadores.csv"
CAMPOS = ["indicador", "ano", "uf", "valor", "unidade", "fonte"]

# código IBGE do estado -> sigla
UF = {11: "RO", 12: "AC", 13: "AM", 14: "RR", 15: "PA", 16: "AP", 17: "TO", 21: "MA", 22: "PI",
      23: "CE", 24: "RN", 25: "PB", 26: "PE", 27: "AL", 28: "SE", 29: "BA", 31: "MG", 32: "ES",
      33: "RJ", 35: "SP", 41: "PR", 42: "SC", 43: "RS", 50: "MS", 51: "MT", 52: "GO", 53: "DF"}


def abrir_csv(caminho):
    """Lê um CSV detectando o separador (',' ou ';') e devolve (separador, linhas)."""
    texto = Path(caminho).read_text(encoding="utf-8-sig")
    primeira = texto.splitlines()[0]
    sep = ";" if primeira.count(";") > primeira.count(",") else ","
    return sep, list(csv.DictReader(texto.splitlines(), delimiter=sep))


def ler_origem(caminho):
    sep, linhas = abrir_csv(caminho)
    dados = {}  # ano -> {uf: valor}
    for l in linhas:
        chaves = {k.strip().lower(): v for k, v in l.items() if k}
        periodo = chaves.get("período") or chaves.get("periodo") or ""
        regiao = chaves.get("região id") or chaves.get("regiao id") or ""
        valor = (chaves.get("valor") or "").strip()
        if not periodo or not regiao.strip().isdigit() or valor == "":
            continue
        uf = UF.get(int(regiao))
        if not uf:
            continue  # ignora Brasil, regiões, municípios
        v = float(valor.replace(",", ".")) if sep == ";" else float(valor)
        dados.setdefault(periodo[:4], {})[uf] = v
    return dados


def ler_destino():
    if not DESTINO.exists():
        return []
    sep, linhas = abrir_csv(DESTINO)
    return [{c: (l.get(c) or "").strip() for c in CAMPOS} for l in linhas]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("arquivo")
    ap.add_argument("--indicador", required=True)
    ap.add_argument("--ano")
    ap.add_argument("--unidade", default="")
    ap.add_argument("--fonte", default="")
    a = ap.parse_args()

    origem = ler_origem(a.arquivo)
    if not origem:
        sys.exit("Não encontrei dados por estado nesse arquivo (confira se baixou o nível 'Estados').")
    ano = a.ano or max(origem)
    if ano not in origem:
        sys.exit(f"Ano {ano} não existe no arquivo. Anos disponíveis: {min(origem)} a {max(origem)}")
    valores = origem[ano]

    linhas = ler_destino()
    existentes = {(l["indicador"], l["uf"]): l for l in linhas}
    novas = 0
    for uf, v in valores.items():
        reg = existentes.get((a.indicador, uf))
        if reg is None:
            reg = {"indicador": a.indicador, "ano": "", "uf": uf, "valor": "",
                   "unidade": a.unidade, "fonte": a.fonte}
            linhas.append(reg)
            novas += 1
        reg["ano"] = ano
        reg["valor"] = f"{v:.2f}".replace(".", ",")

    DESTINO.parent.mkdir(exist_ok=True)
    with open(DESTINO, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS, delimiter=";")
        w.writeheader()
        w.writerows(linhas)

    ordem = sorted(valores.items(), key=lambda x: -x[1])
    print(f"Indicador: {a.indicador} | ano {ano} | {len(valores)} estados preenchidos"
          + (f" ({novas} linhas novas)" if novas else ""))
    print("  Maiores: " + ", ".join(f"{u} {v:.1f}" for u, v in ordem[:3]))
    print("  Menores: " + ", ".join(f"{u} {v:.1f}" for u, v in ordem[-3:]))
    print(f"  salvo: {DESTINO}")


if __name__ == "__main__":
    main()
