# Mewlin Pomodoro
### *Memoriale scritto da Mewlin, gatto stregone, nell’anno del Signore MCCCXXVI*

O buon viandante, io sono Mewlin: gatto sapiente d’erbe, d’orologi e d’incanti. Ho raccolto in questa piccola stanza un congegno che divide lo studio in ore di vigore e pause di ristoro. Così la mente non fugge dalla finestra dietro al primo pipistrello.

> «Prima il dovere, poi il sonnellino. E, se possibile, entrambi sopra un libro caldo.»

## Le figure della mia dimora

Ecco le stanze e gli strumenti che il mio grimorio sa evocare. Le anteprime recano le illustrazioni originali dell’app e mostrano le sue schermate principali.

| Il desco dello studio | La stanza del riposo |
|:--:|:--:|
| ![Schermata di studio](docs/screens/study.png) | ![Schermata di riposo](docs/screens/break.png) |

| Il consiglio delle opzioni | L’ordine del Flow |
|:--:|:--:|
| ![Schermata delle opzioni](docs/screens/options.png) | ![Schermata Flow](docs/screens/flow.svg) |

| Il rito del Recall | La scelta del cammino |
|:--:|:--:|
| ![Schermata Recall](docs/screens/recall.png) | ![Scelta della modalità](docs/screens/mode-chooser.svg) |

## Le arti di Mewlin

- **Pomodoro:** studio concentrato, poi riposo; il numero dei cicli e la durata li scegli tu.
- **Recall:** dopo lo studio ripeti ad alta voce ciò che ricordi. Whisper trascrive localmente le tue parole e la chat ti aiuta a rivederle.
- **Chat perseverante:** puoi proseguire la conversazione già aperta oppure iniziarne una nuova, ché non sempre si studia un argomento diverso a ogni campana.
- **Flow:** trascina le schede per riordinare le fasi. Lo studio rimane primo; Recall precede sempre la correzione. Il riposo può accomodarsi dove più gli aggrada.
- **Musica da laboratorio:** riproduci canali lo-fi con `mpv`; aggiungi, modifica o rimuovi le tue melodie.
- **Messaggero ntfy:** ricevi sul telefono l’annuncio del cambio di fase.
- **Figure animate:** gatto, pipistrelli e stanza hanno i loro slot in `assets/`; l’editor si apre col tasto `L`.

All’avvio dal menu compare un solo Mewlin: scegli **Pomodoro** oppure **Recall + LLM chat**. La finestra si posa al centro, libera di fluttuare come gatto su un tetto.

## Come installare il grimorio (Omarchy / Arch)

Occorrono Python, PyQt6 e Qt WebEngine. Per la musica sono utili `mpv`, `yt-dlp` e `deno`; per la trascrizione locale servono `faster-whisper` e `numpy`.

```bash
./bin/build
cd pkgbuild
makepkg -si
```

Il pacchetto aggiunge **Mewlin Pomodoro** al menu delle applicazioni.

## Come destarlo dal sorgente

```bash
python mewlin_pomodoro.py          # lascia scegliere il rito
python mewlin_pomodoro.py --recall # entra direttamente nel Recall
```

Le dipendenze Python son raccolte in [`requirements.txt`](requirements.txt). Se vuoi custodirle in un ambiente separato:

```bash
python -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements.txt
```

Il primo uso di Whisper scarica il modello prescelto. Le trascrizioni riposano in `~/.local/share/mewlin-pomodoro/recalls/`; le preferenze stanno in `~/.config/mewlin-pomodoro/config.json`.

## Tasti e manovre

| Incanto | Gesto |
|---|---|
| Avviare, sospendere, riprendere | clic sul timer o `Spazio` |
| Azzerare il ciclo | clic destro sul timer o pulsante Reset |
| Saltare alla fase seguente | pulsante Skip |
| Aprire o celare la chat | `V` |
| Spostare le figure animate | `L` |
| Riordinare il Flow | trascina una scheda |

## Se vuoi mutare le figure

Sostituisci i GIF o PNG in `assets/`, mantenendo il nome dello slot. `build_assets.py` converte i fogli illustrati in risorse per l’app. L’editor, invocato con `L`, permette di spostare, ingrandire e accelerare ciascuna figura.

## Nota del copista

Questo grimorio è ancora in viaggio: apri una issue o una pull request se trovi un errore o desideri aggiungere un incanto. Le licenze e le attribuzioni degli asset di terzi andranno indicate prima della distribuzione pubblica.

*Scritto con una zampa d’inchiostro e l’altra sul calamaio,*<br>
**Mewlin, magister felis**
