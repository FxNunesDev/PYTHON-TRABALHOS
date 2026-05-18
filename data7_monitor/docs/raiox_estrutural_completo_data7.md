# Raio-X estrutural completo do PostgreSQL Data7

## Objetivo
Mapear toda a estrutura vis?vel do PostgreSQL do Data7, com invent?rio por schema, tipos de objeto, colunas, chaves e relacionamentos, sem infer?ncia de neg?cio al?m do que o banco e os documentos oficiais sustentam.

## Padr?o de conex?o
- Conex?o feita pelo padr?o oficial do projeto via `db.py` e `.env`.
- Nenhuma credencial ? exposta neste documento.

## Panorama geral
- Schemas n?o sist?micos encontrados: **23**
- Objetos totais n?o sist?micos (tabelas + views): **1944**
- Maior schema por volume estrutural: **dbo** com 771 objetos

## Resumo por schema
| schema | tabelas | views | total | leitura funcional |
|---|---:|---:|---:|---|
| dbo | 754 | 17 | 771 | N?cleo do sistema: opera??o/OS, cadastros, financeiro mestre, apoio administrativo e integra??es. |
| escritafiscal | 264 | 0 | 264 | M?dulo fiscal oficial: NFS-e, NF-e, itens fiscais e eventos. |
| agricultura | 166 | 0 | 166 | Dom?nio agr?cola especializado. |
| replicacao | 148 | 0 | 148 | Schema funcional especializado / apoio |
| compra | 110 | 0 | 110 | Schema funcional especializado / apoio |
| customizado | 77 | 0 | 77 | Extens?es, views e apoio customizado do sistema. |
| financeiro | 75 | 0 | 75 | Apoio financeiro, remessas, cobran?a, renegocia??o e integra??es. |
| venda | 73 | 0 | 73 | M?dulo comercial: vendas, itens, parcelas e pontes para fiscal. |
| pcp | 39 | 0 | 39 | Planejamento e controle de produ??o. |
| forcavenda | 36 | 0 | 36 | Configura??es e automa??es de for?a de venda. |
| agente | 27 | 0 | 27 | Automa??o, agentes e integra??es auxiliares. |
| pecuaria | 27 | 0 | 27 | Dom?nio pecu?rio especializado. |
| folhalite | 22 | 0 | 22 | M?dulo de pessoal / folha. |
| dicionario | 18 | 0 | 18 | Configura??o sem?ntica, par?metros e dicion?rios. |
| frenteloja | 14 | 0 | 14 | Ponto de venda / frente de loja. |
| ativofixo | 13 | 0 | 13 | Ativo fixo e patrim?nio. |
| datachef | 13 | 0 | 13 | Opera??o especializada ligada ao ecossistema DataChef. |
| receituario | 12 | 0 | 12 | Receitu?rio / apoio espec?fico de dom?nio. |
| geral | 11 | 0 | 11 | Tabelas gerais e configura??o compartilhada. |
| registradora | 11 | 0 | 11 | Registradora / apoio transacional. |
| hotel | 8 | 0 | 8 | Dom?nio hoteleiro especializado. |
| estoque | 7 | 0 | 7 | M?dulo de estoque e invent?rio. |
| contabil | 2 | 0 | 2 | Apoio cont?bil. |

## Invent?rio estrutural por schema
> `est_rows` ? uma estimativa estrutural derivada do cat?logo do PostgreSQL. N?o deve ser tratada como contagem exata sem confer?ncia dedicada.

### Schema `dbo`
N?cleo do sistema: opera??o/OS, cadastros, financeiro mestre, apoio administrativo e integra??es.

