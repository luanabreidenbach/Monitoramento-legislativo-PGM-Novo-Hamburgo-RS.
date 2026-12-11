# Monitor Legislativo – Procuradoria-Geral do Município de Novo Hamburgo

Painel que acompanha diariamente:

| Fonte | O que é monitorado |
|---|---|
| **Câmara Municipal de Novo Hamburgo** – SAPL (<https://sapl.camaranh.rs.gov.br>) | **Todos** os projetos normativos: projetos de lei, de lei complementar, de resolução, de decreto legislativo, de emenda à Lei Orgânica, de sugestão, com seus substitutivos, emendas e vetos. Em tramitação (qualquer ano) e encerrados desde 2024. |
| **Legislação de Novo Hamburgo** – CESPRO (<https://www.cespro.com.br/visualizarLegislacao.php?cdMunicipio=7707>) | **Todas** as normas publicadas desde 2024: leis, leis complementares, emendas à LOM, decretos, portarias e instruções normativas (inclusive as da PGM), ordens de serviço etc. |
| **Câmara dos Deputados** e **Senado Federal** (dados abertos) | **Somente** as proposições que **podem ter relação com a PGM** (procuradores municipais, advocacia pública, honorários, dívida ativa, execução fiscal, precatórios, transação, Fazenda Pública em juízo, improbidade, tributos municipais/IBS…) e as da lista fixa de acompanhamento. |

Em Novo Hamburgo nada é filtrado: a relação com a PGM serve para **destacar** (selo e cor) e para **filtrar**
na aba "Relevantes à PGM". No federal, a relação com a PGM é o critério de entrada.

## O painel

- **Fontes** (abas no alto): *Projetos da Câmara Municipal* · *Normas publicadas (CESPRO)* · *Câmara dos Deputados* · *Senado Federal*.
- **Abas**: *Alterações no período* · *Relevantes à PGM* · *Todos em tramitação* · *Aprovados* · *Arquivados* · *★ Acompanhando*
  (no CESPRO: *Novas e alteradas no período* · *Relevantes à PGM* · *Todas as normas* · *★ Acompanhando*).
- **Busca**: palavras soltas (todas precisam aparecer), "frase exata" entre aspas, número (`39/2026`, `3.759`), autor ou
  título de documento; ignora acentos e maiúsculas. Opção de buscar também no **texto integral**.
- **Filtros**: período, tipo de alteração, espécie/tipo de norma, situação (vigência), relevância PGM, tema, ano.
- **Links**: o número abre a matéria no SAPL (ou a norma no CESPRO); cada documento abre o arquivo original. Projetos
  aprovados mostram a lei gerada e o link para o texto no CESPRO; normas mostram o projeto de origem na Câmara.
- **★ Acompanhar**: a lista fica no navegador; "Copiar link da minha lista" leva a lista a outro computador.
- **Exportar**: botões **Excel** e **Word** exportam exatamente a lista filtrada na tela.
- Os quadros numéricos do topo são clicáveis e aplicam o filtro correspondente.

## O que é detectado a cada coleta

- **Câmara**: novos projetos; novos documentos (parecer jurídico da Procuradoria da Câmara, pareceres das comissões,
  emendas, substitutivos, vetos, redação final, autógrafo, mensagens, ofícios); novas tramitações; mudança de
  situação; votações; norma gerada; saída de tramitação (aprovado ou arquivado).
- **CESPRO**: novas normas publicadas; mudança de vigência (revogada, vigência esgotada…).
- **Federal**: novas proposições de interesse; novos andamentos; mudança de situação; encerramento.

> **Primeira coleta (linha de base)**: como não há histórico anterior, as "alterações" exibidas são as tramitações e
> publicações dos últimos 30 dias informadas pelas próprias fontes (marcadas como "histórico").

## Relevância para a PGM

Regras editáveis em **`config/regras-pgm.json`** (Novo Hamburgo) e **`config/federal.json`** (federal). Cada regra tem
um padrão (expressão regular sobre o texto em maiúsculas e sem acentos), um peso e uma explicação:

- **Alta (relação direta)**: PGM/Procuradoria-Geral do Município, procuradores municipais, advocacia pública,
  Lei nº 2.257/2011 (organização da PGM), Lei nº 3.487/2023 (honorários de sucumbência), honorários advocatícios,
  Lei nº 3.238/2019 (Câmara de Conciliação de Precatórios), pareceres referenciais/atos da PGM.
- **Média/baixa (relação indireta)**: transação (Lei nº 3.630/2025), dívida ativa e execução fiscal (Lei nº 3.237/2019),
  precatórios/RPV, conciliação, desapropriação, regularização fundiária, bens públicos (LC nº 3.649/2025), parcelamento/
  anistia/remissão, improbidade e processo disciplinar, estrutura organizacional (Lei nº 3.572/2025), regime jurídico
  (Lei nº 333/2000) e cargos (Lei nº 334/2000), IPASEM, matéria tributária (LC nº 1.031/2003 – CTM), licitações e contratos.

A análise usa ementa, títulos e nomes de documentos e, nas regras com `padrao_texto`, o **texto integral** (projetos,
emendas, substitutivos, vetos, redação final e mensagens da Câmara; texto compilado das normas do CESPRO). Os trechos
encontrados aparecem no cartão. Depois de editar as regras, reaplique sem baixar nada:

```
Atualizar-agora.bat --so-reclassificar        (ou: python coletor/coletor.py --so-reclassificar)
```

Para acompanhar sempre uma proposição federal específica, acrescente uma linha em `"acompanhar"` no
`config/federal.json` (ex.: `{ "casa": "cd", "sigla": "PL", "numero": 1234, "ano": 2026, "nota": "…" }`; `cd` =
Câmara dos Deputados, `sf` = Senado).

Trata-se de triagem automática: confira sempre na fonte. PDFs digitalizados (imagem) não têm texto legível.

## Publicação online e atualização automática

O sistema foi feito para rodar no **GitHub** (gratuito), sem precisar de computador ligado:

1. Crie um repositório no GitHub (pode ser privado, se o plano permitir Pages privado; senão, público) e envie esta pasta.
2. Em **Settings → Pages**, escolha *Source: GitHub Actions*.
3. Em **Actions**, rode o fluxo **"Coleta e publicação do painel"** (*Run workflow*). A primeira coleta (linha de
   base) leva de 30 a 60 minutos; as seguintes, poucos minutos.
4. O painel fica em `https://<usuario>.github.io/<repositorio>/`. A coleta roda sozinha de segunda a sexta às 08:10 e
   17:10 (horário de Brasília) e guarda a base em `dados/`.

**Se alguma fonte recusar os servidores do GitHub** (aconteceu com a Câmara de Porto Alegre), rode a coleta num
computador da Procuradoria: instale o Python 3 e o Git, clone o repositório e agende com
`powershell -ExecutionPolicy Bypass -File instalar-agendamento.ps1` (padrão 09:00; `-Hora 08:30` para mudar;
`-Remover` para desfazer). O `Atualizar-agora.bat` coleta e envia a base ao GitHub, que republica o painel.

| O que fazer | Como |
|---|---|
| Ver o painel | Endereço do GitHub Pages, ou `Abrir-painel.bat` (cópia local) |
| Atualizar agora | Aba **Actions → Run workflow**, ou `Atualizar-agora.bat` |
| Só reaplicar regras | `Atualizar-agora.bat --so-reclassificar` (ou Run workflow com *reclassificar*) |
| Ver se deu certo | Indicador colorido no topo do painel (clique para detalhes) e aba **Actions** |

## Estrutura

```
coletor/coletor.py     orquestra a coleta, compara com a anterior, classifica e gera o painel
coletor/sapl.py        leitura do SAPL da Câmara (a API do SAPL é fechada; lê as páginas públicas)
coletor/cespro.py      leitura do CESPRO (API interna do portal, município 7707)
coletor/federal.py     dados abertos da Câmara dos Deputados e do Senado
coletor/textos.py      extração de texto de PDF/DOCX/ODT/RTF/DOC (cache em dados/textos/)
coletor/regras.py      aplicação das regras de relevância e temas
config/                regras e parâmetros (editáveis)
dados/estado.json      base completa (itens + histórico de alterações)
painel/                painel (index.html, app.js, exportar.js, estilo.css; dados.js e textos-*.js gerados)
```
