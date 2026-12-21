# Perinea — materiali di stampa pronti per Vistaprint e altre tipografie online

Materiali generati dal brandbook [`docs/studio-design-scientifico.md`](../studio-design-scientifico.md)
(Concept A «Il Bacino», palette cream/sage/terracotta, Cormorant Garamond + Nunito Sans).

---

## 1. I file

| File | Formato | Dimensione | Uso |
|---|---|---|---|
| `biglietti/perinea-biglietto-fronte.pdf` | PDF vettoriale | **91 × 61 mm** (= 85 × 55 mm finiti + 3 mm di vivo per lato) | **Retto** del biglietto — caricalo come «fronte» |
| `biglietti/perinea-biglietto-retro.pdf` | PDF vettoriale | idem | **Retro** del biglietto — caricalo come «retro» |
| `timbro/perinea-timbro-40mm.pdf` | PDF vettoriale, nero 100% | Ø **40 mm** (scala 1:1) | Artwork per timbro automatico tondo |
| `biglietti/*.svg`, `timbro/*.svg` | SVG sorgente | idem | Per modifiche o per tipografie che chiedono SVG |
| `anteprime/biglietti-anteprima.png` | PNG 300 dpi | — | Anteprima di comodità (non è un file di stampa) |
| `anteprime/timbro-anteprima.png` | PNG 300 dpi | — | idem |
| `scheda-tecnica-stampa.pdf` | PDF A4 | 210 × 297 mm | Scheda da allegare/mandare al tipografo |

**Tutti i testi sono tracciati in curve di Bézier** (nessun font da installare, nessun
rischio di sostituzione tipografica), tutto 100% vettoriale, nessun bitmap.
I colori sono in RGB: Vistaprint e gli altri convertono automaticamente in CMYK.

---

## 2. Specifiche tecniche (valgono per qualsiasi tipografo)

### Biglietti da visita

| Voce | Valore |
|---|---|
| Formato finito | **85 × 55 mm** (standard Italia/Europa) |
| Formato file (con vivo) | **91 × 61 mm** — vivo di **3 mm su ogni lato** |
| Zona di sicurezza | contenuto entro **5 mm** dal taglio (rispettata da tutto il layout) |
| Corpo minimo del testo | 5,4 pt (P.IVA) — tutto il resto ≥ 5,4 pt, spesso 6–7 pt |
| Colori | RGB (i valori HEX sono nel brandbook) — conversione CMYK automatica dal fornitore |
| Angoli | file rettangolari: se ordini **angoli arrotondati** è il fornitore a tagliarli |

### Timbro

