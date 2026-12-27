# Dragon's Lair FMV v01: cambio automatico delle immagini REU sul RAD Expansion Unit (firmware RAD-DL).
#   python patch_prg_black.py <PRG originale> <PRG modificato>
# Nella schermata "carica DrL-NN-xxxx.reu" il gioco chiamava warte_auf_taste ($17EE) e poi
# rileggeva la REU (jmp $0939). Questa patch mette al posto di quella jsr una routine (in coda al
# programma, $631C) che chiede il file al RAD e aspetta che sia caricato; se il RAD non c'è, non
# risponde o non trova il file, chiama warte_auf_taste come prima.
#
# v1.1 (2026-12-19): sorveglianza dopo il cambio. Sul C64 vero, qualche volta il processore si perdeva
# nei 0,19 s fra il cambio e la partenza del video (schermo blu vuoto, bordo azzurro). Ora:
#   - l'interrupt di raster e' spento durante il cambio (il player lo riaccende da solo);
#   - dopo la risposta del RAD si aspetta circa 1/4 s prima di rileggere la REU;
#   - il timer B del CIA 2 genera NMI: se il video non parte entro circa 1,3 s il caricamento riparte da
#     DL_neue_Datei_laden_manuell (al massimo MAX_RIPR volte). sampleplayer_start spegne la sorveglianza
#     da solo (lda #$7f / sta $dd0d);
#   - alla richiesta successiva, al posto del tipo SID si manda $01, PC basso, PC alto, numero di riprese:
#     il firmware non accetta quei byte come tipo, tiene quello in uso e li scrive in RAD/dl-log.txt.
#
# v1.1 Black (2026-12-27): schermo nero durante il cambio.
#   - la richiesta al RAD parte all'inizio di REU_nicht_ok ($185A), prima che il gioco scriva il testo; se va bene si
#     salta direttamente a REU_header_lesen, altrimenti il gioco disegna la schermata e aspetta il tasto come l'originale;
#   - il VIC-II resta spento (bit DEN di $D011 = 0, bordo nero) da DL_neue_Datei_laden_manuell alla partenza del video;
#   - warte_auf_taste riaccende lo schermo: ogni messaggio che aspetta un tasto si vede sempre.
import sys

LOAD = 0x0801
HOOK = 0x185A            # jsr che scrive il titolo della schermata "REU content required"
TITOLO = 0x1A41          # la routine che chiamava
LEGGI = 0x0939           # REU_header_lesen
BUIO = [(0x5C3D, 'a91b8d11d0', 1, 0x0B),   # DL_neue_Datei_laden_manuell: schermo spento...
        (0x5C4D, 'a90e8d20d0', 1, 0x00),   # ...e bordo nero
        (0x0CA4, 'a91b8d11d0', 1, 0x0B)]   # player_start: resta spento finche' non parte la grafica ($0E78)
WAIT = 0x17EE            # warte_auf_taste
END = 0x631B             # ultimo byte del PRG originale
ORG = END + 1
DL_DATEI = 0x55          # numero della parte richiesta
OPT_SID = 0x6A           # DL_Option+1: 0=6581 1=8580 2=FPGA 3=Ultimate Audio (usa FPGA)
SID = [0x6288, 0x628C, 0x6290, 0x6294]   # DL_menue_lookup_sid_1..4
TIMEOUT_HI = 22          # circa 30 s di attesa massima
RELOAD = 0x5C2E          # DL_neue_Datei_laden_manuell: modo testo, colori, poi player_neustart
WAIT_END = 0x1848        # primo byte dopo warte_auf_taste
WD_TICKS = 20            # NMI ogni 65,5 ms: circa 1,3 s
MAX_RIPR = 5
ZP_DA, ZP_N = 0x54, 0x29  # DL_Raum ... DL_Tode_Lo
BUF = 0x6700             # memoria libera fra il programma e $6800