| objeto | tipo | colunas | linhas est. | PK | FKs de sa?da |
|---|---|---:|---:|---|---|
| achavendedorcomissao | VIEW | 6 | -1 | - | - |
| classificacaocobranca | VIEW | 29 | -1 | - | - |
| customizado_relatorio_notas_emitidas | VIEW | 34 | -1 | - | - |
| customizadorelatoriocurvaabcpormarca | VIEW | 34 | -1 | - | - |
| digitacaocontagemestoque | VIEW | 28 | -1 | - | - |
| logsistemadetalheview | VIEW | 6 | -1 | - | - |
| logsistemaview | VIEW | 14 | -1 | - | - |
| parcela | VIEW | 6 | -1 | - | - |
| parcelavendanfe | VIEW | 6 | -1 | - | - |
| produtoentregar | VIEW | 16 | -1 | - | - |
| relatoriocomissao_recebimento_novo | VIEW | 39 | -1 | - | - |
| totalizador_condicao_pagamento | VIEW | 7 | -1 | - | - |
| totalizador_situacao_ordemservico | VIEW | 7 | -1 | - | - |
| totalizador_vendedor | VIEW | 8 | -1 | - | - |
| vendarapidamodelo5 | VIEW | 224 | -1 | - | - |
| viewmovimentacaoestoque | VIEW | 20 | -1 | - | - |
| vw_dashboard_faturamento_os | VIEW | 23 | -1 | - | - |
| abastecimentoconcentrador | BASE TABLE | 32 | -1 | codabastecimentoconcentrador | - |
| acessodllbpl | BASE TABLE | 4 | 78 | codusuario, nomedllbpl, rotina | codusuario -> dbo.usuario(codusuario) |
| acessoempresa | BASE TABLE | 4 | 22 | codusuario, codempresa, codfilial | - |
| acessomenu | BASE TABLE | 4 | 3268 | codusuario, codmodulo, codmenu | - |
| acessomodulo | BASE TABLE | 3 | 9 | codusuario, codmodulo | - |
| acessoprocessotabela | BASE TABLE | 4 | 6124 | codusuario, codtabela, codprocessotabela | - |
| acessoregraanaliseconciliacaobancaria | BASE TABLE | 3 | -1 | codusuario, codregraanaliseconciliacaobancaria | - |
| acessoregraanaliseconferenciavenda | BASE TABLE | 3 | -1 | codusuario, codregraanaliseconferenciavenda | - |
| acessoregraanaliseformatrocochequeemitido | BASE TABLE | 3 | -1 | codusuario, codregraanaliseformatrocochequeemitido | - |
| acessoregraanaliseformatrocochequerecebido | BASE TABLE | 3 | -1 | codusuario, codregraanaliseformatrocochequerecebido | - |
| acessoregraanaliseformatrocodeposito | BASE TABLE | 3 | -1 | codusuario, codregraanaliseformatrocodeposito | - |
| acessoregraanaliseformatrocodinheiro | BASE TABLE | 3 | -1 | codusuario, codregraanaliseformatrocodinheiro | - |
| acessoregraanaliseformatrocooutros | BASE TABLE | 3 | -1 | codusuario, codregraanaliseformatrocooutros | - |
| acessoregraanalisefretevenda | BASE TABLE | 3 | 5 | codusuario, codregraanalisefretevenda | - |
| acessoregraanalisepagamentochequeemitido | BASE TABLE | 3 | -1 | codregraanalisepagamentochequeemitido, codusuario | codregraanalisepagamentochequeemitido -> dbo.regraanalisepagamentochequeemitido(codregraanalisepagamentochequeemitido) |
| acessoregraanalisepagamentochequerecebido | BASE TABLE | 3 | -1 | codregraanalisepagamentochequerecebido, codusuario | codregraanalisepagamentochequerecebido -> dbo.regraanalisepagamentochequerecebido(codregraanalisepagamentochequerecebido) |
| acessoregraanalisepagamentodeposito | BASE TABLE | 3 | -1 | codregraanalisepagamentodeposito, codusuario | codregraanalisepagamentodeposito -> dbo.regraanalisepagamentodeposito(codregraanalisepagamentodeposito) |
| acessoregraanalisepagamentodinheiro | BASE TABLE | 3 | -1 | codregraanalisepagamentodinheiro, codusuario | codregraanalisepagamentodinheiro -> dbo.regraanalisepagamentodinheiro(codregraanalisepagamentodinheiro) |
| acessoregraanalisepagamentooutros | BASE TABLE | 3 | -1 | codregraanalisepagamentooutros, codusuario | codregraanalisepagamentooutros -> dbo.regraanalisepagamentooutros(codregraanalisepagamentooutros) |
| acessoregraanalisepagamentopix | BASE TABLE | 3 | -1 | codregraanalisepagamentopix, codusuario | codregraanalisepagamentopix -> dbo.regraanalisepagamentopix(codregraanalisepagamentopix) |
| acessoregraanalisepagamentotrococheque | BASE TABLE | 3 | -1 | codregraanalisepagamentotrococheque, codusuario | codregraanalisepagamentotrococheque -> dbo.regraanalisepagamentotrococheque(codregraanalisepagamentotrococheque) |
| acessoregraanalisepagamentotrocodeposito | BASE TABLE | 3 | -1 | codregraanalisepagamentotrocodeposito, codusuario | codregraanalisepagamentotrocodeposito -> dbo.regraanalisepagamentotrocodeposito(codregraanalisepagamentotrocodeposito) |
| acessoregraanalisepagamentotrocodinheiro | BASE TABLE | 3 | -1 | codregraanalisepagamentotrocodinheiro, codusuario | codregraanalisepagamentotrocodinheiro -> dbo.regraanalisepagamentotrocodinheiro(codregraanalisepagamentotrocodinheiro) |
| acessoregraanalisepagamentotrocooutros | BASE TABLE | 3 | -1 | codregraanalisepagamentotrocooutros, codusuario | codregraanalisepagamentotrocooutros -> dbo.regraanalisepagamentotrocooutros(codregraanalisepagamentotrocooutros) |
| acessoregraanaliseparcelachequevenda | BASE TABLE | 3 | 12 | codusuario, codregraanaliseparcelachequevenda | - |
| acessoregraanaliseparcelavenda | BASE TABLE | 3 | 67 | codusuario, codregraanaliseparcelavenda | - |
| acessoregraanaliseprodutosaidaproduto | BASE TABLE | 3 | 18 | codusuario, codregraanaliseprodutosaidaproduto | - |
| acessoregraanaliseprodutovenda | BASE TABLE | 3 | 151 | codusuario, codregraanaliseprodutovenda | - |
| acessoregraanaliseprodutovendagrade | BASE TABLE | 3 | -1 | codusuario, codregraanaliseprodutovendagrade | - |
| acessoregraanaliseprodutovendalote | BASE TABLE | 3 | -1 | codusuario, codregraanaliseprodutovendalote | - |
| acessoregraanaliseprodutovendaserie | BASE TABLE | 3 | -1 | codusuario, codregraanaliseprodutovendaserie | - |
| acessoregraanaliserecebimentocheque | BASE TABLE | 3 | -1 | codusuario, codregraanaliserecebimentocheque | - |
| acessoregraanaliserecebimentodeposito | BASE TABLE | 3 | -1 | codusuario, codregraanaliserecebimentodeposito | - |
| acessoregraanaliserecebimentodepositonaoidentificado | BASE TABLE | 3 | -1 | codusuario, codregraanaliserecebimentodepositonaoidentificado | - |
| acessoregraanaliserecebimentodinheiro | BASE TABLE | 3 | -1 | codusuario, codregraanaliserecebimentodinheiro | - |
| acessoregraanaliserecebimentooutros | BASE TABLE | 3 | -1 | codusuario, codregraanaliserecebimentooutros | - |
| acessoregraanaliserecebimentopix | BASE TABLE | 3 | -1 | codregraanaliserecebimentopix, codusuario | codregraanaliserecebimentopix -> dbo.regraanaliserecebimentopix(codregraanaliserecebimentopix) |
| acessoregraanaliserecebimentotrocochequeemitido | BASE TABLE | 3 | 1 | codusuario, codregraanaliserecebimentotrocochequeemitido | - |
| acessoregraanaliserecebimentotrocochequerecebido | BASE TABLE | 3 | 1 | codusuario, codregraanaliserecebimentotrocochequerecebido | - |
| acessoregraanaliserecebimentotrocodeposito | BASE TABLE | 3 | 1 | codusuario, codregraanaliserecebimentotrocodeposito | - |
| acessoregraanaliserecebimentotrocodinheiro | BASE TABLE | 3 | 2 | codusuario, codregraanaliserecebimentotrocodinheiro | - |
| acessoregraanaliserecebimentotrocooutros | BASE TABLE | 3 | -1 | codusuario, codregraanaliserecebimentotrocooutros | - |
| acessoregraanaliserecebimentotrocovale | BASE TABLE | 3 | -1 | codusuario, codregraanaliserecebimentotrocovale | - |
| acessoregraanaliserecebimentovale | BASE TABLE | 3 | -1 | codusuario, codregraanaliserecebimentovale | - |
| acessoregraanaliserenegociacaocontareceber | BASE TABLE | 3 | -1 | codusuario, codregraanaliserenegociacaocontareceber | - |
| acessoregraanalisesaidaproduto | BASE TABLE | 3 | -1 | codusuario, codregraanalisesaidaproduto | - |
| acessoregraanalisetitulopagamento | BASE TABLE | 3 | 18 | codusuario, codregraanalisetitulo | - |
| acessoregraanalisetitulorecebimento | BASE TABLE | 3 | 13 | codusuario, codregraanalisetitulo | - |
| acessoregraanalisetitulorenegociacaocontareceber | BASE TABLE | 3 | -1 | codusuario, codregraanalisetitulorenegociacaocontareceber | - |
| acessoregraanalisevenda | BASE TABLE | 3 | 170 | codusuario, codregraanalisevenda | - |
| acessorioobjetoordemservico | BASE TABLE | 3 | -1 | codacessorioobjetoordemservico | - |
| acessorioordemservico | BASE TABLE | 5 | -1 | codempresa, codordemservico, codacessorioobjetoordemservico | - |
| acessotabela | BASE TABLE | 15 | 9707 | codusuario, codtabela | - |
| acessoteclaatalho | BASE TABLE | 3 | 48 | codteclaatalho, codusuario | - |
| acumuladorestoque | BASE TABLE | 6 | -1 | codacumuladorestoque | - |
| admfinanceira | BASE TABLE | 12 | 4 | codadmfinanceira | - |
| agencia | BASE TABLE | 17 | 14 | numerobanco, numeroagencia | - |
| agenda_contato | BASE TABLE | 40 | -1 | codcontato | - |
| agenda_tarefa | BASE TABLE | 19 | 4 | codtarefa | - |
| agente | BASE TABLE | 5 | -1 | codagente | - |
| ajsutecontareceberparcial | BASE TABLE | 5 | -1 | - | - |
| ajsutecontareceberparcial2 | BASE TABLE | 5 | -1 | - | - |
| ajuda | BASE TABLE | 17 | 3852 | codajuda | - |
| alinea | BASE TABLE | 2 | 39 | codalinea | - |
| amarracaocontabil | BASE TABLE | 2 | -1 | codamarracaocontabil | - |
| anexoemail | BASE TABLE | 5 | -1 | id | - |
| antigatabela_solicitacaocompra | BASE TABLE | 33 | -1 | codempresa, codsolicitacaocompra, itemsolicitacaocompra | - |
| apagar_contarecebernegociado | BASE TABLE | 2 | -1 | - | - |
| aplicacaoparametro | BASE TABLE | 4 | -1 | codparametro, item | - |
| apontamentoservicoos | BASE TABLE | 67 | 22463 | codempresa, codordemservico, item | - |
| apuracaoresultado | BASE TABLE | 8 | -1 | - | - |
| arquivoanexoemail | BASE TABLE | 4 | 4 | id | - |
| atividadeeconomicafilial | BASE TABLE | 5 | 1 | codempresa, codfilial, cnae | - |
| atualizaversaotriggerdesativada | BASE TABLE | 3 | -1 | nomeschema, nometabela, nometrigger | - |
| auxreplicador | BASE TABLE | 2 | -1 | nome | - |
| balanca | BASE TABLE | 15 | -1 | codbalanca | - |
| banco | BASE TABLE | 25 | 245 | numerobanco | - |
| bancoreferenciacliente | BASE TABLE | 13 | -1 | codcliente, nome | - |
| basereplicar | BASE TABLE | 5 | -1 | codbasereplicar | - |
| bhassuntocontato | BASE TABLE | 2 | 3 | codassunto | - |
| bhcontatoclientequalidade | BASE TABLE | 15 | -1 | codcontato | - |
| bhcontroleferramenta | BASE TABLE | 10 | -1 | id | - |
| bheventosos | BASE TABLE | 12 | -1 | codeventoos | - |
| bhhistoricocreditocliente | BASE TABLE | 6 | -1 | id | - |
| bhitemproducaotinta | BASE TABLE | 10 | -1 | - | - |
| bhmodeloimportacao | BASE TABLE | 2 | 3 | codmodeloimportacao | - |
| bhosapontamentoprodutivo | BASE TABLE | 18 | -1 | id | - |
| bhosprodutivocargahoraria | BASE TABLE | 10 | -1 | id | - |
| bhposicaoos | BASE TABLE | 2 | 8 | codposicaoos | - |
| bhpreentradarastreio | BASE TABLE | 11 | -1 | id | - |
| bhpreentradarastreioetiqueta | BASE TABLE | 4 | -1 | - | - |
| bhpreentradarastreioitem | BASE TABLE | 38 | -1 | id, preentradaid, item | - |
| bhproducaotinta | BASE TABLE | 25 | -1 | codproducaotinta | - |
| bhprodutivoxservico | BASE TABLE | 6 | -1 | codprodutivoxservico | - |
| bhregistronfse | BASE TABLE | 9 | -1 | codnfse | - |
| bhrequisicaoestoque | BASE TABLE | 18 | -1 | codrequisicaoestoque | - |
| bhservicodetalhado | BASE TABLE | 2 | -1 | codservicodetalhado | - |
| bicobombacombustivel | BASE TABLE | 12 | -1 | codempresa, codbicobombacombustivel | - |
| bloqueioregistro | BASE TABLE | 8 | 1 | - | - |
| bombaabastecimento | BASE TABLE | 3 | -1 | bico | - |
| bombacombustivel | BASE TABLE | 9 | -1 | codbombacombustivel | - |
| caixaoperador | BASE TABLE | 37 | 12 | codusuario, codempresa | - |
| calculovisaogerencial | BASE TABLE | 15 | -1 | codvisaogerencial, itemvisaogerencial, item | - |
| calendariocontabil | BASE TABLE | 3 | -1 | codcalendariocontabil | - |
| campo | BASE TABLE | 70 | 16742 | codtabela, codcampo | - |
| campoajustelarguratemp | BASE TABLE | 6 | 6497 | - | - |
| campobuscapesquisapadrao | BASE TABLE | 5 | 506 | codtabela, codpesquisapadrao, codcampo, condicao | - |
| campoextraforcavendaandroiddepracted | BASE TABLE | 3 | -1 | id | - |
| campofiltro | BASE TABLE | 12 | 34 | - | - |
| campopesquisapadrao | BASE TABLE | 8 | -1 | - | - |
| camporodapepesquisapadrao | BASE TABLE | 4 | -1 | - | - |
| cancelamentoreserva | BASE TABLE | 6 | -1 | hospedagemreservaid | - |
| cargo | BASE TABLE | 3 | -1 | codcargo | - |
| cargocontato | BASE TABLE | 2 | -1 | - | - |
| cartaoabastecimento | BASE TABLE | 3 | -1 | codcartaoabastecimento | - |
| catalogoproduto | BASE TABLE | 5 | -1 | codcatalogoproduto | - |
| categoriacliente | BASE TABLE | 2 | 3 | codcategoriacliente | - |
| categoriafornecedor | BASE TABLE | 2 | 15 | codcategoriafornecedor | - |
| categoriaproduto | BASE TABLE | 2 | 1 | codcategoriaproduto | - |
| centrocusto | BASE TABLE | 10 | 100 | codcentrocusto | - |
| certificadodigital | BASE TABLE | 23 | -1 | id | - |
| cfgposicaoproduto | BASE TABLE | 5 | -1 | - | - |
| checklistobjetoordemservico | BASE TABLE | 4 | 1 | codchecklistobjetoordemservico | - |
| checklistordemservico | BASE TABLE | 17 | 6011 | codempresa, codordemservico, codchecklistobjetoordemservico | - |
| chequeemitido | BASE TABLE | 67 | -1 | codempresa, codchequeemitido | codempresa, codempresa, codfilial, codfilial -> dbo.filial(codempresa, codfilial, codempresa, codfilial) |
| chequerecebido | BASE TABLE | 79 | -1 | codempresa, codchequerecebido | - |
| classefornecedor | BASE TABLE | 2 | -1 | codclassefornecedor | - |
| classeproduto | BASE TABLE | 2 | 1 | codclasseproduto | - |
| classificacaoabateacabamento | BASE TABLE | 2 | -1 | codclassificacaoabateacabamento | - |
| classificacaoabatecontusao | BASE TABLE | 2 | -1 | codclassificacaoabatecontusao | - |
| classificacaoabateestadocarcaca | BASE TABLE | 2 | -1 | codclassificacaoabateestadocarcaca | - |
| classificacaoabategordura | BASE TABLE | 2 | -1 | codclassificacaoabategordura | - |
| classificacaoabategraucontusao | BASE TABLE | 2 | -1 | codclassificacaoabategraucontusao | - |
| classificacaoabategraumutilacao | BASE TABLE | 2 | -1 | codclassificacaoabategraumutilacao | - |
| classificacaoabatematuridade | BASE TABLE | 2 | -1 | codclassificacaoabatematuridade | - |
| classificacaoabatemutilacao | BASE TABLE | 2 | -1 | codclassificacaoabatemutilacao | - |
| classificacaoabatepecacupom | BASE TABLE | 2 | -1 | codclassificacaoabatepecacupom | - |
| classificacaoabatepeso | BASE TABLE | 5 | -1 | codclassificacaoabatepeso | - |
| classificacaochamadotecnico | BASE TABLE | 2 | -1 | codclassificacaochamadotecnico | - |
| classificacaosolicitacao | BASE TABLE | 2 | -1 | codclassificacaosolicitacao | - |
| cliente | BASE TABLE | 164 | 74 | codcliente | codempresafaturamento, codempresafaturamento, codfilialfaturamento, codfilialfaturamento -> dbo.filial(codempresa, codfilial, codempresa, codfilial)<br>codtabelapreco -> dbo.tabelapreco(codtabelapreco) |
| clienteconversao | BASE TABLE | 156 | 24512 | - | - |
| cobrador | BASE TABLE | 28 | -1 | codcobrador | - |
| codigobarrasitemgradeproduto | BASE TABLE | 7 | -1 | codproduto, codgradeproduto, itemtabelagradeprodutolinha, itemtabelagradeprodutocoluna | - |
| codigogenericoefd | BASE TABLE | 2 | 100 | codigo | - |
| codigointegracaocontabil | BASE TABLE | 2 | -1 | codintegracaocontabil | - |
| colunausuario | BASE TABLE | 7 | 2030 | codtabela, codusuario, tipo, ordem | - |
| comando | BASE TABLE | 1 | -1 | - | - |
| comissionado | BASE TABLE | 11 | -1 | codcomissionado | - |
| comprador | BASE TABLE | 4 | -1 | codcomprador | - |
| conceitocliente | BASE TABLE | 2 | -1 | codconceitocliente | - |
| conceitofornecedor | BASE TABLE | 2 | 3 | codconceitofornecedor | - |
| conceitoproduto | BASE TABLE | 2 | -1 | codconceitoproduto | - |
| concentradorforcavenda | BASE TABLE | 3 | -1 | - | - |
| conciliacaocartoesconfiguracao | BASE TABLE | 14 | -1 | codconfiguracao | - |
| condicaopagamento | BASE TABLE | 49 | 71 | codcondicaopagamento | codtabelapreco -> dbo.tabelapreco(codtabelapreco) |
| condicaopagamentopromocao | BASE TABLE | 3 | -1 | codempresa, codpromocao, codcondicaopagamento | - |
| configexportadorforcavendaandroid | BASE TABLE | 2 | -1 | id | - |
| configuracaoenvioemail | BASE TABLE | 15 | -1 | codconfiguracaoenvioemail | - |
| conhecimentofrete | BASE TABLE | 50 | -1 | codempresa, codconhecimentofrete | - |
| contacontabil | BASE TABLE | 22 | 125 | codcontacontabil | - |
| contador | BASE TABLE | 17 | 1 | codcontador | - |
| contadorremessabancaria | BASE TABLE | 2 | 4 | codcontadorremessabancaria | - |
| contafinanceira | BASE TABLE | 50 | 10 | codempresa, codcontafinanceira | codempresa, codempresa, customizadofilial, customizadofilial -> dbo.filial(codfilial, codempresa, codfilial, codempresa)<br>codtipotitulo -> dbo.tipotitulo(codtipotitulo) |
| contagemestoque | BASE TABLE | 11 | -1 | codcontagemestoque | - |
| contagemestoquelancamento | BASE TABLE | 13 | -1 | codcontagemestoque, codproduto, numerocontagem | - |
| contagemestoquelancamentograde | BASE TABLE | 12 | -1 | codcontagemestoque, codproduto, numerocontagem, codgradeproduto, codtabelagradeprodutolinha, codtabelagradeprodutocoluna, itemtabelagradeprodutolinha, itemtabelagradeprodutocoluna | - |
| contagemestoquelancamentogradehistorico | BASE TABLE | 9 | -1 | codcontagemestoquelancamentogradehistorico | codgradeproduto -> dbo.gradeproduto(codgradeproduto)<br>codcontagemestoquelancamentohistorico -> dbo.contagemestoquelancamentohistorico(codcontagemestoquelancamentohistorico) |
| contagemestoquelancamentohistorico | BASE TABLE | 11 | -1 | codcontagemestoquelancamentohistorico | codcontagemestoque, codcontagemestoque, codcontagemestoque, codproduto, codproduto, codproduto, numerocontagem, numerocontagem, numerocontagem -> dbo.contagemestoquelancamento(codproduto, codcontagemestoque, numerocontagem, codcontagemestoque, numerocontagem, codproduto, numerocontagem, codcontagemestoque, codproduto) |
| contagemestoquelancamentolote | BASE TABLE | 8 | -1 | codcontagemestoque, codproduto, numerocontagem, numerolote | - |
| contagemestoquelancamentolotehistorico | BASE TABLE | 7 | -1 | codcontagemestoquelancamentolotehistorico | codcontagemestoquelancamentohistorico -> dbo.contagemestoquelancamentohistorico(codcontagemestoquelancamentohistorico) |
| contagemestoquelancamentoserie | BASE TABLE | 6 | -1 | codcontagemestoque, codproduto, numerocontagem, numeroserie | - |
| contagemestoquelancamentoseriehistorico | BASE TABLE | 5 | -1 | codcontagemestoquelancamentoseriehistorico | codcontagemestoquelancamentohistorico -> dbo.contagemestoquelancamentohistorico(codcontagemestoquelancamentohistorico) |
| contagemestoqueproduto | BASE TABLE | 2 | -1 | codcontagemestoque, codproduto | - |
| contapagar | BASE TABLE | 115 | 1116 | codempresa, codcontapagar | - |
| contapagarcanceladosaidaproduto | BASE TABLE | 4 | -1 | id | - |
| contapagarconversao | BASE TABLE | 87 | 94005 | - | - |
| contareceber | BASE TABLE | 133 | 5974 | codempresa, codcontareceber | - |
| contareceberbackup | BASE TABLE | 113 | -1 | - | - |
| contrato | BASE TABLE | 30 | -1 | codcontrato, codempresa | - |
| contratovendalote | BASE TABLE | 5 | -1 | numerocontratovendalote | - |
| conversaoprodutogrupotributacao | BASE TABLE | 2 | 10982 | - | - |
| conversaounidademedida | BASE TABLE | 19 | -1 | codproduto, codunidademedida | - |
| cor | BASE TABLE | 2 | -1 | codcor | - |
| correioeletronicointerno | BASE TABLE | 28 | -1 | codmensagem | - |
| cpfcli | BASE TABLE | 2 | -1 | - | - |
| creditocliente | BASE TABLE | 17 | -1 | codcreditocliente | - |
| creditofornecedor | BASE TABLE | 27 | 1 | codempresa, codcreditofornecedor | codempresa -> dbo.empresa(codempresa)<br>codempresa, codempresa, codcreditofornecedorestorno, codcreditofornecedorestorno -> dbo.creditofornecedor(codcreditofornecedor, codempresa, codcreditofornecedor, codempresa) |
| cupomfiscalreferenciado | BASE TABLE | 6 | -1 | id | - |
| customizado_clienteautorizados | BASE TABLE | 4 | -1 | - | - |
| customizado_clientefiliacao | BASE TABLE | 5 | -1 | - | - |
| customizado_clientesocios | BASE TABLE | 4 | -1 | - | - |
| customizado_cobrancapixlog | BASE TABLE | 27 | -1 | txid | - |
| customizado_relatoriotabela | BASE TABLE | 6 | 1 | id | - |
| customizado_relatoriousuario | BASE TABLE | 16 | 1 | codempresa, codfilial, codusuario, codrelatorio, item | - |
| custoproduto | BASE TABLE | 14 | 361 | codempresa, codfilial, codproduto | - |
| dadosreceitafarmaciapopular | BASE TABLE | 20 | -1 | id | - |
| dependentecliente | BASE TABLE | 13 | -1 | coddependentecliente, codcliente | - |
| dependentefuncionario | BASE TABLE | 15 | -1 | matricula, item | - |
| depositobancario | BASE TABLE | 13 | -1 | codempresa, coddepositobancario | - |
| depositobancariochequecliente | BASE TABLE | 11 | -1 | codempresa, coddepositobancario, sequencia | - |
| depositobancariochequeempresa | BASE TABLE | 11 | -1 | codempresa, coddepositobancario, sequencia | - |
| depositobancariodinheiro | BASE TABLE | 10 | -1 | codempresa, coddepositobancario, sequencia | - |
| despertadorhotel | BASE TABLE | 6 | -1 | coddespertadorhotel | - |
| despesaordemservico | BASE TABLE | 29 | -1 | codempresa, codordemservico, item | - |
| devolucaoordemservico | BASE TABLE | 16 | 468 | codempresa, codordemservico, item | - |
| devolucaoordemservicograde | BASE TABLE | 10 | -1 | codempresa, codordemservico, item, itemtabelagradeprodutolinha, itemtabelagradeprodutocoluna | - |
| devolucaoordemservicolote | BASE TABLE | 8 | -1 | codempresa, codordemservico, item, codproduto, numerolote | - |
| devolucaoordemservicoserie | BASE TABLE | 6 | -1 | codempresa, codordemservico, item, codproduto, numeroserie | - |
| devolucaovenda | BASE TABLE | 27 | 132 | codempresa, coddevolucaovenda | - |
| devolucaovenda_tituloreceber | BASE TABLE | 4 | -1 | codempresa, coddevolucaovenda, codcontareceber | - |
| dispositivovendedor | BASE TABLE | 6 | -1 | codvendedor, gcmid | - |
| documentofiscal | BASE TABLE | 63 | -1 | codempresa, coddocumentofiscal | - |
| documentonaofiscal | BASE TABLE | 10 | -1 | coddocumentonaofiscal | - |
| documentoreferenciadosaidaproduto | BASE TABLE | 14 | -1 | id | - |
| emaildadosenvio | BASE TABLE | 25 | 4 | id | codconfiguracaoenvioemail -> dbo.configuracaoenvioemail(codconfiguracaoenvioemail) |
| embarque | BASE TABLE | 22 | -1 | codempresa, codembarque | - |
| empresa | BASE TABLE | 38 | 1 | codempresa | codtabelapreco -> dbo.tabelapreco(codtabelapreco) |
| empresareferenciacliente | BASE TABLE | 18 | -1 | codcliente, nome | - |
| enderecoproduto | BASE TABLE | 2 | -1 | - | - |
| entradaproduto | BASE TABLE | 77 | -1 | codempresa, codentradaproduto | - |
| entradasistema | BASE TABLE | 10 | 6 | codentradasistema | - |
| entradatora | BASE TABLE | 27 | -1 | codempresa, codentradatora | - |
| envioemaillayoutrelatorio | BASE TABLE | 7 | 3 | codrelatorio, item | - |
| equipamentoecf | BASE TABLE | 19 | -1 | codequipamentoecf | - |
| especiedocumento | BASE TABLE | 2 | -1 | codespeciedocumento | - |
| especiemadeira | BASE TABLE | 5 | -1 | codespeciemadeira | - |
| estacao | BASE TABLE | 41 | -1 | codestacao | - |
| estado | BASE TABLE | 16 | 27 | siglaestado | codtabelapreco -> dbo.tabelapreco(codtabelapreco) |
| estoquetanquecombustivel | BASE TABLE | 18 | -1 | codestoquetanquecombustivel | codlocalarmazenagemtanque1 -> dbo.localarmazenagem(codlocalarmazenagem)<br>codlocalarmazenagemtanque2 -> dbo.localarmazenagem(codlocalarmazenagem)<br>codlocalarmazenagemtanque3 -> dbo.localarmazenagem(codlocalarmazenagem)<br>codlocalarmazenagemtanque4 -> dbo.localarmazenagem(codlocalarmazenagem)<br>codlocalarmazenagemtanque5 -> dbo.localarmazenagem(codlocalarmazenagem)<br>codlocalarmazenagemtanque6 -> dbo.localarmazenagem(codlocalarmazenagem) |
| estruturaproduto | BASE TABLE | 8 | -1 | codproduto, codprodutocomponente | - |
| estruturarelatoriousuario | BASE TABLE | 4 | -1 | codestruturarelatoriousuario | - |
| etiquetaproduto | BASE TABLE | 20 | -1 | - | - |
| evento | BASE TABLE | 24 | -1 | codevento | - |
| eventocobranca | BASE TABLE | 6 | -1 | codeventocobranca | - |
| eventocobrancacliente | BASE TABLE | 16 | -1 | codempresa, codeventocobrancacliente | - |
| eventocobrancacontareceber | BASE TABLE | 16 | -1 | codempresa, codeventocobrancacliente | - |
| eventomensalfolha | BASE TABLE | 12 | -1 | codeventomensalfolha | - |
| eventovisita | BASE TABLE | 2 | -1 | codeventovisita | - |
| expedicaovenda | BASE TABLE | 8 | -1 | codempresa, codexpedicaovenda | - |
| faixapagamentomininofatura | BASE TABLE | 4 | -1 | codfaixapagamentomininofatura | - |
| faixasalario | BASE TABLE | 3 | -1 | codfaixasalario | - |
| fator | BASE TABLE | 4 | -1 | codadmfinanceira, codcondicaopagamento | - |
| fcsi | BASE TABLE | 2 | -1 | codfcsi | - |
| feriado | BASE TABLE | 7 | -1 | data | - |
| filial | BASE TABLE | 76 | 10 | codempresa, codfilial | codempresa, codempresa, codcontafinanceira, codcontafinanceira -> dbo.contafinanceira(codcontafinanceira, codempresa, codcontafinanceira, codempresa)<br>codtabelapreco -> dbo.tabelapreco(codtabelapreco) |
| filtro | BASE TABLE | 4 | 8 | codtabela, codfiltro | - |
| folhalmc | BASE TABLE | 45 | -1 | data, codlivrolmc | - |
| folhalmcvenda | BASE TABLE | 10 | -1 | id | - |
| folhalmcvolumerecebido | BASE TABLE | 7 | -1 | id | - |
| formapagamento | BASE TABLE | 30 | 20 | codformapagamento | - |
| formapagamentoconceitocliente | BASE TABLE | 5 | -1 | codconceitocliente, codformapagamento | - |
| formapagamentocriteriodesconto | BASE TABLE | 11 | -1 | codformapagamento, nroitem | codgrupoproduto -> dbo.grupoproduto(codgrupoproduto)<br>codproduto -> dbo.produto(codproduto) |
| formapagamentoporcontafinanceira | BASE TABLE | 4 | -1 | codempresa, codfilial, codformapagamento, codcontafinanceira | codempresa, codempresa, codcontafinanceira, codcontafinanceira -> dbo.contafinanceira(codempresa, codcontafinanceira, codcontafinanceira, codempresa)<br>codempresa -> dbo.empresa(codempresa)<br>codempresa, codempresa, codfilial, codfilial -> dbo.filial(codempresa, codfilial, codempresa, codfilial)<br>codformapagamento -> dbo.formapagamento(codformapagamento) |
| formulavisaogerencial | BASE TABLE | 3 | -1 | codformulavisaogerencial | - |
| fornecedor | BASE TABLE | 86 | 1 | codfornecedor | - |
| fornecedorconversao | BASE TABLE | 76 | 1221 | - | - |
| frig_abate | BASE TABLE | 44 | -1 | codempresa, codabate | codempresa, codempresa, codpedidocompra, codpedidocompra -> dbo.frig_pedidocompra(codpedidocompra, codempresa, codempresa, codpedidocompra) |
| frig_animal | BASE TABLE | 14 | -1 | codanimal | - |
| frig_compraanimal | BASE TABLE | 20 | -1 | codempresa, codcompraanimal | - |
| frig_compraanimal_adiantamento | BASE TABLE | 6 | -1 | codempresa, codcompraanimal, item | - |
| frig_compraanimal_animal | BASE TABLE | 11 | -1 | codempresa, codcompraanimal, item | - |
| frig_compraanimal_corretor | BASE TABLE | 8 | -1 | codempresa, codcompraanimal, item | - |
| frig_compraanimal_frete | BASE TABLE | 11 | -1 | codempresa, codcompraanimal, item | - |
| frig_compraanimal_ocorrencia | BASE TABLE | 6 | -1 | codempresa, codcompraanimal, item | - |
| frig_compraanimal_vencimento | BASE TABLE | 7 | -1 | codempresa, codcompraanimal, item | - |
| frig_corretor | BASE TABLE | 4 | -1 | codcorretor | - |
| frig_escalaabate | BASE TABLE | 6 | -1 | codempresa, codescalaabate | codempresa, codempresa, codpedidocompra, codpedidocompra -> dbo.frig_pedidocompra(codpedidocompra, codempresa, codpedidocompra, codempresa) |
| frig_escalaabate_animal | BASE TABLE | 6 | -1 | codempresa, codescalaabate, item | - |
| frig_fazenda | BASE TABLE | 7 | -1 | codfazenda | - |
| frig_fazenda_proprietario | BASE TABLE | 4 | -1 | codfazenda, codpecuarista | - |
| frig_freteiro | BASE TABLE | 2 | -1 | codfreteiro | - |
| frig_marchant | BASE TABLE | 3 | -1 | codmarchant | - |
| frig_motorista | BASE TABLE | 7 | -1 | codmotorista | - |
| frig_ocorrencia | BASE TABLE | 5 | -1 | codocorrencia | - |
| frig_pedidocompra | BASE TABLE | 17 | -1 | codempresa, codpedidocompra | - |
| frig_pedidocompra_adiantamento | BASE TABLE | 6 | -1 | codempresa, codpedidocompra, item | codempresa, codempresa, codpedidocompra, codpedidocompra -> dbo.frig_pedidocompra(codempresa, codpedidocompra, codempresa, codpedidocompra) |
| frig_pedidocompra_animal | BASE TABLE | 11 | -1 | codempresa, codpedidocompra, item | - |
| frig_pedidocompra_corretor | BASE TABLE | 8 | -1 | codempresa, codpedidocompra, item | codempresa, codempresa, codpedidocompra, codpedidocompra -> dbo.frig_pedidocompra(codempresa, codpedidocompra, codpedidocompra, codempresa) |
| frig_pedidocompra_frete | BASE TABLE | 13 | -1 | codempresa, codpedidocompra, item | codempresa, codempresa, codpedidocompra, codpedidocompra -> dbo.frig_pedidocompra(codempresa, codpedidocompra, codempresa, codpedidocompra) |
| frig_pedidocompra_ocorrencia | BASE TABLE | 6 | -1 | codempresa, codpedidocompra, item | codempresa, codempresa, codpedidocompra, codpedidocompra -> dbo.frig_pedidocompra(codpedidocompra, codempresa, codpedidocompra, codempresa) |
| frig_pedidocompra_vencimento | BASE TABLE | 7 | -1 | codempresa, codpedidocompra, item | codempresa, codempresa, codpedidocompra, codpedidocompra -> dbo.frig_pedidocompra(codempresa, codpedidocompra, codempresa, codpedidocompra) |
| frig_pesagem | BASE TABLE | 8 | -1 | codempresa, codpesagem | - |
| frig_pesagem_movimento | BASE TABLE | 7 | -1 | codempresa, codpesagem, data, hora, codproduto | - |
| frig_pesagem_tipooperacao | BASE TABLE | 4 | -1 | codempresa, codtipooperacaopesagem | - |
| frig_tabelafrete | BASE TABLE | 4 | -1 | codtabelafrete | - |
| frig_tabelafrete_faixavalor | BASE TABLE | 4 | -1 | codtabelafrete, item | - |
| frig_tipocompra | BASE TABLE | 2 | -1 | codtipocompra | - |
| frig_tipofaturamento | BASE TABLE | 4 | -1 | codtipofaturamento | - |
| frig_tipoveiculo | BASE TABLE | 3 | -1 | codtipoveiculo | - |
| frig_veiculo | BASE TABLE | 8 | -1 | codveiculo | - |
| funcao | BASE TABLE | 3 | -1 | codcargo, codfuncao | - |
| funcionario | BASE TABLE | 105 | -1 | matricula | - |
| gradeproduto | BASE TABLE | 5 | -1 | codgradeproduto | - |
| grupocatalogoproduto | BASE TABLE | 4 | -1 | codgrupocatalogoproduto | - |
| grupochecklist | BASE TABLE | 2 | 7 | codgrupochecklist | - |
| grupocliente | BASE TABLE | 2 | 2 | codgrupocliente | - |
| grupocomprador | BASE TABLE | 2 | 1 | codgrupocomprador | - |
| grupocontabil | BASE TABLE | 2 | 14 | codgrupocontabil | - |
| grupocontrato | BASE TABLE | 4 | 2 | codgrupocontrato | - |
| grupofaixadesconto | BASE TABLE | 3 | 3 | codgrupofaixadesconto | - |
| grupofornecedor | BASE TABLE | 2 | -1 | codgrupofornecedor | - |
| grupoinstrucaosqlrelatoriousuario | BASE TABLE | 4 | -1 | codgrupoinstrucaosqlrelatoriousuario | - |
| grupomensagem | BASE TABLE | 3 | 12 | codgrupomensagem | - |
| gruponaturezafinanceira | BASE TABLE | 2 | 24 | codgruponaturezafinanceira | - |
| grupoparametro | BASE TABLE | 2 | -1 | codgrupoparametro | - |
| grupoproduto | BASE TABLE | 15 | 1 | codgrupoproduto | - |
| grupoquimico | BASE TABLE | 2 | -1 | codgrupoquimico | - |
| grupotabela | BASE TABLE | 3 | 29 | codgrupotabela | - |
| grupotributacao | BASE TABLE | 7 | 9 | codgrupotributacao | - |
| grupovendedor | BASE TABLE | 2 | 7 | codgrupovendedor | - |
| hbeventosos | BASE TABLE | 10 | -1 | - | - |
| historicoatualizacaoversao | BASE TABLE | 9 | 436 | id | - |
| historicobackup | BASE TABLE | 6 | -1 | codhistoricobackup | - |
| historicoclassificacaocontabilizacao | BASE TABLE | 3 | -1 | codhistoricoclassificacaocontabilizacao | - |
| historicocontabil | BASE TABLE | 2 | -1 | codhistoricocontabil | - |
| historicocontapagar | BASE TABLE | 18 | 1137 | id | - |
| historicocontareceber | BASE TABLE | 29 | 12308 | id | - |
| historicocreditofornecedor | BASE TABLE | 8 | -1 | id | - |
| historicocustoproduto | BASE TABLE | 11 | 980 | id | - |
| historicoenvioemail | BASE TABLE | 6 | -1 | id | - |
| historicomanutencaopreco | BASE TABLE | 9 | -1 | codempresa, codfilial, codmanutencao | - |
| historicomanutencaoprecoitem | BASE TABLE | 20 | 14 | codempresa, codfilial, codmanutencao, codproduto, item | - |
| historicorecebimentoreplicador | BASE TABLE | 7 | -1 | - | - |
| historicovale | BASE TABLE | 28 | 235 | id | - |
| hospedagem | BASE TABLE | 45 | -1 | codhospedagem | - |
| hospedagemhospede | BASE TABLE | 7 | -1 | codhospedagem, nome | - |
| hospedagemligacao | BASE TABLE | 10 | -1 | codhospedagem, item | - |
| hospedagemprodutoservico | BASE TABLE | 12 | -1 | codhospedagem, item | - |
| hospedagemprodutoservicograde | BASE TABLE | 9 | -1 | codhospedagem, item, itemtabelagradeprodutolinha, itemtabelagradeprodutocoluna | - |
| hospedagemprodutoservicolote | BASE TABLE | 6 | -1 | codhospedagem, item, numerolote | - |
| hospedagemprodutoservicoserie | BASE TABLE | 4 | -1 | codhospedagem, item, numeroserie | - |
| hospedagemquarto | BASE TABLE | 8 | -1 | codhospedagem, numeroquarto | - |
| hospedagemreserva | BASE TABLE | 19 | -1 | id | - |
| implantacaosaldoestoque | BASE TABLE | 5 | -1 | - | - |
| implantacaosaldoestoquelote | BASE TABLE | 6 | -1 | - | - |
| impressorafiscal | BASE TABLE | 3 | -1 | codimpressorafiscal | - |
| informacaonutricional | BASE TABLE | 30 | -1 | codinformacaonutricional | - |
| instituicaoreferenciacliente | BASE TABLE | 7 | -1 | codcliente, nome | - |
| instrucaoabate | BASE TABLE | 9 | -1 | codempresa, codinstrucaoabate | - |
| instrucaosqlrelatoriousuario | BASE TABLE | 5 | -1 | codinstrucaosqlrelatoriousuario | - |
| inutilizacoesnfe | BASE TABLE | 18 | -1 | codinutilizacao | - |
| inventario | BASE TABLE | 16 | -1 | codinventario | - |
| inventariograde | BASE TABLE | 8 | -1 | codinventario, codproduto, codgradeproduto, codtabelagradeprodutocoluna, codtabelagradeprodutolinha, itemtabelagradeprodutocoluna, itemtabelagradeprodutolinha | - |
| inventariolote | BASE TABLE | 6 | -1 | codinventario, codproduto, numerolote | - |
| inventarioold | BASE TABLE | 16 | -1 | - | - |
| inventarioserie | BASE TABLE | 4 | -1 | codinventario, codproduto, numeroserie | - |
| itemagente7 | BASE TABLE | 6 | -1 | coditemagente7 | - |
| itemcobranca | BASE TABLE | 8 | 2 | coditemcobranca | codcentrocusto -> dbo.centrocusto(codcentrocusto)<br>codcontacontabil -> dbo.contacontabil(codcontacontabil)<br>coditemcontabil -> dbo.itemcontabil(coditemcontabil) |
| itemcobrancadocontrato | BASE TABLE | 9 | -1 | item, codcontrato, codempresa | - |
| itemcobrancafatura | BASE TABLE | 10 | -1 | - | - |
| itemconhecimentofrete | BASE TABLE | 14 | -1 | id | - |
| itemcontabil | BASE TABLE | 5 | -1 | coditemcontabil | - |
| itemdevolucaovenda | BASE TABLE | 31 | 573 | codempresa, coddevolucaovenda, itemdevolucaovenda | codunidademedidatributavel -> dbo.unidademedida(codunidademedida) |
| itemdevolucaovendagrade | BASE TABLE | 10 | 1 | codempresa, coddevolucaovenda, itemdevolucaovenda, itemtabelagradeprodutolinha, itemtabelagradeprodutocoluna | - |
| itemdevolucaovendalote | BASE TABLE | 8 | -1 | codempresa, coddevolucaovenda, itemdevolucaovenda, codproduto, numerolote | - |
| itemdevolucaovendaserie | BASE TABLE | 6 | -1 | codempresa, coddevolucaovenda, itemdevolucaovenda, codproduto, numeroserie | - |
| itemdocumentofiscal | BASE TABLE | 57 | -1 | codempresa, coddocumentofiscal, item | - |
| itementradaproduto | BASE TABLE | 81 | -1 | codempresa, codentradaproduto, item | - |
| itementradaprodutograde | BASE TABLE | 10 | -1 | codempresa, codentradaproduto, itementradaproduto, itemtabelagradeprodutolinha, itemtabelagradeprodutocoluna | - |
| itementradaprodutolote | BASE TABLE | 8 | -1 | codempresa, codentradaproduto, itementradaproduto, codproduto, numerolote | - |
| itementradaprodutoserie | BASE TABLE | 6 | -1 | codempresa, codentradaproduto, itementradaproduto, codproduto, numeroserie | - |
| itementradatora | BASE TABLE | 32 | -1 | codempresa, codentradatora, itementradatora | - |
| itemexpedicaovenda | BASE TABLE | 4 | -1 | codempresa, codexpedicaovenda, itemexpedicaovenda | - |
| itemfichatecnicacustomizada | BASE TABLE | 9 | -1 | id | - |
| itemliberacaobloqueio | BASE TABLE | 26 | 6405 | codliberacaobloqueio, item | - |
| itemorcamentobalcao | BASE TABLE | 196 | -1 | codempresa, codorcamento, item | - |
| itemorcamentobalcaoantigo | BASE TABLE | 171 | -1 | - | - |
| itemorcamentobalcaocamposlivres | BASE TABLE | 21 | -1 | codempresa, codorcamento, item | - |
| itemorcamentobalcaograde | BASE TABLE | 13 | -1 | codempresa, codorcamento, itemorcamentobalcao, itemtabelagradeprodutolinha, itemtabelagradeprodutocoluna | - |
| itemorcamentobalcaolote | BASE TABLE | 11 | -1 | codempresa, codorcamento, itemorcamentobalcao, codproduto, numerolote | - |
| itemorcamentobalcaoserie | BASE TABLE | 9 | -1 | codempresa, codorcamento, itemorcamentobalcao, codproduto, numeroserie | - |
| itemorcamentocontabil | BASE TABLE | 6 | -1 | codorcamentocontabil, sequencia | - |
| itemordemcarga | BASE TABLE | 9 | -1 | codempresa, codordemcarga, itemordemcarga, codprodutovendido, itemprodutovendido | - |
| itemordemembarque | BASE TABLE | 10 | -1 | codempresa, codordemembarque, itemordemembarque | - |
| itemordemproducao | BASE TABLE | 22 | -1 | codempresa, codordemproducao, itemordemproducao | - |
| itempedidocompra | BASE TABLE | 42 | -1 | codempresa, codpedidocompra, itempedidocompra | - |
| itempedidocompragrade | BASE TABLE | 9 | -1 | codempresa, codpedidocompra, codgradeproduto, codtabelagradeprodutolinha, codtabelagradeprodutocoluna, itemtabelagradeprodutolinha, itemtabelagradeprodutocoluna, codproduto | - |
| itempedidovenda | BASE TABLE | 62 | -1 | codempresa, codpedidovenda, itempedidovenda | - |
| itemprodutovendido | BASE TABLE | 190 | 18830 | codempresa, codprodutovendido, itemprodutovendido | - |
| itemprodutovendidocancelado | BASE TABLE | 21 | -1 | coditemprodutovendidocancelado | - |
| itemprodutovendidograde | BASE TABLE | 14 | -1 | codempresa, codprodutovendido, itemprodutovendido, itemtabelagradeprodutolinha, itemtabelagradeprodutocoluna | - |
| itemprodutovendidolote | BASE TABLE | 12 | -1 | codempresa, codprodutovendido, itemprodutovendido, codproduto, numerolote | - |
| itemprodutovendidoserie | BASE TABLE | 10 | -1 | codempresa, codprodutovendido, itemprodutovendido, codproduto, numeroserie | - |
| itempromocao | BASE TABLE | 11 | -1 | codempresa, codpromocao, itempromocao | - |
| itemquarto | BASE TABLE | 2 | 3 | coditemquarto | - |
| itemretornoremessabancaria | BASE TABLE | 4 | -1 | retornoremessabancariaid, sequencia | - |
| itemsaidaproduto | BASE TABLE | 146 | 17967 | codempresa, codsaidaproduto, item | - |
| itemsaidaprodutograde | BASE TABLE | 13 | -1 | codempresa, codsaidaproduto, itemsaidaproduto, itemtabelagradeprodutolinha, itemtabelagradeprodutocoluna | - |
| itemsaidaprodutolote | BASE TABLE | 11 | -1 | codempresa, codsaidaproduto, itemsaidaproduto, codproduto, numerolote | - |
| itemsaidaprodutoserie | BASE TABLE | 9 | -1 | codempresa, codsaidaproduto, itemsaidaproduto, codproduto, numeroserie | - |
| itemtabelapreco | BASE TABLE | 9 | 76 | codtabelapreco, codproduto, itemtabelapreco | codproduto -> dbo.produto(codproduto)<br>codtabelapreco -> dbo.tabelapreco(codtabelapreco)<br>codunidademedida -> dbo.unidademedida(codunidademedida) |
| itemtipoacrescimo | BASE TABLE | 21 | -1 | codtipoacrescimo, item | - |
| itemtipodesconto | BASE TABLE | 22 | -1 | codtipodesconto, item | - |
| itemvisaogerencial | BASE TABLE | 15 | -1 | codvisaogerencial, itemvisaogerencial | - |
| lacrebombacombustivel | BASE TABLE | 4 | -1 | codlacrebombacombustivel | - |
| lacrevolumefretesaidaproduto | BASE TABLE | 3 | -1 | id | volumefretesaidaprodutoid -> dbo.volumefretesaidaproduto(id) |
| lanctofuncionario | BASE TABLE | 30 | -1 | codempresa, codlanctofuncionario | - |
| lanctofuncionariochequecliente | BASE TABLE | 10 | -1 | codempresa, codlanctofuncionario, sequencia | - |
| lanctofuncionariochequeempresa | BASE TABLE | 11 | -1 | codempresa, codlanctofuncionario, sequencia | - |
| layoutrelatorio | BASE TABLE | 32 | 446 | codrelatorio, item | - |
| legendatabela | BASE TABLE | 6 | 145 | codtabela, codlegendatabela | - |
| liberacao | BASE TABLE | 4 | -1 | - | - |
| liberacaobloqueio | BASE TABLE | 12 | 3809 | codliberacaobloqueio | - |
| liberacaopdv | BASE TABLE | 3 | -1 | codliberacaopdv | - |
| liberacaovenda | BASE TABLE | 23 | -1 | - | - |
| licencacobrebemx | BASE TABLE | 35 | -1 | codempresa, codlicencacobrebemx | - |
| licencasistema | BASE TABLE | 3 | -1 | - | - |
| linhaproduto | BASE TABLE | 2 | -1 | codlinhaproduto | - |
| lmc | BASE TABLE | 8 | -1 | codlivrolmc | - |
| localarmazenagem | BASE TABLE | 13 | 9 | codlocalarmazenagem | - |
| localarmazenagemfilial | BASE TABLE | 3 | 2 | codempresa, codfilial, codlocalarmazenagem | - |
| localizacaoquarto | BASE TABLE | 2 | 2 | codlocalizacaoquarto | - |
| logotipo | BASE TABLE | 5 | -1 | codlogotipo | - |
| logsistema | BASE TABLE | 19 | 129653 | codlogsistema | - |
| logsistema_backup | BASE TABLE | 19 | -1 | codlogsistema | - |
| logsistemadetalhe | BASE TABLE | 6 | 1206010 | id_logsistema, sequencia | - |
| logsistemadetalhe_backup | BASE TABLE | 6 | -1 | - | - |
| lote | BASE TABLE | 13 | -1 | codloteamento, numerolote, numeroquadra | - |
| loteamento | BASE TABLE | 2 | -1 | codloteamento | - |
| marca | BASE TABLE | 12 | 1 | codmarca | - |
| mensagem | BASE TABLE | 2 | -1 | codmensagem | - |
| mensagempadrao | BASE TABLE | 6 | 271 | codmensagem | - |
| menu | BASE TABLE | 17 | 653 | codmodulo, codmenu | - |
| menufavorito | BASE TABLE | 5 | 44 | - | - |
| menuusuario | BASE TABLE | 15 | -1 | codmenuusuario | - |
| modelo | BASE TABLE | 2 | -1 | codmodelo | - |
| modeloetiqueta | BASE TABLE | 9 | -1 | - | - |
| modulo | BASE TABLE | 4 | 1 | codmodulo | - |
| moeda | BASE TABLE | 4 | 1 | sigla | - |
| moedaconversao | BASE TABLE | 3 | -1 | siglamoeda, datacotacao | - |
| monitorecf | BASE TABLE | 7 | -1 | codmonitorecf | - |
| motivobaixa | BASE TABLE | 5 | 4 | codmotivobaixa | - |
| motivobaixabem | BASE TABLE | 2 | -1 | - | - |
| motivocancelamento | BASE TABLE | 3 | 18 | codmotivocancelamento | codmotivocancelamentorecebimento -> dbo.motivocancelamentorecebimento(codmotivocancelamentorecebimento) |
| motivocancelamentoos | BASE TABLE | 2 | 5 | codmotivocancelamentoos | - |
| motivocancelamentopagamento | BASE TABLE | 2 | 2 | codmotivocancelamentopagamento | - |
| motivocancelamentopedidovenda | BASE TABLE | 2 | 2 | codmotivocancelamentopedidovenda | - |
| motivocancelamentoproducao | BASE TABLE | 2 | 1 | codmotivocancelamentoproducao | - |
| motivocancelamentorecebimento | BASE TABLE | 2 | 8 | codmotivocancelamentorecebimento | - |
| motivocancelamentoreserva | BASE TABLE | 2 | -1 | codmotivocancelamentoreserva | - |
| motivodevolucaovenda | BASE TABLE | 2 | 14 | codmotivodevolucaovenda | - |
| motivoestornomovimentacao | BASE TABLE | 2 | -1 | codmotivoestornomovimentacao | - |
| motivonaovenda | BASE TABLE | 2 | -1 | id | - |
| motivoreaberturaos | BASE TABLE | 2 | 4 | codmotivoreaberturaos | - |
| motivosangria | BASE TABLE | 2 | 4 | codmotivosangria | - |
| motivosuprimento | BASE TABLE | 2 | 2 | codmotivosuprimento | - |
| motivoviagem | BASE TABLE | 2 | -1 | codmotivoviagem | - |
| motorista | BASE TABLE | 18 | -1 | codmotorista | - |
| movcontafinanceira | BASE TABLE | 67 | 607 | codempresa, codmovcontafinanceira | codempresa, codempresa, codcreditofornecedor, codcreditofornecedor -> dbo.creditofornecedor(codempresa, codcreditofornecedor, codcreditofornecedor, codempresa) |
| movimentacaocomissionado | BASE TABLE | 24 | -1 | codempresa, codmovimentacaocomissionado | - |
| movimentacaoestoque | BASE TABLE | 50 | 4730 | codempresa, codmovimentacaoestoque | - |
| movimentacaoestoquefiscal | BASE TABLE | 12 | -1 | codempresa, codmovimentacaoestoquefiscal | - |
| movimentacaoestoquegrade | BASE TABLE | 14 | -1 | codempresa, codmovimentacaoestoquegrade, itemtabelagradeprodutolinha, itemtabelagradeprodutocoluna | - |
| movimentacaoestoquelote | BASE TABLE | 12 | -1 | codempresa, codmovimentacaoestoquelote | - |
| movimentacaoestoqueporacumulador | BASE TABLE | 10 | -1 | id | - |
| movimentacaoestoqueserie | BASE TABLE | 10 | -1 | codempresa, codmovimentacaoestoqueserie | - |
| movimentocontabil | BASE TABLE | 23 | -1 | codempresa, codmovimentocontabil | - |
| movimentointerno | BASE TABLE | 21 | -1 | codempresa, codmovimentointerno | - |
| movimentointernograde | BASE TABLE | 9 | -1 | codempresa, codmovimentointerno, codproduto, itemtabelagradeprodutocoluna, itemtabelagradeprodutolinha | - |
| movimentointernolote | BASE TABLE | 7 | -1 | codempresa, codmovimentointerno, codproduto, numerolote | - |
| movimentointernoserie | BASE TABLE | 5 | -1 | codempresa, codmovimentointerno, codproduto, numeroserie | - |
| movimentonaturezafinanceira | BASE TABLE | 30 | 1147 | codempresa, codmovimentonaturezafinanceira | - |
| municipio | BASE TABLE | 15 | 5526 | codmunicipio | codtabelapreco -> dbo.tabelapreco(codtabelapreco) |
| natureza | BASE TABLE | 13 | 161 | codnatureza | - |
| naturezaoperacao | BASE TABLE | 2 | 629 | codnaturezaoperacao | - |
| notafiscalreferenciada | BASE TABLE | 18 | -1 | id | - |
| notafiscalsaidaproduto | BASE TABLE | 3 | -1 | codempresa, codsaidaproduto, notafiscalid | - |
| notificacaoservicoemail | BASE TABLE | 7 | -1 | id | - |
| numeroserieproduto | BASE TABLE | 10 | -1 | codproduto, codlocalarmazenagem, numeroserie | - |
| objetocliente | BASE TABLE | 9 | -1 | codcliente, item | - |
| obscli | BASE TABLE | 2 | -1 | - | - |
| observacaonotafiscal | BASE TABLE | 8 | -1 | id, codempresa | codempresa, codempresa, coddevolucaovenda, coddevolucaovenda -> dbo.devolucaovenda(codempresa, coddevolucaovenda, coddevolucaovenda, codempresa)<br>codempresa, codempresa, codorcamento, codorcamento -> dbo.orcamentobalcao(codorcamento, codempresa, codempresa, codorcamento) |
| obsfinal | BASE TABLE | 4 | -1 | - | - |
| orcamentobalcao | BASE TABLE | 249 | -1 | codempresa, codorcamento | - |
| orcamentobalcaoajusteestoque | BASE TABLE | 3 | -1 | codorcamento | codempresa, codempresa, codorcamento, codorcamento -> dbo.orcamentobalcao(codorcamento, codempresa, codorcamento, codempresa) |
| orcamentobalcaoantigo | BASE TABLE | 234 | -1 | - | - |
| orcamentocontabil | BASE TABLE | 4 | -1 | codorcamentocontabil | - |
| ordemcarga | BASE TABLE | 14 | -1 | codempresa, codordemcarga | - |
| ordemembarque | BASE TABLE | 22 | -1 | codempresa, codordemembarque | - |
| ordemproducao | BASE TABLE | 20 | -1 | codempresa, codordemproducao | - |
| ordemservico | BASE TABLE | 176 | 6136 | codempresa, codordemservico | codveiculo -> dbo.veiculo(codveiculo) |
| origemtora | BASE TABLE | 7 | -1 | codorigemtora | - |
| pagamento | BASE TABLE | 62 | -1 | codempresa, codpagamento | - |
| pagamentochequeemitido | BASE TABLE | 22 | -1 | codempresa, codpagamento, sequencia | - |
| pagamentochequerecebido | BASE TABLE | 27 | -1 | codempresa, codpagamento, sequencia | - |
| pagamentodeposito | BASE TABLE | 20 | -1 | codempresa, codpagamento, sequencia | - |
| pagamentodinheiro | BASE TABLE | 17 | -1 | codempresa, codpagamento, sequencia | - |
| pagamentoformapagamento | BASE TABLE | 12 | -1 | codempresa, codpagamento, item | - |
| pagamentooutrasforma | BASE TABLE | 16 | -1 | codempresa, codpagamento, sequencia | - |
| pagamentopix | BASE TABLE | 16 | -1 | codempresa, codpagamento, sequencia | codempresa, codempresa, codcontafinanceira, codcontafinanceira -> dbo.contafinanceira(codcontafinanceira, codempresa, codempresa, codcontafinanceira)<br>codempresa -> dbo.empresa(codempresa)<br>codnatureza -> dbo.natureza(codnatureza)<br>codempresa, codempresa, codpagamento, codpagamento -> dbo.pagamento(codempresa, codpagamento, codempresa, codpagamento) |
| pagamentotitulo | BASE TABLE | 31 | -1 | codempresa, codpagamento, codcontapagar | - |
| pagamentotrococheque | BASE TABLE | 32 | -1 | codempresa, codpagamento, sequencia | - |
| pagamentotrocodeposito | BASE TABLE | 16 | -1 | codempresa, codpagamento, sequencia | - |
| pagamentotrocodinheiro | BASE TABLE | 15 | -1 | codempresa, codpagamento, sequencia | - |
| pagamentotrocoformapagamento | BASE TABLE | 12 | -1 | codempresa, codpagamento, item | - |
| pagamentotrocooutrasforma | BASE TABLE | 16 | -1 | codempresa, codpagamento, sequencia | - |
| paineltabela | BASE TABLE | 16 | 39 | codtabela, codpaineltabela | - |
| pais | BASE TABLE | 3 | 2 | siglapais | - |
| parametro | BASE TABLE | 19 | 1050 | codparametro | - |
| parcelaentradaproduto | BASE TABLE | 9 | -1 | codempresa, codentradaproduto, tipoparcela, numeroparcela | - |
| parcelaorcamentobalcao | BASE TABLE | 29 | -1 | codempresa, numeroparcela, codorcamento | - |
| parcelaordemservico | BASE TABLE | 19 | -1 | codempresa, codordemservico, numeroparcela | - |
| parcelapedidocompra | BASE TABLE | 7 | -1 | codempresa, codpedidocompra, numeroparcela | - |
| parcelaprodutovendido | BASE TABLE | 33 | 5833 | codempresa, codprodutovendido, numeroparcela | - |
| parcelaprodutovendidocancelado | BASE TABLE | 6 | -1 | codparcelaprodutovendidocancelado | - |
| pasta | BASE TABLE | 8 | 296 | codtabela, codpasta | - |
| patrimonio | BASE TABLE | 40 | -1 | - | - |
| pdv_caixa | BASE TABLE | 13 | -1 | codempresa, idcaixa | - |
| pdv_caixaoffline | BASE TABLE | 8 | -1 | caminho | - |
| pdv_concentradorcfg | BASE TABLE | 17 | -1 | - | - |
| pdv_ecf | BASE TABLE | 12 | -1 | - | - |
| pdv_parametro | BASE TABLE | 78 | -1 | codempresa | - |
| pdv_saldocaixa | BASE TABLE | 8 | -1 | codempresa, idcaixa, idformapagamento | - |
| pdv_usuario | BASE TABLE | 21 | -1 | idusuario | - |
| pedidocompra | BASE TABLE | 32 | -1 | codempresa, codpedidocompra | - |
| pedidovenda | BASE TABLE | 74 | -1 | codempresa, codpedidovenda | siglamoeda -> dbo.moeda(sigla) |
| periodocaixa | BASE TABLE | 57 | 196 | codempresa, codperiodocaixa | - |
| periodocaixamovimentacaocombustivel | BASE TABLE | 9 | -1 | codempresa, codperiodocaixa, codbicobombacombustivel | - |
| periodocaixamovimentacaoestoque | BASE TABLE | 9 | -1 | codempresa, codperiodocaixa, codlocalarmazenagem, codproduto | - |
| periodocalendariocontabil | BASE TABLE | 5 | -1 | codcalendariocontabil, periodo | - |
| pesquisapadrao | BASE TABLE | 27 | 494 | codpesquisapadrao | - |
| pessoalreferenciacliente | BASE TABLE | 8 | -1 | codcliente, nome | - |
| prestadorservico | BASE TABLE | 3 | -1 | codprestadorservico | - |
| previsaodre | BASE TABLE | 9 | 2 | id | - |
| prisma | BASE TABLE | 3 | 2 | numeroprisma | - |
| processotabela | BASE TABLE | 15 | 466 | codtabela, codprocessotabela | - |
| producao | BASE TABLE | 35 | -1 | codempresa, codproducao | - |
| produto | BASE TABLE | 235 | 1663 | codproduto | codtemperatura -> dbo.temperatura(codtemperatura)<br>codinformacaonutricional -> dbo.informacaonutricional(codinformacaonutricional) |
| produtoatualizacao | BASE TABLE | 12 | -1 | - | - |
| produtocodigos | BASE TABLE | 8 | -1 | codproduto, codigo | - |
| produtoconfiguracaograde | BASE TABLE | 19 | -1 | codproduto, codgradeproduto, codtabelagradeprodutolinha, codtabelagradeprodutocoluna, itemtabelagradeprodutolinha, itemtabelagradeprodutocoluna | - |
| produtoconversao | BASE TABLE | 217 | 20483 | - | - |
| produtosimilar | BASE TABLE | 3 | -1 | codproduto, codprodutosimilar | - |
| produtoteste | BASE TABLE | 204 | 21156 | - | - |
| produtovendido | BASE TABLE | 200 | 4873 | codempresa, codprodutovendido | - |
| produtovendidocancelado | BASE TABLE | 19 | -1 | codprodutovendidocancelado | - |
| produtovendidotrocochequeemitido | BASE TABLE | 22 | -1 | codempresa, codprodutovendido, sequencia | - |
| produtovendidotrocochequerecebido | BASE TABLE | 27 | -1 | codempresa, codprodutovendido, sequencia | - |
| produtovendidotrocodeposito | BASE TABLE | 20 | -1 | codempresa, codprodutovendido, sequencia | - |
| produtovendidotrocodinheiro | BASE TABLE | 15 | -1 | codempresa, codprodutovendido, sequencia | - |
| produtovendidotrocoformapagamento | BASE TABLE | 12 | -1 | codempresa, codprodutovendido, item | - |
| produtovendidotrocooutrasforma | BASE TABLE | 16 | -1 | codempresa, codprodutovendido, sequencia | - |
| produtoxfornecedor | BASE TABLE | 5 | 403 | codfornecedor, codproduto | - |
| profissao | BASE TABLE | 2 | -1 | codprofissao | - |
| projetomanejo | BASE TABLE | 2 | -1 | codprojetomanejo | - |
| promocao | BASE TABLE | 13 | -1 | codempresa, codpromocao | - |
| proprietarioveiculo | BASE TABLE | 8 | -1 | codproprietarioveiculo | - |
| quadra | BASE TABLE | 3 | -1 | codloteamento, numeroquadra | - |
| qualificacaoabate | BASE TABLE | 3 | -1 | codqualificacaoabate | - |
| quarto | BASE TABLE | 11 | 1 | numeroquarto | - |
| quartoanimal | BASE TABLE | 2 | -1 | codquartoanimal | - |
| raca | BASE TABLE | 2 | -1 | codraca | - |
| ramal | BASE TABLE | 3 | -1 | codramal | - |
| ramoatividade | BASE TABLE | 3 | -1 | codramoatividade | - |
| rateiochequerecebido | BASE TABLE | 9 | -1 | id | - |
| rateiocontapagar | BASE TABLE | 12 | 1103 | codempresa, codcontapagar, sequencia | - |
| rateiocontareceber | BASE TABLE | 12 | 7659 | codempresa, codcontareceber, sequencia | - |
| rateiomovcontafinanceira | BASE TABLE | 13 | -1 | id | - |
| rateiovendedorsistemaantigo | BASE TABLE | 5 | -1 | - | - |
| reajusteprecoproduto | BASE TABLE | 21 | -1 | id, codproduto | - |
| recebimento | BASE TABLE | 69 | 727 | codempresa, codrecebimento | - |
| recebimentocartao | BASE TABLE | 22 | -1 | codempresa, codrecebimento, sequencia | - |
| recebimentocheque | BASE TABLE | 33 | -1 | codempresa, codrecebimento, sequencia | - |
| recebimentodeposito | BASE TABLE | 16 | -1 | codempresa, codrecebimento, sequencia | - |
| recebimentodepositonaoidentificado | BASE TABLE | 12 | 3 | codempresa, codrecebimento, sequencia | - |
| recebimentodinheiro | BASE TABLE | 15 | -1 | codempresa, codrecebimento, sequencia | - |
| recebimentoformapagamento | BASE TABLE | 11 | 739 | codempresa, codrecebimento, item | - |
| recebimentooutrasforma | BASE TABLE | 16 | -1 | codempresa, codrecebimento, sequencia | - |
| recebimentopix | BASE TABLE | 18 | 578 | codempresa, codrecebimento, sequencia | codempresa, codempresa, codcontafinanceira, codcontafinanceira -> dbo.contafinanceira(codempresa, codcontafinanceira, codcontafinanceira, codempresa)<br>codempresa -> dbo.empresa(codempresa)<br>codnatureza -> dbo.natureza(codnatureza)<br>codempresa, codempresa, codrecebimento, codrecebimento -> dbo.recebimento(codrecebimento, codempresa, codrecebimento, codempresa) |
| recebimentopixtef | BASE TABLE | 27 | -1 | codempresa, codrecebimento, sequencia | codadmfinanceira -> dbo.admfinanceira(codadmfinanceira)<br>codempresa, codempresa, codcontafinanceira, codcontafinanceira -> dbo.contafinanceira(codcontafinanceira, codempresa, codempresa, codcontafinanceira)<br>codformapagamento -> dbo.formapagamento(codformapagamento)<br>codnatureza -> dbo.natureza(codnatureza)<br>codempresa, codempresa, codperiodocaixacancelamento, codperiodocaixacancelamento -> dbo.periodocaixa(codempresa, codperiodocaixa, codempresa, codperiodocaixa)<br>codempresa, codempresa, codperiodocaixarecebimento, codperiodocaixarecebimento -> dbo.periodocaixa(codempresa, codperiodocaixa, codempresa, codperiodocaixa)<br>codempresa, codempresa, codrecebimento, codrecebimento -> dbo.recebimento(codrecebimento, codempresa, codrecebimento, codempresa) |
| recebimentotitulo | BASE TABLE | 39 | 6017 | codempresa, codrecebimento, codcontareceber | - |
| recebimentotrocochequeemitido | BASE TABLE | 22 | -1 | codempresa, codrecebimento, sequencia | - |
| recebimentotrocochequerecebido | BASE TABLE | 27 | -1 | codempresa, codrecebimento, sequencia | - |
| recebimentotrocodeposito | BASE TABLE | 20 | -1 | codempresa, codrecebimento, sequencia | - |
| recebimentotrocodinheiro | BASE TABLE | 15 | -1 | codempresa, codrecebimento, sequencia | - |
| recebimentotrocoformapagamento | BASE TABLE | 12 | -1 | codempresa, codrecebimento, item | - |
| recebimentotrocooutrasforma | BASE TABLE | 16 | -1 | codempresa, codrecebimento, sequencia | - |
| recebimentovale | BASE TABLE | 15 | 107 | codempresa, codrecebimento, sequencia | - |
| receitacliente | BASE TABLE | 35 | -1 | id | codcliente -> dbo.cliente(codcliente) |
| redetef | BASE TABLE | 3 | 320 | codredetef | - |
| reducaoz | BASE TABLE | 34 | -1 | codreducaoz | - |
| regiao | BASE TABLE | 5 | 4 | codregiao | codtabelapreco -> dbo.tabelapreco(codtabelapreco) |
| regraacrescimo | BASE TABLE | 27 | -1 | codregraacrescimo | - |
| regraanaliseconciliacaobancaria | BASE TABLE | 8 | 1 | codregraanaliseconciliacaobancaria | - |
| regraanaliseconferenciavenda | BASE TABLE | 10 | -1 | codregraanaliseconferenciavenda | - |
| regraanaliseformapagamento | BASE TABLE | 8 | -1 | codregraanaliseformapagamento | - |
| regraanaliseformarecebimento | BASE TABLE | 8 | -1 | codregraanaliseformarecebimento | - |
| regraanaliseformatrocochequeemitido | BASE TABLE | 8 | -1 | codregraanaliseformatrocochequeemitido | - |
| regraanaliseformatrocochequerecebido | BASE TABLE | 8 | -1 | codregraanaliseformatrocochequerecebido | - |
| regraanaliseformatrocodeposito | BASE TABLE | 8 | -1 | codregraanaliseformatrocodeposito | - |
| regraanaliseformatrocodinheiro | BASE TABLE | 8 | -1 | codregraanaliseformatrocodinheiro | - |
| regraanaliseformatrocooutros | BASE TABLE | 8 | -1 | codregraanaliseformatrocooutros | - |
| regraanaliseformatrocopagamento | BASE TABLE | 8 | -1 | codregraanaliseformatrocopagamento | - |
| regraanaliseformatrocorecebimento | BASE TABLE | 8 | -1 | codregraanaliseformatrocorecebimento | - |
| regraanalisefretevenda | BASE TABLE | 10 | 1 | codregraanalisefretevenda | - |
| regraanalisepagamentochequeemitido | BASE TABLE | 10 | -1 | codregraanalisepagamentochequeemitido | - |
| regraanalisepagamentochequerecebido | BASE TABLE | 10 | -1 | codregraanalisepagamentochequerecebido | - |
| regraanalisepagamentodeposito | BASE TABLE | 10 | -1 | codregraanalisepagamentodeposito | - |
| regraanalisepagamentodinheiro | BASE TABLE | 10 | -1 | codregraanalisepagamentodinheiro | - |
| regraanalisepagamentooutros | BASE TABLE | 10 | -1 | codregraanalisepagamentooutros | - |
| regraanalisepagamentopix | BASE TABLE | 10 | -1 | codregraanalisepagamentopix | - |
| regraanalisepagamentotrococheque | BASE TABLE | 10 | -1 | codregraanalisepagamentotrococheque | - |
| regraanalisepagamentotrocodeposito | BASE TABLE | 10 | -1 | codregraanalisepagamentotrocodeposito | - |
| regraanalisepagamentotrocodinheiro | BASE TABLE | 10 | -1 | codregraanalisepagamentotrocodinheiro | - |
| regraanalisepagamentotrocooutros | BASE TABLE | 10 | -1 | codregraanalisepagamentotrocooutros | - |
| regraanaliseparcelachequevenda | BASE TABLE | 10 | 1 | codregraanaliseparcelachequevenda | - |
| regraanaliseparcelavenda | BASE TABLE | 10 | 8 | codregraanaliseparcelavenda | - |
| regraanaliseprodutosaidaproduto | BASE TABLE | 7 | 3 | codregraanaliseprodutosaidaproduto | - |
| regraanaliseprodutovenda | BASE TABLE | 10 | 21 | codregraanaliseprodutovenda | - |
| regraanaliseprodutovendagrade | BASE TABLE | 10 | -1 | codregraanaliseprodutovendagrade | - |
| regraanaliseprodutovendalote | BASE TABLE | 10 | -1 | codregraanaliseprodutovendalote | - |
| regraanaliseprodutovendaserie | BASE TABLE | 10 | -1 | codregraanaliseprodutovendaserie | - |
| regraanaliserecebimentocheque | BASE TABLE | 10 | 1 | codregraanaliserecebimentocheque | - |
| regraanaliserecebimentodeposito | BASE TABLE | 10 | 1 | codregraanaliserecebimentodeposito | - |
| regraanaliserecebimentodepositonaoidentificado | BASE TABLE | 10 | 1 | codregraanaliserecebimentodepositonaoidentificado | - |
| regraanaliserecebimentodinheiro | BASE TABLE | 10 | 1 | codregraanaliserecebimentodinheiro | - |
| regraanaliserecebimentooutros | BASE TABLE | 10 | 1 | codregraanaliserecebimentooutros | - |
| regraanaliserecebimentopix | BASE TABLE | 10 | 1 | codregraanaliserecebimentopix | - |
| regraanaliserecebimentotrocochequeemitido | BASE TABLE | 10 | 1 | codregraanaliserecebimentotrocochequeemitido | - |
| regraanaliserecebimentotrocochequerecebido | BASE TABLE | 10 | 1 | codregraanaliserecebimentotrocochequerecebido | - |
| regraanaliserecebimentotrocodeposito | BASE TABLE | 10 | 1 | codregraanaliserecebimentotrocodeposito | - |
| regraanaliserecebimentotrocodinheiro | BASE TABLE | 10 | 1 | codregraanaliserecebimentotrocodinheiro | - |
| regraanaliserecebimentotrocooutros | BASE TABLE | 10 | 1 | codregraanaliserecebimentotrocooutros | - |
| regraanaliserecebimentotrocovale | BASE TABLE | 10 | 1 | codregraanaliserecebimentotrocovale | - |
| regraanaliserecebimentovale | BASE TABLE | 10 | 1 | codregraanaliserecebimentovale | - |
| regraanalisesaidaproduto | BASE TABLE | 7 | -1 | codregraanalisesaidaproduto | - |
| regraanalisetitulopagamento | BASE TABLE | 8 | 1 | codregraanalisetitulopagamento | - |
| regraanalisetitulorecebimento | BASE TABLE | 8 | 2 | codregraanalisetitulorecebimento | - |
| regraanalisevenda | BASE TABLE | 12 | 20 | codregraanalisevenda | - |
| regracomissao | BASE TABLE | 5 | 3 | codregracomissao | - |
| regradesconto | BASE TABLE | 28 | -1 | codregradesconto | - |
| regraintegracaocontabil | BASE TABLE | 15 | -1 | codregraintegracaocontabil, sequencia | - |
| relatorio | BASE TABLE | 4 | 304 | codrelatorio | - |
| relatoriofluxocaixa | BASE TABLE | 10 | -1 | nomeusuario, estacaotrabalho, sequencia | - |
| relatoriofluxocaixacontafinanceira | BASE TABLE | 4 | -1 | nomeusuario, estacaotrabalho, codcontafinanceira | - |
| relatoriofluxocaixadetalhe | BASE TABLE | 8 | -1 | - | - |
| relatoriosistema | BASE TABLE | 3 | 4 | codrelatoriosistema | - |
| relatoriosistema_campocalculadolayout | BASE TABLE | 4 | 38 | codrelatoriosistema, codrelatoriosistema_layout, nomeparacampo | - |
| relatoriosistema_campofiltro | BASE TABLE | 6 | 56 | codrelatoriosistema, nometabela, nomecampo | - |
| relatoriosistema_groupbylayout | BASE TABLE | 6 | 51 | codrelatoriosistema, codrelatoriosistema_layout, nometabela, nomecampo | - |
| relatoriosistema_grupolayout | BASE TABLE | 5 | -1 | codrelatoriosistema, codrelatoriosistema_layout, codrelatoriosistema_grupolayout | - |
| relatoriosistema_layout | BASE TABLE | 8 | 51 | codrelatoriosistema, codrelatoriosistema_layout | - |
| relatoriosistema_layout_ordenacao | BASE TABLE | 7 | 6 | codrelatoriosistema, codrelatoriosistema_layout, nometabela, nomecampo | - |
| relatoriosistema_tabela | BASE TABLE | 5 | 33 | codrelatoriosistema, nometabela | - |
| relatoriousuario | BASE TABLE | 5 | -1 | codrelatoriousuario | - |
| renegociacaocontareceber | BASE TABLE | 16 | -1 | codempresa, codrenegociacaocontareceber | - |
| renegociacaoreceberdestino | BASE TABLE | 3 | -1 | codempresa, codcontareceber | - |
| renegociacaoreceberorigem | BASE TABLE | 3 | -1 | codempresa, codcontareceber | - |
| repositorioimagem | BASE TABLE | 3 | 156 | codimagem | - |
| requisicaoordemservico | BASE TABLE | 67 | 6047 | codempresa, codordemservico, item | codunidademedida -> dbo.unidademedida(codunidademedida) |
| requisicaoordemservicograde | BASE TABLE | 10 | -1 | codempresa, codordemservico, item, itemtabelagradeprodutolinha, itemtabelagradeprodutocoluna | - |
| requisicaoordemservicolote | BASE TABLE | 8 | -1 | codempresa, codordemservico, item, codproduto, numerolote | - |
| requisicaoordemservicoserie | BASE TABLE | 6 | -1 | codempresa, codordemservico, item, codproduto, numeroserie | - |
| retencaoicmsfretesaidaproduto | BASE TABLE | 8 | -1 | id | codempresa, codempresa, codsaidaproduto, codsaidaproduto -> dbo.saidaproduto(codempresa, codsaidaproduto, codempresa, codsaidaproduto) |
| retornoremessabancaria | BASE TABLE | 8 | -1 | id | - |
| rivelmigragrupotributacao | BASE TABLE | 5 | -1 | - | - |
| rivelrequisicao | BASE TABLE | 2 | -1 | - | - |
| rivelvendedor | BASE TABLE | 2 | -1 | - | - |
| rua | BASE TABLE | 2 | -1 | codrua | - |
| saidaproduto | BASE TABLE | 109 | 4794 | codempresa, codsaidaproduto | - |
| saldocontacontabil | BASE TABLE | 7 | -1 | codempresa, codcontacontabil | - |
| saldocontafinanceira | BASE TABLE | 6 | 286 | codempresa, codcontafinanceira, datasaldo | - |
| saldodiarioestoque | BASE TABLE | 17 | 3278 | codproduto, codlocalarmazenagem, data | - |
| saldodiarioestoquefiscal | BASE TABLE | 9 | -1 | codempresa, codfilial, codproduto, data | - |
| saldodiarioestoquegrade | BASE TABLE | 14 | -1 | codproduto, codlocalarmazenagem, codgradeproduto, codtabelagradeprodutolinha, codtabelagradeprodutocoluna, itemtabelagradeprodutolinha, itemtabelagradeprodutocoluna, data | - |
| saldodiarioestoquelote | BASE TABLE | 9 | -1 | codproduto, codlocalarmazenagem, numerolote, data | - |
| saldodiarioestoqueporacumulador | BASE TABLE | 9 | -1 | id | - |
| saldodiarioestoqueserie | BASE TABLE | 9 | -1 | codproduto, codlocalarmazenagem, numeroserie, data | - |
| saldoestoque | BASE TABLE | 21 | 1381 | codlocalarmazenagem, codproduto | codlocalarmazenagem -> dbo.localarmazenagem(codlocalarmazenagem) |
| saldoestoquefiscal | BASE TABLE | 9 | -1 | codempresa, codfilial, codproduto | - |
| saldoestoquegrade | BASE TABLE | 20 | -1 | codproduto, codlocalarmazenagem, codgradeproduto, codtabelagradeprodutolinha, codtabelagradeprodutocoluna, itemtabelagradeprodutolinha, itemtabelagradeprodutocoluna | - |
| saldoestoquelote | BASE TABLE | 18 | -1 | codproduto, codlocalarmazenagem, numerolote | - |
| saldoestoqueporacumulador | BASE TABLE | 7 | -1 | id | - |
| saldoestoqueserie | BASE TABLE | 16 | -1 | codproduto, codlocalarmazenagem, numeroserie | - |
| saldonaturezafinanceiradataefetivacao | BASE TABLE | 4 | -1 | codempresa, codnatureza, datasaldo | - |
| saldonaturezafinanceiradataemissao | BASE TABLE | 4 | 225 | codempresa, codnatureza, datasaldo | - |
| saldonaturezafinanceiradatavencimento | BASE TABLE | 4 | 192 | codempresa, codnatureza, datasaldo | - |
| saldonaturezafinanceiramesanoreferente | BASE TABLE | 5 | 29 | codempresa, codnatureza, messaldo, anosaldo | - |
| saldoperiodocaixa | BASE TABLE | 7 | -1 | codempresa, codperiodocaixa, codformapagamento | - |
| sangria | BASE TABLE | 15 | -1 | codempresa, codsangria | - |
| sequenciaregistro | BASE TABLE | 4 | 448 | - | - |
| serienf | BASE TABLE | 6 | -1 | codempresa, codserienf | - |
| sessaoconexao | BASE TABLE | 12 | 6 | codsessaoconexao | - |
| sindicato | BASE TABLE | 15 | -1 | codsindicato | - |
| sistema | BASE TABLE | 18 | 1 | - | - |
| situacaoquarto | BASE TABLE | 5 | -1 | - | - |
| suprimento | BASE TABLE | 15 | -1 | codempresa, codsuprimento | - |
| tabela | BASE TABLE | 49 | 1216 | codtabela | - |
| tabelabasereplicar | BASE TABLE | 5 | -1 | codbasereplicar, nometabela | - |
| tabelacomissao | BASE TABLE | 4 | 63 | codigo | - |
| tabelagradeproduto | BASE TABLE | 4 | 2 | codtabelagradeproduto | - |
| tabelagradeprodutoitem | BASE TABLE | 6 | 23 | codtabelagradeproduto, item | - |
| tabelapreco | BASE TABLE | 13 | -1 | codtabelapreco | codgrupovendedor -> dbo.grupovendedor(codgrupovendedor) |
| tabelaprecotora | BASE TABLE | 12 | -1 | codorigemtora, item | - |
| tamanhopadraograde | BASE TABLE | 5 | -1 | codtamanhopadraograde | - |
| teclaatalho | BASE TABLE | 13 | 17 | codteclaatalho | - |
| telecobranca | BASE TABLE | 16 | -1 | codempresa, codtelecobranca | - |
| temperatura | BASE TABLE | 2 | -1 | codtemperatura | - |
| terceiro | BASE TABLE | 3 | -1 | codterceiro | - |
| tes | BASE TABLE | 37 | 48 | codtes | - |
| tesinteligente | BASE TABLE | 20 | -1 | codtesinteligente | codempresa, codempresa, codfilial, codfilial -> dbo.filial(codfilial, codempresa, codempresa, codfilial) |
| tipoacrescimo | BASE TABLE | 4 | -1 | codtipoacrescimo | - |
| tipocobranca | BASE TABLE | 2 | 1 | codtipocobranca | - |
| tipocontafinanceira | BASE TABLE | 2 | -1 | codtipocontafinanceira | - |
| tipocontrato | BASE TABLE | 3 | 2 | codtipocontrato | - |
| tipodesconto | BASE TABLE | 4 | -1 | codtipodesconto | - |
| tipogarantia | BASE TABLE | 8 | 2 | codtipogarantia | - |
| tipogrupocontrato | BASE TABLE | 2 | -1 | codtipogrupocontrato | - |
| tipogrupoproduto | BASE TABLE | 3 | 1 | codtipogrupoproduto | - |
| tipoitemefd | BASE TABLE | 2 | 12 | codtipoitemefd | - |
| tipomovimentacao | BASE TABLE | 5 | 2 | codtipomovimentacao | - |
| tipomovimentoestoque | BASE TABLE | 2 | 25 | codtipomovimentoestoque | - |
| tipooperacaodevolucao | BASE TABLE | 20 | 17 | codempresa, codtipooperacaodevolucao | codtabelapreco -> dbo.tabelapreco(codtabelapreco) |
| tipooperacaoentrada | BASE TABLE | 17 | 2 | codempresa, codtipooperacaoentrada | - |
| tipooperacaofv | BASE TABLE | 28 | -1 | codtipooperacaofv | - |
| tipooperacaolanctofuncionario | BASE TABLE | 11 | -1 | codempresa, codtipooperacaolanctofuncionario | - |
| tipooperacaosaida | BASE TABLE | 46 | 84 | codempresa, codtipooperacaosaida | codempresa, codempresa, codfilial, codfilial -> dbo.filial(codempresa, codfilial, codfilial, codempresa)<br>codtabelapreco -> dbo.tabelapreco(codtabelapreco) |
| tipooperacaosaidafaturamento | BASE TABLE | 3 | -1 | codempresa, codtipooperacaosaida, codtipooperacaosaidafaturamento | - |
| tipoordemproducao | BASE TABLE | 2 | -1 | codtipoordemproducao | - |
| tipoordemservico | BASE TABLE | 2 | 18 | codtipoordemservico | - |
| tipopagamento | BASE TABLE | 2 | -1 | codtipopagamento | - |
| tipoprocedimento | BASE TABLE | 2 | -1 | codpocedimento | - |
| tipoproduto | BASE TABLE | 2 | -1 | codtipoproduto | - |
| tipoquarto | BASE TABLE | 10 | 1 | codtipoquarto | - |
| tipoquartomobilia | BASE TABLE | 4 | 2 | codtipoquartomobilia | - |
| tipotitulo | BASE TABLE | 7 | 37 | codtipotitulo | - |
| titulotelecobranca | BASE TABLE | 3 | -1 | codtelecobranca, codempresa, codcontareceber | - |
| totalizadorparcialreducaoz | BASE TABLE | 8 | -1 | - | - |
| transferenciaestoque | BASE TABLE | 20 | -1 | codtransferenciaestoque | - |
| transferenciaestoquegrade | BASE TABLE | 14 | -1 | codempresa, codtransferenciaestoquegrade, itemtabelagradeprodutolinha, itemtabelagradeprodutocoluna | - |
| transferenciaestoquelote | BASE TABLE | 12 | -1 | codempresa, codtransferenciaestoquelote | - |
| transferenciaestoqueserie | BASE TABLE | 10 | -1 | codempresa, codtransferenciaestoqueserie | - |
| transferenciaquarto | BASE TABLE | 10 | -1 | codtransferenciaquarto | - |
| transportadora | BASE TABLE | 16 | -1 | codtransportadora | - |
| tributacaoitemsaidaproduto | BASE TABLE | 61 | 16462 | codempresa, codsaidaproduto, item | - |
| turnotrabalho | BASE TABLE | 2 | -1 | codturnotrabalho | - |
| ultimaoperacao | BASE TABLE | 4 | 44 | - | - |
| unidademedida | BASE TABLE | 4 | 45 | codunidademedida | - |
| usuario | BASE TABLE | 45 | 31 | codusuario | - |
| usuariogrupo | BASE TABLE | 2 | 103 | codusuario, codgrupousuario | - |
| vale | BASE TABLE | 38 | 133 | codempresa, codvale | - |
| valorapuracaoresultado | BASE TABLE | 10 | -1 | - | - |
| valororcamentocontabil | BASE TABLE | 4 | -1 | codorcamentocontabil, periodo, sequencia | - |
| valorparametro | BASE TABLE | 9 | 335 | codparametro, item | codempresa, codempresa, codfilial, codfilial -> dbo.filial(codfilial, codempresa, codfilial, codempresa) |
| veiculo | BASE TABLE | 51 | 3387 | codveiculo | - |
| veiculofreteorcamentobalcao | BASE TABLE | 6 | -1 | codempresa, codorcamento, item | - |
| veiculofreteprodutovendido | BASE TABLE | 6 | -1 | codempresa, codprodutovendido, item | - |
| veiculofretesaidaproduto | BASE TABLE | 7 | -1 | id | uf -> dbo.estado(siglaestado)<br>codempresa, codempresa, codsaidaproduto, codsaidaproduto -> dbo.saidaproduto(codempresa, codsaidaproduto, codempresa, codsaidaproduto) |
| vendedor | BASE TABLE | 113 | 10 | codvendedor | codtabelapreco -> dbo.tabelapreco(codtabelapreco) |
| vendedorfilial | BASE TABLE | 5 | -1 | id | - |
| vendedorprodutovendido | BASE TABLE | 7 | 18996 | codempresa, codprodutovendido, itemprodutovendido, item | - |
| visaogerencial | BASE TABLE | 6 | -1 | codvisaogerencial | - |
| volumefretesaidaproduto | BASE TABLE | 9 | -1 | id | codempresa, codempresa, codsaidaproduto, codsaidaproduto -> dbo.saidaproduto(codsaidaproduto, codempresa, codempresa, codsaidaproduto) |

