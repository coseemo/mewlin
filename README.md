# 🐈‍⬛📜 Mewlin Pomodoro
### *Memoriale del gatto stregone Mewlin, vergato nell’anno del Signore MCCCXXVI*

O pellegrino, ben giunto al mio scrittoio! Io sono Mewlin, gatto dottissimo d’erbe, d’orologi e d’incanti. Ho forgiato questo congegno affinché tu possa studiare con lena, riposare senza rimorso e tornare ai libri prima che i topi ne facciano cena.

> «Un capitolo alla volta, buon umano. Poi si dorme — sopra il libro, se non v’è cuscino.» 🐾

## 🧙‍♂️ I due incanti

- 🍅 **Pomodoro:** alterna studio e riposo per il numero di cicli che desideri.
- 🎙️ **Recall:** dopo lo studio ripeti ciò che ricordi. Whisper trascrive la voce in locale; la chat aiuta a correggere e ripassare.
- 💬 **Una chat che rammenta:** puoi continuare la conversazione in corso oppure aprirne una nuova per un altro argomento.
- 🃏 **Flow:** trascina le schede per riordinare le fasi. Lo studio resta primo e Recall precede la correzione; il riposo è libero di scegliere il suo posto.
- 🎶 **Musica da laboratorio:** riproduci e gestisci canali lo-fi con `mpv`.
- 📯 **Messaggero ntfy:** ricevi sul telefono un avviso a ogni cambio di fase.
- ✨ **Figure animate:** gatto, pipistrelli e stanza vivono nei GIF e PNG custoditi in `assets/`.

Un solo Mewlin appare nel menu: all’avvio scegli il rito Pomodoro oppure Recall + LLM chat. La finestra si posa al centro, libera di fluttuare come gatto sopra i tetti. 🏰

## ⚒️ Installare il grimorio (Omarchy / Arch)

Servono Python, PyQt6 e Qt WebEngine. Per la musica sono utili `mpv`, `yt-dlp` e `deno`; per la trascrizione locale occorrono `faster-whisper` e `numpy`.

```bash
./bin/build
cd pkgbuild
makepkg -si
```

Il pacchetto aggiunge **Mewlin Pomodoro** al menu delle applicazioni. 🪄

## 🚪 Avviare dal sorgente

```bash
python mewlin_pomodoro.py          # mostra la scelta del rito
python mewlin_pomodoro.py --recall # evoca subito Recall
```

Le dipendenze Python sono raccolte in [`requirements.txt`](requirements.txt). Per tenerle in una piccola teca separata:

```bash
python -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements.txt
```

Alla prima trascrizione Whisper scarica il modello scelto. Le parole registrate riposano in `~/.local/share/mewlin-pomodoro/recalls/`; le preferenze abitano in `~/.config/mewlin-pomodoro/config.json`. 🔐

## 🎮 Tasti e manovre

| Incanto | Gesto |
|---|---|
| Scegliere il rito all’avvio | clic su una carta, oppure `↑` / `↓` e `Enter` |
| Avviare, sospendere o riprendere | clic sul timer o `Spazio` |
| Azzera il ciclo | clic destro sul timer o pulsante Reset |
| Saltare alla fase seguente | pulsante Skip |
| Aprire o celare la chat | `V` |
| Spostare le figure animate | `L` |
| Riordinare il Flow | trascina una scheda |

## 🎨 Cambiare le figure

Sostituisci i GIF o PNG in `assets/` conservando il nome di ciascuno slot. `build_assets.py` converte i fogli illustrati in risorse per l’app. Premi `L` per spostare, ingrandire o accelerare le creature. 🦇

## 🐾 Una nota del copista

Se trovi un errore o vuoi aggiungere un incanto, apri una issue o una pull request. Prima della distribuzione pubblica andranno annotate le licenze e le attribuzioni degli asset di terzi.

*Scritto con una zampa d’inchiostro e l’altra nel calamaio,*<br>
**Mewlin, magister felis** 🐈‍⬛
