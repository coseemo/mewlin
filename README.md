# Mewlin Pomodoro

Un timer da studio in pixel art: un gatto stregone accompagna i cicli di concentrazione e riposo. La modalità Recall aggiunge ripetizione a voce, trascrizione locale con Whisper e una chat integrata per rivedere ciò che hai studiato.

## Anteprime

Le immagini qui sotto sono anteprime illustrative dell’interfaccia, non catture dal desktop.

| Scelta della modalità | Ordine delle fasi |
|:--:|:--:|
| ![Anteprima del selettore modalità](docs/screens/mode-chooser.svg) | ![Anteprima di Flow con le fasi riordinabili](docs/screens/flow.svg) |

Le GIF mostrano in forma illustrativa la scelta della modalità e il trascinamento delle fasi:

| Scegli una modalità | Riordina Flow |
|:--:|:--:|
| ![Scelta della modalità](docs/demos/choose-mode.gif) | ![Riordino delle fasi](docs/demos/reorder-flow.gif) |

Per rigenerarle: `python docs/demos/build_gifs.py` (richiede ImageMagick).

## Funzioni

- Cicli Pomodoro configurabili, con studio e riposo.
- Modalità Recall: studio → ripetizione a voce → correzione → riposo.
- Trascrizione vocale locale con faster-whisper; il testo può essere inviato alla chat integrata (ChatGPT o un altro sito configurato).
- Scelta tra continuare la chat precedente e iniziarne una nuova.
- Riordino delle fasi trascinando le schede in **Options → Flow**. Lo studio resta primo e Recall precede Correction.
- Player musicale basato su `mpv`, avvisi `ntfy`, notifiche di fase e animazioni sostituibili in `assets/`.
- Un solo avvio dal menu: scegli Pomodoro o Recall + LLM chat. La finestra è flottante e centrata su Omarchy/Hyprland.

## Installazione su Omarchy / Arch Linux

Nel repository è incluso un `PKGBUILD` per creare e installare il pacchetto:

```bash
./bin/build
cd pkgbuild
makepkg -si
```

L’installazione aggiunge **Mewlin Pomodoro** al menu applicazioni. Servono Qt 6, PyQt6 e PyQt6-WebEngine; `mpv`, `yt-dlp` e `deno` servono per la musica. Per la trascrizione vocale installa anche `faster-whisper` e `numpy` nell’ambiente Python usato dall’app.

## Avvio dal sorgente

```bash
python mewlin_pomodoro.py          # apre il selettore della modalità
python mewlin_pomodoro.py --recall # avvia direttamente Recall
```

Le dipendenze Python sono elencate in [`requirements.txt`](requirements.txt). Se preferisci un ambiente virtuale:

```bash
python -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements.txt
```

La prima trascrizione scarica il modello Whisper selezionato. Le trascrizioni vengono salvate in `~/.local/share/mewlin-pomodoro/recalls/`; le preferenze sono in `~/.config/mewlin-pomodoro/config.json`.

## Comandi e controlli

| Azione | Controllo |
|---|---|
| Avvia, sospendi o riprendi | clic sul timer o `Spazio` |
| Azzera il ciclo | clic destro sul timer o pulsante reset |
| Salta la fase | pulsante skip |
| Mostra o nasconde la chat | `V` |
| Modifica il layout delle animazioni | `L` |
| Riordina le fasi di Flow | trascina una scheda nella posizione desiderata |

## Personalizzazione delle animazioni

Sostituisci i file GIF/PNG in `assets/` mantenendo i nomi degli slot. `build_assets.py` converte i fogli illustrati su sfondo magenta in risorse pronte per l’app. Il layout delle animazioni si può regolare dall’app con `L`.

## Licenza e contributi

Apri una issue o una pull request per segnalare problemi e proporre miglioramenti. Prima della distribuzione, aggiungi qui la licenza scelta e le attribuzioni degli asset di terze parti.