| Voce | Valore |
|---|---|
| Forma e misura | tondo, diametro impronta **40 mm** (scala 1:1 nel file) |
| Colore artwork | **nero 100%** (un solo colore, come vuole l'incisione) |
| Linee minime | 0,18 mm (anello interno) — sotto lo 0,1 mm si perdono, qui stiamo bene |
| Testo minimo | ~6 pt (arco) e 5,4 pt (sito web) — sopra la soglia tipica dei timbri |
| Modelli compatibili | qualsiasi timbro automatico tondo con impronta **40–41 mm** (es. Colop R-40, Trodat 46040 Ø41): se l'impronta è 41 mm il fornitore riscala l'artwork del 2,5%, nessun problema |

### Colori (RGB → CMYK approssimato, per l'offset)

| Ruolo | HEX | CMYK ~ |
|---|---|---|
| Cream (fondo retto) | `#FAF6F0` | 2 · 3 · 5 · 0 |
| Sage-900 (fondo retro) | `#2F3C2D` | 73 · 48 · 73 · 47 |
| Sage-700 (mark) | `#41563F` | 67 · 40 · 69 · 31 |
| Sage-600 (descriptor, eco) | `#4E6A4D` | 64 · 34 · 67 · 24 |
| Terracotta-500 (nucleo) | `#C07A5E` | 22 · 60 · 65 · 3 |
| Terracotta-600 (regola, punto) | `#A96449` | 32 · 68 · 72 · 12 |
| Terracotta-300 (label su scuro) | `#E1AC8F` | 10 · 40 · 45 · 0 |
| Ink (testo) | `#2C332B` | 73 · 55 · 73 · 57 |

*La conversione esatta (con profilo ICC) la fa la tipografia: non serve intervenire.*

---

## 3. Come ordinare su **Vistaprint**

1. Vai su `vistaprint.it` → **Biglietti da visita** → scegli **«Carica il tuo design»**
   (in alternativa: *Design* → *Carica file* → template vuoto).
2. Formato: **85 × 55 mm**.
3. Carica il **fronte** con `perinea-biglietto-fronte.pdf` e il **retro** con
   `perinea-biglietto-retro.pdf`. Vistaprint riconosce il vivo di 3 mm e lo mostra
   nell'anteprima «taglio di precisione».
4. Opzioni consigliate:
   - **angoli arrotondati** (coerente con il sistema di brand, raggi generosi);
   - bordo/colore **a vivo** attivo (i fondi cream e verde arrivano già al vivo);
   - niente extra (lamina, vernice selettiva): il design è già in equilibrio.
5. **Carta consigliata** (in ordine di preferenza):
   - *Carta patinata opaca 350 g* — la più fedele ai colori del brand, non-ospedaliera;
   - *Carta effetto cotone 300–350 g* — tattile, premium, ottima col cream;
   - *Carta riciclata 300 g* — coerente con la palette naturale (verifica la stampa
     del verde scuro su carta ruvida).
6. Controlla l'**anteprima online** su entrambi i lati: nessun testo deve apparire
   tagliato (il layout ha 5 mm di margine di sicurezza, quindi non dovrebbe).
7. Quantità: per una professionista con due sedi, **200–500 pezzi** è la scelta
   razionale; ordina prima un piccolo lotto di prova se cambi carta.

### Alternativa a Vistaprint

Gli stessi due PDF funzionano su **qualsiasi** sito che accetti PDF per biglietti
da visita (Pixartprinting, Smartpix, PrintingForLess, tipografie locali):
carica `fronte.pdf` come facciata 1 e `retro.pdf` come facciata 2, formato
85 × 55 mm, vivo 3 mm. Se la piattaforma chiede un «template», scarica il loro
template e incolla i due riquadri alle coordinate 0,0 del foglio 91 × 61 mm.
Se chiedono RGB o CMYK: **RGB** (loro convertono).

---

## 4. Come ordinare il **timbro**

1. Cerca **«timbro automatico tondo 40 mm»** (Colop R-40, Trodat 46040, o i
   modelli equivalenti dei shop online di cancelleria/quickprint).
2. Carica `timbro/perinea-timbro-40mm.pdf` (o il `.svg`) come artwork personalizzato.
3. Scegli l'**inchiostro**: **nero** (consigliato, massima leggibilità) o blu.
4. Verifica in anteprima che:
   - il testo ad arco sia completo e non ruotato;
   - il marchio al centro non sia ritagliato.
5. Alternative: timbro automatico rettangolare (l'artwork andrebbe ridisegnato —
   chiedi, se ti interessa, posso generarne una versione), timbro da tavoletta
   per la posta, o timbro da sportello in negozio di cancelleria.

**Nota:** sul timbro manca il numero di iscrizione all'Ordine delle Ostetriche
(non configurato in `lib/site.ts`): se vuoi aggiungerlo, è una riga di testo da
inserire nel blocco centrale — rigenero il file in un attimo.

---

## 5. Checklist prima dell'ordine

- [ ] Apro i PDF e misuro: biglietti **91 × 61 mm**, timbro **40 × 40 mm** ✔
- [ ] Fronte e retro non sono invertiti ✔
- [ ] Nessun testo tagliato nell'anteprima del fornitore ✔
- [ ] Colori dell'anteprima fedeli al brand (cream caldo, verde scuro, terracotta) ✔
- [ ] Nome, telefono `347 093 1701`, email e sedi sono corretti ✔
- [ ] Ho scelto carta e angoli come da guida ✔
- [ ] (Opzionale) ho richiesto la **prova digitale** gratuita prima del lotto completo ✔

---

## 6. Rigenerare i file (per modifiche)

```bash
python3 -m venv .venv && .venv/bin/pip install fonttools reportlab svglib pymupdf pillow
.venv/bin/python brand/print/src/build_print.py
```

- I font (Cormorant Garamond, Nunito Sans — licenza **OFL** di Google Fonts)
  vengono scaricati e istanziati alla prima esecuzione in `src/fonts/`
  (cartella non versionata: non serve distribuirli).
- Il script rigenera PDF, SVG e anteprime, e stampa un controllo automatico
  dei margini di sicurezza (tutte le righe `[OK]` sono obbligatorie).
- Dati anagrafici (telefono, sedi, P.IVA) vivono in `lib/site.ts`: se cambiano,
  si aggiorna il corrispondente nel script e si rigenera.
