# Democracia Simples

Portal para qualquer pessoa conferir **como cada deputado e cada partido votou** no plenário da Câmara, com filtros por partido e por estado. Os dados são oficiais (Dados Abertos da Câmara e do Senado) e se atualizam sozinhos todos os dias.

**Site:** `https://viniciusodin.github.io/democracia-simples/`

## O que o portal mostra

- **Parlamentares:** hemiciclo com os 513 deputados e 81 senadores, com busca por nome e filtros por partido e estado.
- **Votações:** votações nominais do plenário, quem votou como, resultado por partido e por estado, orientação das lideranças e voto fora da orientação. Cada votação tem link para compartilhar.
- **Pauta:** próximas sessões do plenário.
- **BI (beta):** compara o voto dos estados com um indicador (hoje, homicídios do Atlas da Violência). As votações de cada tema são marcadas por quem usa.
- **Sobre e metodologia:** fontes, como ler os dados e limites.

## Como funciona

```
index.html, app.js, style.css   -> o site (sem bibliotecas externas)
dados/*.json, indicadores.csv   -> dados que o site lê
baixar_parlamentares.py         -> deputados e senadores
baixar_votacoes.py              -> votações, votos, orientações e pauta
baixar_mapa.py, importar_indicador.py -> mapa dos estados e indicadores
.github/workflows/publicar.yml  -> atualiza os dados e publica o site
```

A automação roda duas vezes por dia (08:00 e 23:30, horário de Brasília): baixa os dados, grava em `dados/` só se algo mudou e publica o site no GitHub Pages. Se a atualização falhar, o site continua no ar com os dados anteriores e a falha aparece na aba **Actions**.

Cuidados com a qualidade dos dados:
- Falha de rede nunca vira "votação simbólica": a votação é pulada e tentada de novo.
- Os arquivos só são trocados se passarem na validação.
- As votações dos últimos 7 dias são baixadas de novo, para pegar correções da Câmara.
- Partido e estado de cada voto são os informados pela Câmara na votação (suplentes e trocas de partido aparecem certos).

## Rodar no seu computador

```bash
pip install -r requirements.txt
python baixar_parlamentares.py
python baixar_votacoes.py        # a primeira execução demora alguns minutos
python -m http.server 8000 --bind 127.0.0.1
# abra http://localhost:8000
```

No Windows, o arquivo `iniciar_portal.bat` abre o servidor local.

Para baixar também os projetos de cada deputado: `python baixar_votacoes.py --proposicoes`.

## Segurança

- Site estático, sem login, sem banco de dados e sem cookies.
- Política de segurança do navegador (CSP) restringe scripts e imagens ao próprio site e às fotos oficiais da Câmara e do Senado.
- Todo texto vindo das APIs é escapado antes de ir para a tela.
- A automação usa só o `GITHUB_TOKEN` do repositório, sem chaves ou senhas.
- Para o repositório: ative autenticação em dois fatores na conta, proteção da branch `main`, Dependabot e secret scanning (Settings → Security).

## Limites atuais e próximos passos

- [ ] Votações do Senado.
- [ ] Orientação dos partidos que estão dentro de blocos (hoje aparece na linha "Orientações registradas").
- [ ] Alinhamento de cada parlamentar com o governo e com o próprio partido ao longo do tempo.
- [ ] Mais indicadores no BI, sempre com fonte oficial e ano.
- [ ] Votações de comissões.

## Dados e licença

Os dados vêm de fontes públicas oficiais (Câmara dos Deputados, Senado Federal, IBGE e IPEA). O código é livre sob a licença MIT (arquivo `LICENSE`).

Encontrou um erro ou tem uma ideia? Abra uma *issue* neste repositório.
