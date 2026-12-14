# Dragon's Lair FMV v01: cambio automatico delle immagini REU sul RAD Expansion Unit (firmware RAD-DL).
#   python patch_prg.py <PRG originale> <PRG modificato>
# Nella schermata "carica DrL-NN-xxxx.reu" il gioco chiamava warte_auf_taste ($17EE) e poi
# rileggeva la REU (jmp $0939). Questa patch mette al posto di quella jsr una routine (in coda al
# programma, $631C) che chiede il file al RAD e aspetta che sia caricato; se il RAD non c'è, non
# risponde o non trova il file, chiama warte_auf_taste come prima.
import sys

LOAD = 0x0801
HOOK = 0x192F            # jsr warte_auf_taste dopo "lda #21 / sta $05FD"
WAIT = 0x17EE            # warte_auf_taste
END = 0x631B             # ultimo byte del PRG originale
ORG = END + 1
DL_DATEI = 0x55          # numero della parte richiesta
OPT_SID = 0x6A           # DL_Option+1: 0=6581 1=8580 2=FPGA 3=Ultimate Audio (usa FPGA)
SID = [0x6288, 0x628C, 0x6290, 0x6294]   # DL_menue_lookup_sid_1..4
TIMEOUT_HI = 22          # circa 30 s di attesa massima

# codice: lista di (mnemonico, modo, operando); etichette come stringhe "nome:"
OPC = {
    ('lda', 'imm'): 0xA9, ('lda', 'zp'): 0xA5, ('lda', 'abs'): 0xAD, ('lda', 'absx'): 0xBD,
    ('sta', 'abs'): 0x8D, ('ldx', 'zp'): 0xA6, ('ldx', 'imm'): 0xA2, ('ldy', 'imm'): 0xA0,
    ('cmp', 'imm'): 0xC9, ('cmp', 'zp'): 0xC5, ('cmp', 'abs'): 0xCD,
    ('cpx', 'imm'): 0xE0, ('cpy', 'imm'): 0xC0, ('inx', 'imp'): 0xE8, ('dex', 'imp'): 0xCA, ('iny', 'imp'): 0xC8,
    ('dec', 'abs'): 0xCE, ('beq', 'rel'): 0xF0, ('bne', 'rel'): 0xD0,
    ('jmp', 'abs'): 0x4C, ('rts', 'imp'): 0x60,
}
SIZE = {'imm': 2, 'zp': 2, 'abs': 3, 'absx': 3, 'rel': 2, 'imp': 1}

