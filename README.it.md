<p align="center"><a href="README.md">English</a> · <b>Italiano</b></p>

# RAD-DL - Dragon's Lair FMV sul RAD Expansion Unit, senza reset

**RAD-DL** è una piccola modifica al firmware del [RAD Expansion Unit](https://github.com/frntc/RAD) (v014) e al gioco
per C64 **Dragon's Lair FMV v01**: il gioco carica da solo le sue 17 immagini REU, senza resettare il C64.

<p align="center"><img src="docs/images/dragonslair-title.png" width="640" alt="Schermata del titolo di Dragon's Lair FMV sul C64"></p>

### → [Guida illustrata: retrofixer.it/rad-dragons-lair](https://retrofixer.it/rad-dragons-lair/)
### → [Download: Releases](https://github.com/zeus074/RAD-DragonsLair/releases/latest)

## Il problema

Dragon's Lair FMV per C64 (di mac of tugcs e daddlerTL) usa **17 immagini REU da 16 MB** (`DrL-00` … `DrL-16`).
Quando serve la parte successiva il gioco mostra *"REU content required"* e aspetta un tasto: sull'Ultimate il file
si carica da solo, sugli altri dispositivi va cambiato a mano. Sul RAD il cambio si fa dal menu, che prende il
controllo del C64 e alla fine lo **resetta**: la partita è persa.

## La soluzione

- **Gioco**: invece di aspettare il tasto, il PRG modificato scrive numero della parte e tipo di SID in due registri
  liberi della REU (`$DF1E`/`$DF1F`) e aspetta la risposta.
- **Firmware**: il RAD riconosce la richiesta, legge il file dalla SD (circa 1,8 s per 16 MB) senza toccare il C64 e
  risponde in `$DF1F`. Il gioco rilegge la REU e va avanti.

Provato sull'hardware vero: gioco finito dall'inizio alla fine.

## Novità della v1.1

Con la v1.0 a volte il gioco si bloccava subito dopo un cambio di parte (schermo blu vuoto, bordo azzurro), anche se il RAD
aveva letto bene il file. Il gioco v1.1 aspetta 1/4 s dopo ogni cambio e fa partire una sorveglianza (timer B del CIA 2, NMI):
se il video non parte entro circa 1,3 s, ricarica quella parte da solo e va avanti. La causa fisica del blocco **non è stata
trovata**: in simulazione la sorveglianza ha ripreso 375 blocchi casuali su 400 (v1.0: 4 su 60), quindi un blocco è ancora
possibile. Su un C64 vero la v1.1 è stata giocata per intero una volta: 16 cambi su 16, nessun blocco.

Cambia solo il PRG: chi ha la v1.0 deve sostituire solo `Dragon's Lair FMV v01 RAD.prg`. Il firmware è lo stesso.

## v1.1 Black: schermo nero durante il caricamento

La [release v1.1-black](https://github.com/zeus074/RAD-DragonsLair/releases/tag/v1.1-black) è una variante del gioco v1.1: il
VIC-II è spento mentre il RAD carica la parte successiva, quindi lo schermo resta nero per circa 2,5 s e la schermata
*"REU content required"* non si vede. Se il file manca o il RAD non risponde, lo schermo si riaccende con le istruzioni.
Il firmware è lo stesso: cambia solo `Dragon's Lair FMV v01 RAD Black.prg`. Per ora è stata provata in emulatore (VICE con
RAD-DL simulato), non ancora su un C64 vero.

## Installare e giocare

1. Fai una copia della SD del RAD (firmware ufficiale v014).
2. Copia `kernel_rad_dl.img` dallo zip della release nella radice della SD, accanto a `kernel_rad.img` (non cancellarlo).
3. In `config.txt` cambia `kernel=kernel_rad.img` in `kernel=kernel_rad_dl.img`.
4. Metti i 17 file `.reu` della tua versione (`8580`, `6581` o `FPGA`) nella stessa cartella, con i nomi originali.
   Si scaricano dal download ufficiale del gioco ([CSDb](https://csdb.dk/release/?id=263962)); qui non ci sono.
5. Nel menu del RAD scegli `DrL-00-xxxx.reu` della versione che usi, poi lancia `Dragon's Lair FMV v01 RAD.prg`.
6. Nel menu del gioco imposta **SOUND** come i file (8580, 6581, FPGASID / Ultimate Audio → FPGA). Il resto è automatico.

## Differenze dal RAD originale v014

| Funzione | v014 ufficiale | RAD-DL |
|---|---|---|
| Cambio immagine REU chiesto dal C64, senza reset | no | **sì** |
| Registro `RAD/dl-log.txt` sulla SD (una riga per cambio) | no | **sì** |
| IECBuddy e stampante tramite IECBuddy | sì | **no** (sorgenti non pubblici) |
| Menu, REU, GeoRAM, caricamento programmi | sì | uguale al v014 |
| Versione di Circle | più recente | Step44.3 |

**Se ti serve una funzione che qui manca, rimetti `kernel=kernel_rad.img` in `config.txt`**: il RAD torna esattamente com'era.

Il PRG modificato su un RAD originale, su un Ultimate, in VICE o con una REU vera si comporta come l'originale (mostra il
nome del file e aspetta un tasto). Il PRG originale su RAD-DL funziona come sul firmware ufficiale.

Protocollo, struttura del repository e compilazione: vedi il [README in inglese](README.md) e [firmware/BUILD.md](firmware/BUILD.md).

## Crediti e licenze

- **RAD Expansion Unit**, hardware e firmware: [frntc](https://github.com/frntc/RAD). Firmware GPL-3.0, hardware CC BY-NC-SA 4.0.
- **Circle**, ambiente bare metal per Raspberry Pi: Rene Stange, [rsta2/circle](https://github.com/rsta2/circle), GPL-3.0.
- **Dragon's Lair FMV v01** per C64: **mac of tugcs** e **daddlerTL** (freeware), [release su CSDb](https://csdb.dk/release/?id=263962).
  Conversione del gioco laserdisc di Cinematronics del 1983. Come chiedono gli autori per le versioni modificate, i
  loro nomi restano nel file e il sorgente della modifica è in `game/patch_prg.py`.
- **RAD-DL**: [RetroFixer](https://retrofixer.it), dicembre 2026. Distribuito con licenza GPL-3.0 (vedi `LICENSE`), senza alcuna garanzia.