### Schema `escritafiscal`
M?dulo fiscal oficial: NFS-e, NF-e, itens fiscais e eventos.

| objeto | tipo | colunas | linhas est. | PK | FKs de sa?da |
|---|---|---:|---:|---|---|
| adicaodeclaracaoimportacaonotafiscal | BASE TABLE | 7 | -1 | id | - |
| agencianacionalproduto | BASE TABLE | 6 | 1024 | codigoanp | - |
| aliquotaibpt | BASE TABLE | 11 | 85040 | uf, ncm | - |
| apuracaoicms | BASE TABLE | 8 | -1 | id | - |
| autorizadoparadownloadconhecimentotransporte | BASE TABLE | 3 | -1 | id | - |
| autorizadoparadownloadmdf | BASE TABLE | 3 | -1 | id | - |
| balsaaquaviarioconhecimentotransporte | BASE TABLE | 3 | -1 | id | - |
| beneficiofiscal | BASE TABLE | 21 | 2738 | codbeneficiofiscal | - |
| beneficiofiscalporcsticms | BASE TABLE | 9 | -1 | codbeneficiofiscalporcsticms | codbeneficiofiscal -> escritafiscal.beneficiofiscal(codbeneficiofiscal)<br>csticmsid -> escritafiscal.codigosituacaotributariaicms(id)<br>codgruponcm1 -> escritafiscal.gruponcm1(codgruponcm1)<br>codgruponcm2 -> escritafiscal.gruponcm2(codgruponcm2)<br>ncm -> escritafiscal.nomenclaturacomummercosul(ncm) |
| cancelamentocomprovanteentregacte | BASE TABLE | 9 | -1 | id | - |
| cancelamentodesacordoservicocte | BASE TABLE | 9 | -1 | id | desacordoservicocteid -> escritafiscal.desacordoservicoconhecimentotransporte(id) |
| cancelamentodocumentoarrecadacao | BASE TABLE | 7 | -1 | documentoarrecadacaoid | - |
| cancelamentomdf | BASE TABLE | 3 | -1 | eventomdfid | - |
| cartacorrecaoeletronica | BASE TABLE | 16 | -1 | id | - |
| cbsconhecimentotransporte | BASE TABLE | 21 | -1 | conhecimentotransporteid | - |
| cbsitemnotafiscal | BASE TABLE | 28 | 944 | itemnotafiscalid | codigoclassificacaotributariaid -> escritafiscal.classificacaotributariaibscbs(id)<br>codigosituacaotributariaid -> escritafiscal.codigosituacaotributariaibscbs(id)<br>itemnotafiscalid -> escritafiscal.itemnotafiscal(id) |
| cidecombustivelnotafiscal | BASE TABLE | 4 | -1 | detalhamentocombustivelnotafiscalid | - |
| ciotmdf | BASE TABLE | 4 | -1 | id | - |
| classificacaocreditopresumidoibscbs | BASE TABLE | 10 | -1 | id | - |
| classificacaotributariaibscbs | BASE TABLE | 15 | 149 | id | cstid -> escritafiscal.codigosituacaotributariaibscbs(id) |
| codigobarrasconhecimentotransporte | BASE TABLE | 2 | -1 | conhecimentotransporteid | - |
| codigobarrasmdf | BASE TABLE | 2 | -1 | mdfid | - |
| codigoenquadramentoipi | BASE TABLE | 3 | 125 | codigoenquadramento | - |
| codigoespecificadorsubstituicaotributaria | BASE TABLE | 3 | 872 | cest | - |
| codigofiscaloperacao | BASE TABLE | 17 | 342 | cfop | - |
| codigosituacaotributariaibscbs | BASE TABLE | 17 | 19 | id | - |
| codigosituacaotributariaicms | BASE TABLE | 38 | 46 | id | - |
| codigosituacaotributariaipi | BASE TABLE | 7 | 14 | cst | - |
| codigosituacaotributariaissqn | BASE TABLE | 3 | -1 | cst | - |
| codigosituacaotributariapiscofins | BASE TABLE | 8 | 34 | cst | - |
| cofinsitemnotafiscal | BASE TABLE | 16 | 2949 | itemnotafiscalid | - |
| coletaassociadamodalrodoviario | BASE TABLE | 10 | -1 | id | - |
| comercioexteriornotafiscal | BASE TABLE | 4 | -1 | notafiscalid | - |
| componenteservicoconhecimentotransporte | BASE TABLE | 4 | -1 | id | - |
| comprovanteentregacte | BASE TABLE | 15 | -1 | id | - |
| conciliacaofinanceiranotafiscal | BASE TABLE | 28 | -1 | id | eventoregistroid -> escritafiscal.eventonotafiscal(id)<br>notafiscalid -> escritafiscal.notafiscal(id) |
| condutoradicionalmdf | BASE TABLE | 3 | -1 | eventomdfid | - |
| condutormdf | BASE TABLE | 5 | -1 | id | - |
| conhecimentotransporte | BASE TABLE | 39 | -1 | id | - |
| conhecimentotransporteanulacao | BASE TABLE | 3 | -1 | conhecimentotransporteid | - |
| conhecimentotransportecomplementacao | BASE TABLE | 2 | -1 | conhecimentotransporteid | - |
| conhecimentotransporteeletronicoreferenciadonotafiscal | BASE TABLE | 3 | -1 | - | - |
| conhecimentotransportemdf | BASE TABLE | 8 | -1 | id | - |
| conhecimentotransportesubstituicao | BASE TABLE | 2 | -1 | conhecimentotransporteid | - |
| construcaocivilnotafiscalservico | BASE TABLE | 3 | -1 | notafiscalservicoid | - |
| contagemestoque | BASE TABLE | 17 | -1 | codcontagemestoque | codigosituacaotributariaicmsid -> escritafiscal.codigosituacaotributariaicms(id) |
| contingenciamdf | BASE TABLE | 6 | -1 | mdfid | - |
| contingencianotafiscal | BASE TABLE | 4 | -1 | notafiscalid | - |
| contraparteimovelrural | BASE TABLE | 6 | -1 | codempresa, codfilial, cnpjcpf | - |
| contratantemdf | BASE TABLE | 3 | -1 | id | - |
| cupomfiscal | BASE TABLE | 25 | -1 | id | - |
| cupomfiscalreferenciadonotafiscal | BASE TABLE | 5 | -1 | id | - |
| dadoscomplementaresconhecimentotransporte | BASE TABLE | 6 | -1 | conhecimentotransporteid | - |
| dadosnotafiscalservico | BASE TABLE | 33 | 4800 | id | codlistaservico -> escritafiscal.listaservico(codlistaservico) |
| dadosretiradaconhecimentotransporte | BASE TABLE | 2 | -1 | conhecimentotransporteid | - |
| declaracaoimportacaonotafiscal | BASE TABLE | 14 | -1 | id | codigolocaldesembaraco -> escritafiscal.recintoaduaneiro(codrecintoaduaneiro) |
| defensivoagricolanotafiscal | BASE TABLE | 10 | -1 | codempresa, id | notafiscalid -> escritafiscal.notafiscal(id) |
| desacordoservicoconhecimentotransporte | BASE TABLE | 16 | -1 | id | conhecimentotransporteid -> escritafiscal.conhecimentotransporte(id) |
| despesafiscal | BASE TABLE | 45 | -1 | id | - |
| despesafiscaldadoscancelamento | BASE TABLE | 7 | -1 | despesafiscalid | - |
| destinatarioconhecimentotransporte | BASE TABLE | 18 | -1 | conhecimentotransporteid | - |
| destinatarionotafiscal | BASE TABLE | 19 | 1307 | notafiscalid | - |
| detalhamentoarmamentonotafiscal | BASE TABLE | 6 | -1 | id | - |
| detalhamentocombustivelnotafiscal | BASE TABLE | 8 | -1 | itemnotafiscalid | - |
| detalhamentogradenotafiscal | BASE TABLE | 10 | -1 | id | - |
| detalhamentolotenotafiscal | BASE TABLE | 6 | -1 | id | - |
| detalhamentomedicamentonotafiscal | BASE TABLE | 4 | -1 | itemnotafiscalid | - |
| detalhamentoserienotafiscal | BASE TABLE | 4 | -1 | id | - |
| detalhamentoveiculonovonotafiscal | BASE TABLE | 25 | -1 | itemnotafiscalid | - |
| documentoanteriorconhecimentotransporte | BASE TABLE | 6 | -1 | id | - |
| documentoarrecadacao | BASE TABLE | 12 | -1 | id | - |
| documentoconhecimentotransporte | BASE TABLE | 8 | -1 | id | - |
| documentoeletronicoconhecimentotransporte | BASE TABLE | 3 | -1 | id | - |
| documentopapelconhecimentotransporte | BASE TABLE | 7 | -1 | id | - |
| downloadcte | BASE TABLE | 18 | 63 | id | - |
| duplicataconhecimentotransporte | BASE TABLE | 5 | -1 | id | - |
| emitenteconhecimentotransporte | BASE TABLE | 14 | -1 | conhecimentotransporteid | - |
| emitentemdf | BASE TABLE | 16 | -1 | mdfid | - |
| emitentenotafiscal | BASE TABLE | 17 | 1307 | notafiscalid | - |
| encerramentomdf | BASE TABLE | 3 | -1 | eventomdfid | - |
| encerranteabastecimentonotafiscal | BASE TABLE | 6 | -1 | detalhamentocombustivelnotafiscalid | - |
| eventoconhecimentotransporte | BASE TABLE | 20 | -1 | id | - |
| eventomanifestodestinatario | BASE TABLE | 18 | 2157 | id | - |
| eventomdf | BASE TABLE | 15 | -1 | id | - |
| eventonotafiscal | BASE TABLE | 21 | 22 | id | - |
| eventonotafiscalservico | BASE TABLE | 21 | -1 | id | - |
| eventopagamentofretemdf | BASE TABLE | 10 | -1 | eventomdfid | - |
| expedidorconhecimentotransporte | BASE TABLE | 18 | -1 | conhecimentotransporteid | - |
| faturaconhecimentotransporte | BASE TABLE | 6 | -1 | id | - |
| fethab | BASE TABLE | 10 | -1 | codfethab | - |
| formapagamentocartaonotafiscal | BASE TABLE | 8 | 61 | id | - |
| formapagamentoeletronico | BASE TABLE | 8 | 6 | id | formapagamentonotafiscalid -> escritafiscal.formapagamentonotafiscal(id) |
| formapagamentonotafiscal | BASE TABLE | 9 | 1308 | id | - |
| fretenotafiscal | BASE TABLE | 4 | 1307 | notafiscalid | - |
| generoproduto | BASE TABLE | 2 | 101 | codgeneroproduto | - |
| grupocartacorrecao | BASE TABLE | 6 | -1 | id | - |
| gruponcm1 | BASE TABLE | 3 | 1 | codgruponcm1 | - |
| gruponcm2 | BASE TABLE | 3 | -1 | codgruponcm2 | - |
| guiatransitonotafiscal | BASE TABLE | 12 | -1 | codempresa, id | notafiscalid -> escritafiscal.notafiscal(id) |
| historicoexportacaodfe | BASE TABLE | 24 | -1 | id | conhecimentotransporteid -> escritafiscal.conhecimentotransporte(id)<br>eventoconhecimentotransporteid -> escritafiscal.eventoconhecimentotransporte(id)<br>eventonotafiscalid -> escritafiscal.eventonotafiscal(id)<br>inutilizacaoconhecimentotransporteid -> escritafiscal.inutilizacaoconhecimentotransporte(id)<br>notafiscalid -> escritafiscal.notafiscal(id)<br>manifestodestinatarioid -> escritafiscal.notafiscalmanifestodestinatario(id)<br>notafiscalservicoid -> escritafiscal.notafiscalservico(id)<br>numeracaoinutilizadaid -> escritafiscal.numeracaoinutilizadanotafiscal(id) |
| historiconsumanifestodestinatario | BASE TABLE | 6 | 3805 | id | - |
| historicooperacaoconhecimentotransporte | BASE TABLE | 13 | -1 | id | - |
| historicooperacaodownloadcte | BASE TABLE | 18 | 21097 | id | - |
| historicooperacaomanifestodestinatario | BASE TABLE | 17 | 3624 | id | - |
| historicooperacaomdf | BASE TABLE | 13 | -1 | id | - |
| historicooperacaonotafiscal | BASE TABLE | 15 | 2528 | id | - |
| historicooperacaonotafiscalservico | BASE TABLE | 13 | 10998 | id | - |
| ibscbsmonofasicoitemnotafiscal | BASE TABLE | 27 | -1 | itemnotafiscalid | itemnotafiscalid -> escritafiscal.itemnotafiscal(id)<br>codigoclassificacaotributariaid -> escritafiscal.classificacaotributariaibscbs(id)<br>codigosituacaotributariaid -> escritafiscal.codigosituacaotributariaibscbs(id) |
| ibsconhecimentotransporte | BASE TABLE | 29 | -1 | conhecimentotransporteid | - |
| ibsitemnotafiscal | BASE TABLE | 43 | 944 | itemnotafiscalid | itemnotafiscalid -> escritafiscal.itemnotafiscal(id)<br>codigoclassificacaotributariaid -> escritafiscal.classificacaotributariaibscbs(id)<br>codigosituacaotributariaid -> escritafiscal.codigosituacaotributariaibscbs(id) |
| icmsinterestadualitemnotafiscal | BASE TABLE | 13 | 435 | itemnotafiscalid | - |
| icmsitemnotafiscal | BASE TABLE | 32 | 2949 | itemnotafiscalid | - |
| impostoconhecimentotransporte | BASE TABLE | 11 | -1 | conhecimentotransporteid | - |
| impostoimportacaonotafiscal | BASE TABLE | 6 | 2949 | id | - |
| impostopiscofinsconhecimentotransporte | BASE TABLE | 15 | -1 | conhecimentotransporteid | codigosituacaotributariacofins -> escritafiscal.codigosituacaotributariapiscofins(cst)<br>codigosituacaotributariapis -> escritafiscal.codigosituacaotributariapiscofins(cst)<br>codnaturezabasecalculocofins -> escritafiscal.naturezabasecalculopiscofins(codigo)<br>codnaturezabasecalculopis -> escritafiscal.naturezabasecalculopiscofins(codigo)<br>codnaturezafrete -> escritafiscal.naturezafrete(codigo)<br>conhecimentotransporteid -> escritafiscal.conhecimentotransporte(id) |
| impostoseletivoitemnotafiscal | BASE TABLE | 11 | -1 | itemnotafiscalid | itemnotafiscalid -> escritafiscal.itemnotafiscal(id)<br>codigoclassificacaotributariaid -> escritafiscal.classificacaotributariaibscbs(id)<br>codigosituacaotributariaid -> escritafiscal.codigosituacaotributariaibscbs(id) |
| informacaocargaconhecimentotransporte | BASE TABLE | 4 | -1 | conhecimentotransporteid | - |
| informacaocomplementarinventario | BASE TABLE | 7 | -1 | id | - |
| informacaofiscoconhecimentotransporte | BASE TABLE | 2 | -1 | conhecimentotransporteid | - |
| informacoescompranotafiscal | BASE TABLE | 4 | -1 | notafiscalid | - |
| inutilizacaoconhecimentotransporte | BASE TABLE | 26 | -1 | id | - |
| inventario | BASE TABLE | 20 | -1 | codempresa, codinventario | codcontagemestoque -> escritafiscal.contagemestoque(codcontagemestoque)<br>codigosituacaotributariaicmsid -> escritafiscal.codigosituacaotributariaicms(id) |
| ipiitemnotafiscal | BASE TABLE | 17 | 2949 | itemnotafiscalid | - |
| issqnitemnotafiscal | BASE TABLE | 17 | 2949 | itemnotafiscalid | - |
| itemcontagemestoque | BASE TABLE | 7 | -1 | codcontagemestoque, codproduto | codcontagemestoque -> escritafiscal.contagemestoque(codcontagemestoque) |
| itemcupomfiscal | BASE TABLE | 16 | -1 | id | - |
| itemdocumentoarrecadacao | BASE TABLE | 2 | -1 | documentoarrecadacaoid, compraid | - |
| itemeventopagamentofretemdf | BASE TABLE | 5 | -1 | id | - |
| itemnotafiscal | BASE TABLE | 35 | 2949 | id | - |
| itemnotafiscalservico | BASE TABLE | 8 | 16211 | id | - |
| itempagamentofretemdf | BASE TABLE | 5 | -1 | id | - |
| lacreconhecimentotransporte | BASE TABLE | 5 | -1 | id | - |
| lacremdf | BASE TABLE | 6 | -1 | id | - |
| lacrevolumefretenotafiscal | BASE TABLE | 3 | -1 | id | - |
| listaservico | BASE TABLE | 4 | 573 | codlistaservico | - |
| localcoletaconhecimentotransporte | BASE TABLE | 8 | -1 | conhecimentotransporteid | - |
| localentregaconhecimentotransporte | BASE TABLE | 8 | -1 | conhecimentotransporteid | - |
| localentreganotafiscal | BASE TABLE | 14 | -1 | notafiscalid | - |
| localizacaomdf | BASE TABLE | 6 | -1 | id | - |
| localretiradanotafiscal | BASE TABLE | 14 | -1 | notafiscalid | - |
| logcupomfiscal | BASE TABLE | 8 | -1 | id | - |
| manifestodocumentoeletronico | BASE TABLE | 40 | -1 | id | - |
| mdeitemnfeimpressao | BASE TABLE | 17 | 2 | id | - |
| mdenfeimpressao | BASE TABLE | 67 | 1 | id | - |
| mercadoriaicmsantecipado | BASE TABLE | 7 | 4402 | codmercadoriaicmsantecipado | - |
| modalaquaviarioconhecimentotransporte | BASE TABLE | 14 | -1 | id | - |
| modalrodoviarioconhecimentotransporte | BASE TABLE | 6 | -1 | id | - |
| modalrodoviariomdf | BASE TABLE | 4 | -1 | mdfid | - |
| motivocancelamentoconhecimentotransporte | BASE TABLE | 2 | -1 | id | - |
| motivocancelamentodespesafiscal | BASE TABLE | 2 | -1 | codmotivocancelamento | - |
| motivocancelamentodocumentoarrecadacao | BASE TABLE | 2 | -1 | codmotivocancelamentodocumentoarrecadacao | - |
| motivocancelamentomdf | BASE TABLE | 3 | -1 | id | - |
| motivocancelamentonotafiscalservico | BASE TABLE | 3 | -1 | codmotivocancelamento | - |
| motoristamodalrodoviario | BASE TABLE | 4 | -1 | id | - |
| movimentacaolcdpr | BASE TABLE | 11 | -1 | codempresa, codfilial, codmovimentacao | - |
| municipiocarregamentomdf | BASE TABLE | 4 | -1 | id | - |
| municipiodescarregamentomdf | BASE TABLE | 4 | -1 | id | - |
| naturezabasecalculopiscofins | BASE TABLE | 2 | 18 | codigo | - |
| naturezafrete | BASE TABLE | 2 | 7 | codigo | - |
| naturezareceitapiscofins | BASE TABLE | 3 | 531 | cst, codigonaturezareceita | - |
| nf_cttomadorconhecimentotransporte | BASE TABLE | 8 | -1 | conhecimentotransporteid | - |
| nfeconhecimentotransporte | BASE TABLE | 5 | -1 | id | - |
| nfepagamentoantecipadoreferenciadanotafiscal | BASE TABLE | 3 | -1 | id | notafiscalid -> escritafiscal.notafiscal(id) |
| nfereferenciadanotafiscal | BASE TABLE | 6 | 42 | id | - |
| nomenclaturabrasileiraservicos | BASE TABLE | 3 | 918 | nbs | - |
| nomenclaturacomummercosul | BASE TABLE | 14 | 18183 | ncm | - |
| notafiscal | BASE TABLE | 102 | 1291 | id | - |
| notafiscalconhecimentotransporte | BASE TABLE | 18 | -1 | id | - |
| notafiscaleletronicacontigenciamdf | BASE TABLE | 8 | -1 | notafiscaleletronicamdfid | - |
| notafiscaleletronicamdf | BASE TABLE | 8 | -1 | id | - |
| notafiscalmanifestodestinatario | BASE TABLE | 21 | 727 | id | - |
| notafiscalsaidacancelada | BASE TABLE | 6 | -1 | vendaid | - |
| notafiscalservico | BASE TABLE | 30 | 4815 | id | - |
| notafiscalservicocancelada | BASE TABLE | 9 | 107 | notafiscalservicoid | - |
| notafiscalservicovinculoimportacao | BASE TABLE | 6 | 7 | id | - |
| notafiscalvinculoimportacao | BASE TABLE | 7 | -1 | id | - |
| notamodelo1referenciadanotafiscal | BASE TABLE | 8 | -1 | id | - |
| notaprodutorreferenciadanotafiscal | BASE TABLE | 11 | -1 | id | - |
| nsudownloadcte | BASE TABLE | 5 | 3 | codempresa, codfilial | - |
| numeracaoinutilizadanotafiscal | BASE TABLE | 16 | -1 | id | - |
| numeracaoseriedocumentofiscal | BASE TABLE | 8 | 3 | codempresa, codfilial, modelodocumentofiscal, ambientehomologacao, serie | - |
| observacaocontribuinteconhecimentotransporte | BASE TABLE | 4 | -1 | id | - |
| observacaofiscoconhecimentotransporte | BASE TABLE | 4 | -1 | id | - |
| observacaogeralconhecimentotransporte | BASE TABLE | 2 | -1 | conhecimentotransporteid | - |
| observacaonotafiscal | BASE TABLE | 5 | -1 | id | - |
| orgaogovernamental | BASE TABLE | 5 | -1 | id | - |
| origemcombustivelnotafiscal | BASE TABLE | 5 | -1 | id | detalhamentocombustivelnotafiscalid -> escritafiscal.detalhamentocombustivelnotafiscal(itemnotafiscalid) |
| pagamentofretemdf | BASE TABLE | 10 | -1 | id | - |
| parcelacupomfiscal | BASE TABLE | 5 | -1 | id | - |
| parcelaeventopagamentofretemdf | BASE TABLE | 5 | -1 | id | - |
| parcelanotafiscal | BASE TABLE | 5 | 2133 | - | - |
| parcelapagamentofretemdf | BASE TABLE | 5 | -1 | id | - |
| passagemconhecimentotransporte | BASE TABLE | 3 | -1 | id | - |
| percentualmva | BASE TABLE | 4 | -1 | codpercentualmva | - |
| percentualpartilha | BASE TABLE | 4 | 81 | id | - |
| pisitemnotafiscal | BASE TABLE | 16 | 2949 | itemnotafiscalid | - |
| prestadornotafiscalservico | BASE TABLE | 20 | 4800 | notafiscalservicoid | - |
| previsaodataentregaconhecimentotransporte | BASE TABLE | 4 | -1 | conhecimentotransporteid | - |
| previsaofluxocargaconhecimentotransporte | BASE TABLE | 4 | -1 | conhecimentotransporteid | - |
| previsaohoraentregaconhecimentotransporte | BASE TABLE | 4 | -1 | conhecimentotransporteid | - |
| processoreferenciadonotafiscal | BASE TABLE | 4 | -1 | id | - |
| produtoperigosoconhecimentotransporte | BASE TABLE | 9 | -1 | id | - |
| produtoperigosomdf | BASE TABLE | 9 | -1 | id | - |
| produtopredominantemdf | BASE TABLE | 6 | -1 | mdfid | - |
| proprietarioveiculomdf | BASE TABLE | 7 | -1 | veiculomdfid | - |
| proprietarioveiculomodalrodoviario | BASE TABLE | 7 | -1 | veiculomodalrodoviarioid | - |
| provedornfse | BASE TABLE | 5 | -1 | codmunicipio, servico, ambiente | - |
| qrcodenotafiscal | BASE TABLE | 4 | -1 | id | - |
| quantidadecargaconhecimentotransporte | BASE TABLE | 5 | -1 | id | - |
| recebedorconhecimentotransporte | BASE TABLE | 17 | -1 | conhecimentotransporteid | - |
| reciboprovisorioserviconotafiscalservico | BASE TABLE | 7 | 4800 | notafiscalservicoid | - |
| recintoaduaneiro | BASE TABLE | 6 | -1 | codrecintoaduaneiro | - |
| regraicmscompra | BASE TABLE | 13 | -1 | - | - |
| regraicmsentradaproduto | BASE TABLE | 21 | -1 | id | - |
| regraicmssaidaproduto | BASE TABLE | 38 | -1 | id | codbeneficiofiscal -> escritafiscal.beneficiofiscal(codbeneficiofiscal) |
| regraipicompra | BASE TABLE | 3 | -1 | - | - |
| regrapiscofinscompra | BASE TABLE | 4 | -1 | - | - |
| regratributacaocompra | BASE TABLE | 22 | -1 | codregratributacaocompra | - |
| remetenteconhecimentotransporte | BASE TABLE | 18 | -1 | conhecimentotransporteid | - |
| retencaoicmsfretenotafiscal | BASE TABLE | 6 | -1 | notafiscalid | - |
| retencaotributoitemnotafiscal | BASE TABLE | 9 | 2949 | itemnotafiscalid | itemnotafiscalid -> escritafiscal.itemnotafiscal(id) |
| retencaotributonotafiscal | BASE TABLE | 8 | -1 | notafiscalid | - |
| seguradora | BASE TABLE | 4 | -1 | codseguradora | - |
| segurocargamdf | BASE TABLE | 9 | -1 | id | codseguradora -> escritafiscal.seguradora(codseguradora) |
| seguroconhecimentotransporte | BASE TABLE | 8 | -1 | id | codseguradora -> escritafiscal.seguradora(codseguradora) |
| servicoconhecimentotransporte | BASE TABLE | 3 | -1 | conhecimentotransporteid | - |
| spedtabela | BASE TABLE | 6 | 1158 | pacote, tabela, codigo | - |
| statusserviconotafiscal | BASE TABLE | 13 | 6 | sefaz, documento, ambiente | - |
| tipoconhecimentotransporte | BASE TABLE | 24 | -1 | codtipoconhecimentotransporte | codnaturezabasecalculocofins -> escritafiscal.naturezabasecalculopiscofins(codigo)<br>codnaturezabasecalculopis -> escritafiscal.naturezabasecalculopiscofins(codigo)<br>codnaturezafrete -> escritafiscal.naturezafrete(codigo)<br>cstpiscofins -> escritafiscal.codigosituacaotributariapiscofins(cst) |
| tipomanifestodocumentoeletronico | BASE TABLE | 9 | -1 | id | - |
| tiponotafiscal | BASE TABLE | 29 | 43 | codtiponotafiscal | - |
| tiponotafiscalservico | BASE TABLE | 26 | 4 | codtiponotafiscalservico | codlistaservico -> escritafiscal.listaservico(codlistaservico) |
| tipooperacaoibscbs | BASE TABLE | 3 | -1 | codtipooperacaoibscbs | - |
| tipounidademedida | BASE TABLE | 4 | -1 | codtipounidademedida | - |
| tomadorcontribuinteicmscte | BASE TABLE | 3 | -1 | conhecimentotransporteid | - |
| tomadornaocontribuinteicmscte | BASE TABLE | 2 | -1 | conhecimentotransporteid | - |
| tomadornotafiscalservico | BASE TABLE | 17 | 4800 | notafiscalservicoid | - |
| tomadorservicoconhecimentotransporte | BASE TABLE | 19 | -1 | conhecimentotransporteid | - |
| transportadorafretenotafiscal | BASE TABLE | 14 | -1 | notafiscalid | - |
| tributacaoproduto | BASE TABLE | 21 | -1 | id | - |
| tributacaoprodutocompracofins | BASE TABLE | 3 | -1 | tributacaoprodutoid | - |
| tributacaoprodutocompraipi | BASE TABLE | 4 | -1 | tributacaoprodutoid | - |
| tributacaoprodutocompraissqn | BASE TABLE | 3 | -1 | tributacaoprodutoid | - |
| tributacaoprodutocomprapis | BASE TABLE | 3 | -1 | tributacaoprodutoid | - |
| tributacaoprodutovendaecf | BASE TABLE | 4 | -1 | tributacaoprodutoid | - |
| tributacaoprodutovendaibscbs | BASE TABLE | 53 | -1 | id | tributacaoprodutoid -> escritafiscal.tributacaoproduto(id)<br>codigoclassificacaocreditopresumidoid -> escritafiscal.classificacaocreditopresumidoibscbs(id)<br>codigoclassificacaotributariaid -> escritafiscal.classificacaotributariaibscbs(id)<br>codigosituacaotributariaid -> escritafiscal.codigosituacaotributariaibscbs(id) |
| tributacaoprodutovendaipi | BASE TABLE | 12 | -1 | id | - |
| tributacaoprodutovendaissqn | BASE TABLE | 3 | -1 | tributacaoprodutoid | - |
| tributacaoprodutovendapiscofins | BASE TABLE | 14 | -1 | id | - |
| ufpercursomdf | BASE TABLE | 3 | -1 | id | - |
| unidadecargaconhecimentotransporte | BASE TABLE | 8 | -1 | id | - |
| unidadecargamdf | BASE TABLE | 5 | -1 | id | - |
| unidadepadraofiscal | BASE TABLE | 4 | -1 | uf, ano, mes | - |
| unidadetransporteconhecimentotransporte | BASE TABLE | 7 | -1 | id | - |
| unidadetransportemdf | BASE TABLE | 6 | -1 | id | - |
| valepedagiomdf | BASE TABLE | 7 | -1 | id | - |
| valepedagiomodalrodoviario | BASE TABLE | 6 | -1 | id | - |
| veiculofretenotafiscal | BASE TABLE | 6 | 228 | id | - |
| veiculomdf | BASE TABLE | 12 | -1 | id | - |
| veiculomodalrodoviario | BASE TABLE | 13 | -1 | id | - |
| veiculonovoconhecimentotransporte | BASE TABLE | 8 | -1 | id | - |
| veiculotracaomdf | BASE TABLE | 5 | -1 | veiculomdfid | - |
| volumefretenotafiscal | BASE TABLE | 8 | -1 | id | - |
| webservice | BASE TABLE | 6 | 792 | sefaz, documento, servico, ambiente, versao | - |

