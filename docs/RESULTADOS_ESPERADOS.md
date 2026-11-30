# Resultados Esperados

Valores obtidos executando localmente **exatamente o mesmo código** do pipeline
(Glue Job em PySpark + SELECT dos CTAS) sobre o arquivo `Base_Financeiro.xlsx`
versionado no repositório. Use para conferir o resultado no Athena: se os números
baterem, o seu Lakehouse está correto.

> Formato dos números: separador de milhar `,` e decimal `.` (padrão do Athena).

## Volumetria por camada

| Tabela (Trusted)   | Linhas  |
|--------------------|--------:|
| dim_cliente        |  5.580  |
| dim_fornecedor     |  4.788  |
| dim_localidade     |     11  |
| fato_pagamentos    | 23.737  |
| fato_recebimentos  | 37.934  |

## Totais de controle (usados nas checagens de qualidade)

| Controle                                   | Valor              |
|--------------------------------------------|-------------------:|
| Soma de `valor_movimento` – pagamentos     | 509.625.200,92     |
| Soma de `valor_movimento` – recebimentos   | 501.446.756,44     |
| Pagamentos em atraso (`dias_atraso > 0`)   | 8.433              |
| Recebimentos em dia (`dias_atraso = 0`)    | 31.425             |
| Pagamentos sem fornecedor cadastrado       | 60 (0,25%)         |
| Recebimentos sem cliente cadastrado        | 3 (0,01%)          |

## Indicadores (camada Curated)

### 01_ind_total_pagamento_fornecedor (1416 linhas)

| cod_fornecedor   | fornecedor                      | estado            |   qtd_pagamentos |   total_pagamento |
|:-----------------|:--------------------------------|:------------------|-----------------:|------------------:|
| F0039100         | BENITES E SANDOVAL E ASSOCIADOS | AMAZONAS          |            6,943 |     91,889,558.18 |
| F0240200         | MARIN E BARROS                  | RIO DE JANEIRO    |              290 |     52,615,273.56 |
| F0268000         | TELES E CORDEIRO S.A.           | RIO GRANDE DO SUL |               37 |     19,725,831.20 |
| F0231200         | PAES E ORTEGA                   | CEARÁ             |              296 |     15,424,061.95 |
| F0012600         | TAMOIO COMERCIAL LTDA.          | SÃO PAULO         |               72 |     14,590,898.74 |
| F0039400         | TELES COMERCIAL LTDA.           | MINAS GERAIS      |              322 |     11,977,568.45 |
| F0256000         | GREGO E CALDEIRA                | AMAZONAS          |              222 |     11,600,119.03 |
| T0037300         | ORTEGA-ORTEGA                   | SÃO PAULO         |              108 |     11,192,502.47 |
| F0261300         | FERNANDES-CORREIA               | MINAS GERAIS      |               57 |     10,339,540.83 |
| F0146302         | D ÁVILA LTDA.                   | SÃO PAULO         |               31 |      8,443,390.85 |

### 02_ind_total_recebimento_estado (11 linhas)

| estado            | sigla_uf   |   qtd_recebimentos |   total_recebimento |
|:------------------|:-----------|-------------------:|--------------------:|
| SÃO PAULO         | SP         |             11,500 |      109,393,013.72 |
| MATO GROSSO       | MT         |              2,838 |      107,436,012.80 |
| MINAS GERAIS      | MG         |              3,448 |       67,920,556.54 |
| RIO DE JANEIRO    | RJ         |              4,685 |       57,174,654.17 |
| AMAZONAS          | AM         |              4,305 |       49,666,156.40 |
| CEARÁ             | CE         |              3,856 |       43,082,227.80 |
| PERNAMBUCO        | PE         |              4,057 |       41,908,495.54 |
| RIO GRANDE DO SUL | RS         |              1,835 |       10,649,443.99 |
| SANTA CATARINA    | SC         |                823 |        7,510,556.43 |
| PARANÁ            | PR         |                584 |        6,704,352.24 |
| NAO IDENTIFICADO  | ND         |                  3 |            1,286.82 |

### 03_ind_qtd_recebimento_em_dia_cidade (12 linhas)

| cidade           | estado            |   qtd_recebimentos_em_dia |
|:-----------------|:------------------|--------------------------:|
| SAO PAULO        | SÃO PAULO         |                     8,225 |
| RIO DE JANEIRO   | RIO DE JANEIRO    |                     3,744 |
| MANAUS           | AMAZONAS          |                     3,643 |
| RECIFE           | PERNAMBUCO        |                     3,343 |
| FORTALEZA        | CEARÁ             |                     3,058 |
| BELO HORIZONTE   | MINAS GERAIS      |                     2,704 |
| CUIABA           | MATO GROSSO       |                     2,461 |
| PORTO ALEGRE     | RIO GRANDE DO SUL |                     1,536 |
| CAMPINAS         | SÃO PAULO         |                     1,452 |
| FLORIANOPOLIS    | SANTA CATARINA    |                       723 |
| CURITIBA         | PARANÁ            |                       533 |
| NAO IDENTIFICADO | NAO IDENTIFICADO  |                         3 |

### 04_ind_qtd_pagamento_atraso_estado (11 linhas)

| estado            | sigla_uf   |   qtd_pagamentos_em_atraso |
|:------------------|:-----------|---------------------------:|
| AMAZONAS          | AM         |                      6,066 |
| SÃO PAULO         | SP         |                        993 |
| CEARÁ             | CE         |                        343 |
| MINAS GERAIS      | MG         |                        297 |
| RIO DE JANEIRO    | RJ         |                        225 |
| MATO GROSSO       | MT         |                        162 |
| RIO GRANDE DO SUL | RS         |                        144 |
| PERNAMBUCO        | PE         |                        129 |
| SANTA CATARINA    | SC         |                         34 |
| PARANÁ            | PR         |                         28 |
| NAO IDENTIFICADO  | ND         |                         12 |

> No Indicador 1 aparecem só os 10 maiores; a tabela completa tem 1.416 linhas
> (fornecedores que tiveram pelo menos um pagamento).
