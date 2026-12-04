# Democracia Simples 1.0

Portal em Python + HTML que baixa dados públicos do Congresso Nacional, organiza em arquivos locais e mostra, em um só lugar: quem são os parlamentares, como votaram, o que está na pauta do plenário e como os votos se relacionam com indicadores sociais por estado.

Projeto pessoal de Vinicius Vasconcelos Pereira — engenheiro de software Jr em transição para engenharia de dados.

## O que o projeto faz

Pipeline ETL em Python, com extração de APIs públicas, transformação em JSON/CSV e visualização em um portal HTML local:

1. **Extração** — deputados e senadores em exercício, votações do plenário da Câmara, pauta das próximas sessões e mapa do Brasil por estado.
2. **Transformação** — normalização dos dados, votos nominais por deputado, totais e orientação por partido, e preenchimento de indicadores por estado.
3. **Carga / visualização** — arquivos em `dados/` consumidos por um portal HTML com hemiciclo, lista de votações, pauta e uma aba de BI.

## Fontes de dados

| Dado | Fonte |
| --- | --- |
| Deputados | API de Dados Abertos da Câmara dos Deputados |
| Senadores | API de Dados Abertos do Senado Federal |
| Votações e pauta | API de Dados Abertos da Câmara dos Deputados |
| Mapa por estado | API de Malhas do IBGE |
| Homicídios por 100 mil hab. | Atlas da Violência (IPEA) — arquivo `Taxa_de_homicidios_registrados_estados_dados.csv` |

## Como rodar

Pré-requisitos: Python 3.10+.

```bash
pip install -r requirements.txt
```

Execute os scripts **nesta ordem**:

```bash
# 1. Baixa o mapa do Brasil e cria o modelo dados/indicadores.csv
py baixar_mapa.py

# 2. Baixa deputados e senadores em exercício
py baixar_parlamentares.py

# 3. Baixa votações do plenário (últimos 60 dias) e a pauta
py baixar_votacoes.py

# 4. Preenche o indicador de homicídios em dados/indicadores.csv
py importar_indicador.py Taxa_de_homicidios_registrados_estados_dados.csv --indicador "Homicídios por 100 mil hab."
```

Opções úteis do `baixar_votacoes.py`:

```bash
py baixar_votacoes.py --dias 180        # mais histórico
py baixar_votacoes.py --proposicoes     # também baixa projetos por deputado (demora alguns minutos)
```

Depois, abra o portal:

```bash
# Windows: clique duas vezes em iniciar_portal.bat
# ou, no terminal:
py -m http.server 8000
```

Acesse `http://localhost:8000`.

## Estrutura

```
.
├── baixar_mapa.py            # Extração: mapa IBGE + modelo de indicadores
├── baixar_parlamentares.py   # Extração: deputados (Câmara) e senadores (Senado)
├── baixar_votacoes.py        # Extração: votações, votos, pauta e proposições
├── importar_indicador.py     # Transformação: CSV do Atlas da Violência -> indicadores.csv
├── index.html                # Portal: Parlamentares, Votações, Pauta e BI
├── iniciar_portal.bat        # Sobe o servidor local (Windows)
├── Taxa_de_homicidios_registrados_estados_dados.csv  # Fonte do indicador (Atlas da Violência/IPEA)
├── requirements.txt
└── dados/                    # Gerado pelos scripts (ignorado pelo git)
    ├── brasil_uf.geojson
    ├── deputados.json
    ├── senadores.json
    ├── votacoes.json
    ├── votos.json
    ├── pauta.json
    ├── proposicoes.json
    ├── indicadores.csv
    └── meta.json
```

## O que cada script entrega

- **`baixar_parlamentares.py`** — `deputados.json`, `senadores.json` e `meta.json` (data da atualização e totais). A API da Câmara é percorrida com paginação; o campo `votos` fica como `null` até a integração com os dados do TSE.
- **`baixar_votacoes.py`** — `votacoes.json` (data, descrição, ementa, resultado, totais e votos por partido), `votos.json` (voto de cada deputado por votação nominal), `pauta.json` (sessões dos próximos 14 dias) e, com `--proposicoes`, `proposicoes.json`. A execução é incremental: votações já baixadas não são baixadas de novo. Há retentativas em caso de falha da API.
- **`baixar_mapa.py`** — `brasil_uf.geojson` e o modelo de `indicadores.csv`, com 4 indicadores sugeridos para os 27 UFs.
- **`importar_indicador.py`** — lê o CSV do Atlas da Violência, mapeia o código IBGE do estado para a sigla da UF e preenche (ou atualiza) o indicador em `dados/indicadores.csv`.

## Aba BI · Cobrança

Na aba **BI · Cobrança** do portal, você marca votações por tema (Meio ambiente, Mulheres, Segurança, Fome e assistência social, Outro) e escolhe se o "Sim" favorece o tema. O portal então mostra:

- mapas por estado do indicador e do % de votos favoráveis ao tema;
- % favorável por partido e por deputado;
- a correlação (r) entre o indicador e o % de votos favoráveis entre os estados.

Correlação não prova causa — o resultado depende de quais votações foram marcadas. As marcações ficam salvas no navegador (localStorage) e podem ser exportadas/importadas em JSON.

## Tecnologias

Python 3 (`requests`, biblioteca padrão), HTML/CSS/JavaScript (portal em arquivo único, sem framework), APIs REST públicas e CSV/JSON como camada de dados.

## Limitações e próximos passos

- Votos por deputado vindos do TSE ainda não estão integrados (`votos: null` em `baixar_parlamentares.py`).
- Votos e projetos do Senado ainda não aparecem no portal.
- Sem testes automatizados e sem logs estruturados — hoje o acompanhamento é por `print`.
- Próximos passos: `requirements.txt` já incluído; adicionar testes para a transformação de indicadores, agendar a atualização dos dados e, depois, migrar a camada `dados/` para um banco (SQLite/PostgreSQL).