### Schema `agricultura`
Dom?nio agr?cola especializado.

| objeto | tipo | colunas | linhas est. | PK | FKs de sa?da |
|---|---|---:|---:|---|---|
| abastecimento | BASE TABLE | 23 | -1 | id | ultimoabastecimentoid -> agricultura.abastecimento(id) |
| abastecimentoexterno | BASE TABLE | 6 | -1 | abastecimentoid | - |
| abastecimentomaquinarioagricola | BASE TABLE | 16 | -1 | abastecimentoid | codtiposervicoabastecimento -> agricultura.tiposervicoabastecimento(codtiposervicoabastecimento) |
| abastecimentoveiculoterceiro | BASE TABLE | 7 | -1 | abastecimentoid | - |
| agrupamentocontrato | BASE TABLE | 3 | -1 | id | - |
| anomodelomaquinaagricola | BASE TABLE | 2 | -1 | id | - |
| aplicacaoinsumo | BASE TABLE | 22 | -1 | id | - |
| apontamentoservico | BASE TABLE | 19 | -1 | id | - |
| atividadeapontamentoservico | BASE TABLE | 5 | -1 | id | - |
| atividademaquinario | BASE TABLE | 3 | -1 | codatividademaquinario | - |
| autorizacaosolicitacaoproduto | BASE TABLE | 8 | -1 | id | - |
| avancocolheita | BASE TABLE | 20 | -1 | id | - |
| avancoplantio | BASE TABLE | 19 | -1 | id | - |
| beneficiamentoalgodao | BASE TABLE | 22 | -1 | id | - |
| cancelamentoabastecimento | BASE TABLE | 6 | -1 | abastecimentoid | - |
| cancelamentomanutencaomaquinario | BASE TABLE | 6 | -1 | manutencaomaquinarioid | - |
| cancelamentoreceitaagriq | BASE TABLE | 6 | -1 | receitaagriqid | - |
| cancelamentorevisaomaquinario | BASE TABLE | 6 | -1 | codrevisaomaquinario | - |
| checklist | BASE TABLE | 3 | -1 | id | - |
| checklistgrupomaquinaagricola | BASE TABLE | 3 | -1 | id | - |
| checklisttransferenciamaquinario | BASE TABLE | 5 | -1 | id | - |
| classificacaoalgodao | BASE TABLE | 18 | -1 | id | - |
| classificacaoalgodaohvi | BASE TABLE | 11 | -1 | id | - |
| classificacaoalgodaovisual | BASE TABLE | 20 | -1 | id | - |
| classificacaorequisicaoproduto | BASE TABLE | 4 | -1 | solicitacaotransferenciaprodutoid | - |
| colheitaalgodao | BASE TABLE | 17 | -1 | id | - |
| contratosaidaproduto | BASE TABLE | 14 | -1 | id | - |
| controleart | BASE TABLE | 9 | -1 | id | - |
| controleembarque | BASE TABLE | 12 | -1 | codcontroleembarque | - |
| cultura | BASE TABLE | 3 | -1 | id | - |
| culturaagriq | BASE TABLE | 8 | -1 | id | - |
| culturaagriqproduto | BASE TABLE | 3 | -1 | id | - |
| customediofilial | BASE TABLE | 5 | -1 | id | - |
| devolucaoaplicacaoinsumo | BASE TABLE | 9 | -1 | id | - |
| devolucaodefensivo | BASE TABLE | 8 | -1 | requisicaodefensivoid | - |
| devolucaoproduto | BASE TABLE | 15 | -1 | id | - |
| diagnosticoagriq | BASE TABLE | 11 | -1 | id | - |
| diagnosticoagriqculturaproduto | BASE TABLE | 4 | -1 | id | - |
| diariobordo | BASE TABLE | 15 | -1 | id | - |
| emblocamentoalgodao | BASE TABLE | 16 | -1 | id | - |
| emblocamentoalgodao_old | BASE TABLE | 13 | -1 | - | - |
| entradaalgodao | BASE TABLE | 21 | -1 | id | - |
| entradaproduto | BASE TABLE | 51 | -1 | id | - |
| entradaprodutopropria | BASE TABLE | 6 | -1 | entradaprodutoid | - |
| entradaprodutoterceiro | BASE TABLE | 4 | -1 | entradaprodutoid | - |
| equipamentoagriq | BASE TABLE | 2 | -1 | id | - |
| equipamentoagriqmodalidadeaplicacao | BASE TABLE | 3 | -1 | id | - |
| equipamentopatrimonio | BASE TABLE | 18 | -1 | id | equipamentopatrimonioanteriorid -> agricultura.equipamentopatrimonio(id) |
| fabricantemaquinaagricola | BASE TABLE | 2 | -1 | id | - |
| fardoalgodao | BASE TABLE | 14 | -1 | id | - |
| fardoalgodaobeneficiado | BASE TABLE | 9 | -1 | id | - |
| fardoemblocamentoalgodao | BASE TABLE | 3 | -1 | id | - |
| faseagriq | BASE TABLE | 8 | -1 | id | - |
| fazenda | BASE TABLE | 7 | -1 | id | - |
| fechamentocontrato | BASE TABLE | 6 | -1 | contratosaidaprodutoid | - |
| finalizacaoaplicacaoinsumo | BASE TABLE | 9 | -1 | aplicacaoinsumoid | - |
| finalizacaorequisicaodefensivo | BASE TABLE | 11 | -1 | requisicaodefensivoid | - |
| finalizacaosolicitacaotransferenciaproduto | BASE TABLE | 6 | -1 | solicitacaotransferenciaprodutoid | - |
| gestorfilial | BASE TABLE | 5 | -1 | id | - |
| grupomaquinaagricola | BASE TABLE | 2 | -1 | id | - |
| historicoavisolubrificacao | BASE TABLE | 8 | -1 | id | - |
| historicoconsultaapiagriq | BASE TABLE | 8 | -1 | id | - |
| historicoequipamentopatrimonio | BASE TABLE | 11 | -1 | id | manutencaomaquinarioid -> agricultura.manutencaomaquinario(id) |
| historicoplantio | BASE TABLE | 10 | -1 | id | - |
| historicopluviometro | BASE TABLE | 8 | -1 | codhistoricopluviometro | - |
| itemaplicacaoinsumo | BASE TABLE | 7 | -1 | id | - |
| itemautorizacaosolicitacaoproduto | BASE TABLE | 7 | -1 | id | - |
| itembeneficiamentoalgodao | BASE TABLE | 3 | -1 | id | - |
| itemclassificacaoalgodaohvi | BASE TABLE | 29 | -1 | id | - |
| itemclassificacaoalgodaovisual | BASE TABLE | 6 | -1 | id | - |
| itemcolheitaalgodao | BASE TABLE | 3 | -1 | id | - |
| itemdevolucaoaplicacaoinsumo | BASE TABLE | 4 | -1 | id | - |
| itemdevolucaodefensivo | BASE TABLE | 4 | -1 | itemrequisicaodefensivoid | - |
| itemdevolucaoproduto | BASE TABLE | 8 | -1 | id | - |
| itememblocamentoalgodao | BASE TABLE | 4 | -1 | id | - |
| itementradaalgodao | BASE TABLE | 3 | -1 | id | - |
| itemfinalizacaosolicitacao | BASE TABLE | 7 | -1 | itemautorizacaosolicitacaotransferenciaprodutoid | - |
| itemlubrificacaomaquinario | BASE TABLE | 6 | -1 | id | - |
| itemmalaalgodao | BASE TABLE | 3 | -1 | id | - |
| itemmanutencaomaquinario | BASE TABLE | 7 | -1 | id | - |
| itemplantio | BASE TABLE | 7 | -1 | id | - |
| itemprevisaolubrificacaomaquinario | BASE TABLE | 4 | -1 | id | - |
| itemprodutomanutencaomaquinario | BASE TABLE | 12 | -1 | id | - |
| itemrecebimentocompra | BASE TABLE | 6 | -1 | id | - |
| itemrecebimentoproduto | BASE TABLE | 5 | -1 | id | - |
| itemreceitaagriq | BASE TABLE | 26 | -1 | id | - |
| itemrequisicaodefensivo | BASE TABLE | 8 | -1 | id | - |
| itemrequisicaodefensivofinal | BASE TABLE | 5 | -1 | itemrequisicaodefensivoid | - |
| itemretiradaaplicacaoinsumo | BASE TABLE | 6 | -1 | id | - |
| itemretiradadefensivo | BASE TABLE | 4 | -1 | itemrequisicaodefensivoid | - |
| itemrevisaomaquinario | BASE TABLE | 5 | -1 | codrevisaomaquinario, item | - |
| itemsolicitacaotransferenciaproduto | BASE TABLE | 8 | -1 | id | - |
| itemtalhaoaplicacaoinsumo | BASE TABLE | 5 | -1 | itemaplicacaoinsumoid, talhaoaplicacaoinsumoid | - |
| itemtalhaorequisicaodefensivo | BASE TABLE | 7 | -1 | itemrequisicaodefensivoid, talhaorequisicaodefensivoid | - |
| itemtransferenciaproduto | BASE TABLE | 8 | -1 | id | - |
| itemtransferenciaprodutohistoricocustoproduto | BASE TABLE | 2 | -1 | itemtransferenciaprodutoid, historicocustoprodutoid | - |
| itemvendaalgodaobeneficiado | BASE TABLE | 4 | -1 | id | - |
| lancamentomanual | BASE TABLE | 24 | -1 | id | - |
| localaplicacaocliente | BASE TABLE | 13 | -1 | codlocalaplicacaocliente | - |
| localaplicacaoreceitaagriq | BASE TABLE | 11 | -1 | receitaagriqid | - |
| localarmazenagemcontratosaidaproduto | BASE TABLE | 3 | -1 | id | - |
| localarmazenagemfilial | BASE TABLE | 3 | -1 | codempresa, codfilial, codlocalarmazenagem | - |
| localrecebimento | BASE TABLE | 8 | -1 | id | - |
| localrecebimentoreceitaagriq | BASE TABLE | 8 | -1 | receitaagriqid | - |
| lotealgodao | BASE TABLE | 12 | -1 | id | - |
| lotetakeup | BASE TABLE | 4 | -1 | id | - |
| lotevendaalgodaobeneficiado | BASE TABLE | 3 | -1 | id | - |
| lubrificacaomaquinario | BASE TABLE | 27 | -1 | id | - |
| malaalgodao | BASE TABLE | 17 | -1 | id | - |
| manutencaomaquinario | BASE TABLE | 21 | -1 | id | - |
| manutencaosolicitacaoproduto | BASE TABLE | 9 | -1 | id | - |
| maquinaagricola | BASE TABLE | 54 | -1 | id | anomodelomaquinaagricolaid -> agricultura.anomodelomaquinaagricola(id)<br>modelomaquinaagricolaid -> agricultura.modelomaquinaagricola(id) |
| maquinaagricolaitemplantio | BASE TABLE | 3 | -1 | id | - |
| maquinarioagricoladiariobordo | BASE TABLE | 6 | -1 | id | - |
| maquinarioapontamentoservico | BASE TABLE | 3 | -1 | id | - |
| maquinariofinalizacaoaplicacaoinsumo | BASE TABLE | 9 | -1 | id | - |
| modalidadeaplicacaoagriq | BASE TABLE | 5 | -1 | id | - |
| modalidadeaplicacaoagriqproduto | BASE TABLE | 3 | -1 | id | - |
| modelomaquinaagricola | BASE TABLE | 3 | -1 | id | - |
| movimentacaocontratosaidaproduto | BASE TABLE | 16 | -1 | id | - |
| movimentacaoproducaoalgodao | BASE TABLE | 5 | -1 | id | - |
| ocorrenciadiariobordo | BASE TABLE | 6 | -1 | id | - |
| operacaodiariobordo | BASE TABLE | 4 | -1 | codoperacaodiariobordo | - |
| origemfardoalgodaobeneficiado | BASE TABLE | 3 | -1 | id | - |
| percaumidadeproduto | BASE TABLE | 4 | -1 | id | - |
| pesoalgodaobeneficiado | BASE TABLE | 6 | -1 | id | - |
| plantio | BASE TABLE | 13 | -1 | id | - |
| pluviometro | BASE TABLE | 5 | -1 | codpluviometro | - |
| pressaoaplicacaoinsumo | BASE TABLE | 3 | -1 | id | - |
| previsaolubrificacaomaquinario | BASE TABLE | 7 | -1 | id | - |
| producaoalgodao | BASE TABLE | 3 | -1 | codproduto | - |
| produtoagriq | BASE TABLE | 8 | -1 | id | - |
| produtopadraoalgodaobeneficiado | BASE TABLE | 3 | -1 | id | - |
| recebimentocompra | BASE TABLE | 17 | -1 | id | - |
| recebimentoproduto | BASE TABLE | 11 | -1 | id | - |
| receitaagriq | BASE TABLE | 22 | -1 | id | - |
| registrokmhoramaquinario | BASE TABLE | 12 | -1 | id | equipamentopatrimonioid -> agricultura.equipamentopatrimonio(id)<br>maquinaagricolaid -> agricultura.maquinaagricola(id) |
| requisicaoabastecimentoveiculoterceiro | BASE TABLE | 29 | -1 | id | - |
| requisicaodefensivo | BASE TABLE | 20 | -1 | id | - |
| responsavelsolicitacaotransferencia | BASE TABLE | 4 | -1 | solicitacaotransferenciaprodutoid | - |
| responsaveltecnico | BASE TABLE | 7 | -1 | id | - |
| resumocolheitaalgodao | BASE TABLE | 6 | -1 | id | - |
| retiradaaplicacaoinsumo | BASE TABLE | 12 | -1 | id | - |
| retiradadefensivo | BASE TABLE | 11 | -1 | requisicaodefensivoid | - |
| revisaomaquinario | BASE TABLE | 16 | -1 | codrevisaomaquinario | - |
| safra | BASE TABLE | 6 | -1 | id | - |
| saidaproduto | BASE TABLE | 45 | -1 | id | - |
| solicitacaotransferenciaproduto | BASE TABLE | 22 | -1 | id | - |
| takeup | BASE TABLE | 17 | -1 | id | - |
| talhao | BASE TABLE | 6 | -1 | id | - |
| talhaoaplicacaoinsumo | BASE TABLE | 5 | -1 | id | - |
| talhaoapontamentoservico | BASE TABLE | 3 | -1 | id | - |
| talhaorequisicaodefensivo | BASE TABLE | 5 | -1 | id | - |
| tipobicoaplicacaoinsumo | BASE TABLE | 3 | -1 | id | - |
| tipofardo | BASE TABLE | 4 | -1 | id | - |
| tipoocorrencia | BASE TABLE | 4 | -1 | codtipoocorrencia | - |
| tiposervicoabastecimento | BASE TABLE | 3 | 6 | codtiposervicoabastecimento | - |
| tokenagriq | BASE TABLE | 5 | -1 | id | - |
| toleranciaclassificacaoproduto | BASE TABLE | 6 | -1 | codproduto | - |
| transferenciamaquinario | BASE TABLE | 19 | -1 | id | - |
| transferenciaproduto | BASE TABLE | 21 | -1 | id | - |
| trocaequipamentopatrimonio | BASE TABLE | 11 | -1 | id | - |
| turnotrabalho | BASE TABLE | 2 | -1 | id | - |
| variedade | BASE TABLE | 2 | -1 | id | - |
| vendaalgodaobeneficiado | BASE TABLE | 23 | -1 | id | - |
| vistocrea | BASE TABLE | 6 | -1 | id | - |

### Schema `replicacao`
Schema funcional especializado / apoio

