from engine_regras.coletor_aprendizado import ColetorAprendizado

coletor = ColetorAprendizado("aprendizado")

coletor.registrar_match_ok(
    arquivo_ofx="OFX 270326.ofx",
    txid=101,
    descricao_original="PIX EMITIDO OUTRA IF - PAGAMENTO PIX ***.656.981-** WERLEY ADIANTAMENTO - PIX",
    valor="850,00",
    data_lancamento="27/03/2026",
    conta="SICOOB WAGNER",
    rule_id="R066",
    tipo_id="4",
    categoria_id="128352",
    fornecedor_id="12298",
    centro_id="1655",
    forma_pagamento="1",
)

coletor.registrar_sem_regra(
    arquivo_ofx="OFX 270326.ofx",
    txid=102,
    descricao_original="PIX EMITIDO OUTRA IF - PAGAMENTO PIX ***.999.111-** REMILSON PREPARADOR 24/03 A 28/03 - PIX",
    valor="700,00",
    data_lancamento="27/03/2026",
    conta="SICOOB WAGNER",
)

coletor.registrar_manual_confirmado(
    arquivo_ofx="OFX 270326.ofx",
    txid=103,
    descricao_original="PIX EMITIDO OUTRA IF - PAGAMENTO PIX ***.123.456-** YURY PREPARADOR 10/03 A 14/03 - PIX",
    valor="650,00",
    data_lancamento="27/03/2026",
    conta="SICOOB WAGNER",
    tipo_id="4",
    categoria_id="128352",
    fornecedor_id="53602",
    centro_id="1657",
    forma_pagamento="1",
    observacao="classificado manualmente no Cashtrack",
)

print("Teste concluído.")