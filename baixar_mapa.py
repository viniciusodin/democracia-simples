"""
Baixa o mapa do Brasil por estados (IBGE) e cria o modelo dados/indicadores.csv.

Uso:  py baixar_mapa.py
"""

import csv
from pathlib import Path

import requests

PASTA = Path("dados")
PASTA.mkdir(exist_ok=True)

URL = (
    "https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR"
    "?formato=application/vnd.geo+json&qualidade=minima&intrarregiao=UF"
)

UFS = ["AC", "AL", "AM", "AP", "BA", "CE", "DF", "ES", "GO", "MA", "MG", "MS", "MT", "PA", "PB",
       "PE", "PI", "PR", "RJ", "RN", "RO", "RR", "RS", "SC", "SE", "SP", "TO"]

# Indicadores sugeridos. Preencha a coluna "valor" (use o dado mais recente de cada fonte).
INDICADORES = [
    ("Homicídios por 100 mil hab.", "por 100 mil", "Atlas da Violência (IPEA) ou Anuário FBSP"),
    ("Desmatamento", "km²", "INPE/PRODES (TerraBrasilis) ou MapBiomas Alerta"),
    ("Insegurança alimentar grave", "% dos domicílios", "IBGE (PNAD, segurança alimentar)"),
    ("Feminicídios por 100 mil mulheres", "por 100 mil", "Anuário Brasileiro de Segurança Pública (FBSP)"),
]


def main():
    print("Baixando mapa dos estados (IBGE)...")
    r = requests.get(URL, timeout=60)
    r.raise_for_status()
    (PASTA / "brasil_uf.geojson").write_bytes(r.content)
    print(f"  salvo: dados/brasil_uf.geojson ({len(r.content) // 1024} KB)")

    modelo = PASTA / "indicadores.csv"
    if modelo.exists():
        print("  dados/indicadores.csv já existe, não foi alterado.")
        return
    # utf-8-sig e ";" para abrir direto no Excel em português
    with open(modelo, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["indicador", "ano", "uf", "valor", "unidade", "fonte"])
        for nome, unidade, fonte in INDICADORES:
            for uf in UFS:
                w.writerow([nome, "", uf, "", unidade, fonte])
    print("  criado modelo: dados/indicadores.csv (preencha 'ano' e 'valor')")


if __name__ == "__main__":
    main()