| objeto | tipo | colunas | linhas est. | PK | FKs de sa?da |
|---|---|---:|---:|---|---|
| acessoempresa | BASE TABLE | 4 | 172 | codusuario, codempresa, codfilial | - |
| admfinanceira | BASE TABLE | 2 | 4 | codadmfinanceira | - |
| agenteconfiguracaofrenteloja | BASE TABLE | 2 | 1 | id | - |
| bicobombacombustivel | BASE TABLE | 2 | -1 | codbicobombacombustivel | - |
| campo | BASE TABLE | 3 | 16897 | codtabela, codcampo | - |
| campoextra | BASE TABLE | 2 | -1 | id | - |
| cartaoabastecimento | BASE TABLE | 2 | -1 | codcartaoabastecimento | - |
| categoriaproduto | BASE TABLE | 2 | 580 | codcategoriaproduto | - |
| certificadodigital | BASE TABLE | 2 | 6 | id | - |
| chequerecebido | BASE TABLE | 3 | -1 | codempresa, codchequerecebido | - |
| cliente | BASE TABLE | 2 | 74 | codcliente | - |
| condicaopagamento | BASE TABLE | 2 | 71 | codcondicaopagamento | - |
| condicaopagamentopromocao | BASE TABLE | 4 | 85 | codempresa, codpromocao, codcondicaopagamento | - |
| configuracaoenvioemail | BASE TABLE | 2 | 9 | codconfiguracaoenvioemail | - |
| contador | BASE TABLE | 2 | 1 | codcontador | - |
| contafinanceira | BASE TABLE | 3 | 18 | codempresa, codcontafinanceira | - |
| contagemestoque | BASE TABLE | 2 | -1 | codcontagemestoque | - |
| contagemestoquelancamento | BASE TABLE | 4 | 2304 | codcontagemestoque, codproduto, numerocontagem | - |
| contagemestoquelancamentograde | BASE TABLE | 9 | -1 | codcontagemestoque, codproduto, numerocontagem, codgradeproduto, codtabelagradeprodutolinha, codtabelagradeprodutocoluna, itemtabelagradeprodutolinha, itemtabelagradeprodutocoluna | - |
| contagemestoquelancamentolote | BASE TABLE | 5 | -1 | codcontagemestoque, codproduto, numerocontagem, numerolote | - |
| contagemestoquelancamentoserie | BASE TABLE | 5 | -1 | codcontagemestoque, codproduto, numerocontagem, numeroserie | - |
| contagemestoqueproduto | BASE TABLE | 3 | 2484 | codcontagemestoque, codproduto | - |
| contareceber | BASE TABLE | 3 | 5974 | codempresa, codcontareceber | - |
| conversaounidademedida | BASE TABLE | 3 | 14 | codproduto, codunidademedida | - |
| custoproduto | BASE TABLE | 4 | 24019 | codempresa, codfilial, codproduto | - |
| dependentecliente | BASE TABLE | 3 | 3 | coddependentecliente, codcliente | - |
| escritafiscalagencianacionalproduto | BASE TABLE | 2 | -1 | codigoanp | - |
| escritafiscalaliquotaibpt | BASE TABLE | 3 | 85040 | uf, ncm | - |
| escritafiscalbeneficiofiscalporcsticms | BASE TABLE | 2 | 12 | codbeneficiofiscalporcsticms | - |
| escritafiscalclassificacaocreditopresumidoibscbs | BASE TABLE | 2 | -1 | id | - |
| escritafiscalclassificacaotributariaibscbs | BASE TABLE | 2 | 149 | id | - |
| escritafiscalcodigosituacaotributariaibscbs | BASE TABLE | 2 | -1 | id | - |
| escritafiscalcodigosituacaotributariaicms | BASE TABLE | 2 | 48 | id | - |
| escritafiscalnomenclaturacomummercosul | BASE TABLE | 2 | 18196 | ncm | - |
| escritafiscalpercentualmva | BASE TABLE | 2 | -1 | codpercentualmva | - |
| escritafiscalpercentualpartilha | BASE TABLE | 2 | 81 | id | - |
| escritafiscalregraicmssaidaproduto | BASE TABLE | 2 | 94 | id | - |
| escritafiscaltributacaoproduto | BASE TABLE | 2 | 30 | id | - |
| escritafiscaltributacaoprodutovendaibscbs | BASE TABLE | 2 | -1 | id | - |
| escritafiscaltributacaoprodutovendaipi | BASE TABLE | 2 | 29 | id | - |
| escritafiscaltributacaoprodutovendaissqn | BASE TABLE | 2 | 2 | tributacaoprodutoid | - |
| escritafiscaltributacaoprodutovendapiscofins | BASE TABLE | 2 | 28 | id | - |
| escritafiscalwebservice | BASE TABLE | 6 | 896 | sefaz, documento, servico, ambiente, versao | - |
| estado | BASE TABLE | 2 | -1 | siglaestado | - |
| estoquecodigobarraproduto | BASE TABLE | 2 | -1 | codigobarra | - |
| estruturaproduto | BASE TABLE | 3 | 4 | codproduto, codprodutocomponente | - |
| feriado | BASE TABLE | 2 | -1 | data | - |
| filial | BASE TABLE | 3 | 10 | codempresa, codfilial | - |
| financeirofilialintegradoracarteiradigital | BASE TABLE | 2 | -1 | codfilialintegradoracarteiradigital | - |
| financeirointegradoracarteiradigital | BASE TABLE | 2 | -1 | codintegradoracarteiradigital | - |
| financeirosmartpos | BASE TABLE | 2 | -1 | codsmartpos | - |
| forcavendaagrupamentoclientetributacao | BASE TABLE | 2 | -1 | id | - |
| forcavendacampoextra | BASE TABLE | 4 | -1 | - | - |
| forcavendacomandoimpressora | BASE TABLE | 3 | -1 | codimpressora, codcomandoimpressora | - |
| forcavendacondicaopagamentovendedor | BASE TABLE | 2 | -1 | codcondicaopagamentovendedor | - |
| forcavendaconfiguracao | BASE TABLE | 2 | 1 | codconfiguracao | - |
| forcavendaformulasicms | BASE TABLE | 2 | -1 | id | - |
| forcavendaformulasipi | BASE TABLE | 2 | -1 | id | - |
| forcavendagrupoprodutovendedor | BASE TABLE | 2 | -1 | codgrupoprodutovendedor | - |
| forcavendaimpressora | BASE TABLE | 2 | -1 | codimpressora | - |
| forcavendalayoutimpressao | BASE TABLE | 2 | -1 | id | - |
| forcavendalogoaplicativo | BASE TABLE | 2 | -1 | codlogoaplicativo | - |
| forcavendamarcavendedor | BASE TABLE | 2 | -1 | codmarcavendedor | - |
| forcavendamotivonaovenda | BASE TABLE | 2 | -1 | id | - |
| forcavendaordenacaopesquisa | BASE TABLE | 2 | -1 | codordenacaopesquisa | - |
| forcavendaregraanalisepedido | BASE TABLE | 2 | 3 | id | - |
| forcavendarota | BASE TABLE | 2 | -1 | id | - |
| forcavendarotavendedor | BASE TABLE | 2 | -1 | codrotavendedor | - |
| forcavendasequenciabuscaproduto | BASE TABLE | 2 | -1 | id | - |
| forcavendatipopedidovenda | BASE TABLE | 3 | 2 | codempresa, codtipopedidovenda | - |
| forcavendatributacaoproduto | BASE TABLE | 2 | -1 | id | - |
| formapagamento | BASE TABLE | 2 | -1 | codformapagamento | - |
| formapagamentoconceitocliente | BASE TABLE | 3 | 2 | codconceitocliente, codformapagamento | - |
| formapagamentocriteriodesconto | BASE TABLE | 3 | -1 | codformapagamento, nroitem | - |
| formapagamentoporcontafinanceira | BASE TABLE | 5 | 14 | codempresa, codfilial, codformapagamento, codcontafinanceira | - |
| fornecedor | BASE TABLE | 2 | 1 | codfornecedor | - |
| frentelojaacesso | BASE TABLE | 2 | 35 | id | - |
| frentelojaatualizacaopreco | BASE TABLE | 2 | -1 | codatualizacaopreco | - |
| geralanexotabela | BASE TABLE | 2 | 5457 | codanexotabela | - |
| geralparametroapi | BASE TABLE | 2 | -1 | codparametroapi | - |
| gradeproduto | BASE TABLE | 2 | 1 | codgradeproduto | - |
| grupoproduto | BASE TABLE | 2 | 454 | codgrupoproduto | - |
| itempromocao | BASE TABLE | 4 | 1386 | codempresa, codpromocao, itempromocao | - |
| itemtabelapreco | BASE TABLE | 4 | 76 | codtabelapreco, codproduto, itemtabelapreco | - |
| localarmazenagem | BASE TABLE | 2 | 9 | codlocalarmazenagem | - |
| localarmazenagemfilial | BASE TABLE | 4 | 13 | codempresa, codfilial, codlocalarmazenagem | - |
| marca | BASE TABLE | 2 | 1 | codmarca | - |
| mensagem | BASE TABLE | 2 | 5 | codmensagem | - |
| motivobaixa | BASE TABLE | 2 | 4 | codmotivobaixa | - |
| motivocancelamento | BASE TABLE | 2 | 16 | codmotivocancelamento | - |
| motivosangria | BASE TABLE | 2 | 4 | codmotivosangria | - |
| motivosuprimento | BASE TABLE | 2 | 2 | codmotivosuprimento | - |
| municipio | BASE TABLE | 2 | 5526 | codmunicipio | - |
| orcamentobalcao | BASE TABLE | 3 | -1 | codempresa, codorcamento | - |
| parametro | BASE TABLE | 2 | -1 | codparametro | - |
| pasta | BASE TABLE | 3 | 306 | codtabela, codpasta | - |
| pecuariaanimal | BASE TABLE | 2 | -1 | codanimal | - |
| pecuariaestadoanimal | BASE TABLE | 2 | 10 | codestadoanimal | - |
| pecuariafaseanimal | BASE TABLE | 2 | 6 | codfaseanimal | - |
| pecuariafaseiatf | BASE TABLE | 2 | -1 | codfaseiatf | - |
| pecuariafazenda | BASE TABLE | 2 | -1 | codfazenda | - |
| pecuariagenero | BASE TABLE | 2 | 3 | codgenero | - |
| pecuariahormonio | BASE TABLE | 2 | -1 | codhormonio | - |
| pecuariaimplanteiatf | BASE TABLE | 2 | -1 | codimplanteiatf | - |
| pecuarialoteanimal | BASE TABLE | 2 | -1 | codloteanimal | - |
| pecuarianumerobrinco | BASE TABLE | 2 | -1 | codnumerobrinco | - |
| pecuariaracaanimal | BASE TABLE | 2 | 4 | codracaanimal | - |
| pecuariatipobrinco | BASE TABLE | 2 | -1 | codtipobrinco | - |
| pecuariatipoevento | BASE TABLE | 2 | 20 | codtipoevento | - |
| pecuariavacina | BASE TABLE | 2 | -1 | codvacina | - |
| pecuariaveterinario | BASE TABLE | 2 | -1 | codveterinario | - |
| pedidovenda | BASE TABLE | 3 | -1 | codempresa, codpedidovenda | - |
| pesquisapadrao | BASE TABLE | 3 | 500 | codtabela, codpesquisapadrao | - |
| produto | BASE TABLE | 2 | 12296 | codproduto | - |
| promocao | BASE TABLE | 3 | -1 | codempresa, codpromocao | - |
| redetef | BASE TABLE | 2 | 609 | codredetef | - |
| saldoestoque | BASE TABLE | 3 | 103031 | codproduto, codlocalarmazenagem | - |
| saldoestoquegrade | BASE TABLE | 8 | 53 | codproduto, codlocalarmazenagem, codgradeproduto, codtabelagradeprodutolinha, codtabelagradeprodutocoluna, itemtabelagradeprodutolinha, itemtabelagradeprodutocoluna | - |
| saldoestoquelote | BASE TABLE | 4 | 4 | codproduto, codlocalarmazenagem, numerolote | - |
| saldoestoqueserie | BASE TABLE | 4 | 794 | codproduto, codlocalarmazenagem, numeroserie | - |
| tabela | BASE TABLE | 2 | 1221 | codtabela | - |
| tabelagradeproduto | BASE TABLE | 2 | 2 | codtabelagradeproduto | - |
| tabelagradeprodutoitem | BASE TABLE | 3 | 37 | codtabelagradeproduto, item | - |
| tabelapreco | BASE TABLE | 2 | 4 | codtabelapreco | - |
| tamanhopadraograde | BASE TABLE | 2 | -1 | codtamanhopadraograde | - |
| tes | BASE TABLE | 2 | 48 | codtes | - |
| tesinteligente | BASE TABLE | 2 | 42 | codtesinteligente | - |
| tipogrupoproduto | BASE TABLE | 2 | 4 | codtipogrupoproduto | - |
| tipooperacaosaida | BASE TABLE | 3 | 86 | codempresa, codtipooperacaosaida | - |
| unidademedida | BASE TABLE | 2 | -1 | codunidademedida | - |
| usuario | BASE TABLE | 2 | 111 | codusuario | - |
| usuariogrupo | BASE TABLE | 3 | 403 | codusuario, codgrupousuario | - |
| vale | BASE TABLE | 3 | 4091 | codempresa, codvale | - |
| valorparametro | BASE TABLE | 3 | 363 | codparametro, item | - |
| vendabeneficiopromocao | BASE TABLE | 2 | -1 | id | - |
| vendacondicaopromocao | BASE TABLE | 2 | -1 | id | - |
| vendaconfiguracaogeralcanalvenda | BASE TABLE | 2 | -1 | codconfiguracaogeralcanalvenda | - |
| vendafilialcanalvenda | BASE TABLE | 2 | -1 | codfilialcanalvenda | - |
| vendafilialpromocao | BASE TABLE | 2 | -1 | id | - |
| vendaitembeneficiopromocao | BASE TABLE | 2 | -1 | id | - |
| vendaitemcondicaopromocao | BASE TABLE | 2 | -1 | id | - |
| vendaprodutocanalvenda | BASE TABLE | 2 | -1 | codprodutocanalvenda | - |
| vendapromocao | BASE TABLE | 2 | -1 | id | - |
| vendarelacaopromocaofilial | BASE TABLE | 3 | -1 | filialpromocaoid, promocaoid | - |
| vendavinculocategoriaprodutocanalvenda | BASE TABLE | 2 | -1 | codvinculocategoriaprodutocanalvenda | - |
| vendavinculogrupoprodutocanalvenda | BASE TABLE | 2 | -1 | codvinculogrupoprodutocanalvenda | - |
| vendedor | BASE TABLE | 2 | 17 | codvendedor | - |
| vendedorfilial | BASE TABLE | 2 | -1 | id | - |

### Schema `compra`
Schema funcional especializado / apoio

| objeto | tipo | colunas | linhas est. | PK | FKs de sa?da |
|---|---|---:|---:|---|---|
| acessoregraanalisecotacaocompra | BASE TABLE | 3 | -1 | codregraanalisecotacaocompra, codusuario | - |
| acessoregraanaliseprodutodevolucaocompra | BASE TABLE | 3 | -1 | codregraanaliseprodutodevolucaocompra, codusuario | codregraanaliseprodutodevolucaocompra -> compra.regraanaliseprodutodevolucaocompra(codregraanaliseprodutodevolucaocompra) |
| acessoregraanaliseprodutodevolucaocompragrade | BASE TABLE | 3 | -1 | codregraanaliseprodutodevolucaocompragrade, codusuario | codregraanaliseprodutodevolucaocompragrade -> compra.regraanaliseprodutodevolucaocompragrade(codregraanaliseprodutodevolucaocompragrade) |
| acessoregraanaliseprodutodevolucaocompralote | BASE TABLE | 3 | -1 | codregraanaliseprodutodevolucaocompralote, codusuario | codregraanaliseprodutodevolucaocompralote -> compra.regraanaliseprodutodevolucaocompralote(codregraanaliseprodutodevolucaocompralote) |
| acessoregraanaliseprodutodevolucaocompraserie | BASE TABLE | 3 | -1 | codregraanaliseprodutodevolucaocompraserie, codusuario | codregraanaliseprodutodevolucaocompraserie -> compra.regraanaliseprodutodevolucaocompraserie(codregraanaliseprodutodevolucaocompraserie) |
| autorizacaocotacaocompra | BASE TABLE | 5 | 1 | cotacaocompraid | - |
| autorizacaosolicitacaocompra | BASE TABLE | 5 | -1 | solicitacaocompraid | - |
| bonificacaocompra | BASE TABLE | 2 | -1 | compraid, bonificacaocompraid | compraid -> compra.compra(id) |
| cancelamentocompra | BASE TABLE | 6 | -1 | compraid | - |
| cancelamentocotacaocompra | BASE TABLE | 6 | -1 | cotacaocompraid | - |
| cancelamentodevolucaocompra | BASE TABLE | 7 | -1 | devolucaocompraid | - |
| cancelamentosolicitacaocompra | BASE TABLE | 6 | -1 | solicitacaocompraid | - |
| cbsitemdevolucaocompra | BASE TABLE | 28 | -1 | itemdevolucaocompraid | itemdevolucaocompraid -> compra.itemdevolucaocompra(id) |
| cofinsitemdevolucaocompra | BASE TABLE | 15 | -1 | itemdevolucaocompraid | - |
| compra | BASE TABLE | 28 | 667 | id | - |
| conferenciacega | BASE TABLE | 7 | -1 | id | - |
| conferenciacegachaveacesso | BASE TABLE | 20 | -1 | id | conferenciacegaid -> compra.conferenciacega(id)<br>codmotivocancelamentoconferenciacega -> compra.motivocancelamentoconferenciacega(codmotivocancelamentoconferenciacega) |
| conferenciacegaitem | BASE TABLE | 6 | -1 | id | conferenciacegaid -> compra.conferenciacega(id) |
| conferenciacegavinculochaveacessoitem | BASE TABLE | 5 | -1 | id | conferenciacegachaveacessoid -> compra.conferenciacegachaveacesso(id)<br>conferenciacegaitemid -> compra.conferenciacegaitem(id) |
| contapagardevolucaocompra | BASE TABLE | 6 | -1 | id | - |
| conversaocodigosituacaotributariapiscofins | BASE TABLE | 6 | -1 | - | - |
| cotacaocompra | BASE TABLE | 10 | 1 | id | codempresa, codempresa, codtipocotacaocompra, codtipocotacaocompra -> compra.tipocotacaocompra(codempresa, codtipocotacaocompra, codempresa, codtipocotacaocompra) |
| dadosdespesafiscal | BASE TABLE | 20 | -1 | compraid | - |
| dadosdespesafiscaltributacaoicms | BASE TABLE | 8 | 1 | id | - |
| dadosdocumentoarrecadacao | BASE TABLE | 9 | -1 | id | - |
| dadosentradamercadoria | BASE TABLE | 10 | 611 | compraid | - |
| dadosfretecompra | BASE TABLE | 45 | 143 | id | - |
| dadosnotafiscaleletronica | BASE TABLE | 13 | 614 | compraid | - |
| dadospedidocompra | BASE TABLE | 7 | -1 | compraid | - |
| dadostributacaocompra | BASE TABLE | 50 | 613 | compraid | - |
| dadostributacaoitemcompra | BASE TABLE | 6 | 1115 | itemcompraid | - |
| detalhamentoarmamento | BASE TABLE | 6 | -1 | id | - |
| detalhamentocombustivelcompra | BASE TABLE | 11 | -1 | itemcompraid | itemcompraid -> compra.itemcompra(id) |
| devolucaocompra | BASE TABLE | 24 | 1 | id | - |
| documentoreferenciado | BASE TABLE | 12 | -1 | id | - |
| documentoreferenciadodevolucaocompra | BASE TABLE | 3 | -1 | id | - |
| faturamentocompra | BASE TABLE | 7 | 664 | id | - |
| fechamentocotacaocompra | BASE TABLE | 4 | -1 | cotacaocompraid | - |
| finalizacaodevolucaocompra | BASE TABLE | 6 | -1 | devolucaocompraid | - |
| finalizacaopedidocompra | BASE TABLE | 6 | -1 | compraid | - |
| fornecedorcotacaocompra | BASE TABLE | 13 | -1 | id | - |
| fretedevolucaocompra | BASE TABLE | 8 | -1 | devolucaocompraid | - |
| grupotipooperacaocompra | BASE TABLE | 2 | 5 | codgrupotipooperacaocompra | - |
| historicosituacaocotacao | BASE TABLE | 7 | -1 | id | - |
| ibscbsmonofasicoitemdevolucaocompra | BASE TABLE | 27 | -1 | itemdevolucaocompraid | itemdevolucaocompraid -> compra.itemdevolucaocompra(id) |
| ibsitemdevolucaocompra | BASE TABLE | 43 | -1 | itemdevolucaocompraid | itemdevolucaocompraid -> compra.itemdevolucaocompra(id) |
| icmsinterestadualitemdevolucaocompra | BASE TABLE | 13 | -1 | itemdevolucaocompraid | - |
| icmsitemdevolucaocompra | BASE TABLE | 28 | -1 | itemdevolucaocompraid | - |
| impostoseletivoitemdevolucaocompra | BASE TABLE | 11 | -1 | itemdevolucaocompraid | itemdevolucaocompraid -> compra.itemdevolucaocompra(id) |
| ipiitemdevolucaocompra | BASE TABLE | 15 | -1 | itemdevolucaocompraid | - |
| issitemdevolucaocompra | BASE TABLE | 6 | -1 | itemdevolucaocompraid | - |
| itemcompra | BASE TABLE | 35 | 1100 | id | - |
| itemcompracbs | BASE TABLE | 28 | 122 | itemcompraid | itemcompraid -> compra.itemcompra(id) |
| itemcompracofins | BASE TABLE | 14 | 1115 | itemcompraid | - |
| itemcompraconhecimentofrete | BASE TABLE | 2 | -1 | compraid, itemcompraconhecimentofreteid | - |
| itemcompragrade | BASE TABLE | 8 | -1 | id | - |
| itemcompraibs | BASE TABLE | 43 | 122 | itemcompraid | itemcompraid -> compra.itemcompra(id) |
| itemcompraibscbsmonofasico | BASE TABLE | 27 | 122 | itemcompraid | itemcompraid -> compra.itemcompra(id) |
| itemcompraicms | BASE TABLE | 16 | 975 | itemcompraid | - |
| itemcompraicmsantecipado | BASE TABLE | 4 | -1 | itemcompraid | - |
| itemcompraicmsinterestadual | BASE TABLE | 13 | -1 | itemcompraid | - |
| itemcompraicmssubstituicao | BASE TABLE | 12 | -1 | itemcompraid | - |
| itemcompraimpostoseletivo | BASE TABLE | 11 | -1 | itemcompraid | itemcompraid -> compra.itemcompra(id) |
| itemcompraipi | BASE TABLE | 12 | 1115 | itemcompraid | - |
| itemcompraissqn | BASE TABLE | 18 | -1 | itemcompraid | - |
| itemcompralocalarmazenagem | BASE TABLE | 5 | 1115 | id | - |
| itemcompralote | BASE TABLE | 7 | -1 | id | - |
| itemcomprapis | BASE TABLE | 14 | 1115 | itemcompraid | - |
| itemcompraserie | BASE TABLE | 5 | -1 | id | - |
| itemcompravinculo | BASE TABLE | 3 | -1 | itemcompraid, itemcompravinculoid | - |
| itemcotacaocompra | BASE TABLE | 32 | -1 | id | - |
| itemdevolucaocompra | BASE TABLE | 21 | -1 | id | - |
| itemdevolucaocompragrade | BASE TABLE | 8 | -1 | id | - |
| itemdevolucaocompralote | BASE TABLE | 6 | -1 | id | - |
| itemdevolucaocompraserie | BASE TABLE | 4 | -1 | id | - |
| itemfaturamentocompra | BASE TABLE | 2 | 664 | faturamentocompraid, compraid | - |
| lacrefretedevolucaocompra | BASE TABLE | 3 | -1 | id | devolucaocompraid -> compra.devolucaocompra(id) |
| manifestacaododestinatario | BASE TABLE | 12 | -1 | id | - |
| motivocancelamentocompra | BASE TABLE | 2 | -1 | codmotivocancelamentocompra | - |
| motivocancelamentoconferenciacega | BASE TABLE | 2 | -1 | codmotivocancelamentoconferenciacega | - |
| motivocancelamentocotacaocompra | BASE TABLE | 2 | -1 | codmotivocancelamentocotacaocompra | - |
| motivocancelamentodevolucaocompra | BASE TABLE | 3 | 1 | codmotivocancelamentodevolucaocompra | - |
| motivocancelamentosolicitacaocompra | BASE TABLE | 2 | -1 | codmotivocancelamentosolicitacaocompra | - |
| motivofinalizacaopedidocompra | BASE TABLE | 2 | 1 | codmotivofinalizacaopedidocompra | - |
| motivorejeicaocotacaocompra | BASE TABLE | 2 | -1 | codmotivorejeicaocotacaocompra | - |
| motivorejeicaosolicitacaocompra | BASE TABLE | 2 | -1 | codmotivorejeicaosolicitacaocompra | - |
| origemcombustivelcompra | BASE TABLE | 5 | -1 | id | detalhamentocombustivelcompraid -> compra.detalhamentocombustivelcompra(itemcompraid) |
| parcelacompra | BASE TABLE | 7 | 69 | id | - |
| pisitemdevolucaocompra | BASE TABLE | 15 | -1 | itemdevolucaocompraid | - |
| produtocotacaocompra | BASE TABLE | 15 | -1 | id | - |
| regraanalisecotacaocompra | BASE TABLE | 10 | -1 | codregraanalisecotacaocompra | - |
| regraanaliseprodutodevolucaocompra | BASE TABLE | 10 | 1 | codregraanaliseprodutodevolucaocompra | - |
| regraanaliseprodutodevolucaocompragrade | BASE TABLE | 10 | -1 | codregraanaliseprodutodevolucaocompragrade | - |
| regraanaliseprodutodevolucaocompralote | BASE TABLE | 10 | -1 | codregraanaliseprodutodevolucaocompralote | - |
| regraanaliseprodutodevolucaocompraserie | BASE TABLE | 10 | -1 | codregraanaliseprodutodevolucaocompraserie | - |
| rejeicaocotacaocompra | BASE TABLE | 6 | -1 | cotacaocompraid | - |
| rejeicaosolicitacaocompra | BASE TABLE | 6 | -1 | solicitacaocompraid | - |
| retencaoicmsfretedevolucaocompra | BASE TABLE | 6 | -1 | devolucaocompraid | devolucaocompraid -> compra.devolucaocompra(id) |
| solicitacaocompra | BASE TABLE | 20 | -1 | id | - |
| templateplanilhacotacao | BASE TABLE | 5 | -1 | id | - |
| tipocotacaocompra | BASE TABLE | 21 | 1 | codempresa, codtipocotacaocompra | - |
| tipooperacaocompra | BASE TABLE | 29 | 83 | codempresa, codtipooperacaocompra | - |
| tipooperacaocompraregracfop | BASE TABLE | 7 | 51 | id | - |
| tipooperacaodevolucaocompra | BASE TABLE | 13 | 8 | codtipooperacaodevolucaocompra | - |
| tiposolicitacaocompra | BASE TABLE | 9 | -1 | codtiposolicitacaocompra | - |
| transportadorafretedevolucaocompra | BASE TABLE | 12 | -1 | devolucaocompraid | devolucaocompraid -> compra.devolucaocompra(id) |
| veiculofretedevolucaocompra | BASE TABLE | 6 | -1 | id | - |
| vinculodevolucaocompra | BASE TABLE | 3 | -1 | id | - |
| vinculosaidaprodutocompra | BASE TABLE | 5 | -1 | codempresa, codsaidaproduto, compraid, itemsaidaproduto, itemcompraid | - |
| volumefretedevolucaocompra | BASE TABLE | 7 | -1 | devolucaocompraid | devolucaocompraid -> compra.devolucaocompra(id) |

### Schema `customizado`
Extens?es, views e apoio customizado do sistema.

| objeto | tipo | colunas | linhas est. | PK | FKs de sa?da |
|---|---|---:|---:|---|---|
| agenda | BASE TABLE | 51 | -1 | id | consultorioid -> customizado.consultorio(id)<br>filaencaixeid -> customizado.filaencaixe(id) |
| alteracaoprecoproduto | BASE TABLE | 14 | 101711 | id | - |
| atestadosimpressos | BASE TABLE | 13 | -1 | id, codempresa | - |
| cadastrocid | BASE TABLE | 2 | -1 | categoria | - |
| cancelamentomultaatraso | BASE TABLE | 9 | -1 | codempresa, id | - |
| codigobarras | BASE TABLE | 2 | -1 | - | - |
| configuracaocotacao | BASE TABLE | 4 | -1 | codconfiguracaocotacao | - |
| configuracaohorario | BASE TABLE | 8 | 7 | id | - |
| configuracaopermissaofichapaciente | BASE TABLE | 6 | 1 | codusuario | - |
| consultorio | BASE TABLE | 2 | -1 | id | - |
| contarecebervendedor | BASE TABLE | 4 | -1 | - | - |
| controleveiculo | BASE TABLE | 15 | 11 | codcontroleveiculo | - |
| conveniopaciente | BASE TABLE | 3 | -1 | codcliente, codcondicaopagamento | - |
| cotacaovenda | BASE TABLE | 22 | -1 | codcotacaovenda | - |
| emprestimoproduto | BASE TABLE | 26 | -1 | codempresa, codordemservico, item | - |
| enderecoentrega | BASE TABLE | 12 | 74 | id | - |
| entrega | BASE TABLE | 29 | -1 | id | - |
| entregaveiculo | BASE TABLE | 17 | 2 | id | - |
| etiquetaproduto | BASE TABLE | 22 | -1 | id | - |
| eventosos | BASE TABLE | 3 | -1 | id | - |
| eventosterminal | BASE TABLE | 3 | -1 | id | - |
| evolucaopaciente | BASE TABLE | 11 | -1 | id, codempresa | - |
| faixacepestado | BASE TABLE | 4 | -1 | id | - |
| faturamentoospecasservicos | BASE TABLE | 3 | 377 | - | - |
| fichapaciente | BASE TABLE | 6 | -1 | id, codempresa | - |
| filaencaixe | BASE TABLE | 17 | -1 | id | - |
| funcaotrabalho | BASE TABLE | 3 | 1529 | codfuncao | - |
| grupocondicaopagamento | BASE TABLE | 2 | -1 | id | - |
| historicoagenda | BASE TABLE | 22 | -1 | id | - |
| historicoalteracaoproduto | BASE TABLE | 8 | 189 | id | - |
| historicocadastrocliente | BASE TABLE | 88 | -1 | id | - |
| historicocontatocliente | BASE TABLE | 9 | -1 | id | agendaid -> customizado.agenda(id) |
| historicocotacaovenda | BASE TABLE | 12 | -1 | codhistoricocotacaovenda | - |
| historicoeventosos | BASE TABLE | 10 | -1 | id | - |
| historicoeventosterminal | BASE TABLE | 10 | -1 | id | - |
| historicoligacoes | BASE TABLE | 18 | 2 | id | - |
| historicoligacoesos | BASE TABLE | 17 | -1 | id | - |
| historicoligacoesterminal | BASE TABLE | 17 | -1 | id | - |
| horariobloqueado | BASE TABLE | 8 | -1 | id | agendaid -> customizado.agenda(id)<br>consultorioid -> customizado.consultorio(id) |
| itemcotacaovenda | BASE TABLE | 16 | -1 | codempresa, codcotacaovenda, itemcotacaovenda | - |
| itementrega | BASE TABLE | 15 | -1 | id | - |
| itementregacancelada | BASE TABLE | 10 | -1 | id | - |
| itementregaretornada | BASE TABLE | 10 | -1 | - | - |
| itementregue | BASE TABLE | 10 | -1 | id | - |
| itemhistoricocotacaovenda | BASE TABLE | 4 | -1 | codhistoricocotacaovenda, itemcotacaovenda | - |
| itemparaentrega | BASE TABLE | 8 | -1 | id | - |
| itemprocedimentoagenda | BASE TABLE | 17 | -1 | agendaid, item, codproduto | agendaid -> customizado.agenda(id) |
| itemreceituario | BASE TABLE | 9 | -1 | id, codempresa | - |
| lembreteagenda | BASE TABLE | 7 | -1 | codempresa, codprofissional, data | - |
| medicamento | BASE TABLE | 5 | -1 | id | - |
| metavenda | BASE TABLE | 28 | -1 | id, codempresa, codfilial | - |
| modelo | BASE TABLE | 3 | 318 | codmodelo | - |
| operacaocotacao | BASE TABLE | 11 | -1 | codoperacaocotacao | - |
| oshorastrabalhadas | BASE TABLE | 11 | -1 | id | - |
| parametrousuario | BASE TABLE | 3 | -1 | codusuario, parametro | - |
| perfil | BASE TABLE | 2 | -1 | id | - |
| perfilgrupocondicaopagamento | BASE TABLE | 2 | -1 | perfilid, codgrupocondicaopagamento | - |
| perfilgrupoprocedimento | BASE TABLE | 2 | -1 | perfilid, codgrupoprocedimento | - |
| posvenda | BASE TABLE | 17 | -1 | id | - |
| posvendaitem | BASE TABLE | 7 | -1 | id | - |
| posvendaproduto | BASE TABLE | 5 | -1 | id | - |
| procedimento | BASE TABLE | 8 | -1 | codproduto | - |
| procedimentoprofissional | BASE TABLE | 2 | -1 | codvendedor, codproduto | - |
| qphda | BASE TABLE | 5 | -1 | codempresa, id | - |
| receituario | BASE TABLE | 7 | -1 | codempresa, id | - |
| receituariopaciente | BASE TABLE | 11 | -1 | id, codempresa | - |
| relatoriocomissaorecebimento | BASE TABLE | 25 | -1 | - | - |
| relatoriogerencial | BASE TABLE | 21 | -1 | - | - |
| relatoriogerencialcabecalho | BASE TABLE | 8 | -1 | - | - |
| setorcotacao | BASE TABLE | 8 | -1 | codsetorcotacao | - |
| tipoexame | BASE TABLE | 2 | 13 | codtipoexame | - |
| validacaocobrebem | BASE TABLE | 12 | -1 | - | - |
| validacaolayoutcobrebem | BASE TABLE | 5 | -1 | - | - |
| vendascontareceber | BASE TABLE | 2 | -1 | - | - |
| vendasistemaanterior | BASE TABLE | 37 | -1 | - | - |
| viaadministracaomedicamento | BASE TABLE | 2 | -1 | medicamentoid, via | medicamentoid -> customizado.medicamento(id) |
| vinculoagendamento | BASE TABLE | 3 | -1 | agendaid, proximaagendaid, codempresa | agendaid -> customizado.agenda(id)<br>proximaagendaid -> customizado.agenda(id) |

### Schema `financeiro`
Apoio financeiro, remessas, cobran?a, renegocia??o e integra??es.