PROG = [
    'start:',
    # stessa parte chiesta di nuovo subito dopo un caricamento riuscito: il file sulla SD non e' quello
    # giusto. Niente giro infinito: schermata col tasto (premendolo si riprova una volta).
    ('lda', 'zp', DL_DATEI), ('cmp', 'abs', 'v_last'), ('bne', 'rel', 'first'),
    ('jmp', 'abs', 'fail'),
    'first:',
    # RAD-DL presente? $DF1F deve valere $52/$5A/$EE per 8 letture di fila
    ('ldx', 'imm', 8),
    'chk:',
    ('lda', 'abs', 0xDF1F),
    ('cmp', 'imm', 0x52), ('beq', 'rel', 'chk_ok'),
    ('cmp', 'imm', 0x5A), ('beq', 'rel', 'chk_ok'),
    ('cmp', 'imm', 0xEE), ('beq', 'rel', 'chk_ok'),
    ('jmp', 'abs', WAIT),           # nessun RAD-DL: come prima
    'chk_ok:',
    ('dex', 'imp', None),
    ('bne', 'rel', 'chk'),
    'req:',
    # richiesta: $A5 in $DF1F, poi numero + 4 caratteri del tipo in $DF1E
    ('lda', 'imm', 0xA5), ('sta', 'abs', 0xDF1F),
    ('lda', 'zp', DL_DATEI), ('sta', 'abs', 0xDF1E), ('sta', 'abs', 'v_last'),
    ('ldx', 'zp', OPT_SID),
    ('lda', 'absx', SID[0]), ('sta', 'abs', 0xDF1E),
    ('lda', 'absx', SID[1]), ('sta', 'abs', 0xDF1E),
    ('lda', 'absx', SID[2]), ('sta', 'abs', 0xDF1E),
    ('lda', 'absx', SID[3]), ('sta', 'abs', 0xDF1E),
    ('lda', 'imm', 0), ('sta', 'abs', 'v_lo'), ('sta', 'abs', 'v_mid'),
    ('lda', 'imm', TIMEOUT_HI), ('sta', 'abs', 'v_hi'),
    ('ldx', 'imm', 0), ('ldy', 'imm', 0),
    'loop:',
    # mentre il RAD legge la SD il bus e' libero: si accetta la risposta solo dopo 32 letture uguali
    ('lda', 'abs', 0xDF1E), ('cmp', 'zp', DL_DATEI), ('bne', 'rel', 'miss'),
    ('lda', 'abs', 0xDF1F),
    ('cmp', 'imm', 0x5A), ('bne', 'rel', 'not_ok'),
    ('ldx', 'imm', 0), ('iny', 'imp', None), ('cpy', 'imm', 32), ('bne', 'rel', 'tick'),
    ('rts', 'imp', None),           # caricata: il chiamante salta a REU_header_lesen
    'not_ok:',
    ('cmp', 'imm', 0xEE), ('bne', 'rel', 'miss'),
    ('ldy', 'imm', 0), ('inx', 'imp', None), ('cpx', 'imm', 32), ('bne', 'rel', 'tick'),
    ('jmp', 'abs', 'fail'),         # file non trovato: si carica a mano come prima
    'miss:',
    ('ldx', 'imm', 0), ('ldy', 'imm', 0),
    'tick:',
    ('dec', 'abs', 'v_lo'), ('bne', 'rel', 'loop'),
    ('dec', 'abs', 'v_mid'), ('bne', 'rel', 'loop'),
    ('dec', 'abs', 'v_hi'), ('bne', 'rel', 'loop'),
    'fail:',                        # tempo scaduto, file non trovato o ripetuto
    ('lda', 'imm', 0xFF), ('sta', 'abs', 'v_last'),
    ('jmp', 'abs', WAIT),
    'v_lo:', ('byte', 0), 'v_mid:', ('byte', 0), 'v_hi:', ('byte', 0), 'v_last:', ('byte', 0xFF),
]


def assemble(prog, org):
    labels, pc = {}, org
    for it in prog:
        if isinstance(it, str):
            labels[it[:-1]] = pc
        elif it[0] == 'byte':
            pc += 1
        else:
            pc += SIZE[it[1]]
    out, pc = bytearray(), org
    for it in prog:
        if isinstance(it, str):
            continue
        if it[0] == 'byte':
            out.append(it[1]); pc += 1; continue
        m, mode, op = it
        v = labels[op] if isinstance(op, str) else op
        out.append(OPC[(m, mode)])
        if mode in ('imm', 'zp'):
            out.append(v & 0xFF)
        elif mode in ('abs', 'absx'):
            out += bytes([v & 0xFF, v >> 8])
        elif mode == 'rel':
            d = v - (pc + 2)
            assert -128 <= d <= 127, (m, op, d)
            out.append(d & 0xFF)
        pc += SIZE[mode]
    return bytes(out), labels


def main(src, dst):
    d = bytearray(open(src, 'rb').read())
    assert d[0] | d[1] << 8 == LOAD, 'indirizzo di caricamento diverso'
    assert LOAD + len(d) - 3 == END, 'PRG di lunghezza diversa: versione diversa del gioco?'
    o = lambda a: a - LOAD + 2
    assert d[o(HOOK) - 5:o(HOOK) + 6] == bytes.fromhex('a9158dfd0520ee174c3909'), 'punto di aggancio diverso'
    assert d[o(SID[0]):o(SID[0]) + 16] == b'68FF55PP88GG10AA', 'tabelle SID diverse'
    code, labels = assemble(PROG, ORG)
    d[o(HOOK) + 1] = ORG & 0xFF
    d[o(HOOK) + 2] = ORG >> 8
    d += code
    open(dst, 'wb').write(d)
    print('routine a $%04X-$%04X (%d byte), jsr a $%04X ora punta lì' % (ORG, ORG + len(code) - 1, len(code), HOOK))
    return code, labels


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
