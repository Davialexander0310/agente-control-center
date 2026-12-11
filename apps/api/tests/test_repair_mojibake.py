from scripts.repair_mojibake import repair_cp437_mojibake


def test_repairs_cp437_decoded_utf8_portuguese_text():
    assert repair_cp437_mojibake("execu├º├úo") == "execução"


def test_leaves_correct_utf8_unchanged():
    assert repair_cp437_mojibake("Ciclo de execução concluído") == "Ciclo de execução concluído"


def test_leaves_unrelated_text_unchanged():
    assert repair_cp437_mojibake("Agente Hermes") == "Agente Hermes"


def test_leaves_invalid_byte_sequences_unchanged():
    assert repair_cp437_mojibake("texto ├") == "texto ├"


def test_handles_none():
    assert repair_cp437_mojibake(None) is None