| objeto | tipo | colunas | linhas est. | PK | FKs de sa?da |
|---|---|---:|---:|---|---|
| acaoremessabancariapagar | BASE TABLE | 7 | 4 | codacaoremessabancariapagar | - |
| acaoremessapagarpermitidaporsituacaotitulo | BASE TABLE | 7 | 24 | codacaoremessabancariapagar, codsituacaotitulobancario | codacaoremessabancariapagar -> financeiro.acaoremessabancariapagar(codacaoremessabancariapagar)<br>codsituacaotitulobancario -> financeiro.situacaotitulobancario(codsituacaotitulobancario) |
| acaoretornobancariopagar | BASE TABLE | 8 | 5 | codacaoretornobancariopagar | codsituacaotitulobancario -> financeiro.situacaotitulobancario(codsituacaotitulobancario) |
| acessoregraanalisefaturamentocontapagar | BASE TABLE | 3 | 2 | codusuario, codregraanalisefaturamentocontapagar | - |
| acessoregraanalisefaturamentocontareceber | BASE TABLE | 3 | -1 | codusuario, codregraanalisefaturamentocontareceber | - |
| acessoregraanaliseparcelarenegociacaocontareceber | BASE TABLE | 3 | 2 | codusuario, codregraanaliseparcelarenegociacaocontareceber | - |
| acessoregraanaliserenegociacaocontapagar | BASE TABLE | 3 | 1 | codusuario, codregraanaliserenegociacaocontapagar | - |
| acessoregraanalisetitulofaturamentocontapagar | BASE TABLE | 3 | 3 | codusuario, codregraanalisetitulofaturamentocontapagar | - |
| acessoregraanalisetitulofaturamentocontareceber | BASE TABLE | 3 | 2 | codusuario, codregraanalisetitulofaturamentocontareceber | - |
| acessoregraanalisetitulorenegociacaocontapagar | BASE TABLE | 3 | -1 | codusuario, codregraanalisetitulorenegociacaocontapagar | - |
| borderopagamento | BASE TABLE | 15 | -1 | codempresa, codborderopagamento | codacaoremessabancariapagar -> financeiro.acaoremessabancariapagar(codacaoremessabancariapagar)<br>codcontratobancariopagamento -> financeiro.contratobancariopagamento(codcontratobancariopagamento) |
| cancelamentoborderopagamento | BASE TABLE | 8 | -1 | codempresa, codborderopagamento | codempresa, codempresa, codborderopagamento, codborderopagamento -> financeiro.borderopagamento(codborderopagamento, codempresa, codempresa, codborderopagamento)<br>codmotivocancelamentoborderopagamento -> financeiro.motivocancelamentoborderopagamento(codmotivocancelamento) |
| cancelamentofaturamentocontapagar | BASE TABLE | 7 | -1 | codempresa, codfaturamento | codempresa, codempresa, codfaturamento, codfaturamento -> financeiro.faturamentocontapagar(codempresa, codfaturamento, codempresa, codfaturamento)<br>codmotivocancelamentofaturamento -> financeiro.motivocancelamentofaturamentocontapagar(codmotivocancelamento) |
| cancelamentofaturamentocontareceber | BASE TABLE | 7 | -1 | codempresa, codfaturamento | codempresa, codempresa, codfaturamento, codfaturamento -> financeiro.faturamentocontareceber(codfaturamento, codempresa, codfaturamento, codempresa)<br>codmotivocancelamentofaturamento -> financeiro.motivocancelamentofaturamentocontareceber(codmotivocancelamento) |
| cancelamentorenegociacaocontapagar | BASE TABLE | 7 | -1 | codempresa, codrenegociacao | codmotivocancelamentorenegociacao -> financeiro.motivocancelamentorenegociacaocontapagar(codmotivocancelamento)<br>codempresa, codempresa, codrenegociacao, codrenegociacao -> financeiro.renegociacaocontapagar(codrenegociacao, codempresa, codempresa, codrenegociacao) |
| cancelamentorenegociacaocontareceber | BASE TABLE | 7 | -1 | codempresa, codrenegociacao | codmotivocancelamentorenegociacao -> financeiro.motivocancelamentorenegociacaocontareceber(codmotivocancelamento)<br>codempresa, codempresa, codrenegociacao, codrenegociacao -> financeiro.renegociacaocontareceber(codempresa, codrenegociacao, codempresa, codrenegociacao) |
| cartaoproprio | BASE TABLE | 16 | -1 | codempresa, codcartaoproprio | - |
| cartaopropriocontrato | BASE TABLE | 3 | -1 | codempresa, codcontratocartaoproprio, codcartaoproprio | - |
| configuracaocartaoproprio | BASE TABLE | 6 | -1 | codconfiguracaocartaoproprio | - |
| connecttefcaptorcarteiradigital | BASE TABLE | 14 | -1 | codintegradoracarteiradigital | - |
| contapagarocorrenciabancaria | BASE TABLE | 17 | -1 | codocorrenciabancaria | codacaoremessabancariapagar -> financeiro.acaoremessabancariapagar(codacaoremessabancariapagar)<br>codacaoretornobancariopagar -> financeiro.acaoretornobancariopagar(codacaoretornobancariopagar)<br>codempresa, codempresa, codborderopagamento, codborderopagamento -> financeiro.borderopagamento(codborderopagamento, codempresa, codborderopagamento, codempresa)<br>codcontratobancariopagamento -> financeiro.contratobancariopagamento(codcontratobancariopagamento)<br>codsituacaotitulobanco -> financeiro.situacaotitulobancario(codsituacaotitulobancario) |
| contareceberocorrenciabancaria | BASE TABLE | 14 | -1 | codempresa, codocorrenciabancaria | codempresa, codempresa, codcontratobancariocobranca, codcontratobancariocobranca -> financeiro.contratobancariocobranca(codempresa, codcontratobancariocobranca, codempresa, codcontratobancariocobranca) |
| contratobancariocobranca | BASE TABLE | 35 | -1 | codempresa, codcontratobancariocobranca | - |
| contratobancariopagamento | BASE TABLE | 20 | -1 | codcontratobancariopagamento | codacaoremessapagamentopadrao -> financeiro.acaoremessabancariapagar(codacaoremessabancariapagar) |
| contratobancariopagamentoacao | BASE TABLE | 7 | -1 | codcontratobancariopagamento, codacaoremessabancariapagar | codacaoremessabancariapagar -> financeiro.acaoremessabancariapagar(codacaoremessabancariapagar)<br>codcontratobancariopagamento -> financeiro.contratobancariopagamento(codcontratobancariopagamento) |
| contratocartaoproprio | BASE TABLE | 11 | -1 | codempresa, codcontratocartaoproprio | - |
| detalhelancamentoextrato | BASE TABLE | 11 | -1 | codempresa, codreconciliacaobancaria, item | - |
| detalhelancamentosistema | BASE TABLE | 10 | -1 | codempresa, codreconciliacaobancaria, item | - |
| faturamentocontapagar | BASE TABLE | 21 | -1 | codempresa, codfaturamento | - |
| faturamentocontapagargerada | BASE TABLE | 3 | -1 | codempresa, codfaturamento, codcontapagar | codempresa, codempresa, codfaturamento, codfaturamento -> financeiro.faturamentocontapagar(codfaturamento, codempresa, codempresa, codfaturamento) |
| faturamentocontapagarorigem | BASE TABLE | 3 | -1 | codempresa, codfaturamento, codcontapagar | codempresa, codempresa, codfaturamento, codfaturamento -> financeiro.faturamentocontapagar(codfaturamento, codempresa, codfaturamento, codempresa) |
| faturamentocontareceber | BASE TABLE | 21 | -1 | codempresa, codfaturamento | - |
| faturamentocontarecebergerada | BASE TABLE | 3 | -1 | codempresa, codfaturamento, codcontareceber | codempresa, codempresa, codfaturamento, codfaturamento -> financeiro.faturamentocontareceber(codfaturamento, codempresa, codfaturamento, codempresa) |
| faturamentocontareceberorigem | BASE TABLE | 3 | -1 | codempresa, codfaturamento, codcontareceber | codempresa, codempresa, codfaturamento, codfaturamento -> financeiro.faturamentocontareceber(codfaturamento, codempresa, codfaturamento, codempresa) |
| filialintegradoracarteiradigital | BASE TABLE | 10 | -1 | codfilialintegradoracarteiradigital | codintegradoracarteiradigital -> financeiro.integradoracarteiradigital(codintegradoracarteiradigital) |
| gruporoteirotelecobranca | BASE TABLE | 2 | 1 | codgruporoteirotelecobranca | - |
| historicooperacaocarteiradigital | BASE TABLE | 16 | -1 | codhistoricooperacaocarteiradigital | codmovimentocarteiradigital -> financeiro.movimentocarteiradigital(codmovimentocarteiradigital) |
| integradoracarteiradigital | BASE TABLE | 24 | -1 | codintegradoracarteiradigital | - |
| itemborderopagamento | BASE TABLE | 4 | -1 | codempresa, codborderopagamento, codcontapagar, item | codempresa, codempresa, codborderopagamento, codborderopagamento -> financeiro.borderopagamento(codborderopagamento, codempresa, codempresa, codborderopagamento) |
| itemreconciliado | BASE TABLE | 5 | -1 | codempresa, codreconciliacaobancaria, itemdetalhelancamentosistema, itemdetalhelancamentoextrato | - |
| motivobloqueiocartaoproprio | BASE TABLE | 3 | -1 | codmotivobloqueiocartaoproprio | - |
| motivocancelamentoborderopagamento | BASE TABLE | 2 | -1 | codmotivocancelamento | - |
| motivocancelamentofaturamentocontapagar | BASE TABLE | 2 | -1 | codmotivocancelamento | - |
| motivocancelamentofaturamentocontareceber | BASE TABLE | 2 | 1 | codmotivocancelamento | - |
| motivocancelamentorenegociacaocontapagar | BASE TABLE | 2 | 1 | codmotivocancelamento | - |
| motivocancelamentorenegociacaocontareceber | BASE TABLE | 2 | -1 | codmotivocancelamento | - |
| motivoreaberturareconciliacaobancaria | BASE TABLE | 2 | -1 | codmotivoreaberturareconciliacaobancaria | - |
| movimentocarteiradigital | BASE TABLE | 40 | -1 | codmovimentocarteiradigital | codintegradoracarteiradigital -> financeiro.integradoracarteiradigital(codintegradoracarteiradigital)<br>codsmartpos -> financeiro.smartpos(codsmartpos) |
| movimentopix | BASE TABLE | 19 | -1 | codempresa, codmovimentopix | - |
| ocorrenciaremessabancopagamento | BASE TABLE | 5 | 4 | numerobanco, codigo | codacaoremessabancariapagar -> financeiro.acaoremessabancariapagar(codacaoremessabancariapagar) |
| ocorrenciaretornobancopagamento | BASE TABLE | 5 | 109 | numerobanco, codigo | codacaoretornobancariopagar -> financeiro.acaoretornobancariopagar(codacaoretornobancariopagar) |
| reaberturareconciliacaobancaria | BASE TABLE | 11 | -1 | codempresa, codreconciliacaobancaria, codreaberturareconciliacaobancaria | - |
| reconciliacaobancaria | BASE TABLE | 13 | -1 | codempresa, codreconciliacaobancaria | - |
| regraanalisefaturamentocontapagar | BASE TABLE | 7 | 1 | codregraanalisefaturamentocontapagar | - |
| regraanalisefaturamentocontareceber | BASE TABLE | 7 | -1 | codregraanalisefaturamentocontareceber | - |
| regraanaliseparcelarenegociacaocontareceber | BASE TABLE | 7 | 1 | codregraanaliseparcelarenegociacaocontareceber | - |
| regraanaliserenegociacaocontapagar | BASE TABLE | 7 | 1 | codregraanaliserenegociacaocontapagar | - |
| regraanaliserenegociacaocontareceber | BASE TABLE | 7 | -1 | codregraanaliserenegociacaocontareceber | - |
| regraanalisetitulofaturamentocontapagar | BASE TABLE | 7 | 1 | codregraanalisetitulofaturamentocontapagar | - |
| regraanalisetitulofaturamentocontareceber | BASE TABLE | 7 | 1 | codregraanalisetitulofaturamentocontareceber | - |
| regraanalisetitulorenegociacaocontapagar | BASE TABLE | 7 | 1 | codregraanalisetitulorenegociacaocontapagar | - |
| regraanalisetitulorenegociacaocontareceber | BASE TABLE | 7 | -1 | codregraanalisetitulorenegociacaocontareceber | - |
| renegociacaocontapagar | BASE TABLE | 23 | -1 | codempresa, codrenegociacao | - |
| renegociacaocontapagargerada | BASE TABLE | 3 | -1 | codempresa, codrenegociacao, codcontapagar | codempresa, codempresa, codrenegociacao, codrenegociacao -> financeiro.renegociacaocontapagar(codrenegociacao, codempresa, codempresa, codrenegociacao) |
| renegociacaocontapagarorigem | BASE TABLE | 3 | -1 | codempresa, codrenegociacao, codcontapagar | codempresa, codempresa, codrenegociacao, codrenegociacao -> financeiro.renegociacaocontapagar(codrenegociacao, codempresa, codrenegociacao, codempresa) |
| renegociacaocontareceber | BASE TABLE | 22 | -1 | codempresa, codrenegociacao | - |
| renegociacaocontarecebergerada | BASE TABLE | 3 | -1 | codempresa, codrenegociacao, codcontareceber | codempresa, codempresa, codrenegociacao, codrenegociacao -> financeiro.renegociacaocontareceber(codrenegociacao, codempresa, codrenegociacao, codempresa) |
| renegociacaocontareceberorigem | BASE TABLE | 3 | -1 | codempresa, codrenegociacao, codcontareceber | codempresa, codempresa, codrenegociacao, codrenegociacao -> financeiro.renegociacaocontareceber(codrenegociacao, codempresa, codempresa, codrenegociacao) |
| retornoremessapagamento | BASE TABLE | 7 | -1 | codretorno | - |
| roteirotelecobranca | BASE TABLE | 6 | 3 | codroteirotelecobranca | - |
| situacaotitulobancario | BASE TABLE | 3 | 6 | codsituacaotitulobancario | - |
| smartpos | BASE TABLE | 15 | -1 | codsmartpos | codintegradoracarteiradigital -> financeiro.integradoracarteiradigital(codintegradoracarteiradigital) |
| taxaintegradoracarteiradigital | BASE TABLE | 14 | -1 | codtaxaintegradoracarteiradigital | codintegradoracarteiradigital -> financeiro.integradoracarteiradigital(codintegradoracarteiradigital) |
| tipocontratocartaoproprio | BASE TABLE | 8 | -1 | codempresa, codtipocontratocartaoproprio | - |
| tipodocumentopagamento | BASE TABLE | 3 | 9 | codtipodocumentopagamento | - |

### Schema `venda`
M?dulo comercial: vendas, itens, parcelas e pontes para fiscal.

| objeto | tipo | colunas | linhas est. | PK | FKs de sa?da |
|---|---|---:|---:|---|---|
| beneficiopromocao | BASE TABLE | 3 | -1 | id | - |
| canalvenda | BASE TABLE | 9 | -1 | codcanalvenda | - |
| categoriacanalvenda | BASE TABLE | 12 | -1 | codcategoriacanalvenda | codcanalvenda -> venda.canalvenda(codcanalvenda)<br>codcategoriacanalvendapai -> venda.categoriacanalvenda(codcategoriacanalvenda) |
| clientevenda | BASE TABLE | 17 | -1 | vendaid | - |
| condicaopromocao | BASE TABLE | 3 | -1 | id | - |
| configuracaogeralcanalvenda | BASE TABLE | 21 | -1 | codconfiguracaogeralcanalvenda | - |
| configuracaogeralempresacanalvenda | BASE TABLE | 8 | -1 | codconfiguracaogeralempresacanalvenda | - |
| controlecargacanalvenda | BASE TABLE | 10 | -1 | codcontrolecargacanalvenda | - |
| corcanalvenda | BASE TABLE | 9 | -1 | codcorcanalvenda | - |
| dadosfretevenda | BASE TABLE | 10 | -1 | vendaid | - |
| defensivoagricola | BASE TABLE | 11 | -1 | codempresa, coddefensivoagricola | vendaid -> venda.venda(id) |
| documentoreferenciadovenda | BASE TABLE | 12 | -1 | id | - |
| enderecoentregacanalvenda | BASE TABLE | 15 | -1 | codempresa, codpedidocanalvenda | codempresa, codempresa, codpedidocanalvenda, codpedidocanalvenda -> venda.pedidocanalvenda(codpedidocanalvenda, codempresa, codpedidocanalvenda, codempresa) |
| expedicaovenda | BASE TABLE | 9 | 18467 | codempresa, codprodutovendido | - |
| fechamentodiarioscanntech | BASE TABLE | 10 | -1 | id | - |
| fechamentopromocaodiarioscanntech | BASE TABLE | 15 | -1 | id | - |
| filialcanalvenda | BASE TABLE | 15 | -1 | codfilialcanalvenda | codcanalvenda -> venda.canalvenda(codcanalvenda) |
| filialpromocao | BASE TABLE | 6 | -1 | id | scanntechid -> venda.scanntech(id) |
| guiatransito | BASE TABLE | 13 | -1 | codempresa, codguiatransito | vendaid -> venda.venda(id) |
| imagemprodutocanalvenda | BASE TABLE | 8 | -1 | codimagemprodutocanalvenda | - |
| itembeneficiopromocao | BASE TABLE | 5 | -1 | id | - |
| itemcondicaopromocao | BASE TABLE | 5 | -1 | id | - |
| itemexpedicaovenda | BASE TABLE | 9 | 24661 | codempresa, codprodutovendido, item | - |
| itemvenda | BASE TABLE | 31 | 19161 | id | - |
| itemvendaarmamento | BASE TABLE | 6 | -1 | id | - |
| itemvendacombustivel | BASE TABLE | 8 | -1 | id | - |
| itemvendaencerranteabastecimento | BASE TABLE | 6 | -1 | itemvendacombustivelid | - |
| itemvendagrade | BASE TABLE | 13 | -1 | id | - |
| itemvendalote | BASE TABLE | 9 | -1 | id | - |
| itemvendapromocao | BASE TABLE | 4 | -1 | itemvendaid | - |
| itemvendaserie | BASE TABLE | 7 | 3 | id | - |
| lacrevolumefretevenda | BASE TABLE | 3 | -1 | id | - |
| localentregavenda | BASE TABLE | 13 | 867 | vendaid | - |
| modelodescricaoprodutocanalvenda | BASE TABLE | 7 | -1 | codmodelodescricaoprodutocanalvenda | - |
| motivoliberacaobloqueio | BASE TABLE | 2 | 8 | codmotivoliberacaobloqueio | - |
| movimentacaodescontoflex | BASE TABLE | 13 | -1 | id | - |
| notafiscalservicovenda | BASE TABLE | 3 | 4556 | vendaid, notafiscalservicoid | - |
| notafiscalvenda | BASE TABLE | 2 | 1166 | vendaid, notafiscalid | - |
| observacaonotafiscal | BASE TABLE | 6 | -1 | id | vendaid -> venda.venda(id) |
| observacaovenda | BASE TABLE | 4 | -1 | id | - |
| pagamentoabastecimento | BASE TABLE | 10 | -1 | codpagamentoabastecimento | - |
| pagamentocanalvenda | BASE TABLE | 14 | -1 | codempresa, codpedidocanalvenda | codempresa, codempresa, codpedidocanalvenda, codpedidocanalvenda -> venda.pedidocanalvenda(codempresa, codpedidocanalvenda, codpedidocanalvenda, codempresa) |
| parcelavenda | BASE TABLE | 9 | 5941 | id | - |
| parcelavendacartao | BASE TABLE | 4 | 2 | parcelavendaid | - |
| parcelavendapixqrcode | BASE TABLE | 7 | -1 | parcelavendaid | - |
| pedidocanalvenda | BASE TABLE | 25 | -1 | codempresa, codpedidocanalvenda | codcanalvenda -> venda.canalvenda(codcanalvenda)<br>vendaid -> venda.venda(id) |
| pedidojsoncanalvenda | BASE TABLE | 8 | -1 | codempresa, codpedidocanalvenda | codempresa, codempresa, codpedidocanalvenda, codpedidocanalvenda -> venda.pedidocanalvenda(codempresa, codpedidocanalvenda, codpedidocanalvenda, codempresa) |
| potenciacanalvenda | BASE TABLE | 9 | -1 | codpotenciacanalvenda | - |
| precovendaprodutocanalvenda | BASE TABLE | 14 | -1 | codempresa, codprecovendaprodutocanalvenda | codcanalvenda -> venda.canalvenda(codcanalvenda) |
| produtocanalvenda | BASE TABLE | 15 | -1 | codprodutocanalvenda | codcorcanalvenda -> venda.corcanalvenda(codcorcanalvenda)<br>codpotenciacanalvenda -> venda.potenciacanalvenda(codpotenciacanalvenda)<br>codsaborcanalvenda -> venda.saborcanalvenda(codsaborcanalvenda)<br>codtamanhocanalvenda -> venda.tamanhocanalvenda(codtamanhocanalvenda)<br>codvoltagemcanalvenda -> venda.voltagemcanalvenda(codvoltagemcanalvenda) |
| programapontos | BASE TABLE | 9 | -1 | codprogramapontos | - |
| programapontosfatorconversao | BASE TABLE | 7 | -1 | codprogramapontosfatorconversao | - |
| programapontosmovimentacao | BASE TABLE | 17 | -1 | id | - |
| programapontosregra | BASE TABLE | 15 | -1 | codprogramapontosregra | - |
| programapontosresgate | BASE TABLE | 10 | -1 | codprogramapontosresgate | - |
| promocao | BASE TABLE | 21 | -1 | id | - |
| rastreamentocanalvenda | BASE TABLE | 10 | -1 | codempresa, codpedidocanalvenda | codempresa, codempresa, codpedidocanalvenda, codpedidocanalvenda -> venda.pedidocanalvenda(codempresa, codpedidocanalvenda, codpedidocanalvenda, codempresa) |
| relacaopromocaofilial | BASE TABLE | 3 | -1 | filialpromocaoid, promocaoid | - |
| saborcanalvenda | BASE TABLE | 9 | -1 | codsaborcanalvenda | - |
| scanntech | BASE TABLE | 7 | -1 | id | - |
| tamanhocanalvenda | BASE TABLE | 9 | -1 | codtamanhocanalvenda | - |
| veiculofretevenda | BASE TABLE | 6 | -1 | id | - |
| venda | BASE TABLE | 27 | 4939 | id | - |
| vendacanceladascanntech | BASE TABLE | 5 | -1 | id | - |
| vendadadosnotafiscal | BASE TABLE | 2 | -1 | vendaid | - |
| vendascanntech | BASE TABLE | 8 | -1 | id | - |
| vinculocategoriaprodutocanalvenda | BASE TABLE | 9 | -1 | codvinculocategoriaprodutocanalvenda | codcanalvenda -> venda.canalvenda(codcanalvenda)<br>codcategoriacanalvenda -> venda.categoriacanalvenda(codcategoriacanalvenda) |
| vinculogrupoprodutocanalvenda | BASE TABLE | 9 | -1 | codvinculogrupoprodutocanalvenda | codcanalvenda -> venda.canalvenda(codcanalvenda)<br>codcategoriacanalvenda -> venda.categoriacanalvenda(codcategoriacanalvenda) |
| vinculounidademedidacanalvenda | BASE TABLE | 8 | -1 | codvinculounidademedidacanalvenda | - |
| voltagemcanalvenda | BASE TABLE | 9 | -1 | codvoltagemcanalvenda | - |
| volumefretevenda | BASE TABLE | 8 | 27 | id | - |
| webhookconnecttef | BASE TABLE | 14 | -1 | codwebhookconnecttef | - |
| webservicescanntech | BASE TABLE | 4 | -1 | id | - |

### Schema `pcp`
Planejamento e controle de produ??o.

| objeto | tipo | colunas | linhas est. | PK | FKs de sa?da |
|---|---|---:|---:|---|---|
| acessoregraanaliseproducao | BASE TABLE | 3 | -1 | codregraanaliseproducao | codregraanaliseproducao -> pcp.regraanaliseproducao(codregraanaliseproducao) |
| acessoregraanaliseprodutoproducao | BASE TABLE | 3 | -1 | codregraanaliseprodutoproducao | codregraanaliseprodutoproducao -> pcp.regraanaliseprodutoproducao(codregraanaliseprodutoproducao) |
| acessoregraanaliseprodutoproducaolote | BASE TABLE | 3 | -1 | codregraanaliseprodutoproducaolote | codregraanaliseprodutoproducaolote -> pcp.regraanaliseprodutoproducaolote(codregraanaliseprodutoproducaolote) |
| acessoriomaquinafaseproducaoproduto | BASE TABLE | 6 | -1 | id | - |
| acessoriomaquinaproducao | BASE TABLE | 4 | -1 | codacessoriomaquinaproducao | - |
| apontamentoestruturaproduto | BASE TABLE | 16 | -1 | id | - |
| configuracaonumerolote | BASE TABLE | 5 | -1 | codempresa, codfilial, codproduto | - |
| custoproducaouts | BASE TABLE | 7 | -1 | - | - |
| faseproducao | BASE TABLE | 4 | -1 | codfaseproducao | - |
| faseproducaoproduto | BASE TABLE | 8 | -1 | id | - |
| grupomaquinafaseproducaoproduto | BASE TABLE | 6 | -1 | id | - |
| grupomaquinaproducao | BASE TABLE | 38 | -1 | codgrupomaquinaproducao | - |
| grupooperadorfaseproducaoproduto | BASE TABLE | 5 | -1 | id | - |
| grupooperadorproducao | BASE TABLE | 31 | -1 | codgrupooperadorproducao | - |
| itemapontamentoestruturaproduto | BASE TABLE | 6 | -1 | id | - |
| itemfaseproducaoproduto | BASE TABLE | 8 | -1 | id | - |
| materialordemproducao | BASE TABLE | 8 | -1 | id | - |
| materialordemproducaonumerolote | BASE TABLE | 6 | -1 | id | - |
| materialproducao | BASE TABLE | 7 | -1 | id | - |
| materialproducaonumerolote | BASE TABLE | 6 | -1 | id | - |
| motivocancelamentoordemproducao | BASE TABLE | 3 | 1 | codmotivocancelamento | - |
| motivocancelamentoproducao | BASE TABLE | 3 | 1 | codmotivocancelamentoproducao | - |
| ocorrenciaproducao | BASE TABLE | 8 | -1 | id | - |
| ordemproducao | BASE TABLE | 19 | -1 | id | - |
| ordemproducaodadoscancelamento | BASE TABLE | 7 | -1 | ordemproducaoid | - |
| ordemproducaonumerolote | BASE TABLE | 4 | -1 | ordemproducaoid | - |
| producao | BASE TABLE | 29 | -1 | id | - |
| producaodadoscancelamento | BASE TABLE | 7 | -1 | producaoid | - |
| producaonumerolote | BASE TABLE | 4 | -1 | producaoid | - |
| regraanaliseproducao | BASE TABLE | 10 | -1 | codregraanaliseproducao | - |
| regraanaliseprodutoproducao | BASE TABLE | 10 | -1 | codregraanaliseprodutoproducao | - |
| regraanaliseprodutoproducaolote | BASE TABLE | 10 | -1 | codregraanaliseprodutoproducaolote | - |
| servicoterceirofaseproducaoproduto | BASE TABLE | 5 | -1 | id | - |
| servicoterceiroproducao | BASE TABLE | 3 | -1 | codservicoterceiroproducao | - |
| setorproducao | BASE TABLE | 3 | -1 | codsetorproducao | - |
| solicitacaocompraordemproducao | BASE TABLE | 4 | -1 | - | - |
| tipoocorrenciaproducao | BASE TABLE | 3 | 4 | codtipoocorrenciaproducao | - |
| tipoordemproducao | BASE TABLE | 13 | -1 | codtipoordemproducao | - |
| tipoproducao | BASE TABLE | 8 | 1 | codtipoproducao | - |

### Schema `forcavenda`
Configura??es e automa??es de for?a de venda.

| objeto | tipo | colunas | linhas est. | PK | FKs de sa?da |
|---|---|---:|---:|---|---|
| agrupamentoclientetributacao | BASE TABLE | 6 | -1 | id | codempresa, codempresa, codtipopedidovenda, codtipopedidovenda -> forcavenda.tipopedidovenda(codempresa, codtipopedidovenda, codempresa, codtipopedidovenda) |
| anexocliente | BASE TABLE | 6 | -1 | codanexocliente | - |
| assinaturapedido | BASE TABLE | 5 | -1 | id | - |
| bloqueioexportador | BASE TABLE | 5 | 1 | uuid | - |
| campoextra | BASE TABLE | 3 | 1 | id | - |
| cargaexportacao | BASE TABLE | 3 | 34 | codcargaexportacao | - |
| cargatributacao | BASE TABLE | 2 | -1 | nometabela | - |
| comandoimpressora | BASE TABLE | 5 | -1 | codcomandoimpressora | - |
| condicaopagamentovendedor | BASE TABLE | 4 | -1 | codcondicaopagamentovendedor | - |
| configuracao | BASE TABLE | 51 | -1 | codconfiguracao | - |
| configuracaoservidor | BASE TABLE | 4 | -1 | id | - |
| corlocalizacao | BASE TABLE | 2 | 1 | codvendedor | - |
| dispositivo | BASE TABLE | 12 | 1 | id | - |
| formulasicms | BASE TABLE | 26 | -1 | id | - |
| formulasipi | BASE TABLE | 6 | -1 | id | - |
| grupoprodutovendedor | BASE TABLE | 3 | -1 | codgrupoprodutovendedor | - |
| historicopedido | BASE TABLE | 10 | 1 | id | - |
| impressora | BASE TABLE | 5 | -1 | codimpressora | - |
| layoutimpressao | BASE TABLE | 5 | -1 | id | - |
| licencavendedor | BASE TABLE | 5 | 5 | id | - |
| localizacaopedidovenda | BASE TABLE | 8 | -1 | id | - |
| logoaplicativo | BASE TABLE | 2 | -1 | codlogoaplicativo | - |
| marcavendedor | BASE TABLE | 3 | -1 | codmarcavendedor | - |
| motivonaovenda | BASE TABLE | 3 | -1 | id | - |
| naovenda | BASE TABLE | 18 | -1 | id | - |
| ordenacaopesquisa | BASE TABLE | 4 | -1 | codordenacaopesquisa | - |
| parametro | BASE TABLE | 3 | 3 | id | - |
| regraanalisepedido | BASE TABLE | 4 | 3 | id | - |
| rota | BASE TABLE | 3 | -1 | id | - |
| rotavendedor | BASE TABLE | 3 | -1 | codrotavendedor | codrota -> forcavenda.rota(id) |
| sequenciabuscaproduto | BASE TABLE | 6 | -1 | id | - |
| tipopedidovenda | BASE TABLE | 8 | 2 | codempresa, codtipopedidovenda | - |
| tributacaoproduto | BASE TABLE | 8 | -1 | id | agrupamentoclientetributacaoid -> forcavenda.agrupamentoclientetributacao(id)<br>formulasicmsid -> forcavenda.formulasicms(id)<br>formulasipiid -> forcavenda.formulasipi(id) |
| vendaprontaentrega | BASE TABLE | 10 | -1 | id | - |
| vendedorexportacao | BASE TABLE | 2 | -1 | codvendedor, conexaoid | - |
| versaoconcentrador | BASE TABLE | 3 | 1 | numeroversao | - |

### Schema `agente`
Automa??o, agentes e integra??es auxiliares.

| objeto | tipo | colunas | linhas est. | PK | FKs de sa?da |
|---|---|---:|---:|---|---|
| anexotelegram | BASE TABLE | 4 | -1 | id | - |
| autenticacaotelegram | BASE TABLE | 3 | -1 | id | - |
| configuracaoenviadoremail | BASE TABLE | 11 | -1 | id | - |
| configuracaoenviosms | BASE TABLE | 8 | -1 | codconfiguracaoenviosms | - |
| configuracaofrenteloja | BASE TABLE | 5 | 1 | id | - |
| configuracaotelegram | BASE TABLE | 6 | -1 | codconfiguracaotelegram | - |
| contatotelegram | BASE TABLE | 5 | -1 | id | - |
| emaildadosenvioconfiguracao | BASE TABLE | 16 | -1 | id | - |
| enviomensagemtelegram | BASE TABLE | 10 | -1 | id | - |
| enviosms | BASE TABLE | 10 | -1 | id | - |
| etapatarefa | BASE TABLE | 6 | 3 | id | - |
| etapatarefacrystalreports | BASE TABLE | 6 | 1 | etapatarefaid | - |
| etapatarefadlloujar | BASE TABLE | 3 | -1 | etapatarefaid | - |
| etapatarefaemail | BASE TABLE | 13 | 1 | etapatarefaid | - |
| etapatarefaexecutavelexterno | BASE TABLE | 3 | 1 | etapatarefaid | - |
| etapatarefaimprimir | BASE TABLE | 3 | -1 | etapatarefaid | - |
| etapatarefaprojeto | BASE TABLE | 4 | 1 | etapatarefaid | - |
| etapatarefasalvaremarquivo | BASE TABLE | 3 | -1 | etapatarefaid | - |
| etapatarefascriptsql | BASE TABLE | 3 | -1 | etapatarefaid | - |
| filialdownloadcte | BASE TABLE | 2 | 3 | codempresa, codfilial | - |
| filialmanifestacaodestinatario | BASE TABLE | 2 | 2 | codempresa, codfilial | - |
| grupotelegram | BASE TABLE | 3 | -1 | codgrupotelegram | - |
| horariotarefa | BASE TABLE | 32 | 3 | id | - |
| notafiscalmanifestada | BASE TABLE | 6 | 3008 | id | - |
| prioridadeenvioemail | BASE TABLE | 4 | -1 | codprioridadeenvioemail | - |
| regraenvioemail | BASE TABLE | 5 | -1 | codregraenvioemail | - |
| tarefa | BASE TABLE | 4 | 3 | id | - |

### Schema `pecuaria`
Dom?nio pecu?rio especializado.

| objeto | tipo | colunas | linhas est. | PK | FKs de sa?da |
|---|---|---:|---:|---|---|
| animal | BASE TABLE | 20 | -1 | codanimal | eventoreprodutivoid -> pecuaria.evento(id) |
| atividade | BASE TABLE | 33 | -1 | id | - |
| codigoguid | BASE TABLE | 3 | -1 | id | - |
| dispositivo | BASE TABLE | 6 | -1 | id | - |
| estadoanimal | BASE TABLE | 8 | 10 | codestadoanimal | - |
| evento | BASE TABLE | 16 | -1 | id | codlancamentoeventoemlote -> pecuaria.lancamentoeventoemlote(codlancamentoeventoemlote) |
| eventoanimal | BASE TABLE | 12 | -1 | eventoid | - |
| eventofazenda | BASE TABLE | 2 | -1 | eventoid | - |
| faseanimal | BASE TABLE | 8 | 6 | codfaseanimal | - |
| faseiatf | BASE TABLE | 8 | 10 | codfaseiatf | - |
| fazenda | BASE TABLE | 12 | -1 | codfazenda | - |
| genero | BASE TABLE | 9 | 3 | codgenero | - |
| hormonio | BASE TABLE | 10 | -1 | codhormonio | - |
| implanteiatf | BASE TABLE | 7 | -1 | codimplanteiatf | - |
| itematividade | BASE TABLE | 30 | -1 | id | - |
| lancamentoeventoemlote | BASE TABLE | 13 | -1 | codlancamentoeventoemlote | codmotivocancelamento -> pecuaria.motivocancelamentoevento(codmotivocancelamentoevento) |
| logerro | BASE TABLE | 11 | -1 | id | - |
| loteanimal | BASE TABLE | 8 | -1 | codloteanimal | - |
| motivocancelamentoevento | BASE TABLE | 2 | -1 | codmotivocancelamentoevento | - |
| numerobrinco | BASE TABLE | 9 | -1 | codnumerobrinco | - |
| pontodestaque | BASE TABLE | 9 | -1 | id | - |
| racaanimal | BASE TABLE | 8 | 4 | codracaanimal | - |
| rotadispositivo | BASE TABLE | 11 | -1 | id | - |
| tipobrinco | BASE TABLE | 8 | -1 | codtipobrinco | - |
| tipoevento | BASE TABLE | 10 | 20 | codtipoevento | - |
| vacina | BASE TABLE | 7 | -1 | codvacina | - |
| veterinario | BASE TABLE | 7 | -1 | codveterinario | - |

### Schema `folhalite`
M?dulo de pessoal / folha.