# codice: lista di (mnemonico, modo, operando); etichette come stringhe "nome:"
OPC = {
    ('lda', 'imm'): 0xA9, ('lda', 'zp'): 0xA5, ('lda', 'abs'): 0xAD, ('lda', 'absx'): 0xBD,
    ('sta', 'abs'): 0x8D, ('ldx', 'zp'): 0xA6, ('ldx', 'imm'): 0xA2, ('ldy', 'imm'): 0xA0,
    ('cmp', 'imm'): 0xC9, ('cmp', 'zp'): 0xC5, ('cmp', 'abs'): 0xCD,
    ('cpx', 'imm'): 0xE0, ('cpy', 'imm'): 0xC0, ('inx', 'imp'): 0xE8, ('dex', 'imp'): 0xCA, ('iny', 'imp'): 0xC8,
    ('dec', 'abs'): 0xCE, ('beq', 'rel'): 0xF0, ('bne', 'rel'): 0xD0,
    ('jmp', 'abs'): 0x4C, ('rts', 'imp'): 0x60,
    ('sta', 'zp'): 0x85, ('inc', 'abs'): 0xEE, ('bcc', 'rel'): 0x90, ('bcs', 'rel'): 0xB0,
    ('pha', 'imp'): 0x48, ('pla', 'imp'): 0x68, ('txa', 'imp'): 0x8A, ('tax', 'imp'): 0xAA, ('tsx', 'imp'): 0xBA,
    ('txs', 'imp'): 0x9A, ('sei', 'imp'): 0x78, ('cld', 'imp'): 0xD8, ('rti', 'imp'): 0x40, ('jsr', 'abs'): 0x20,
    ('lda', 'zpx'): 0xB5, ('sta', 'zpx'): 0x95, ('sta', 'absx'): 0x9D, ('bpl', 'rel'): 0x10,
    ('dey', 'imp'): 0x88, ('ldx', 'abs'): 0xAE, ('ldy', 'zp'): 0xA4, ('stx', 'abs'): 0x8E,
}
SIZE = {'zpx': 2, 'imm': 2, 'zp': 2, 'abs': 3, 'absx': 3, 'rel': 2, 'imp': 1}

