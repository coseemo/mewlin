# 🔮 Mewlin Pomodoro
### *Grimorio di un felino stregone, vergato nell'anno del Signore MCCCXXVI*

<!-- DESCRIZIONE: scrivila qui, o nobile autore -->



---

## 📜 Le Visioni (Screenshot)

<!-- Sostituisci i segnaposto con le tue immagini, es. ./docs/screens/main.png -->

| La Sala Maggiore | Lo Studio | Il Recitar a Voce |
|:---:|:---:|:---:|
| ![main](docs/screens/main.png) | ![study](docs/screens/study.png) | ![recall](docs/screens/recall.png) |
| **L'Emendatione** | **Il Riposo** | **Le Opzioni** |
| ![correct](docs/screens/correct.png) | ![break](docs/screens/break.png) | ![options](docs/screens/options.png) |

## 🕯️ Le Apparizioni (Video)

<!-- Trascina i video nell'editor di GitHub, oppure linka YouTube / GIF -->

**Rito della via semplice**

<!-- VIDEO_NORMAL -->

**Rito della Recitatione**

<!-- VIDEO_RECALL -->

---

## ⚗️ Delle Virtù e Facoltà (Feature)

Odi, viandante: questo manoscritto reca in sé tali meraviglie.

- **Il Pomodoro figurato in pixel**: un gatto stregone, un calderone fumante, pipistrelli e una stanza animata mutano d'aspetto a ogni fase (studio, recitatione, emendatione, riposo).
- **Due Riti**: la via semplice del pomodoro, o la via lunga *studio → recall → correzione → riposo* (vedi oltre).
- **Recitatione a voce con trascrizione locale**: ripeti ciò che hai appreso, e [faster-whisper](https://github.com/SYSTRAN/faster-whisper) lo trascrive nella tua stessa dimora, senza che parola alcuna varchi i confini del regno.
- **Maestro d'artificio per l'emendatione**: la trascrizione, preceduta da un prompt da precettore, è deposta in un pannello-chat (ChatGPT, Claude o altro sito) che si apre accanto alla finestra. Il tuo accesso resta custodito.
- **Cammino mutabile**: riordina a piacere le fasi del ciclo; il riposo può cadere ovunque.
- **Tempi a tua misura**: cicli, minuti di studio, recall, correzione e riposo.
- **Musica da camera**: lo spirito lo-fi dei canali YouTube (Lofi Girl, Chillhop, Synthwave) per mezzo di `mpv`. Puoi aggiungere, mutare e cancellare canali.
- **Messaggeri al telefono o al polso** a ogni cambio di fase, per mezzo di [ntfy](https://ntfy.sh).
- **Miagolii evocati dal nulla**: i versi sono sintetizzati dal programma stesso; nessun file sonoro da procacciarsi.
- **Immagini sostituibili**: ogni figura è un "slot" (GIF/PNG in `assets/`). Se una manca, ne appare l'ombra.
- **Editor di posizioni**: sposta, ingrandisci e accelera ogni figura dall'app medesima (tasto `L`).
- **Alambicco di asset**: `build_assets.py` distilla fogli su sfondo magenta in GIF e PNG pronti all'uso.
- **Scongiuro da shell** (`pomo`), col suo suggeritore zsh.

---

## 🧙 Dei Due Riti (Modalità)

### 🍅 Rito Semplice (`normal`)

```
Studio  →  Riposo  →  (ripeti per N cicli)  →  Quest complete!
```

Per consuetudine: 4 cicli, 25 minuti di studio, 5 di riposo.

### 🎙️ Rito della Recitatione (`recall`)

Per chi non si accontenta di leggere, ma vuol saper dire, e farsi correggere.

```
Studio  →  Recall  →  Correzione  →  Riposo  →  (ripeti per N cicli)
```

| Fase | Ciò che avviene |
|---|---|
| **Study** | Il tempo dello studio, come nel rito semplice. |
| **Recall** | Si apre una chat nuova e vuota (onde non sbirciare la correzione passata) e comincia la registrazione. Ripeti ad alta voce quanto hai appreso. |
| **Correction** | Whisper trascrive la tua voce e il testo, preceduto dal prompt, è deposto nella chat. Tu premi Invio e ricevi il giudizio: il giusto, lo sbagliato o mancante, la forma corretta e un voto da 1 a 10. |
| **Rest** | Il riposo, ove il gatto corre e i pipistrelli volano. |

Le trascrizioni sono conservate in `~/.local/share/mewlin-pomodoro/recalls/`.

**Leggi del cammino mutabile** (Options → Flow): lo studio è sempre primo; la recitatione precede sempre l'emendatione; il riposo può stare in qualunque luogo.

**Se manca `PyQt6-WebEngine`**, il pannello-chat non appare: il testo è copiato negli appunti e si apre il browser, ed è tua cura incollare con `Ctrl+V`.

---

## 📦 Delle Cose Necessarie (Requisiti)

Il grimorio è scritto per terre **Linux** (gli incantesimi d'esempio valgono per Arch).

### Dal sistema

| Cosa | A qual fine | Come procacciarla |
|---|---|---|
| Python 3 | sempre | `sudo pacman -S python` |
| `mpv`, `yt-dlp`, `deno` | la musica | `sudo pacman -S mpv yt-dlp deno` |

### Da Python (`requirements.txt`)

| Pacchetto | A qual fine |
|---|---|
| `PyQt6` | l'interfaccia (con QtMultimedia, per il microfono) |
| `PyQt6-WebEngine` | il pannello-chat (solo recall) |
| `faster-whisper`, `numpy` | la trascrizione (solo recall) |
| `pillow` | solo `build_assets.py` |

Per chi preferisce i pacchetti della distribuzione, in luogo di `pip`:

```bash
sudo pacman -S python-pyqt6 qt6-multimedia python-pyqt6-webengine python-pillow python-numpy
```

### Il rito d'installazione

```bash
python -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements.txt
```

> Alla prima trascrizione, il modello Whisper prescelto viene scaricato. Le volte seguenti lo si riusa.

Il file `requirements.txt` è unito a queste carte, nella medesima cartella.

---

## 🚀 Del Come Evocare (Avvio)

### Per mano propria

```bash
python mewlin_pomodoro.py            # rito semplice
python mewlin_pomodoro.py --recall   # rito della recitatione (--vocal è sinonimo)
```

### Per mezzo dello scongiuro `pomo`

```bash
pomo                  # evoca nel rito consueto
pomo normal | n       # rito semplice
pomo recall | r       # study → recall → correzione → riposo

pomo restart [mode]   # riavvia (senza mode, tiene quello in corso)
pomo stop             # congeda l'app e la musica
pomo status           # dice se è desto e in qual rito
pomo log [-f]         # mostra o segue il registro

pomo -f recall        # se già desto in altro rito, lo sostituisce
pomo --fg             # resta in primo piano nel terminale (per scrutare errori)
```

Variabili d'ambiente a tua discrezione:

| Variabile | Effetto |
|---|---|
| `POMO_DIR` | la cartella del progetto |
| `POMO_PYTHON` | l'interprete Python da usare |
| `POMO_DEFAULT_MODE` | `normal` o `recall` |
| `POMO_SKIP_CHECK=1` | omette la verifica delle dipendenze |

Per evocarlo da ogni dove, con suggeritore zsh:

```bash
ln -s /percorso/del/progetto/pomo ~/.local/bin/pomo
# poni il file _pomo in una cartella del tuo $fpath, poi: compinit
```

---

## 🕹️ Dei Gesti e dei Comandi

| Azione | Come |
|---|---|
| Avviare / sospendere / riprendere | clic sulla targa del timer, o `Spazio` |
| Azzerare | clic destro sulla targa, o il bottone reset |
| Saltare alla fine della fase | il bottone skip |
| Aprire/chiudere il pannello-chat (recall) | tasto `V` |
| Editor di posizioni | tasto `L` |
| Musica: avvio/pausa, canale prec./succ. | il lettore in basso |

Negli ultimi 5 secondi prima del riposo, un miagolio ti avverte.

---

## ⚙️ Delle Opzioni

| Pagina | Ciò che si dispone |
|---|---|
| **Timers** | cicli (1–12), studio (5–120 min), riposo (1–30), recall (1–30), correzione (1–30) |
| **Flow** *(recall)* | l'ordine delle fasi |
| **Phone alerts** | ntfy acceso/spento, topic, server, messaggio di prova |
| **Music** | canali: aggiungi, muta, cancella |
| **Recall** *(recall)* | lingua (`it`, `en`, `es`, `fr`, `de`, `auto`), modello Whisper (`tiny`, `base`, `small`, `medium`), sito della chat, testo del prompt |

Le impostazioni dimorano in `~/.config/mewlin-pomodoro/config.json`.

### 📱 De' Messaggeri (ntfy)

1. Installa l'app **ntfy** sul telefono.
2. In *Options → Phone alerts* copia il topic (generato a caso al primo avvio).
3. Iscriviti al medesimo topic nell'app e premi il bottone di prova.

> Il topic è l'unica parola d'ordine: non rivelarlo ad anima viva.

---

## 🎨 Delle Figure e della loro Fattura (Asset)

Ogni figura dimora in `assets/` ed ha nome fisso:

| Slot | Contenuto |
|---|---|
| `scene_bg` | lo sfondo della stanza |
| `cat_idle` | il gatto che dorme |
| `cat_study` | il gatto che legge, col calderone |
| `cat_recall` | il gatto che ripete a voce *(se manca, vale `cat_study`)* |
| `cat_correct` | il gatto precettore che corregge *(se manca, vale `cat_study`)* |
| `cauldron` | il calderone a parte *(facoltativo)* |
| `cat_break`, `bat` | il gatto che corre e i pipistrelli del riposo |
| `plate`, `button`, `panel` | cornici di timer, bottoni e lettore |
| `icon_*` | book, reset, gear, prev, next, play, pause, skip |

Formati: `.gif`, `.webp`, `.apng`, `.png`. Le figure s'ingrandiscono solo per multipli interi: disegnale dunque piccole. Un `font.ttf` facoltativo muta il carattere dei testi. All'avvio l'app scrive `assets/README.txt` con le misure consigliate di ciascuno slot.

### L'Editor di Posizioni (`L`)

| Tasto | Azione |
|---|---|
| `N` | elemento seguente |
| Frecce | sposta (con `Shift`, di 5 px) |
| `+` / `-` | ingrandimento |
| `,` / `.` | rapidità dell'animazione |
| `H` | nascondi / mostra |
| `R` | azzera l'elemento |
| `L` | salva ed esci |

L'esito è registrato in `assets/layout.json`, ove puoi anche regolare i margini interni dei testi (`inset`).

### L'Alambicco `build_assets.py`

Distilla fogli su sfondo magenta in asset pronti.

```bash
python build_assets.py [cartella_raw] [cartella_assets] [--tol 130] [--grid cat_idle=3x2]
```

Poni in `./raw` i fogli con questi nomi (`png`, `jpg` o `webp`):

| File | Forma | Esito |
|---|---|---|
| `cat_idle`, `cat_study`, `cat_recall`, `cat_correct`, `cauldron`, `cat_break` | foglio 3×2 (6 quadri) | GIF |
| `bat` | foglio 4×1 (4 quadri) | GIF |
| `plate`, `button`, `panel` | immagine singola | PNG |
| `scene_bg` | sfondo pieno | PNG |
| `scene_bg_sheet` | foglio 3×2 opaco | `scene_bg.gif` animata |
| `icons` | foglio 4×2 | PNG (book, reset, gear, prev, next, play, pause, skip) |

Ciò che opera: toglie il magenta, riallinea i quadri sulla parte immota, li ritaglia col medesimo riquadro, li rimpicciolisce e ne riduce i colori. Le scene `cat_study`, `cat_recall` e `cat_correct` sono allineate fra loro, sì che gatto e calderone combacino al mutar di fase. Verifica l'esito in `assets/_preview.png`.

| Opzione | Effetto |
|---|---|
| `--tol N` | tolleranza del magenta (più basso = ne toglie di più) |
| `--grid nome=CxR` | muta la griglia d'un foglio |
| `--align auto\|none` | riallineamento dei quadri |
| `--palette adaptive\|fixed` | i colori dei tuoi disegni, o tavolozza fissa |
| `--colors N` | colori per figura/GIF (default 48) |
| `--bg-colors N` | colori per lo sfondo (default 72) |
| `--bg-x 0..1` | sfondo largo: 0 serba la sinistra, 1 la destra |
| `--no-group` | tratta le scene del gatto come fogli indipendenti |

---

## 🗂️ Dell'Ordinamento delle Carte

```
.
├── mewlin_pomodoro.py   # l'app
├── pomo                 # scongiuro da shell (zsh)
├── _pomo                # suggeritore zsh
├── build_assets.py      # alambicco: fogli magenta → asset
├── requirements.txt     # le dipendenze Python
├── assets/              # GIF e PNG
│   └── layout.json      # posizioni create con l'editor
└── TO_IMPROVE
```

Cose che il programma genera al suo operare:

| Percorso | Contenuto |
|---|---|
| `~/.config/mewlin-pomodoro/config.json` | le impostazioni |
| `~/.local/share/mewlin-pomodoro/recalls/` | le trascrizioni delle recitationi |
| `~/.local/state/mewlin-pomodoro/` | pid e registro dello scongiuro |
| `/tmp/mewlin_mpv.log` | il registro della musica |

---

## 🩹 De' Malanni e lor Rimedi

| Malanno | Rimedio |
|---|---|
| L'app non si desta | `pomo log` oppure `pomo --fg`, per scorgere l'errore |
| "Mic error" / nessun microfono | verifica `qt6-multimedia` (o il wheel `PyQt6`) e il microfono predefinito del sistema |
| Trascrizione non disponibile | `faster-whisper` va installato nel `.venv` del progetto |
| Il testo non si incolla nella chat | accedi al sito nel pannello, poi premi Paste o `Ctrl+V` |
| Musica: "Missing JS runtime" | `sudo pacman -S deno` |
| Musica: "yt-dlp not found" | `sudo pacman -S yt-dlp` |
| Figure con orli magenta | rieseguisci `build_assets.py` con `--tol` più basso |

---

## 🗺️ De' Rimedi Avvenire (Roadmap)

- [ ] Il gattino dovrà riposare finché il tempo non sia cominciato
- [ ] Per recitationi assai lunghe, trascrizione **in diretta** anziché a registrazione compiuta
- [ ] Scaricare il modello Whisper durante lo studio, sì che non si debba attenderlo al recall

---

## 📄 Della Licenza

<!-- Aggiungi qui la licenza -->

## 🙏 De' Ringraziamenti

<!-- Font, musica, modelli usati per generare la grafica, ecc. -->

*Explicit liber. Che il Signore protegga il tuo focus e il tuo gatto.* 🐈‍⬛