| objeto | tipo | colunas | linhas est. | PK | FKs de sa?da |
|---|---|---:|---:|---|---|
| cancelamentolancamento | BASE TABLE | 7 | -1 | lancamentoid | - |
| cargo | BASE TABLE | 2 | 9 | codcargo | - |
| faixainss | BASE TABLE | 5 | 1 | codfaixainss | - |
| faixairpf | BASE TABLE | 6 | -1 | codfaixairpf | - |
| folha | BASE TABLE | 11 | -1 | codempresa, codfolha | - |
| funcao | BASE TABLE | 7 | 9 | codfuncao | - |
| funcionario | BASE TABLE | 74 | -1 | codempresa, codfuncionario | - |
| grupopagamento | BASE TABLE | 2 | 2 | codgrupopagamento | - |
| grupotipolancamento | BASE TABLE | 2 | 18 | codgrupotipolancamento | - |
| historicosalario | BASE TABLE | 6 | -1 | id | - |
| itemfaixainss | BASE TABLE | 6 | 4 | coditemfaixainss, codfaixainss | - |
| itemfaixairpf | BASE TABLE | 6 | -1 | coditemfaixairpf, codfaixairpf | codfaixairpf -> folhalite.faixairpf(codfaixairpf) |
| lancamento | BASE TABLE | 24 | -1 | id | - |
| lancamentoagendado | BASE TABLE | 11 | -1 | id | - |
| motivocancelamentolancamento | BASE TABLE | 2 | 1 | codmotivocancelamentolancamento | - |
| setor | BASE TABLE | 3 | -1 | codsetor | - |
| sindicato | BASE TABLE | 2 | -1 | codsindicato | - |
| situacaofolha | BASE TABLE | 5 | -1 | codempresa, codfolha, codfuncionario | - |
| situacaofuncionario | BASE TABLE | 2 | 2 | codsituacaofuncionario | - |
| tipofolha | BASE TABLE | 5 | 1 | codtipofolha | - |
| tipolancamento | BASE TABLE | 28 | 21 | codtipolancamento | - |
| turno | BASE TABLE | 5 | 1 | codturno | - |

### Schema `dicionario`
Configura??o sem?ntica, par?metros e dicion?rios.

| objeto | tipo | colunas | linhas est. | PK | FKs de sa?da |
|---|---|---:|---:|---|---|
| arquivoatualizacaoversao | BASE TABLE | 9 | 95 | codarquivoatualizacaoversao | - |
| campocubodecisao | BASE TABLE | 9 | -1 | id | - |
| consultasql | BASE TABLE | 4 | 6 | codconsultasql | - |
| cubodecisao | BASE TABLE | 5 | -1 | codcubodecisao | - |
| diretorioprojeto | BASE TABLE | 3 | -1 | coddiretorioprojeto | - |
| esquemacubodecisao | BASE TABLE | 5 | -1 | id | - |
| grupocampocubodecisao | BASE TABLE | 4 | -1 | id | - |
| grupoconsultasql | BASE TABLE | 4 | 3 | codgrupoconsultasql | - |
| grupocubodecisao | BASE TABLE | 2 | -1 | codgrupocubodecisao | - |
| grupolayoutrelatorio | BASE TABLE | 5 | 2 | codgrupolayoutrelatorio | - |
| gruporelatorio | BASE TABLE | 4 | 26 | codgruporelatorio | - |
| layoutconsultasql | BASE TABLE | 6 | -1 | codlayoutconsultasql | - |
| legendatabela | BASE TABLE | 5 | 129 | codtabela, codlegendatabela | - |
| opcoesparametroconsultasql | BASE TABLE | 5 | -1 | codopcoesparametroconsultasql | - |
| parametroconsultasql | BASE TABLE | 9 | 17 | codparametroconsultasql | - |
| projeto | BASE TABLE | 9 | 133 | codprojeto | coddiretorioprojeto -> dicionario.diretorioprojeto(coddiretorioprojeto) |
| regralegendatabela | BASE TABLE | 11 | 529 | - | - |
| whatsappconfiguracoesenvio | BASE TABLE | 17 | 2 | codwhatsappconfiguracoesenvio | - |

### Schema `frenteloja`
Ponto de venda / frente de loja.

| objeto | tipo | colunas | linhas est. | PK | FKs de sa?da |
|---|---|---:|---:|---|---|
| abastecimentoconcentrador | BASE TABLE | 6 | -1 | uuid | - |
| acesso | BASE TABLE | 4 | 33 | id | - |
| alteracaocliente | BASE TABLE | 4 | -1 | alteracaoclienteid, uuid | - |
| atualizacaopreco | BASE TABLE | 13 | -1 | codatualizacaopreco | - |
| baixacontareceber | BASE TABLE | 7 | -1 | id | - |
| historico | BASE TABLE | 8 | -1 | id | - |
| movcontafinanceira | BASE TABLE | 6 | -1 | frentelojamovimentofinanceiroid, uuid | - |
| movimentoperiodocaixa | BASE TABLE | 5 | -1 | frentelojamovimentoperiodocaixaid, uuid | - |
| notafiscal | BASE TABLE | 5 | -1 | frentelojanotafiscalid, uuid | - |
| periodocaixa | BASE TABLE | 16 | -1 | uuid | - |
| valebaixado | BASE TABLE | 5 | -1 | frentelojavaleid, uuid | - |
| valegerado | BASE TABLE | 5 | -1 | frentelojavaleid, uuid | - |
| venda | BASE TABLE | 5 | -1 | frentelojavendaid, uuid | - |
| vendasolicitacaocancelamento | BASE TABLE | 9 | -1 | vendaid | - |

### Schema `ativofixo`
Ativo fixo e patrim?nio.

| objeto | tipo | colunas | linhas est. | PK | FKs de sa?da |
|---|---|---:|---:|---|---|
| apolice | BASE TABLE | 9 | -1 | codempresa, codativofixo | codempresa, codempresa, codativofixo, codativofixo -> ativofixo.ativofixo(codempresa, codativofixo, codativofixo, codempresa) |
| ativofixo | BASE TABLE | 23 | -1 | codempresa, codativofixo | codgrupodepreciacao -> ativofixo.grupodepreciacao(codgrupodepreciacao)<br>codsetor -> ativofixo.setor(codsetor) |
| calendariolicenciamento | BASE TABLE | 11 | -1 | codcalendariolicenciamento | - |
| cancelamentomanutencao | BASE TABLE | 9 | -1 | codcancelamento | codempresa, codempresa, codmanutencao, codmanutencao -> ativofixo.manutencao(codmanutencao, codempresa, codmanutencao, codempresa)<br>codmotivocancelamento -> ativofixo.motivocancelamento(codmotivocancelamento) |
| checklisttransferencia | BASE TABLE | 10 | 130 | codchecklisttransferencia | - |
| depreciacao | BASE TABLE | 6 | -1 | coddepreciacao | codempresa, codempresa, codativofixo, codativofixo -> ativofixo.ativofixo(codempresa, codativofixo, codativofixo, codempresa) |
| grupodepreciacao | BASE TABLE | 6 | 1 | codgrupodepreciacao | - |
| imovel | BASE TABLE | 11 | -1 | codempresa, codativofixo | codempresa, codempresa, codativofixo, codativofixo -> ativofixo.ativofixo(codativofixo, codempresa, codativofixo, codempresa) |
| manutencao | BASE TABLE | 39 | -1 | codempresa, codmanutencao | codempresa, codempresa, codativofixo, codativofixo -> ativofixo.ativofixo(codativofixo, codempresa, codativofixo, codempresa)<br>codempresa, codempresa, codmanutencao, codmanutencao -> ativofixo.manutencao(codmanutencao, codempresa, codmanutencao, codempresa) |
| motivocancelamento | BASE TABLE | 2 | 1 | codmotivocancelamento | - |
| setor | BASE TABLE | 2 | 4 | codsetor | - |
| transferencia | BASE TABLE | 32 | -1 | codtransferencia | codsetordestino -> ativofixo.setor(codsetor)<br>codsetororigem -> ativofixo.setor(codsetor) |
| veiculo | BASE TABLE | 11 | -1 | codempresa, codativofixo | codempresa, codempresa, codativofixo, codativofixo -> ativofixo.ativofixo(codativofixo, codempresa, codempresa, codativofixo)<br>codcalendariolicenciamento -> ativofixo.calendariolicenciamento(codcalendariolicenciamento) |

### Schema `datachef`
Opera??o especializada ligada ao ecossistema DataChef.

| objeto | tipo | colunas | linhas est. | PK | FKs de sa?da |
|---|---|---:|---:|---|---|
| botao | BASE TABLE | 23 | -1 | id | - |
| cartaoconsumoemuso | BASE TABLE | 9 | -1 | numerocartaoconsumo | - |
| lancamentoticket | BASE TABLE | 13 | -1 | id | - |
| mesa | BASE TABLE | 8 | -1 | numeromesa | - |
| pagamentoticket | BASE TABLE | 9 | -1 | id | - |
| pagina | BASE TABLE | 3 | -1 | numeropagina | - |
| praca | BASE TABLE | 3 | -1 | codpraca | - |
| pracaterminal | BASE TABLE | 2 | -1 | codpraca, numeroterminal | - |
| pracavendedor | BASE TABLE | 2 | -1 | codpraca, codvendedor | - |
| seriecartaoconsumo | BASE TABLE | 10 | -1 | codseriecartaoconsumo | - |
| teclaatalho | BASE TABLE | 6 | 2 | tecla, ctrl, alt, shift | - |
| ticket | BASE TABLE | 13 | -1 | id | - |
| ticketvenda | BASE TABLE | 2 | -1 | ticketid, vendaid | - |

### Schema `receituario`
Receitu?rio / apoio espec?fico de dom?nio.

| objeto | tipo | colunas | linhas est. | PK | FKs de sa?da |
|---|---|---:|---:|---|---|
| classedefensivo | BASE TABLE | 2 | 31 | codclasse | - |
| classetoxicologica | BASE TABLE | 2 | 4 | codclassetoxicologica | - |
| cultura | BASE TABLE | 4 | 222 | idcultura | - |
| doencapraga | BASE TABLE | 5 | 1841 | iddoencapraga | - |
| familiacultura | BASE TABLE | 2 | 75 | idfamiliacultura | - |
| grupodoencapraga | BASE TABLE | 2 | 3 | idgrupodoencapraga | - |
| grupoquimico | BASE TABLE | 2 | 475 | codgrupoquimico | - |
| ingredienteativo | BASE TABLE | 2 | 1325 | codingredienteativo | - |
| profissional | BASE TABLE | 12 | 1 | idprofissional | - |
| propriedade | BASE TABLE | 9 | 4 | codpropriedade | - |
| receita | BASE TABLE | 20 | -1 | idreceita | - |
| tipoapresentacao | BASE TABLE | 2 | 60 | codtipoapresentacao | - |

### Schema `geral`
Tabelas gerais e configura??o compartilhada.

| objeto | tipo | colunas | linhas est. | PK | FKs de sa?da |
|---|---|---:|---:|---|---|
| anexotabela | BASE TABLE | 9 | -1 | codanexotabela | - |
| autenticacaoemail | BASE TABLE | 13 | 1 | codconfiguracaoenvioemail | - |
| coligadas | BASE TABLE | 3 | -1 | codcoligadas | - |
| filtroconfiguracaoenvioemail | BASE TABLE | 11 | -1 | codempresa, codfiltroconfiguracaoenvioemail | - |
| grupoanexotabela | BASE TABLE | 3 | -1 | codgrupoanexotabela | - |
| itemlistatabela | BASE TABLE | 5 | -1 | listatabelaid, chave | - |
| listatabela | BASE TABLE | 7 | 1 | id | - |
| parametroapi | BASE TABLE | 11 | -1 | codparametroapi | - |
| pessoa | BASE TABLE | 20 | -1 | codpessoa | - |
| rascunho | BASE TABLE | 10 | -1 | id | - |
| rascunhoconteudo | BASE TABLE | 2 | -1 | rascunhoid | - |

### Schema `registradora`
Registradora / apoio transacional.

| objeto | tipo | colunas | linhas est. | PK | FKs de sa?da |
|---|---|---:|---:|---|---|
| conferencia | BASE TABLE | 13 | -1 | id | - |
| conferenciaperiodocaixa | BASE TABLE | 14 | -1 | id | - |
| contagemmovimentoperiodocaixa | BASE TABLE | 5 | -1 | id | - |
| formapagamentoconferenciaperiodocaixa | BASE TABLE | 17 | -1 | id | - |
| historicoperiodocaixa | BASE TABLE | 10 | -1 | id | - |
| movimentoperiodocaixa | BASE TABLE | 7 | -1 | id | - |
| observacaomovimentoperiodocaixa | BASE TABLE | 2 | -1 | movimentoperiodocaixaid | - |
| periodocaixa | BASE TABLE | 9 | -1 | id | - |
| saldoperiodocaixa | BASE TABLE | 6 | -1 | periodocaixaid, codformapagamento | - |
| saldoperiodocaixadetalhe | BASE TABLE | 4 | -1 | periodocaixaid, codformapagamento, tipomovimento | - |
| situacaoperiodocaixa | BASE TABLE | 4 | 3 | codsituacaoperiodocaixa | - |

### Schema `hotel`
Dom?nio hoteleiro especializado.

| objeto | tipo | colunas | linhas est. | PK | FKs de sa?da |
|---|---|---:|---:|---|---|
| adiantamentohospedagem | BASE TABLE | 13 | -1 | id | - |
| adiantamentohospedagemtef | BASE TABLE | 11 | -1 | - | - |
| animalcliente | BASE TABLE | 12 | -1 | codanimalcliente | - |
| especieanimal | BASE TABLE | 3 | -1 | codespecieanimal | - |
| hospedagemhospedeanimal | BASE TABLE | 5 | -1 | codhospedagem, codanimalcliente | - |
| hospedagemreservahospedeanimal | BASE TABLE | 5 | -1 | hospedagemreservaid, codanimalcliente | - |
| porteanimal | BASE TABLE | 4 | -1 | codporteanimal | - |
| racaanimal | BASE TABLE | 3 | -1 | codracaanimal | - |

### Schema `estoque`
M?dulo de estoque e invent?rio.

| objeto | tipo | colunas | linhas est. | PK | FKs de sa?da |
|---|---|---:|---:|---|---|
| codigobarraproduto | BASE TABLE | 4 | -1 | codigobarra | - |
| composicaoproduto | BASE TABLE | 8 | -1 | codprodutomestre | - |
| desagregacaoproduto | BASE TABLE | 34 | -1 | id | codprodutomestre -> estoque.composicaoproduto(codprodutomestre)<br>codmotivocancelamentodesagregacaoproduto -> estoque.motivocancelamentodesagregacaoproduto(codmotivocancelamentodesagregacaoproduto) |
| itemcomposicaoproduto | BASE TABLE | 6 | -1 | codprodutomestre, codprodutoitem | - |
| itemdesagregacaoproduto | BASE TABLE | 14 | -1 | - | - |
| motivocancelamentodesagregacaoproduto | BASE TABLE | 2 | -1 | codmotivocancelamentodesagregacaoproduto | - |
| transferenciaestoqueemlote | BASE TABLE | 15 | -1 | codtransferenciaestoqueemlote | - |

### Schema `contabil`
Apoio cont?bil.

| objeto | tipo | colunas | linhas est. | PK | FKs de sa?da |
|---|---|---:|---:|---|---|
| itemregrarateiocontabil | BASE TABLE | 8 | -1 | id | - |
| regrarateiocontabil | BASE TABLE | 3 | -1 | codregrarateiocontabil | - |