PROG = [
    'start:',
    ('lda', 'imm', 0x0B), ('sta', 'abs', 0xD011),          # VIC-II spento, tutto nero
    ('lda', 'imm', 0x00), ('sta', 'abs', 0xD020),
    # sorveglianza spenta e interrupt di raster spento finche' il player non li rimette
    ('lda', 'imm', 0x7F), ('sta', 'abs', 0xDD0D),
    ('lda', 'imm', 0x00), ('sta', 'abs', 0xD01A),
    ('lda', 'imm', 0x0F), ('sta', 'abs', 0xD019),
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
    ('jmp', 'abs', TITOLO),         # nessun RAD-DL: schermata e tasto come prima
    'chk_ok:',
    ('dex', 'imp', None),
    ('bne', 'rel', 'chk'),
    'req:',
    # richiesta: $A5 in $DF1F, poi numero + 4 caratteri del tipo in $DF1E
    ('lda', 'imm', 0xA5), ('sta', 'abs', 0xDF1F),
    ('lda', 'zp', DL_DATEI), ('sta', 'abs', 0xDF1E), ('sta', 'abs', 'v_last'),
    ('ldx', 'abs', 'v_ripr'), ('beq', 'rel', 'tipo'),      # nessuna ripresa da segnalare
    ('ldy', 'zp', DL_DATEI), ('beq', 'rel', 'tipo'),       # parte 0: il tipo SID puo' essere cambiato nel menu
    ('lda', 'imm', 1), ('sta', 'abs', 0xDF1E),
    ('lda', 'abs', 'v_pcl'), ('sta', 'abs', 0xDF1E),
    ('lda', 'abs', 'v_pch'), ('sta', 'abs', 0xDF1E),
    ('stx', 'abs', 0xDF1E),
    ('jmp', 'abs', 'inviata'),
    'tipo:',
    ('ldx', 'zp', OPT_SID),
    ('lda', 'absx', SID[0]), ('sta', 'abs', 0xDF1E),
    ('lda', 'absx', SID[1]), ('sta', 'abs', 0xDF1E),
    ('lda', 'absx', SID[2]), ('sta', 'abs', 0xDF1E),
    ('lda', 'absx', SID[3]), ('sta', 'abs', 0xDF1E),
    'inviata:',
    ('lda', 'imm', 0), ('sta', 'abs', 'v_ripr'),
    ('lda', 'imm', 0), ('sta', 'abs', 'v_lo'), ('sta', 'abs', 'v_mid'),
    ('lda', 'imm', TIMEOUT_HI), ('sta', 'abs', 'v_hi'),
    ('ldx', 'imm', 0), ('ldy', 'imm', 0),
    'loop:',
    # mentre il RAD legge la SD il bus e' libero: si accetta la risposta solo dopo 32 letture uguali
    ('lda', 'abs', 0xDF1E), ('cmp', 'zp', DL_DATEI), ('bne', 'rel', 'miss'),
    ('lda', 'abs', 0xDF1F),
    ('cmp', 'imm', 0x5A), ('bne', 'rel', 'not_ok'),
    ('ldx', 'imm', 0), ('iny', 'imp', None), ('cpy', 'imm', 32), ('bne', 'rel', 'tick'),
    # caricata: 1/4 s di calma, poi sorveglianza accesa; il chiamante salta a REU_header_lesen
    ('ldx', 'imm', 200), ('ldy', 'imm', 0),
    'calma:',
    ('dey', 'imp', None), ('bne', 'rel', 'calma'), ('dex', 'imp', None), ('bne', 'rel', 'calma'),
    ('jsr', 'abs', 'arma'),
    ('pla', 'imp', None), ('pla', 'imp', None),            # non si torna a disegnare il testo
    ('jmp', 'abs', LEGGI),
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
    ('jmp', 'abs', TITOLO),
    'accendi:',                     # inizio di warte_auf_taste: schermo acceso, poi le due istruzioni sostituite
    ('lda', 'imm', 0x1B), ('sta', 'abs', 0xD011),
    ('lda', 'imm', 0x00), ('sta', 'zp', 0x02),
    ('rts', 'imp', None),
    # --- sorveglianza ---
    'arma:',
    # copia di stanza, parte, vite, punteggio, opzioni e tasti ($54-$7C), rimessa in caso di ripresa
    ('ldx', 'imm', ZP_N - 1),
    'copia:',
    ('lda', 'zpx', ZP_DA), ('sta', 'absx', BUF), ('dex', 'imp', None), ('bpl', 'rel', 'copia'),
    ('lda', 'imm', WD_TICKS), ('sta', 'abs', 'v_wd'),
    ('lda', 'imm', '<nmi'), ('sta', 'abs', 0xFFFA), ('sta', 'abs', 0x0318),
    ('lda', 'imm', '>nmi'), ('sta', 'abs', 0xFFFB), ('sta', 'abs', 0x0319),
    ('lda', 'imm', 0xFF), ('sta', 'abs', 0xDD06), ('sta', 'abs', 0xDD07),
    ('lda', 'imm', 0x11), ('sta', 'abs', 0xDD0F),
    ('lda', 'abs', 0xDD0D),
    ('lda', 'imm', 0x82), ('sta', 'abs', 0xDD0D),
    ('rts', 'imp', None),
    'nmi:',
    ('pha', 'imp', None), ('txa', 'imp', None), ('pha', 'imp', None),
    ('lda', 'zp', 1), ('pha', 'imp', None),
    ('lda', 'imm', 0x35), ('sta', 'zp', 1),                # I/O visibile anche se il processore era fuori strada
    ('lda', 'abs', 0xDD0D),
    ('tsx', 'imp', None),                                  # pila: $01, X, A, P, PC basso, PC alto
    ('lda', 'absx', 0x0106), ('cmp', 'imm', WAIT >> 8), ('bcc', 'rel', 'conta'),
    ('cmp', 'imm', (WAIT_END >> 8) + 1), ('bcs', 'rel', 'conta'),
    ('cmp', 'imm', WAIT >> 8), ('bne', 'rel', 'pag18'),
    ('lda', 'absx', 0x0105), ('cmp', 'imm', WAIT & 0xFF), ('bcc', 'rel', 'conta'), ('bcs', 'rel', 'tasto'),
    'pag18:',
    ('lda', 'absx', 0x0105), ('cmp', 'imm', WAIT_END & 0xFF), ('bcs', 'rel', 'conta'),
    'tasto:',                                              # il gioco aspetta un tasto: non e' un blocco
    ('lda', 'imm', 0x7F), ('sta', 'abs', 0xDD0D), ('bne', 'rel', 'esci'),
    'conta:',
    ('dec', 'abs', 'v_wd'), ('beq', 'rel', 'ripresa'),
    'esci:',
    ('pla', 'imp', None), ('sta', 'zp', 1), ('pla', 'imp', None), ('tax', 'imp', None), ('pla', 'imp', None),
    ('rti', 'imp', None),
    'ripresa:',
    ('lda', 'absx', 0x0105), ('sta', 'abs', 'v_pcl'),
    ('lda', 'absx', 0x0106), ('sta', 'abs', 'v_pch'),
    ('lda', 'imm', 0x7F), ('sta', 'abs', 0xDD0D),
    ('sei', 'imp', None), ('cld', 'imp', None),
    ('ldx', 'imm', 0xFF), ('txs', 'imp', None),
    ('stx', 'abs', 'v_last'),                              # se la REU non e' a posto si richiede la parte
    ('lda', 'imm', 0x2F), ('sta', 'zp', 0),
    ('lda', 'imm', 0), ('sta', 'abs', 0xD01A),
    ('ldx', 'imm', ZP_N - 1),
    'rimetti:',
    ('lda', 'absx', BUF), ('sta', 'zpx', ZP_DA), ('dex', 'imp', None), ('bpl', 'rel', 'rimetti'),
    ('inc', 'abs', 'v_ripr'), ('lda', 'abs', 'v_ripr'), ('cmp', 'imm', MAX_RIPR), ('bcs', 'rel', 'basta'),
    ('jsr', 'abs', 'arma'),
    'basta:',
    ('jmp', 'abs', RELOAD),
    'v_wd:', ('byte', 0), 'v_ripr:', ('byte', 0), 'v_pcl:', ('byte', 0), 'v_pch:', ('byte', 0),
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
        if isinstance(op, str) and op[0] in '<>':
            v = labels[op[1:]]; v = v & 0xFF if op[0] == '<' else v >> 8
        else:
            v = labels[op] if isinstance(op, str) else op
        out.append(OPC[(m, mode)])
        if mode in ('imm', 'zp', 'zpx'):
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
    assert d[o(HOOK):o(HOOK) + 5] == bytes.fromhex('20411aa200'), 'punto di aggancio diverso'
    assert d[o(WAIT):o(WAIT) + 6] == bytes.fromhex('a9008502a200'), 'warte_auf_taste diversa'
    assert d[o(SID[0]):o(SID[0]) + 16] == b'68FF55PP88GG10AA', 'tabelle SID diverse'
    code, labels = assemble(PROG, ORG)
    d[o(HOOK) + 1] = ORG & 0xFF
    d[o(HOOK) + 2] = ORG >> 8
    d[o(WAIT):o(WAIT) + 4] = bytes([0x20, labels['accendi'] & 0xFF, labels['accendi'] >> 8, 0xEA])
    for a, prima, k, v in BUIO:
        assert d[o(a):o(a) + 5] == bytes.fromhex(prima), 'codice diverso a $%04X' % a
        d[o(a) + k] = v
    assert ORG + len(code) <= BUF
    d += code
    open(dst, 'wb').write(d)
    print('routine a $%04X-$%04X (%d byte), jsr a $%04X ora punta lì' % (ORG, ORG + len(code) - 1, len(code), HOOK))
    return code, labels


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