## Relacionamentos principais observados
| origem | chave | destino | observa??o |
|---|---|---|---|
| agricultura.abastecimento | ultimoabastecimentoid | agricultura.abastecimento | FK: fk_Abastecimento_Abastecimento |
| agricultura.abastecimentomaquinarioagricola | codtiposervicoabastecimento | agricultura.tiposervicoabastecimento | FK: fk_AbastecimentoMaquinarioAgricola_TipoServicoAbastecimento |
| agricultura.equipamentopatrimonio | equipamentopatrimonioanteriorid | agricultura.equipamentopatrimonio | FK: fk_EquipamentoPatrimonio_EquipamentoPatrimonio |
| agricultura.historicoequipamentopatrimonio | manutencaomaquinarioid | agricultura.manutencaomaquinario | FK: fk_ManutencaoMaquinario_ID |
| agricultura.maquinaagricola | anomodelomaquinaagricolaid | agricultura.anomodelomaquinaagricola | FK: fk_MaquinaAgricola_AnoModeloMaquinaAgricola |
| agricultura.maquinaagricola | modelomaquinaagricolaid | agricultura.modelomaquinaagricola | FK: fk_MaquinaAgricola_ModeloMaquinaAgricola |
| agricultura.registrokmhoramaquinario | equipamentopatrimonioid | agricultura.equipamentopatrimonio | FK: FK_Agricultura_EquipamentoPatrimonio_ID |
| agricultura.registrokmhoramaquinario | maquinaagricolaid | agricultura.maquinaagricola | FK: FK_Agricultura_MaquinaAgricola_ID |
| ativofixo.apolice | codempresa, codempresa, codativofixo, codativofixo | ativofixo.ativofixo | FK: FK_Apolice_AtivoFixo |
| ativofixo.ativofixo | codgrupodepreciacao | ativofixo.grupodepreciacao | FK: FK_AtivoFixo_GrupoDepreciacao |
| ativofixo.ativofixo | codsetor | ativofixo.setor | FK: fk_AtivoFixo_CodSetor |
| ativofixo.cancelamentomanutencao | codempresa, codempresa, codmanutencao, codmanutencao | ativofixo.manutencao | FK: FK_CancelamentoManutencao_Manutencao |
| ativofixo.cancelamentomanutencao | codmotivocancelamento | ativofixo.motivocancelamento | FK: FK_CancelamentoManutencao_MotivoCancelamento |
| ativofixo.depreciacao | codempresa, codempresa, codativofixo, codativofixo | ativofixo.ativofixo | FK: FK_Depreciacao_AtivoFixo |
| ativofixo.imovel | codempresa, codempresa, codativofixo, codativofixo | ativofixo.ativofixo | FK: FK_Imovel_AtivoFixo |
| ativofixo.manutencao | codempresa, codempresa, codativofixo, codativofixo | ativofixo.ativofixo | FK: FK_Manutencao_AtivoFixo |
| ativofixo.manutencao | codempresa, codempresa, codmanutencao, codmanutencao | ativofixo.manutencao | FK: fk_ativofixomanutencao_abastecimento_anterior |
| ativofixo.transferencia | codsetordestino | ativofixo.setor | FK: fk_Transferencia_CodSetorDestino |
| ativofixo.transferencia | codsetororigem | ativofixo.setor | FK: fk_Transferencia_CodSetorOrigem |
| ativofixo.veiculo | codempresa, codempresa, codativofixo, codativofixo | ativofixo.ativofixo | FK: FK_Veiculo_AtivoFixo |
| ativofixo.veiculo | codcalendariolicenciamento | ativofixo.calendariolicenciamento | FK: FK_Veiculo_CalendarioLicenciamento |
| compra.acessoregraanaliseprodutodevolucaocompra | codregraanaliseprodutodevolucaocompra | compra.regraanaliseprodutodevolucaocompra | FK: fk_compra_acessoregraanaliseprodutodevolucaocompra_compra_regra |
| compra.acessoregraanaliseprodutodevolucaocompragrade | codregraanaliseprodutodevolucaocompragrade | compra.regraanaliseprodutodevolucaocompragrade | FK: fk_compra_acessoregraanaliseprodutodevolucaocompragrade_compra_ |
| compra.acessoregraanaliseprodutodevolucaocompralote | codregraanaliseprodutodevolucaocompralote | compra.regraanaliseprodutodevolucaocompralote | FK: fk_compra_acessoregraanaliseprodutodevolucaocompralote_compra_r |
| compra.acessoregraanaliseprodutodevolucaocompraserie | codregraanaliseprodutodevolucaocompraserie | compra.regraanaliseprodutodevolucaocompraserie | FK: fk_compra_acessoregraanaliseprodutodevolucaocompraserie_compra_ |
| compra.bonificacaocompra | compraid | compra.compra | FK: fk_compra_bonificacaocompra_compra_compra |
| compra.cbsitemdevolucaocompra | itemdevolucaocompraid | compra.itemdevolucaocompra | FK: fk_compra_cbsitemdevolucaocompra_compra_itemdevolucaocompra |
| compra.conferenciacegachaveacesso | conferenciacegaid | compra.conferenciacega | FK: fk_compra_conferenciacegachaveacesso_compra_conferenciacega |
| compra.conferenciacegachaveacesso | codmotivocancelamentoconferenciacega | compra.motivocancelamentoconferenciacega | FK: fk_compra_conferenciacegachaveacesso_compra_motivocancelamentoc |
| compra.conferenciacegaitem | conferenciacegaid | compra.conferenciacega | FK: FK_ConferenciaCega_ConferenciaCegaID |
| compra.conferenciacegavinculochaveacessoitem | conferenciacegachaveacessoid | compra.conferenciacegachaveacesso | FK: fk_conferenciacegavinculochaveacessoitem_chaveacesso |
| compra.conferenciacegavinculochaveacessoitem | conferenciacegaitemid | compra.conferenciacegaitem | FK: fk_conferenciacegavinculochaveacessoitem_item |
| compra.cotacaocompra | codempresa, codempresa, codtipocotacaocompra, codtipocotacaocompra | compra.tipocotacaocompra | FK: fk_compra_cotacaocompra_compra_tipocotacaocompra |
| compra.detalhamentocombustivelcompra | itemcompraid | compra.itemcompra | FK: fk_DetalhamentoCombustivelCompra_ItemCompra |
| compra.ibscbsmonofasicoitemdevolucaocompra | itemdevolucaocompraid | compra.itemdevolucaocompra | FK: fk_ibscbsmonofasicoitemdevolucaocompra_itemdevolucaocompra |
| compra.ibsitemdevolucaocompra | itemdevolucaocompraid | compra.itemdevolucaocompra | FK: fk_compra_ibsitemdevolucaocompra_compra_itemdevolucaocompra |
| compra.impostoseletivoitemdevolucaocompra | itemdevolucaocompraid | compra.itemdevolucaocompra | FK: fk_impostoseletivoitemdevolucaocompra_itemdevolucaocompra |
| compra.itemcompracbs | itemcompraid | compra.itemcompra | FK: fk_compra_itemcompracbs_compra_itemcompra |
| compra.itemcompraibs | itemcompraid | compra.itemcompra | FK: fk_compra_itemcompraibs_compra_itemcompra |
| compra.itemcompraibscbsmonofasico | itemcompraid | compra.itemcompra | FK: fk_compra_itemcompraibscbsmonofasico_compra_itemcompra |
| compra.itemcompraimpostoseletivo | itemcompraid | compra.itemcompra | FK: fk_compra_itemcompraimpostoseletivo_compra_itemcompra |
| compra.lacrefretedevolucaocompra | devolucaocompraid | compra.devolucaocompra | FK: fk_LacreFreteDevolucaoCompra_DevolucaoCompra |
| compra.origemcombustivelcompra | detalhamentocombustivelcompraid | compra.detalhamentocombustivelcompra | FK: fk_OrigemCombustivelCompra_DetalhamentoCombustivel |
| compra.retencaoicmsfretedevolucaocompra | devolucaocompraid | compra.devolucaocompra | FK: fk_RetencaoIcmsFreteDevolucaoCompra_DevolucaoCompra |
| compra.transportadorafretedevolucaocompra | devolucaocompraid | compra.devolucaocompra | FK: fk_TransportadoraFreteDevolucaoCompra_DevolucaoCompra |
| compra.volumefretedevolucaocompra | devolucaocompraid | compra.devolucaocompra | FK: fk_VolumeFreteDevolucaoCompra_DevolucaoCompra |
| customizado.agenda | consultorioid | customizado.consultorio | FK: chaveestrangeira_customizado_agenda_consultorio |
| customizado.agenda | filaencaixeid | customizado.filaencaixe | FK: chaveestrangeira_customizado_agenda_filaencaixe |
| customizado.historicocontatocliente | agendaid | customizado.agenda | FK: chaveestrangeira_customizado_historicocontatocliente_agenda |
| customizado.horariobloqueado | agendaid | customizado.agenda | FK: chaveestrangeira_customizado_horariobloqueado_agenda |
| customizado.horariobloqueado | consultorioid | customizado.consultorio | FK: chaveestrangeira_customizado_horariobloqueado_consultorio |
| customizado.itemprocedimentoagenda | agendaid | customizado.agenda | FK: chaveestrangeira_customizado_itemprocedimentoagenda_agenda |
| customizado.viaadministracaomedicamento | medicamentoid | customizado.medicamento | FK: chaveestrangeira_customizado_viaadministracaomedicamento_medica |
| customizado.vinculoagendamento | agendaid | customizado.agenda | FK: chaveestrangeira_customizado_vinculoagendamento_agenda |
| customizado.vinculoagendamento | proximaagendaid | customizado.agenda | FK: chaveestrangeira_customizado_vinculoagendamento_proximaagenda |
| dbo.acessodllbpl | codusuario | dbo.usuario | FK: fk_AcessoDllBpl |
| dbo.acessoregraanalisepagamentochequeemitido | codregraanalisepagamentochequeemitido | dbo.regraanalisepagamentochequeemitido | FK: fk_acessoregraanalisepagamentochequeemitido_regraanalisepagamen |
| dbo.acessoregraanalisepagamentochequerecebido | codregraanalisepagamentochequerecebido | dbo.regraanalisepagamentochequerecebido | FK: fk_acessoregraanalisepagamentochequerecebido_regraanalisepagame |
| dbo.acessoregraanalisepagamentodeposito | codregraanalisepagamentodeposito | dbo.regraanalisepagamentodeposito | FK: fk_acessoregraanalisepagamentodeposito_regraanalisepagamentodep |
| dbo.acessoregraanalisepagamentodinheiro | codregraanalisepagamentodinheiro | dbo.regraanalisepagamentodinheiro | FK: fk_acessoregraanalisepagamentodinheiro_regraanalisepagamentodin |
| dbo.acessoregraanalisepagamentooutros | codregraanalisepagamentooutros | dbo.regraanalisepagamentooutros | FK: fk_acessoregraanalisepagamentooutros_regraanalisepagamentooutro |
| dbo.acessoregraanalisepagamentopix | codregraanalisepagamentopix | dbo.regraanalisepagamentopix | FK: fk_acessoregraanalisepagamentopix_regraanalisepagamentopix |
| dbo.acessoregraanalisepagamentotrococheque | codregraanalisepagamentotrococheque | dbo.regraanalisepagamentotrococheque | FK: fk_acessoregraanalisepagamentotrococheque_regraanalisepagamento |
| dbo.acessoregraanalisepagamentotrocodeposito | codregraanalisepagamentotrocodeposito | dbo.regraanalisepagamentotrocodeposito | FK: fk_acessoregraanalisepagamentotrocodeposito_regraanalisepagamen |
| dbo.acessoregraanalisepagamentotrocodinheiro | codregraanalisepagamentotrocodinheiro | dbo.regraanalisepagamentotrocodinheiro | FK: fk_acessoregraanalisepagamentotrocodinheiro_regraanalisepagamen |
| dbo.acessoregraanalisepagamentotrocooutros | codregraanalisepagamentotrocooutros | dbo.regraanalisepagamentotrocooutros | FK: fk_acessoregraanalisepagamentotrocooutros_regraanalisepagamento |
| dbo.acessoregraanaliserecebimentopix | codregraanaliserecebimentopix | dbo.regraanaliserecebimentopix | FK: fk_acessoregraanaliserecebimentopix_regraanaliserecebimentopix |
| dbo.chequeemitido | codempresa, codempresa, codfilial, codfilial | dbo.filial | FK: fk_ChequeEmitido_CodFilial_Filial |
| dbo.cliente | codempresafaturamento, codempresafaturamento, codfilialfaturamento, codfilialfaturamento | dbo.filial | FK: fk_Cliente_FilialFaturamento |
| dbo.cliente | codtabelapreco | dbo.tabelapreco | FK: fk_cliente_tabelapreco |
| dbo.condicaopagamento | codtabelapreco | dbo.tabelapreco | FK: fk_condicaopagamento_tabelapreco |
| dbo.contafinanceira | codempresa, codempresa, customizadofilial, customizadofilial | dbo.filial | FK: fk_contafinanceira_filial |
| dbo.contafinanceira | codtipotitulo | dbo.tipotitulo | FK: fk_contafinanceira_tipotitulo |
| dbo.contagemestoquelancamentogradehistorico | codgradeproduto | dbo.gradeproduto | FK: fk_lancamentogradehistorico_gradeproduto |
| dbo.contagemestoquelancamentogradehistorico | codcontagemestoquelancamentohistorico | dbo.contagemestoquelancamentohistorico | FK: fk_lancamentogradehistorico_lancamentohistorico |
| dbo.contagemestoquelancamentohistorico | codcontagemestoque, codcontagemestoque, codcontagemestoque, codproduto, codproduto, codproduto, numerocontagem, numerocontagem, numerocontagem | dbo.contagemestoquelancamento | FK: fk_lancamentohistorico_lancamento |
| dbo.contagemestoquelancamentolotehistorico | codcontagemestoquelancamentohistorico | dbo.contagemestoquelancamentohistorico | FK: fk_lancamentolotehistorico_lancamentohistorico |
| dbo.contagemestoquelancamentoseriehistorico | codcontagemestoquelancamentohistorico | dbo.contagemestoquelancamentohistorico | FK: fk_lancamentoseriehistorico_lancamentohistorico |
| dbo.creditofornecedor | codempresa | dbo.empresa | FK: fk_creditofornecedor_empresa |
| dbo.creditofornecedor | codempresa, codempresa, codcreditofornecedorestorno, codcreditofornecedorestorno | dbo.creditofornecedor | FK: fk_creditofornecedor_estorno |
| dbo.emaildadosenvio | codconfiguracaoenvioemail | dbo.configuracaoenvioemail | FK: fk_emaildadosenvio_configuracaoenvioemail |
| dbo.empresa | codtabelapreco | dbo.tabelapreco | FK: fk_empresa_tabelapreco |
| dbo.estado | codtabelapreco | dbo.tabelapreco | FK: fk_estado_tabelapreco |
| dbo.estoquetanquecombustivel | codlocalarmazenagemtanque1 | dbo.localarmazenagem | FK: fk_estoquetanquecombustivel_localarmazenagem1 |
| dbo.estoquetanquecombustivel | codlocalarmazenagemtanque2 | dbo.localarmazenagem | FK: fk_estoquetanquecombustivel_localarmazenagem2 |
| dbo.estoquetanquecombustivel | codlocalarmazenagemtanque3 | dbo.localarmazenagem | FK: fk_estoquetanquecombustivel_localarmazenagem3 |
| dbo.estoquetanquecombustivel | codlocalarmazenagemtanque4 | dbo.localarmazenagem | FK: fk_estoquetanquecombustivel_localarmazenagem4 |
| dbo.estoquetanquecombustivel | codlocalarmazenagemtanque5 | dbo.localarmazenagem | FK: fk_estoquetanquecombustivel_localarmazenagem5 |
| dbo.estoquetanquecombustivel | codlocalarmazenagemtanque6 | dbo.localarmazenagem | FK: fk_estoquetanquecombustivel_localarmazenagem6 |
| dbo.filial | codempresa, codempresa, codcontafinanceira, codcontafinanceira | dbo.contafinanceira | FK: fk_filial_contafinanceira |
| dbo.filial | codtabelapreco | dbo.tabelapreco | FK: fk_filial_tabelapreco |
| dbo.formapagamentocriteriodesconto | codgrupoproduto | dbo.grupoproduto | FK: fk_formapagamentocriteriodesconto_grupoproduto |
| dbo.formapagamentocriteriodesconto | codproduto | dbo.produto | FK: fk_formapagamentocriteriodesconto_produto |
| dbo.formapagamentoporcontafinanceira | codempresa, codempresa, codcontafinanceira, codcontafinanceira | dbo.contafinanceira | FK: fk_formapagamentoporcontafinanceira_contafinanceira |
| dbo.formapagamentoporcontafinanceira | codempresa | dbo.empresa | FK: fk_formapagamentoporcontafinanceira_empresa |
| dbo.formapagamentoporcontafinanceira | codempresa, codempresa, codfilial, codfilial | dbo.filial | FK: fk_formapagamentoporcontafinanceira_filial |
| dbo.formapagamentoporcontafinanceira | codformapagamento | dbo.formapagamento | FK: fk_formapagamentoporcontafinanceira_formapagamento |
| dbo.frig_abate | codempresa, codempresa, codpedidocompra, codpedidocompra | dbo.frig_pedidocompra | FK: fk_frig_abate_frig_pedidocompra |
| dbo.frig_escalaabate | codempresa, codempresa, codpedidocompra, codpedidocompra | dbo.frig_pedidocompra | FK: fk_frig_escalaabate_frig_pedidocompra |
| dbo.frig_pedidocompra_adiantamento | codempresa, codempresa, codpedidocompra, codpedidocompra | dbo.frig_pedidocompra | FK: fk_frig_pedidocompra_adiantamento_frig_pedidocompra |
| dbo.frig_pedidocompra_corretor | codempresa, codempresa, codpedidocompra, codpedidocompra | dbo.frig_pedidocompra | FK: fk_frig_pedidocompra_corretor_frig_pedidocompra |
| dbo.frig_pedidocompra_frete | codempresa, codempresa, codpedidocompra, codpedidocompra | dbo.frig_pedidocompra | FK: fk_frig_pedidocompra_frete_frig_pedidocompra |
| dbo.frig_pedidocompra_ocorrencia | codempresa, codempresa, codpedidocompra, codpedidocompra | dbo.frig_pedidocompra | FK: fk_frig_pedidocompra_ocorrencia_frig_pedidocompra |
| dbo.frig_pedidocompra_vencimento | codempresa, codempresa, codpedidocompra, codpedidocompra | dbo.frig_pedidocompra | FK: fk_frig_pedidocompra_vencimento_frig_pedidocompra |
| dbo.itemcobranca | codcentrocusto | dbo.centrocusto | FK: fk_itemcobranca_centrocusto |
| dbo.itemcobranca | codcontacontabil | dbo.contacontabil | FK: fk_itemcobranca_contacontabil |
| dbo.itemcobranca | coditemcontabil | dbo.itemcontabil | FK: fk_itemcobranca_itemcontabil |
| dbo.itemdevolucaovenda | codunidademedidatributavel | dbo.unidademedida | FK: fk_itemdevolucaovenda_codunidademedidatributavel_unidademedida |
| dbo.itemtabelapreco | codproduto | dbo.produto | FK: fk_itemtabelapreco_produto |
| dbo.itemtabelapreco | codtabelapreco | dbo.tabelapreco | FK: fk_itemtabelapreco_tabelapreco |
| dbo.itemtabelapreco | codunidademedida | dbo.unidademedida | FK: fk_itemtabelapreco_unidademedida |
| dbo.lacrevolumefretesaidaproduto | volumefretesaidaprodutoid | dbo.volumefretesaidaproduto | FK: fk_lacrevolumefretesaidaproduto_volumefretesaidaproduto |
| dbo.motivocancelamento | codmotivocancelamentorecebimento | dbo.motivocancelamentorecebimento | FK: fk_motivocancelamento_motivocancelamentorecebimento |
| dbo.movcontafinanceira | codempresa, codempresa, codcreditofornecedor, codcreditofornecedor | dbo.creditofornecedor | FK: fk_movcontafinanceira_creditofornecedor |
| dbo.municipio | codtabelapreco | dbo.tabelapreco | FK: fk_municipio_tabelapreco |
| dbo.observacaonotafiscal | codempresa, codempresa, coddevolucaovenda, coddevolucaovenda | dbo.devolucaovenda | FK: fk_observacaonotafiscal_devolucao |
| dbo.observacaonotafiscal | codempresa, codempresa, codorcamento, codorcamento | dbo.orcamentobalcao | FK: fk_observacaonotafiscal_orcamento |
| dbo.orcamentobalcaoajusteestoque | codempresa, codempresa, codorcamento, codorcamento | dbo.orcamentobalcao | FK: fk_orcamentobalcaoajusteestoque_orcamentobalcao |
| dbo.ordemservico | codveiculo | dbo.veiculo | FK: fk_ordemservico_veiculo |
| dbo.pagamentopix | codempresa, codempresa, codcontafinanceira, codcontafinanceira | dbo.contafinanceira | FK: fk_pagamentopix_codcontafinanceira_contafinanceira |
| dbo.pagamentopix | codempresa | dbo.empresa | FK: fk_pagamentopix_codempresa_empresa |
| dbo.pagamentopix | codnatureza | dbo.natureza | FK: fk_pagamentopix_codnatureza_natureza |
| dbo.pagamentopix | codempresa, codempresa, codpagamento, codpagamento | dbo.pagamento | FK: fk_pagamentopix_codpagamento_pagamento |
| dbo.pedidovenda | siglamoeda | dbo.moeda | FK: fk_PedidoVenda_Moeda |
| dbo.produto | codtemperatura | dbo.temperatura | FK: fk_Produto_Temperatura |
| dbo.produto | codinformacaonutricional | dbo.informacaonutricional | FK: fk_produto_informacaonutricional |
| dbo.recebimentopix | codempresa, codempresa, codcontafinanceira, codcontafinanceira | dbo.contafinanceira | FK: fk_RecebimentoPix_CodContaFinanceira_ContaFinanceira |
| dbo.recebimentopix | codempresa | dbo.empresa | FK: fk_RecebimentoPix_CodEmpresa_Empresa |
| dbo.recebimentopix | codnatureza | dbo.natureza | FK: fk_RecebimentoPix_CodNatureza_Natureza |
| dbo.recebimentopix | codempresa, codempresa, codrecebimento, codrecebimento | dbo.recebimento | FK: fk_RecebimentoPix_CodRecebimento_Recebimento |
| dbo.recebimentopixtef | codadmfinanceira | dbo.admfinanceira | FK: fk_recebimentopixtef_admfinanceira |
| dbo.recebimentopixtef | codempresa, codempresa, codcontafinanceira, codcontafinanceira | dbo.contafinanceira | FK: fk_recebimentopixtef_contafinanceira |
| dbo.recebimentopixtef | codformapagamento | dbo.formapagamento | FK: fk_recebimentopixtef_formapagamento |
| dbo.recebimentopixtef | codnatureza | dbo.natureza | FK: fk_recebimentopixtef_natureza |
| dbo.recebimentopixtef | codempresa, codempresa, codperiodocaixacancelamento, codperiodocaixacancelamento | dbo.periodocaixa | FK: fk_recebimentopixtef_periodocaixacancelamento |
| dbo.recebimentopixtef | codempresa, codempresa, codperiodocaixarecebimento, codperiodocaixarecebimento | dbo.periodocaixa | FK: fk_recebimentopixtef_periodocaixarecebimento |
| dbo.recebimentopixtef | codempresa, codempresa, codrecebimento, codrecebimento | dbo.recebimento | FK: fk_recebimentopixtef_recebimento |
| dbo.receitacliente | codcliente | dbo.cliente | FK: ChaveEstrangeira_ReceitaCliente.CodCliente |
| dbo.regiao | codtabelapreco | dbo.tabelapreco | FK: fk_regiao_tabelapreco |
| dbo.requisicaoordemservico | codunidademedida | dbo.unidademedida | FK: fk_requisicaoordemservico_unidademedida |
| dbo.retencaoicmsfretesaidaproduto | codempresa, codempresa, codsaidaproduto, codsaidaproduto | dbo.saidaproduto | FK: fk_retencaoicmsfretesaidaproduto_saidaproduto |
| dbo.saldoestoque | codlocalarmazenagem | dbo.localarmazenagem | FK: fk_saldoestoque_localarmazenagem |
| dbo.tabelapreco | codgrupovendedor | dbo.grupovendedor | FK: FK_TabelaPreco_GrupoVendedor |
| dbo.tesinteligente | codempresa, codempresa, codfilial, codfilial | dbo.filial | FK: fk_TesInteligente_Filial |
| dbo.tipooperacaodevolucao | codtabelapreco | dbo.tabelapreco | FK: fk_tipooperacaodevolucao_tabelapreco |
| dbo.tipooperacaosaida | codempresa, codempresa, codfilial, codfilial | dbo.filial | FK: fk_tipooperacaosaida_filial |
| dbo.tipooperacaosaida | codtabelapreco | dbo.tabelapreco | FK: fk_tipooperacaosaida_tabelapreco |
| dbo.valorparametro | codempresa, codempresa, codfilial, codfilial | dbo.filial | FK: fk_ValorParametro_Filial |
| dbo.veiculofretesaidaproduto | uf | dbo.estado | FK: fk_veiculofretesaidaproduto_estado |
| dbo.veiculofretesaidaproduto | codempresa, codempresa, codsaidaproduto, codsaidaproduto | dbo.saidaproduto | FK: fk_veiculofretesaidaproduto_saidaproduto |
| dbo.vendedor | codtabelapreco | dbo.tabelapreco | FK: fk_vendedor_tabelapreco |
| dbo.volumefretesaidaproduto | codempresa, codempresa, codsaidaproduto, codsaidaproduto | dbo.saidaproduto | FK: fk_volumefretesaidaproduto_saidaproduto |
| dicionario.projeto | coddiretorioprojeto | dicionario.diretorioprojeto | FK: fk_dicionario_projeto_dicionario_diretorioprojeto |
| escritafiscal.beneficiofiscalporcsticms | codbeneficiofiscal | escritafiscal.beneficiofiscal | FK: fk_BeneficioFiscalPorCstIcms_BeneficioFiscal |
| escritafiscal.beneficiofiscalporcsticms | csticmsid | escritafiscal.codigosituacaotributariaicms | FK: fk_BeneficioFiscalPorCstIcms_CodigoSituacaoTributariaICMS |
| escritafiscal.beneficiofiscalporcsticms | codgruponcm1 | escritafiscal.gruponcm1 | FK: fk_BeneficioFiscalPorCstIcms_GrupoNCM1 |
| escritafiscal.beneficiofiscalporcsticms | codgruponcm2 | escritafiscal.gruponcm2 | FK: fk_BeneficioFiscalPorCstIcms_GrupoNCM2 |
| escritafiscal.beneficiofiscalporcsticms | ncm | escritafiscal.nomenclaturacomummercosul | FK: fk_BeneficioFiscalPorCstIcms_NomenclaturaComumMercosul |
| escritafiscal.cancelamentodesacordoservicocte | desacordoservicocteid | escritafiscal.desacordoservicoconhecimentotransporte | FK: fk_CancelamentoDesacordoServicoCTe_DesacordoServicoCTeID |
| escritafiscal.cbsitemnotafiscal | codigoclassificacaotributariaid | escritafiscal.classificacaotributariaibscbs | FK: fk_cbsitemnotafiscal_classificacaotributariaibscbs |
| escritafiscal.cbsitemnotafiscal | codigosituacaotributariaid | escritafiscal.codigosituacaotributariaibscbs | FK: fk_cbsitemnotafiscal_codigosituacaotributariaibscbs |
| escritafiscal.cbsitemnotafiscal | itemnotafiscalid | escritafiscal.itemnotafiscal | FK: fk_escritafiscal_cbsitemnotafiscal_escritafiscal_itemnotafiscal |
| escritafiscal.classificacaotributariaibscbs | cstid | escritafiscal.codigosituacaotributariaibscbs | FK: fk_classificacaotributariaibscbs_codigosituacaotributariaibscbs |
| escritafiscal.conciliacaofinanceiranotafiscal | eventoregistroid | escritafiscal.eventonotafiscal | FK: fk_conciliacaofinanceiranotafiscal_eventonotafiscal |
| escritafiscal.conciliacaofinanceiranotafiscal | notafiscalid | escritafiscal.notafiscal | FK: fk_escritafiscal_conciliacaofinanceiranotafiscal_notafiscal |
| escritafiscal.contagemestoque | codigosituacaotributariaicmsid | escritafiscal.codigosituacaotributariaicms | FK: fk_ContagemEstoque_CodigoSituacaoTributariaICMS |
| escritafiscal.dadosnotafiscalservico | codlistaservico | escritafiscal.listaservico | FK: fk_escritafiscal_dadosnotafiscalservico_listaservico |
| escritafiscal.declaracaoimportacaonotafiscal | codigolocaldesembaraco | escritafiscal.recintoaduaneiro | FK: fk_DeclaracaoImportacaoNFe_CodigoLocalDesembaraco |
| escritafiscal.defensivoagricolanotafiscal | notafiscalid | escritafiscal.notafiscal | FK: fk_escritafiscal_defensivoagricolanotafiscal_notafiscal |
| escritafiscal.desacordoservicoconhecimentotransporte | conhecimentotransporteid | escritafiscal.conhecimentotransporte | FK: fk_DesacordoServicoConhecimentoTransporte_CTeID |
| escritafiscal.formapagamentoeletronico | formapagamentonotafiscalid | escritafiscal.formapagamentonotafiscal | FK: chk_FormaPagamentoEletronico_FormaPagamentoNotaFiscal |
| escritafiscal.guiatransitonotafiscal | notafiscalid | escritafiscal.notafiscal | FK: fk_escritafiscal_guiatransitonotafiscal_notafiscal |
| escritafiscal.historicoexportacaodfe | conhecimentotransporteid | escritafiscal.conhecimentotransporte | FK: fk_HistoricoExportacaoDFe_ConhecimentoTransporte |
| escritafiscal.historicoexportacaodfe | eventoconhecimentotransporteid | escritafiscal.eventoconhecimentotransporte | FK: fk_HistoricoExportacaoDFe_EventoConhecimentoTransporte |
| escritafiscal.historicoexportacaodfe | eventonotafiscalid | escritafiscal.eventonotafiscal | FK: fk_HistoricoExportacaoDFe_EventoNotaFiscal |
| escritafiscal.historicoexportacaodfe | inutilizacaoconhecimentotransporteid | escritafiscal.inutilizacaoconhecimentotransporte | FK: fk_HistoricoExportacaoDFe_InutilizacaoConhecimentoTransporte |
| escritafiscal.historicoexportacaodfe | notafiscalid | escritafiscal.notafiscal | FK: fk_HistoricoExportacaoDFe_NotaFiscal |
| escritafiscal.historicoexportacaodfe | manifestodestinatarioid | escritafiscal.notafiscalmanifestodestinatario | FK: fk_HistoricoExportacaoDFe_NotaFiscalManifestoDestinatario |
| escritafiscal.historicoexportacaodfe | notafiscalservicoid | escritafiscal.notafiscalservico | FK: fk_HistoricoExportacaoDFe_NotaFiscalServico |
| escritafiscal.historicoexportacaodfe | numeracaoinutilizadaid | escritafiscal.numeracaoinutilizadanotafiscal | FK: fk_HistoricoExportacaoDFe_NumeracaoInutilizadaNotaFiscal |
| escritafiscal.ibscbsmonofasicoitemnotafiscal | itemnotafiscalid | escritafiscal.itemnotafiscal | FK: fk_escritafiscal_ibscbsmonofasicoitemnotafiscal_itemnotafiscal |
| escritafiscal.ibscbsmonofasicoitemnotafiscal | codigoclassificacaotributariaid | escritafiscal.classificacaotributariaibscbs | FK: fk_ibscbsmonofasicoitemnotafiscal_classificacaotributariaibscbs |
| escritafiscal.ibscbsmonofasicoitemnotafiscal | codigosituacaotributariaid | escritafiscal.codigosituacaotributariaibscbs | FK: fk_ibscbsmonofasicoitemnotafiscal_codigosituacaotributariaibscb |
| escritafiscal.ibsitemnotafiscal | itemnotafiscalid | escritafiscal.itemnotafiscal | FK: fk_escritafiscal_ibsitemnotafiscal_escritafiscal_itemnotafiscal |
| escritafiscal.ibsitemnotafiscal | codigoclassificacaotributariaid | escritafiscal.classificacaotributariaibscbs | FK: fk_ibsitemnotafiscal_classificacaotributariaibscbs |
| escritafiscal.ibsitemnotafiscal | codigosituacaotributariaid | escritafiscal.codigosituacaotributariaibscbs | FK: fk_ibsitemnotafiscal_codigosituacaotributariaibscbs |
| escritafiscal.impostopiscofinsconhecimentotransporte | codigosituacaotributariacofins | escritafiscal.codigosituacaotributariapiscofins | FK: fk_impostopiscofinscte_codigosituacaotributariacofins |
| escritafiscal.impostopiscofinsconhecimentotransporte | codigosituacaotributariapis | escritafiscal.codigosituacaotributariapiscofins | FK: fk_impostopiscofinscte_codigosituacaotributariapis |
| escritafiscal.impostopiscofinsconhecimentotransporte | codnaturezabasecalculocofins | escritafiscal.naturezabasecalculopiscofins | FK: fk_impostopiscofinscte_codnaturezabasecalculocofins |
| escritafiscal.impostopiscofinsconhecimentotransporte | codnaturezabasecalculopis | escritafiscal.naturezabasecalculopiscofins | FK: fk_impostopiscofinscte_codnaturezabasecalculopis |
| escritafiscal.impostopiscofinsconhecimentotransporte | codnaturezafrete | escritafiscal.naturezafrete | FK: fk_impostopiscofinscte_codnaturezafrete |
| escritafiscal.impostopiscofinsconhecimentotransporte | conhecimentotransporteid | escritafiscal.conhecimentotransporte | FK: fk_impostopiscofinscte_conhecimentotransporteid |
| escritafiscal.impostoseletivoitemnotafiscal | itemnotafiscalid | escritafiscal.itemnotafiscal | FK: fk_escritafiscal_impostoseletivoitemnotafiscal_itemnotafiscal |
| escritafiscal.impostoseletivoitemnotafiscal | codigoclassificacaotributariaid | escritafiscal.classificacaotributariaibscbs | FK: fk_impostoseletivoitemnotafiscal_classificacaotributariaibscbs |
| escritafiscal.impostoseletivoitemnotafiscal | codigosituacaotributariaid | escritafiscal.codigosituacaotributariaibscbs | FK: fk_impostoseletivoitemnotafiscal_codigosituacaotributariaibscbs |
| escritafiscal.inventario | codcontagemestoque | escritafiscal.contagemestoque | FK: fk_EscritaFiscal_Inventario_ContagemEstoque |
| escritafiscal.inventario | codigosituacaotributariaicmsid | escritafiscal.codigosituacaotributariaicms | FK: fk_Inventario_CodigoSituacaoTributariaICMS |
| escritafiscal.itemcontagemestoque | codcontagemestoque | escritafiscal.contagemestoque | FK: fk_EscritaFiscal_ItemContagemEstoque_ContagemEstoque |
| escritafiscal.nfepagamentoantecipadoreferenciadanotafiscal | notafiscalid | escritafiscal.notafiscal | FK: fk_nfepagamentoantecipadoreferenciadanotafiscal_notafiscal |
| escritafiscal.origemcombustivelnotafiscal | detalhamentocombustivelnotafiscalid | escritafiscal.detalhamentocombustivelnotafiscal | FK: fk_OrigemCombustivelNotaFiscal_DetalhamentoCombustivelNF |
| escritafiscal.regraicmssaidaproduto | codbeneficiofiscal | escritafiscal.beneficiofiscal | FK: fk_EscritaFiscal_RegraIcmsSaidaProduto_BeneficioFiscal |
| escritafiscal.retencaotributoitemnotafiscal | itemnotafiscalid | escritafiscal.itemnotafiscal | FK: fk_retencaotributoitemnotafiscal_itemnotafiscalid |
| escritafiscal.segurocargamdf | codseguradora | escritafiscal.seguradora | FK: fk_EscritaFiscal_SeguroCargaMdf_Seguro |
| escritafiscal.seguroconhecimentotransporte | codseguradora | escritafiscal.seguradora | FK: fk_SeguroConhecimentoTransporte_Seguradora |
| escritafiscal.tipoconhecimentotransporte | codnaturezabasecalculocofins | escritafiscal.naturezabasecalculopiscofins | FK: fk_tipoconhecimentotransporte_codnaturezabasecalculocofins |
| escritafiscal.tipoconhecimentotransporte | codnaturezabasecalculopis | escritafiscal.naturezabasecalculopiscofins | FK: fk_tipoconhecimentotransporte_codnaturezabasecalculopis |
| escritafiscal.tipoconhecimentotransporte | codnaturezafrete | escritafiscal.naturezafrete | FK: fk_tipoconhecimentotransporte_codnaturezafrete |
| escritafiscal.tipoconhecimentotransporte | cstpiscofins | escritafiscal.codigosituacaotributariapiscofins | FK: fk_tipoconhecimentotransporte_cstpìscofins |
| escritafiscal.tiponotafiscalservico | codlistaservico | escritafiscal.listaservico | FK: fk_escritafiscal_tiponotafiscalservico_listaservico |
| escritafiscal.tributacaoprodutovendaibscbs | tributacaoprodutoid | escritafiscal.tributacaoproduto | FK: fk_escritafiscal_tributacaoprodutovendaibscbs_tributacaoproduto |
| escritafiscal.tributacaoprodutovendaibscbs | codigoclassificacaocreditopresumidoid | escritafiscal.classificacaocreditopresumidoibscbs | FK: fk_tributacaoprodutovendaibscbs_classificacaocreditopresumidoib |
| escritafiscal.tributacaoprodutovendaibscbs | codigoclassificacaotributariaid | escritafiscal.classificacaotributariaibscbs | FK: fk_tributacaoprodutovendaibscbs_classificacaotributariaibscbs |
| escritafiscal.tributacaoprodutovendaibscbs | codigosituacaotributariaid | escritafiscal.codigosituacaotributariaibscbs | FK: fk_tributacaoprodutovendaibscbs_codigosituacaotributariaibscbs |
| estoque.desagregacaoproduto | codprodutomestre | estoque.composicaoproduto | FK: FK_ComposicaoProduto_CodProdutoMestre |
| estoque.desagregacaoproduto | codmotivocancelamentodesagregacaoproduto | estoque.motivocancelamentodesagregacaoproduto | FK: FK_DesagregacaoProduto_CodMotivoCancelamentoDesagregacao |
| financeiro.acaoremessapagarpermitidaporsituacaotitulo | codacaoremessabancariapagar | financeiro.acaoremessabancariapagar | FK: FK_AcaoRemessaPorSituacaoTitulo_AcaoRemessaBancariaPagar |
| financeiro.acaoremessapagarpermitidaporsituacaotitulo | codsituacaotitulobancario | financeiro.situacaotitulobancario | FK: FK_AcaoRemessaPorSituacaoTitulo_SituacaoTituloBancario |
| financeiro.acaoretornobancariopagar | codsituacaotitulobancario | financeiro.situacaotitulobancario | FK: FK_AcaoRetornoBancarioPagar_SituacaoTituloBancario |
| financeiro.borderopagamento | codacaoremessabancariapagar | financeiro.acaoremessabancariapagar | FK: FK_BorderoPagamento_AcaoRemessaBancariaPagar |
| financeiro.borderopagamento | codcontratobancariopagamento | financeiro.contratobancariopagamento | FK: FK_BorderoPagamento_ContratoBancarioPagamento |
| financeiro.cancelamentoborderopagamento | codempresa, codempresa, codborderopagamento, codborderopagamento | financeiro.borderopagamento | FK: FK_CancelamentoBorderoPagamento_BorderoPagamento |
| financeiro.cancelamentoborderopagamento | codmotivocancelamentoborderopagamento | financeiro.motivocancelamentoborderopagamento | FK: FK_CancelamentoBorderoPagamento_MotivoCancelamentoBordero |
| financeiro.cancelamentofaturamentocontapagar | codempresa, codempresa, codfaturamento, codfaturamento | financeiro.faturamentocontapagar | FK: FK_CancelamentoFaturamentoContaPagar_FaturamentoContaPagar |
| financeiro.cancelamentofaturamentocontapagar | codmotivocancelamentofaturamento | financeiro.motivocancelamentofaturamentocontapagar | FK: FK_CancelamentoFaturamentoContaPagar_MotivoCancelamento |
| financeiro.cancelamentofaturamentocontareceber | codempresa, codempresa, codfaturamento, codfaturamento | financeiro.faturamentocontareceber | FK: FK_CancelamentoFaturamentoContaReceber_FaturamentoContaReceber |
| financeiro.cancelamentofaturamentocontareceber | codmotivocancelamentofaturamento | financeiro.motivocancelamentofaturamentocontareceber | FK: FK_CancelamentoFaturamentoContaReceber_MotivoCancelamento |
| financeiro.cancelamentorenegociacaocontapagar | codmotivocancelamentorenegociacao | financeiro.motivocancelamentorenegociacaocontapagar | FK: FK_CancelamentoRenegociacaoContaPagar_MotivoCancelamento |
| financeiro.cancelamentorenegociacaocontapagar | codempresa, codempresa, codrenegociacao, codrenegociacao | financeiro.renegociacaocontapagar | FK: FK_CancelamentoRenegociacaoContaPagar_RenegociacaoContaPagar |
| financeiro.cancelamentorenegociacaocontareceber | codmotivocancelamentorenegociacao | financeiro.motivocancelamentorenegociacaocontareceber | FK: FK_CancelamentoRenegociacaoContaReceber_MotivoCancelamento |
| financeiro.cancelamentorenegociacaocontareceber | codempresa, codempresa, codrenegociacao, codrenegociacao | financeiro.renegociacaocontareceber | FK: FK_CancelamentoRenegociacaoContaReceber_Renegociacao |
| financeiro.contapagarocorrenciabancaria | codacaoremessabancariapagar | financeiro.acaoremessabancariapagar | FK: FK_ContaPagarOcorrenciaBancaria_AcaoRemessaBancariaPagar |
| financeiro.contapagarocorrenciabancaria | codacaoretornobancariopagar | financeiro.acaoretornobancariopagar | FK: FK_ContaPagarOcorrenciaBancaria_AcaoRetornoBancarioPagar |
| financeiro.contapagarocorrenciabancaria | codempresa, codempresa, codborderopagamento, codborderopagamento | financeiro.borderopagamento | FK: FK_ContaPagarOcorrenciaBancaria_BorderoPagamento |
| financeiro.contapagarocorrenciabancaria | codcontratobancariopagamento | financeiro.contratobancariopagamento | FK: FK_ContaPagarOcorrenciaBancaria_ContratoBancarioPagamento |
| financeiro.contapagarocorrenciabancaria | codsituacaotitulobanco | financeiro.situacaotitulobancario | FK: FK_ContaPagarOcorrenciaBancaria_SituacaoTituloBancario |
| financeiro.contareceberocorrenciabancaria | codempresa, codempresa, codcontratobancariocobranca, codcontratobancariocobranca | financeiro.contratobancariocobranca | FK: FK_ContaReceberOcorrenciaBancaria_ContratoBancarioCobranca |
| financeiro.contratobancariopagamento | codacaoremessapagamentopadrao | financeiro.acaoremessabancariapagar | FK: FK_ContratoBancarioPagamento_AcaoRemessaBancariaPagar |
| financeiro.contratobancariopagamentoacao | codacaoremessabancariapagar | financeiro.acaoremessabancariapagar | FK: FK_ContratoBancarioPagamentoAcao_AcaoRemessaBancariaPagar |
| financeiro.contratobancariopagamentoacao | codcontratobancariopagamento | financeiro.contratobancariopagamento | FK: FK_ContratoBancarioPagamentoAcao_ContratoBancarioPagamento |
| financeiro.faturamentocontapagargerada | codempresa, codempresa, codfaturamento, codfaturamento | financeiro.faturamentocontapagar | FK: FK_FaturamentoContaPagarGerada_FaturamentoContaPagar |
| financeiro.faturamentocontapagarorigem | codempresa, codempresa, codfaturamento, codfaturamento | financeiro.faturamentocontapagar | FK: FK_FaturamentoContaPagarOrigem_FaturamentoContaPagar |
| financeiro.faturamentocontarecebergerada | codempresa, codempresa, codfaturamento, codfaturamento | financeiro.faturamentocontareceber | FK: FK_FaturamentoContaReceberGerada_FaturamentoContaReceber |
| financeiro.faturamentocontareceberorigem | codempresa, codempresa, codfaturamento, codfaturamento | financeiro.faturamentocontareceber | FK: FK_FaturamentoContaReceberOrigem_FaturamentoContaReceber |
| financeiro.filialintegradoracarteiradigital | codintegradoracarteiradigital | financeiro.integradoracarteiradigital | FK: fk_financeiro_filialintegradoracarteiradigital_financeiro_integ |
| financeiro.historicooperacaocarteiradigital | codmovimentocarteiradigital | financeiro.movimentocarteiradigital | FK: fk_financeiro_historicooperacaocarteiradigital_financeiro_movim |
| financeiro.itemborderopagamento | codempresa, codempresa, codborderopagamento, codborderopagamento | financeiro.borderopagamento | FK: FK_ItemBorderoPagamento_BorderoPagamento |
| financeiro.movimentocarteiradigital | codintegradoracarteiradigital | financeiro.integradoracarteiradigital | FK: fk_financeiro_movimentocarteiradigital_financeiro_integradoraca |
| financeiro.movimentocarteiradigital | codsmartpos | financeiro.smartpos | FK: fk_financeiro_movimentocarteiradigital_financeiro_smartpos |
| financeiro.ocorrenciaremessabancopagamento | codacaoremessabancariapagar | financeiro.acaoremessabancariapagar | FK: FK_OcorrenciaRemessaBancoPagamento_AcaoRemessaBancariaPagar |
| financeiro.ocorrenciaretornobancopagamento | codacaoretornobancariopagar | financeiro.acaoretornobancariopagar | FK: FK_OcorrenciaRetornoBancoPagamento_AcaoRetornoBancarioPagar |
| financeiro.renegociacaocontapagargerada | codempresa, codempresa, codrenegociacao, codrenegociacao | financeiro.renegociacaocontapagar | FK: FK_RenegociacaoContaPagarGerada_RenegociacaoContaPagar |
| financeiro.renegociacaocontapagarorigem | codempresa, codempresa, codrenegociacao, codrenegociacao | financeiro.renegociacaocontapagar | FK: FK_RenegociacaoContaPagarOrigem_RenegociacaoContaPagar |
| financeiro.renegociacaocontarecebergerada | codempresa, codempresa, codrenegociacao, codrenegociacao | financeiro.renegociacaocontareceber | FK: FK_RenegociacaoContaReceberGerada_RenegociacaoContaReceber |
| financeiro.renegociacaocontareceberorigem | codempresa, codempresa, codrenegociacao, codrenegociacao | financeiro.renegociacaocontareceber | FK: FK_RenegociacaoContaReceberOrigem_RenegociacaoContaReceber |
| financeiro.smartpos | codintegradoracarteiradigital | financeiro.integradoracarteiradigital | FK: fk_financeiro_smartpos_financeiro_integradoracarteiradigital |
| financeiro.taxaintegradoracarteiradigital | codintegradoracarteiradigital | financeiro.integradoracarteiradigital | FK: fk_financeiro_taxaintegradoracarteiradigital_financeiro_integra |
| folhalite.itemfaixairpf | codfaixairpf | folhalite.faixairpf | FK: fk_folhalite_itemfaixairpf_folhalite_faixairpf |
| forcavenda.agrupamentoclientetributacao | codempresa, codempresa, codtipopedidovenda, codtipopedidovenda | forcavenda.tipopedidovenda | FK: fk_forcavenda_agrupamentoclientetributacao_tipopedidovenda |
| forcavenda.rotavendedor | codrota | forcavenda.rota | FK: fk_rotavendedor_rota |
| forcavenda.tributacaoproduto | agrupamentoclientetributacaoid | forcavenda.agrupamentoclientetributacao | FK: ChaveEstrangeira_ForcaVenda_TributacaoProduto_AgrupamentoClient |
| forcavenda.tributacaoproduto | formulasicmsid | forcavenda.formulasicms | FK: ChaveEstrangeira_ForcaVenda_TributacaoProduto_FormulasIcms |
| forcavenda.tributacaoproduto | formulasipiid | forcavenda.formulasipi | FK: ChaveEstrangeira_ForcaVenda_TributacaoProduto_FormulasIpi |
| pcp.acessoregraanaliseproducao | codregraanaliseproducao | pcp.regraanaliseproducao | FK: fk_pcp_acessoregraanaliseproducao_pcp_regraanaliseproducao |
| pcp.acessoregraanaliseprodutoproducao | codregraanaliseprodutoproducao | pcp.regraanaliseprodutoproducao | FK: fk_pcp_acessoregraanaliseprodutoproducao_pcp_regraanaliseprodut |
| pcp.acessoregraanaliseprodutoproducaolote | codregraanaliseprodutoproducaolote | pcp.regraanaliseprodutoproducaolote | FK: fk_pcp_acessoregraanaliseprodutoproducaolote_pcp_regraanalisepr |
| pecuaria.animal | eventoreprodutivoid | pecuaria.evento | FK: FK_Pecuaria_Animal_Evento |
| pecuaria.evento | codlancamentoeventoemlote | pecuaria.lancamentoeventoemlote | FK: FK_Pecuaria_Evento_CodLancamentoEventoEmLote |
| pecuaria.lancamentoeventoemlote | codmotivocancelamento | pecuaria.motivocancelamentoevento | FK: FK_LancamentoEventoEmLote_CodMovimentoCancelamento |
| venda.categoriacanalvenda | codcanalvenda | venda.canalvenda | FK: fk_venda_categoriacanalvenda_venda_canalvenda |
| venda.categoriacanalvenda | codcategoriacanalvendapai | venda.categoriacanalvenda | FK: fk_venda_categoriacanalvenda_venda_categoriacanalvenda |
| venda.defensivoagricola | vendaid | venda.venda | FK: fk_venda_defensivoagricola_venda_venda |
| venda.enderecoentregacanalvenda | codempresa, codempresa, codpedidocanalvenda, codpedidocanalvenda | venda.pedidocanalvenda | FK: fk_venda_enderecoentregacanalvenda_venda_pedidocanalvenda |
| venda.filialcanalvenda | codcanalvenda | venda.canalvenda | FK: fk_venda_filialcanalvenda_venda_canalvenda |
| venda.filialpromocao | scanntechid | venda.scanntech | FK: ChaveEstrangeira_Venda_FilialPromocao_Scanntech |
| venda.guiatransito | vendaid | venda.venda | FK: fk_venda_guiatransito_venda_venda |
| venda.observacaonotafiscal | vendaid | venda.venda | FK: fk_observacaonotafiscal_venda |
| venda.pagamentocanalvenda | codempresa, codempresa, codpedidocanalvenda, codpedidocanalvenda | venda.pedidocanalvenda | FK: fk_venda_pagamentocanalvenda_venda_pedidocanalvenda |
| venda.pedidocanalvenda | codcanalvenda | venda.canalvenda | FK: fk_venda_pedidocanalvenda_venda_canalvenda |
| venda.pedidocanalvenda | vendaid | venda.venda | FK: fk_venda_pedidocanalvenda_venda_venda |
| venda.pedidojsoncanalvenda | codempresa, codempresa, codpedidocanalvenda, codpedidocanalvenda | venda.pedidocanalvenda | FK: fk_venda_pedidojsoncanalvenda_venda_pedidocanalvenda |
| venda.precovendaprodutocanalvenda | codcanalvenda | venda.canalvenda | FK: fk_venda_precovendaprodutocanalvenda_venda_canalvenda |
| venda.produtocanalvenda | codcorcanalvenda | venda.corcanalvenda | FK: fk_venda_produtocanalvenda_venda_corcanalvenda |
| venda.produtocanalvenda | codpotenciacanalvenda | venda.potenciacanalvenda | FK: fk_venda_produtocanalvenda_venda_potenciacanalvenda |
| venda.produtocanalvenda | codsaborcanalvenda | venda.saborcanalvenda | FK: fk_venda_produtocanalvenda_venda_saborcanalvenda |
| venda.produtocanalvenda | codtamanhocanalvenda | venda.tamanhocanalvenda | FK: fk_venda_produtocanalvenda_venda_tamanhocanalvenda |
| venda.produtocanalvenda | codvoltagemcanalvenda | venda.voltagemcanalvenda | FK: fk_venda_produtocanalvenda_venda_voltagemcanalvenda |
| venda.rastreamentocanalvenda | codempresa, codempresa, codpedidocanalvenda, codpedidocanalvenda | venda.pedidocanalvenda | FK: fk_venda_rastreamentocanalvenda_venda_pedidocanalvenda |
| venda.vinculocategoriaprodutocanalvenda | codcanalvenda | venda.canalvenda | FK: fk_venda_vinculocategoriaprodutocanalvenda_venda_canalvenda |
| venda.vinculocategoriaprodutocanalvenda | codcategoriacanalvenda | venda.categoriacanalvenda | FK: fk_venda_vinculocategoriaprodutocanalvenda_venda_categoriacanal |
| venda.vinculogrupoprodutocanalvenda | codcanalvenda | venda.canalvenda | FK: fk_venda_vinculogrupoprodutocanalvenda_venda_canalvenda |
| venda.vinculogrupoprodutocanalvenda | codcategoriacanalvenda | venda.categoriacanalvenda | FK: fk_venda_vinculogrupoprodutocanalvenda_venda_categoriacanalvend |

## Leitura funcional consolidada
- `dbo` concentra o n?cleo do Data7: OS, cliente, t?tulos, cadastros e apoio mestre.
- `venda` concentra a ponte comercial entre OS e fiscal.
- `escritafiscal` ? a fonte fiscal oficial de servi?o e produto.
- `financeiro` ? apoio de cobran?a, remessa, renegocia??o e integra??es, n?o a base mestra de t?tulos.
- `contabil`, `pcp`, `estoque`, `compras`, `folhalite`, `agricultura`, `pecuaria`, `hotel`, `frenteloja` e afins s?o dom?nios especializados e devem ser tratados por m?dulo, n?o por tabela isolada.

## Pontos confi?veis para an?lise e dashboard
- OS: `dbo.ordemservico`
- Venda: `venda.venda`
- Fiscal de servi?o: `escritafiscal.notafiscalservico`
- Fiscal de produto: `escritafiscal.notafiscal`
- Cliente: `dbo.cliente`
- Grupo: `dbo.grupocliente`
- Receb?veis: `dbo.contareceber`
- Placa: `dbo.ordemservico.placa` / `placa_final` como apoio derivado

## Pontos arriscados
- Assumir taxonomia 1:1 entre grupo operacional e fiscal.
- Usar `financeiro.*` como base mestra de t?tulos.
- Tratar placa como origem de faturamento.
- Misturar `dataemissao` fiscal com datas operacionais.
- Interpretar `reltuples` como contagem exata de linhas.

## Pr?ximas a??es recomendadas
1. Transformar este invent?rio em refer?ncia fixa do projeto.
2. Auditar apenas os schemas relevantes para cada sprint, sem inferir campos de outros m?dulos.
3. Para dashboards, usar somente as bases oficiais e as rela??es documentadas no contrato can?nico.
4. Em qualquer novo indicador, validar primeiro a tabela, a chave e a data oficial no PostgreSQL.