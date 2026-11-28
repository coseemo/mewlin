#!/usr/bin/env python3
"""Mewlin Pomodoro v4 - pixel art a slot: metti GIF/PNG in ./assets, notifiche via ntfy.
Normale:  python mewlin_pomodoro.py
Recall:   python mewlin_pomodoro.py --recall  (studio -> recall a voce -> correzione -> pausa; il recall si trascrive con Whisper e ChatGPT web lo corregge)
(--vocal e' un sinonimo di --recall)"""
import sys, os, re, json, math, time, wave, shutil, subprocess, tempfile, secrets, threading, urllib.request
import array, argparse, datetime, webbrowser
from pathlib import Path
from PyQt6.QtCore import Qt, QTimer, QPointF, QRectF, QRect, QSize, QUrl
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QFontMetrics, QPainterPath, QPixmap, QMovie, QFontDatabase, QRadialGradient, QShortcut, QKeySequence
from PyQt6.QtWidgets import QApplication, QWidget, QInputDialog, QVBoxLayout, QMessageBox, QDialog, QLabel, QPushButton, QButtonGroup
try: from PyQt6.QtMultimedia import QAudioSource, QAudioFormat, QMediaDevices; HAVE_MM = True   # serve solo per --recall
except Exception: HAVE_MM = False
HAVE_WE = False
if any(a in sys.argv for a in ("--recall", "--vocal")):   # il browser integrato si carica solo con --recall (e va importato prima di QApplication)
    try: from PyQt6.QtWebEngineWidgets import QWebEngineView; from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage, QWebEngineSettings; HAVE_WE = True
    except Exception: pass

W, H = 440, 690
PW = 560   # larghezza del pannello chat che si apre a destra (solo --recall)
START_SCALE, MIN_SCALE = .82, .60
HERE = Path(__file__).resolve().parent
PACKAGED_ASSETS = HERE / "assets"
ASSETS = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "mewlin-pomodoro/assets"
CFG = Path.home() / ".config/mewlin-pomodoro/config.json"
TMP = Path(tempfile.gettempdir())
LOG = TMP / "mewlin_mpv.log"
PROMPT = ("Sei il mio insegnante. Qui sotto c'è la trascrizione automatica (da riconoscimento vocale: ignora errori di punteggiatura e di trascrizione) "
          "di come ho ripetuto a voce quello che ho appena studiato. Correggimi: 1) cosa ho detto di giusto, 2) cosa è sbagliato o manca, "
          "3) come avrei dovuto dirlo in modo corretto e chiaro, 4) un voto da 1 a 10 e un consiglio per migliorare. Rispondi in italiano.\n\nLa mia ripetizione:")
DEFAULT_FLOW = ["study", "recall", "correct", "break"]
PHASE = {"study": ("Study", "study", "#9bf08a"), "recall": ("Recall", "recall", "#7ad7ff"), "correct": ("Correction", "fix", "#f3c969"), "break": ("Rest", "rest", "#ff9ec0")}
def valid_flow(fl):   # studio sempre per primo; il recall prima della correzione; la pausa puo' stare in qualunque punto
    return isinstance(fl, list) and sorted(fl) == sorted(DEFAULT_FLOW) and fl[0] == "study" and fl.index("recall") < fl.index("correct")
DEFAULT = {"v": 3, "cycles": 4, "study": 25, "rest": 5, "channel": 0,
           "recall": 5, "lang": "it", "whisper": "small", "chat_url": "https://chatgpt.com/", "prompt": PROMPT, "fix": 5, "flow": list(DEFAULT_FLOW),   # solo --recall / --talk
           "chat_mode": "continue", "chat_last_url": "",
           "ntfy_on": False, "ntfy_server": "https://ntfy.sh", "ntfy_topic": "",
           "channels": [["Lofi Girl", "https://www.youtube.com/@LofiGirl/live"],
                        ["Chillhop", "https://www.youtube.com/@ChillhopMusic/live"],
                        ["Synthwave", "https://www.youtube.com/watch?v=4xDzrJKXOOY"]]}
LIMITS = {"cycles": (1, 12, 1), "study": (5, 120, 5), "rest": (1, 30, 1), "recall": (1, 30, 1), "fix": (1, 30, 1)}
LANGS, WMODELS = ["it", "en", "es", "fr", "de", "auto"], ["tiny", "base", "small", "medium"]
SESSIONS = Path.home() / ".local/share/mewlin-pomodoro/recalls"
PREP = 5
DEF_SPEED = 60   # velocita' predefinita delle GIF (%); si regola dal vivo con L
# margini interni (frazioni di larghezza/altezza) dove stanno i testi, per cornici decorate. Modificabili in assets/layout.json
INSET = {"plate": (.13, .16, .13, .16), "panel": (.09, .16, .09, .16), "button": (.08, .12, .08, .12)}
GOLD, PINK, GREENL, PINKL, PARCH, MUTED, INK = "#f3c969", "#ff9ab8", "#9bf08a", "#ff9ec0", "#f2e6c8", "#9d93c4", "#120c1c"
CYAN = "#7ad7ff"
FAM = ["Pixelify Sans", "Press Start 2P", "Silkscreen", "VT323", "DejaVu Sans Mono", "Monospace"]
CENTER, LEFT = Qt.AlignmentFlag.AlignCenter, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
WRAP = Qt.AlignmentFlag.AlignLeft.value | Qt.AlignmentFlag.AlignTop.value | Qt.TextFlag.TextWordWrap.value

# nome: (x, y, w, h, ancoraggio, colore placeholder, descrizione). x,y,w,h = area massima in pixel finestra.
SLOTS = {
    "scene_bg": (20, 20, 400, 300, "c", "#6a5acd", "sfondo stanza: muro, pavimento, finestra, mensola"),
    "cat_idle": (60, 110, 320, 205, "b", "#8f8cb4", "gatto stregone che dorme sul pavimento"),
    "cat_study": (20, 70, 380, 245, "b", "#5fe06a", "gatto che legge + pentolone con pozione, tutto in una GIF (es. 190x120)"),
    "cat_recall": (20, 70, 380, 245, "b", "#7ad7ff", "gatto che RIPETE a voce quello che ha studiato: bocca/zampa che si muovono, magari un fumetto o onde sonore. Se manca si usa cat_study"),
    "cat_correct": (20, 70, 380, 245, "b", "#f3c969", "gatto INSEGNANTE che CORREGGE: penna o piuma rossa, segni di spunta e di errore su una pergamena. Se manca si usa cat_study"),
    "cauldron": (235, 160, 165, 155, "b", "#3fa43a", "OPZIONALE: pentolone separato (non serve se e' gia' dentro cat_study)"),
    "cat_break": (0, 0, 170, 130, "b", "#ff9ab8", "gatto che corre/insegue (il codice lo sposta e lo specchia)"),
    "bat": (0, 0, 56, 40, "c", "#9a82d8", "pipistrello (il codice ne fa volare 3)"),
    "plate": (20, 346, 400, 116, "c", "#d9b45a", "cornice del contatore (il testo lo scrive il codice)"),
    "button": (0, 0, 124, 46, "c", "#7a62b8", "sfondo dei bottoni cicli/reset/opzioni"),
    "panel": (20, 548, 400, 112, "c", "#5a4690", "pannello del player musicale"),
    "icon_book": (0, 0, 28, 28, "c", "#c06aff", "icona cicli"), "icon_reset": (0, 0, 28, 28, "c", "#c06aff", "icona reset"),
    "icon_gear": (0, 0, 28, 28, "c", "#c06aff", "icona opzioni"), "icon_play": (0, 0, 44, 44, "c", "#5fe06a", "tasto play"),
    "icon_pause": (0, 0, 44, 44, "c", "#5fe06a", "tasto pausa"), "icon_prev": (0, 0, 28, 28, "c", "#c06aff", "canale precedente"),
    "icon_next": (0, 0, 28, 28, "c", "#c06aff", "canale successivo"),
    "icon_skip": (0, 0, 28, 28, "c", "#c06aff", "salta alla fine della fase (freccia verso destra)"),
}


# ---------- helper ----------
def C(c): return c if isinstance(c, QColor) else QColor(c)
def A(c, a): q = QColor(c); q.setAlpha(a); return q

def poly(p, pts, color, line=None, w=2):
    pa = QPainterPath(); pa.moveTo(*pts[0])
    for q in pts[1:]: pa.lineTo(*q)
    pa.closeSubpath(); p.setBrush(QBrush(C(color)))
    p.setPen(QPen(C(line), w) if line else Qt.PenStyle.NoPen); p.drawPath(pa)

def txt(p, s, x, y, w, h, size, c, bold=True, sp=0, al=CENTER, fit=True):
    f = QFont(); f.setFamilies(FAM); f.setBold(bold); f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, sp)
    size = max(7, int(size)); f.setPixelSize(size)
    while fit and size > 7 and QFontMetrics(f).horizontalAdvance(str(s)) > w - 2:
        size -= 1; f.setPixelSize(size)
    p.setFont(f); p.setPen(C(c)); p.drawText(QRectF(x, y, w, h), al, str(s))

def pbox(p, x, y, w, h, fillc, border, c=4, bw=3):
    """riquadro pixel: angoli smussati a gradino, bordo, luce in alto"""
    ch = lambda x, y, w, h, c: [(x + c, y), (x + w - c, y), (x + w, y + c), (x + w, y + h - c),
                                (x + w - c, y + h), (x + c, y + h), (x, y + h - c), (x, y + c)]
    poly(p, ch(x, y, w, h, c), border); poly(p, ch(x + bw, y + bw, w - 2 * bw, h - 2 * bw, max(1, c - 2)), fillc)
    p.fillRect(QRectF(x + bw + c, y + bw, w - 2 * bw - 2 * c, 2), A("#ffffff", 45))

def rect(p, x, y, w, h, c): p.fillRect(QRectF(x, y, w, h), C(c))

def stroke(p, path, c, w):
    p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(C(c), w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.SquareCap)); p.drawPath(path)


# ---------- asset ----------
class Asset:
    def __init__(s, name):
        s.mov = s.pix = s.ref = None
        for folder in (ASSETS, PACKAGED_ASSETS):
            for ext in (".gif", ".webp", ".apng", ".png"):
                f = folder / (name + ext)
                if not f.exists(): continue
                if ext == ".png":
                    s.pix = QPixmap(str(f)); s.ref = s.pix.size() if not s.pix.isNull() else None
                else:
                    m = QMovie(str(f)); m.setCacheMode(QMovie.CacheMode.CacheAll)
                    if m.isValid():
                        w = h = 0
                        for i in range(max(1, m.frameCount())):   # canvas = il frame piu' grande, cosi' le posizioni restano fisse
                            m.jumpToFrame(i); pm = m.currentPixmap(); w, h = max(w, pm.width()), max(h, pm.height())
                        m.jumpToFrame(0); s.mov = m; s.ref = QSize(w, h) if w else None; m.start()
                if s.pix or s.mov: return

    def pixmap(s):
        pm = s.mov.currentPixmap() if s.mov else s.pix
        return None if pm is None or pm.isNull() else pm


README = """MEWLIN POMODORO - cartella assets
Metti qui GIF (anche .webp/.apng animati) o .png con questi nomi. Se un file manca, l'app mostra un placeholder.
Le immagini vengono ingrandite solo di multipli interi (x2, x3...) per restare nitide: disegnale piccole!
Sfondo trasparente consigliato per tutto tranne scene_bg. Opzionale: font.ttf (font pixel per i testi).

nome (area massima in pixel finestra) - cosa deve mostrare
"""

def write_readme():
    ASSETS.mkdir(parents=True, exist_ok=True)
    body = README + "".join(f"{n}  ({v[2]}x{v[3]}, es. {v[2] // 4}x{v[3] // 4} -> x4) - {v[6]}\n" for n, v in SLOTS.items())
    body += """
EDITOR POSIZIONI: premi L nell'app. N = prossimo elemento, frecce = sposta (Shift = 5px), + / - = ingrandimento,
, / . = velocita' animazione, H = nascondi/mostra (es. cauldron se e' gia' dentro cat_study), R = azzera l'elemento, L = salva (assets/layout.json) ed esci.
In layout.json puoi anche cambiare "inset": [sx, alto, dx, basso] (frazioni) per i margini dei testi in plate/panel/button.
"""
    (ASSETS / "README.txt").write_text(body)


# ---------- suoni ----------
def make_meow(path, lo, span, dur, form):
    sr = 22050; n = int(sr * dur); ph = 0.0; buf = bytearray()
    for i in range(n):
        t = i / n; f0 = lo + span * math.sin(math.pi * t) + 12 * math.sin(i * .004); ph += 2 * math.pi * f0 / sr
        s = sum((math.exp(-((k * f0 - form) / 900) ** 2) + .25 / k) * math.sin(k * ph) for k in range(1, 10))
        buf += int(max(-1, min(1, s * math.sin(math.pi * t) ** .6 * min(1, t * 25) / 3)) * 26000).to_bytes(2, "little", signed=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(bytes(buf))

MEOW = {1: TMP / "mewlin_meow1.wav", 2: TMP / "mewlin_meow2.wav"}

def play_meow(n):
    for c in (["pw-play"], ["paplay"], ["aplay", "-q"], ["mpv", "--no-video", "--really-quiet"]):
        if shutil.which(c[0]):
            subprocess.Popen(c + [str(MEOW[n])], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); return


# ---------- vocal: microfono, trascrizione, valutazione AI ----------
class Recorder:
    """registra dal microfono con QtMultimedia; tiene i campioni in memoria e calcola il livello per il meter"""
    def __init__(s): s.src = s.io = s.fmt = None; s.buf = bytearray(); s.level = 0.0

    def start(s):
        if not HAVE_MM: raise RuntimeError("QtMultimedia missing (pacman -S qt6-multimedia)")
        dev = QMediaDevices.defaultAudioInput()
        if dev.isNull(): raise RuntimeError("no microphone found")
        fmt = QAudioFormat(); fmt.setSampleRate(16000); fmt.setChannelCount(1); fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)
        if not dev.isFormatSupported(fmt):   # il mic non fa 16 kHz mono: uso il suo formato (Whisper ricampiona da solo)
            pf = dev.preferredFormat(); fmt = QAudioFormat(); fmt.setSampleRate(pf.sampleRate()); fmt.setChannelCount(pf.channelCount())
            fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)
            if not dev.isFormatSupported(fmt): raise RuntimeError("mic format not supported")
        s.fmt = fmt; s.src = QAudioSource(dev, fmt); s.io = s.src.start()
        if s.io is None: raise RuntimeError("cannot open the microphone")
        s.io.readyRead.connect(s.pull)

    def pull(s):
        if s.io is None: return
        d = bytes(s.io.readAll())[:]
        if not d: return
        s.buf += d; a = array.array("h"); a.frombytes(d[:len(d) // 2 * 2])
        if a: v = a[::max(1, len(a) // 200)]; s.level = min(1.0, (sum(x * x for x in v) / len(v)) ** .5 / 5000)

    def suspend(s): s.src and s.src.suspend()
    def resume(s): s.src and s.src.resume()

    def stop(s):
        s.pull()
        if s.src: s.src.stop()
        s.src = s.io = None

    def seconds(s): return len(s.buf) / (s.fmt.sampleRate() * s.fmt.channelCount() * 2) if s.fmt else 0

    def save(s, path):
        with wave.open(str(path), "wb") as w:
            w.setnchannels(s.fmt.channelCount()); w.setsampwidth(2); w.setframerate(s.fmt.sampleRate()); w.writeframes(bytes(s.buf))


def load_wav16k(path):
    """legge il WAV scritto da Recorder e lo porta a float32 mono 16 kHz (evito la decodifica di faster-whisper: dipende da PyAV, che a volte si rompe)"""
    import numpy as np
    with wave.open(str(path)) as w: ch, sr, raw = w.getnchannels(), w.getframerate(), w.readframes(w.getnframes())
    a = np.frombuffer(raw[:len(raw) // 2 * 2], np.int16).astype(np.float32) / 32768
    if ch > 1: a = a[:len(a) // ch * ch].reshape(-1, ch).mean(1)
    if sr % 16000 == 0 and sr > 16000: k = sr // 16000; a = a[:len(a) // k * k].reshape(-1, k).mean(1)   # es. 48k -> 16k: media = filtro passa-basso
    elif sr != 16000: a = np.interp(np.linspace(0, len(a) - 1, int(len(a) * 16000 / sr)), np.arange(len(a)), a).astype(np.float32)
    return a.astype(np.float32)

_WM = {}
_WM_LOCK = threading.Lock()
_TRANSCRIBE_LOCK = threading.Lock()

def whisper_model(model):
    with _WM_LOCK:
        if model not in _WM:
            from faster_whisper import WhisperModel
            _WM[model] = WhisperModel(model, device="cpu", compute_type="int8")
        return _WM[model]

def transcribe(path, model, lang):
    """faster-whisper, locale e offline (il modello si scarica alla prima volta)"""
    model = whisper_model(model)
    with _TRANSCRIBE_LOCK:
        segs, _ = model.transcribe(load_wav16k(path), language=None if lang == "auto" else lang, vad_filter=True)
        return " ".join(x.text.strip() for x in segs).strip()


class ChatPane(QWidget if HAVE_WE else object):
    """pannello web incorporato (QtWebEngine) accanto alla UI: carica il chatbot e incolla il testo appena la casella di input e' pronta"""
    JS = """(function(t){var el=document.querySelector('#prompt-textarea')||document.querySelector('div[contenteditable="true"]')||document.querySelector('textarea');
    if(!el)return false; el.focus();
    if(el.tagName==='TEXTAREA'){Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(el,t);el.dispatchEvent(new Event('input',{bubbles:true}));}
    else{var dt=new DataTransfer();dt.setData('text/plain',t);el.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}));
         if(!(el.innerText||'').trim())document.execCommand('insertText',false,t);}
    return ((el.value||el.innerText||'').trim().length>0);})(%s)"""

    def __init__(s, parent):
        super().__init__(parent); s.text, s.tries, s.done, s.loaded, s.active = "", 0, True, False, False
        s.prof = prof = QWebEngineProfile("mewlin-chat")   # profilo persistente: il login resta salvato
        prof.setHttpUserAgent(re.sub(r"\sQtWebEngine/\S+", "", prof.httpUserAgent()))
        s.view = QWebEngineView(s); s.view.setZoomFactor(.8); s.page = QWebEnginePage(prof, s.view); s.page.setBackgroundColor(QColor("#150f22")); s.view.setPage(s.page)
        dark_mode = getattr(QWebEngineSettings.WebAttribute, "ForceDarkMode", None)
        if dark_mode is not None: s.page.settings().setAttribute(dark_mode, True)
        s.page.urlChanged.connect(parent.remember_chat_url)
        lay = QVBoxLayout(s); lay.setContentsMargins(0, 0, 0, 0); lay.addWidget(s.view)
        s.view.loadFinished.connect(lambda ok: setattr(s, "loaded", True))
        s.timer = QTimer(s); s.timer.setInterval(1000); s.timer.timeout.connect(s.tick)

    def start(s, url):
        s.text, s.done, s.loaded, s.active, s.tries = "", True, False, True, 0; s.timer.stop(); s.view.load(QUrl(url))

    def stop(s): s.timer.stop(); s.text, s.done, s.active = "", True, False; s.view.load(QUrl("about:blank"))

    def set_text(s, text):
        s.text = text; QApplication.clipboard().setText(text); s.tries, s.done = 0, False; s.timer.start()

    def tick(s):
        s.tries += 1
        if s.done or s.tries > 180: s.timer.stop(); return
        if s.loaded: s.view.page().runJavaScript(s.JS % json.dumps(s.text), s.got)

    def got(s, ok):
        if ok and not s.done: s.done = True; s.timer.stop()

    def shutdown(s):   # la pagina va distrutta prima del profilo, altrimenti Qt si lamenta in chiusura
        s.timer.stop(); s.view.setPage(None); s.page.deleteLater(); s.prof.deleteLater()


def save_transcript(text):
    SESSIONS.mkdir(parents=True, exist_ok=True)
    (SESSIONS / f"{datetime.datetime.now():%Y%m%d-%H%M%S}.txt").write_text(text)

def mic_name():
    try: d = QMediaDevices.defaultAudioInput(); return "none found" if d.isNull() else d.description()
    except Exception: return "QtMultimedia missing"


# ---------- app ----------
class App(QWidget):
    def __init__(s, vocal=False):
        super().__init__()
        s.setMouseTracking(True)
        s.vocal = vocal
        s.cfg = dict(DEFAULT)
        try:
            d = json.loads(CFG.read_text())
            if d.get("v", 0) < 2: d.pop("channels", None)
            s.cfg.update(d)
        except Exception: pass
        s.cfg["v"] = 3
        for k in ("ai_key", "ai_model", "mode", "talk_prompt", "talk_fix_prompt"): s.cfg.pop(k, None)   # residui di versioni precedenti
        if not valid_flow(s.cfg.get("flow")): s.cfg["flow"] = list(DEFAULT_FLOW)
        if s.cfg.get("chat_mode") not in ("continue", "new"): s.cfg["chat_mode"] = "continue"
        s.idx = 0
        if not s.cfg["ntfy_topic"]: s.cfg["ntfy_topic"] = "mewlin-" + secrets.token_hex(6)
        write_readme(); s.assets = {n: Asset(n) for n in SLOTS}
        try: s.ov = json.loads((ASSETS / "layout.json").read_text())
        except Exception: s.ov = {}
        s.rects, s.autok, s.edit, s.sel = {}, {}, False, 0; s.apply_speed()
        s.page, s.state, s.msg, s.paused, s.hits = "main", "idle", None, None, []
        s.hover_name = None
        s.left, s.end, s.press, s.cd_played, s.nstat = s.cfg["cycles"], 0, 0, False, ""
        s.proc, s.mstat, s.merr, s.mstart, s.t0, s.t = None, "Off", False, 0, time.monotonic(), 0.0
        s.rec, s.rid, s.transcript, s.pane, s.panel, s.pane_wait = None, 0, "", None, False, False   # solo --recall
        s.live_text, s.live_busy, s.live_offset, s.live_at = "", False, 0, 0.0
        s.whisper_loading, s.whisper_error = False, ""
        s.canvas_scale, s.canvas_x, s.canvas_y = START_SCALE, 0.0, 0.0
        s.flow_drag_source, s.flow_drag_target = None, None
        s.vstat, s.busy_tr, s.mic, s.toast_txt, s.toast_until = "", False, "", "", 0
        make_meow(MEOW[1], 360, 430, .8, 1700); make_meow(MEOW[2], 520, 380, .5, 2300)
        s.setWindowTitle("Mewlin Pomodoro" + (" - recall" if vocal else ""))
        s.setMinimumSize(round(W * MIN_SCALE), round(H * MIN_SCALE))
        s.resize(round(W * START_SCALE), round(H * START_SCALE))
        s.timer = QTimer(s); s.timer.timeout.connect(s.step); s.timer.start(33); s.save()
        if vocal and HAVE_WE: s.grow(True); QTimer.singleShot(300, s.show_panel)   # la chat c'e' fin dall'apertura

    # --- logica ---
    def save(s):
        CFG.parent.mkdir(parents=True, exist_ok=True); CFG.write_text(json.dumps(s.cfg, indent=1))

    def rem(s): return s.paused if s.paused is not None else max(0, s.end - time.monotonic())

    def cd(s):
        if s.state == "countdown": return s.rem()
        if s.state == "break" and s.paused is None and s.rem() <= PREP: return s.rem()
        return None

    def dur(s, kind): return PREP if kind == "countdown" else s.cfg[{"study": "study", "recall": "recall", "correct": "fix", "break": "rest"}[kind]] * 60

    def begin(s, kind):
        s.state, s.cd_played = kind, False
        s.end = time.monotonic() + s.dur(kind)

    def notify(s, title, msg, force=False):
        if not (s.cfg["ntfy_on"] or force): return
        url = f'{s.cfg["ntfy_server"].rstrip("/")}/{s.cfg["ntfy_topic"]}'
        def run():
            try:
                req = urllib.request.Request(url, data=msg.encode(), headers={"Title": title, "Priority": "high", "Tags": "cat"})
                urllib.request.urlopen(req, timeout=8).read(); s.nstat = "Alert sent!"
            except Exception as e: s.nstat = "Alert failed: " + str(e)[:34]
        threading.Thread(target=run, daemon=True).start()

    def step(s):
        now = time.monotonic(); s.t = now - s.t0
        if s.rec: s.rec.pull(); s.rec.level *= .8
        if s.rec and s.rec.seconds() - s.live_at >= 35: s.start_live_transcription()
        if s.pane_wait and not s.busy_tr: s.pane_wait = False; s.deliver()   # trascrizione pronta -> nel pannello chat
        if s.proc:
            if s.proc.poll() is not None: s.music_died()
            else: s.mstat = "Connecting..." if now - s.mstart < 4 else "Playing"
        if s.state == "break" and s.paused is None and s.rem() <= PREP and not s.cd_played:
            s.cd_played = True; play_meow(1)
        if s.state != "idle" and s.paused is None and now >= s.end: s.advance()
        s.update()

    def flow(s): return s.cfg["flow"] if s.vocal else ["study", "break"]

    def next_phase(s):
        fl = s.flow()
        return fl[0] if s.state == "countdown" else fl[(s.idx + 1) % len(fl)]

    def next_label(s): return {"study": "Next spell in", "recall": "Recall in", "correct": "Correction in", "break": "Break in"}[s.next_phase()]

    def advance(s):   # fine della fase corrente -> fase successiva del flusso
        old, c, fl = s.state, s.cfg, s.flow()
        if old == "countdown": s.idx = 0
        else:
            s.leave(old)
            if s.idx == max(i for i, ph in enumerate(fl) if ph != "break"):   # ultima fase di lavoro del ciclo
                s.left -= 1
                if s.left <= 0:
                    s.state, s.msg, s.left, s.idx = "idle", ("Quest complete!", "Meow-velous!"), c["cycles"], 0
                    s.notify("Quest complete", "All cycles done. Great job!"); play_meow(2); s.update(); return
            s.idx = (s.idx + 1) % len(fl)
        s.enter(fl[s.idx])

    def leave(s, old):
        if old == "recall":
            s.rec_stop()

    def enter(s, ph):
        c = s.cfg; s.begin(ph)
        if ph == "study" and s.vocal: s.preload_whisper()
        if ph == "recall":
            s.live_text, s.live_busy, s.live_offset, s.live_at = "", False, 0, 0.0
            if HAVE_WE and c["chat_mode"] == "new": s.start_new_chat()
            elif HAVE_WE and s.pane and not s.pane.active: s.pane.start(s.resume_chat_url())
            s.rec_start()
        elif ph == "correct": s.start_correction()
        play_meow(2)
        s.notify(*{"study": ("Study time", f"Focus for {c['study']} min. Cycles left: {s.left}"),
                   "recall": ("Recall time", f"Say it out loud for {c['recall']} min"),
                   "correct": ("Correction time", f"Review your answer for {c['fix']} min"),
                   "break": ("Break time", f"Rest for {c['rest']} min. Cycles left: {s.left}")}[ph])

    def move_phase(s, i, d):
        fl = list(s.cfg["flow"]); j = i + d
        if 0 <= j < len(fl):
            fl[i], fl[j] = fl[j], fl[i]
            if valid_flow(fl): s.cfg["flow"] = fl; s.save()

    def reorder_phase(s, source, target):
        fl = list(s.cfg["flow"])
        if source == target or not (0 <= source < len(fl) and 0 <= target < len(fl)): return
        phase = fl.pop(source); fl.insert(target, phase)
        if valid_flow(fl): s.cfg["flow"] = fl; s.save()
        else: s.toast("Study must stay first; recall must stay before correction")

    def flow_card_at(s, y):
        for i in range(len(s.cfg["flow"])):
            if 100 + i * 78 <= y <= 160 + i * 78: return i
        return None

    def reset(s):
        s.idx = 0
        s.state, s.paused, s.msg, s.left, s.cd_played = "idle", None, None, s.cfg["cycles"], False
        s.rec_stop(True); s.pane_wait = False

    # --- vocal: registrazione, trascrizione, valutazione ---
    def rec_start(s):
        s.rid += 1; s.transcript = s.vstat = ""
        try: s.rec = Recorder(); s.rec.start(); s.vstat = "Recording..."
        except Exception as e: s.rec, s.vstat = None, "Mic error: " + str(e)[:60]

    def preload_whisper(s):
        if s.whisper_loading or _WM.get(s.cfg["whisper"]): return
        s.whisper_loading = True; s.whisper_error = ""; model = s.cfg["whisper"]
        def load():
            try: whisper_model(model)
            except Exception as e: s.whisper_error = str(e)[:90]
            finally: s.whisper_loading = False
        threading.Thread(target=load, daemon=True).start()

    def start_live_transcription(s):
        if s.live_busy or s.whisper_error or not s.rec or not HAVE_MM: return
        raw = bytes(s.rec.buf); fmt = s.rec.fmt
        rate, channels = fmt.sampleRate(), fmt.channelCount()
        frame_bytes = channels * 2
        offset = max(0, s.live_offset - rate * frame_bytes * 2)  # due secondi di sovrapposizione evitano parole tagliate
        chunk = raw[offset:]
        if len(chunk) < rate * frame_bytes * 20: return
        s.live_busy = True; rid = s.rid; model, lang = s.cfg["whisper"], s.cfg["lang"]
        path = TMP / f"mewlin_recall_live_{rid}.wav"
        def run():
            try:
                with wave.open(str(path), "wb") as out:
                    out.setnchannels(channels); out.setsampwidth(2); out.setframerate(rate); out.writeframes(chunk)
                text = transcribe(path, model, lang)
                if rid == s.rid:
                    if text: s.live_text = " ".join(part for part in (s.live_text, text) if part)
                    s.live_offset = len(raw); s.live_at = len(raw) / (rate * frame_bytes)
            except Exception as e:
                if rid == s.rid: s.whisper_error = str(e)[:90]
            finally:
                path.unlink(missing_ok=True)
                if rid == s.rid: s.live_busy = False
        threading.Thread(target=run, daemon=True).start()

    def rec_pause(s, on):
        if s.rec: s.rec.suspend() if on else s.rec.resume()

    def rec_stop(s, discard=False):
        r, s.rec = s.rec, None
        if r is None: return
        r.stop()
        if discard: s.vstat = ""; return
        if r.seconds() < 1: s.vstat = "No audio captured"; return
        path = TMP / "mewlin_recall.wav"; r.save(path); rid = s.rid; s.busy_tr = True
        s.vstat = "Transcribing (the first time it downloads the model)..."
        def run():
            try: text, msg = transcribe(path, s.cfg["whisper"], s.cfg["lang"]), ""
            except ImportError: text, msg = "", "Missing faster-whisper: pip install faster-whisper"
            except Exception as e: text, msg = "", "Transcription failed: " + str(e)[:80]
            if rid == s.rid: s.transcript, s.vstat = text, msg or ("" if text else "No speech detected")
            if text:
                try: save_transcript(text)
                except Exception: pass
            s.busy_tr = False
        threading.Thread(target=run, daemon=True).start()

    def full_prompt(s): return s.cfg["prompt"].rstrip() + "\n\n" + s.transcript.strip()

    def toast(s, text, secs=6): s.toast_txt, s.toast_until = text, time.monotonic() + secs

    def grow(s, on):
        if s.panel == on: return
        old_logical = W + (PW if s.panel else 0)
        scale = max(MIN_SCALE, min(s.width() / old_logical, s.height() / H))
        if not on and s.pane: s.pane.hide()
        s.panel = on; new_logical = W + (PW if on else 0)
        s.setMinimumSize(round(new_logical * MIN_SCALE), round(H * MIN_SCALE))
        s.resize(max(round(new_logical * scale), s.minimumWidth()), max(round(H * scale), s.minimumHeight()))
        if on and s.pane: s.pane.show()
        s.update()

    def prepare_pane(s):   # creo il browser (nascosto) poco dopo l'avvio: la prima creazione avvia Chromium e blocca la UI per un paio di secondi
        if HAVE_WE and s.pane is None: s.pane = ChatPane(s); s.pane.setVisible(s.panel)

    def remember_chat_url(s, url):
        value = url.toString()
        if value and value != "about:blank" and value.startswith(("http://", "https://")):
            s.cfg["chat_last_url"] = value; s.save()

    def resume_chat_url(s): return s.cfg.get("chat_last_url") or s.cfg["chat_url"]

    def new_chat_url(s):
        url = QUrl(s.cfg["chat_url"]); host = url.host().lower()
        if host.endswith("chatgpt.com"): return "https://chatgpt.com/"
        if host.endswith("claude.ai"): return "https://claude.ai/new"
        return s.cfg["chat_url"]

    def start_new_chat(s):
        if not HAVE_WE: return
        s.prepare_pane()
        if not s.panel: s.grow(True)
        s.pane.start(s.new_chat_url()); s.pane_wait = False

    def show_panel(s):
        if not HAVE_WE: return
        s.prepare_pane()
        if not s.panel: s.grow(True)
        if not s.pane.active: s.pane.start(s.resume_chat_url())
        s.pane_wait = bool(s.busy_tr or s.transcript.strip())   # c'e' (o sta arrivando) del testo da incollare

    def hide_panel(s):   # chiusura manuale (X, icona microfono, tasto V)
        if not s.panel: return
        s.pane_wait = False; s.grow(False)

    def start_correction(s):   # il testo arriva nella chat appena la trascrizione e' pronta
        if HAVE_WE: s.show_panel()
        else: s.pane_wait = bool(s.busy_tr or s.transcript.strip())

    def deliver(s):
        if not s.transcript.strip(): return
        text = s.full_prompt()
        if s.panel and s.pane: s.pane.set_text(text)
        else: QApplication.clipboard().setText(text); webbrowser.open(s.cfg["chat_url"]); s.toast("Copied: Ctrl+V in the chat (no PyQt6-WebEngine)")

    def panel_status(s):
        if time.monotonic() < s.toast_until: return s.toast_txt
        if s.pane is None: return "Starting the browser..."
        if s.rec is not None: return "Recording · live text starts after 35 s" if not s.live_text else "Recording · live text ready"
        if s.busy_tr: return "Transcribing... (first time: downloads the model)"
        if not s.transcript.strip(): return s.vstat or "Chat ready: your recall arrives at the correction"
        if s.pane.done: return "Pasted: check it and press Enter"
        if s.pane.tries > 180: return "Not pasted: press Paste or Ctrl+V"
        return "Waiting for the chat box (log in if needed)..."

    def music_died(s):
        try: lines = [l.strip() for l in LOG.read_text(errors="ignore").splitlines() if l.strip()]
        except Exception: lines = []
        low = " ".join(lines).lower()
        if "javascript" in low or "js runtime" in low or "deno" in low: m = "Missing JS runtime: pacman -S deno"
        elif "yt-dlp" in low and ("not found" in low or "no such" in low): m = "yt-dlp not found"
        else: m = (lines[-1][:46] if lines else "Stream failed") + " (log in /tmp)"
        s.proc, s.mstat, s.merr = None, m, True

    def toggle_music(s, restart=False):
        if s.proc:
            s.proc.terminate(); s.proc = None
            if not restart: s.mstat, s.merr = "Off", False; return
        for tool, hint in (("mpv", "Install mpv"), ("yt-dlp", "Install yt-dlp + deno")):
            if not shutil.which(tool): s.mstat, s.merr = hint, True; return
        out = open(LOG, "w")
        s.proc = subprocess.Popen(["mpv", "--no-video", "--no-input-terminal", "--msg-level=all=warn", "--ytdl-format=bestaudio/best",
                                   s.cfg["channels"][s.cfg["channel"]][1]], stdin=subprocess.DEVNULL, stdout=out, stderr=out)
        s.mstart, s.mstat, s.merr = time.monotonic(), "Connecting...", False

    def fixurl(s, u): u = u.strip(); return u if "://" in u else "https://" + u

    def restart_music(s):
        if s.proc: s.toggle_music(True)

    def act(s, name, right=False):
        if name == "plate":
            s.press = s.t + .15
            if right: return s.reset()
            if s.state == "idle": s.msg = None; s.begin("countdown"); play_meow(1)
            elif s.state != "countdown":
                if s.paused is None: s.paused = s.rem()
                else: s.end, s.paused = time.monotonic() + s.paused, None
                s.rec_pause(s.paused is not None)
        elif name == "reset": s.reset()
        elif name == "skip" and s.state != "idle":   # salta alla fine dello studio / della pausa / del conto alla rovescia
            s.paused, s.cd_played, s.end = None, True, time.monotonic()
        elif name == "opts": s.page = "opts"
        elif name in ("gtimers", "galerts", "gmusic", "gflow"): s.page = name[1:]
        elif name[:3] in ("fup", "fdn") and name[3:].isdigit(): s.move_phase(int(name[3:]), -1 if name[:3] == "fup" else 1)
        elif name == "freset": s.cfg["flow"] = list(DEFAULT_FLOW); s.save()
        elif name == "obk": s.save(); s.page = "opts"
        elif name == "back": s.save(); s.page = "main"
        elif name == "play": s.toggle_music()
        elif name in ("prev", "next"):
            s.cfg["channel"] = (s.cfg["channel"] + (1 if name == "next" else -1)) % len(s.cfg["channels"]); s.save()
            if s.proc: s.toggle_music(True)
        elif name == "madd":
            nm, ok = QInputDialog.getText(s, "New channel", "Name:")
            if ok and nm.strip():
                u, ok = QInputDialog.getText(s, "New channel", "Link (YouTube live/playlist, or any URL mpv can open):")
                if ok and u.strip():
                    s.cfg["channels"].append([nm.strip()[:24], s.fixurl(u)]); s.cfg["channel"] = len(s.cfg["channels"]) - 1; s.save(); s.restart_music()
        elif name == "medit":
            cur = s.cfg["channels"][s.cfg["channel"]]
            nm, ok = QInputDialog.getText(s, "Edit channel", "Name:", text=cur[0])
            if ok and nm.strip():
                u, ok = QInputDialog.getText(s, "Edit channel", "Link:", text=cur[1])
                if ok and u.strip(): s.cfg["channels"][s.cfg["channel"]] = [nm.strip()[:24], s.fixurl(u)]; s.save(); s.restart_music()
        elif name == "mdel" and len(s.cfg["channels"]) > 1:
            del s.cfg["channels"][s.cfg["channel"]]; s.cfg["channel"] %= len(s.cfg["channels"]); s.save(); s.restart_music()
        elif name == "alerts": s.cfg["ntfy_on"] = not s.cfg["ntfy_on"]; s.save()
        elif name == "topic":
            v, ok = QInputDialog.getText(s, "ntfy topic", "Topic (nome segreto da iscrivere nell'app ntfy):", text=s.cfg["ntfy_topic"])
            if ok and v.strip(): s.cfg["ntfy_topic"] = v.strip().replace(" ", "-"); s.save()
        elif name == "test": s.nstat = "Sending..."; s.notify("Mewlin test", "Meow! Notifications work.", True)
        elif name == "vocal": s.mic = mic_name() if HAVE_MM else "QtMultimedia missing"; s.page = "vopts"
        elif name == "vback": s.save(); s.page = "opts"
        elif name == "lang": s.cfg["lang"] = LANGS[(LANGS.index(s.cfg["lang"]) + 1) % len(LANGS)]; s.save()
        elif name == "wmodel": s.cfg["whisper"] = WMODELS[(WMODELS.index(s.cfg["whisper"]) + 1) % len(WMODELS)]; s.save()
        elif name == "curl":
            v, ok = QInputDialog.getText(s, "Chat site", "Address (es. https://chatgpt.com/ , https://claude.ai/new):", text=s.cfg["chat_url"])
            if ok and v.strip(): s.cfg["chat_url"] = s.fixurl(v); s.save()
        elif name == "chatmode":
            s.cfg["chat_mode"] = "new" if s.cfg["chat_mode"] == "continue" else "continue"; s.save()
            s.toast("Each recall starts a new chat" if s.cfg["chat_mode"] == "new" else "Recall continues the same chat")
        elif name == "cnew": s.start_new_chat()
        elif name == "pedit":
            v, ok = QInputDialog.getMultiLineText(s, "Prompt", "Testo messo prima della trascrizione:", s.cfg["prompt"])
            if ok and v.strip(): s.cfg["prompt"] = v.strip(); s.save()
        elif name == "chat":
            if s.panel: s.hide_panel()
            elif HAVE_WE: s.show_panel()
            else: s.toast("Install PyQt6-WebEngine for the in-app chat")
        elif name == "cpaste":
            if s.pane and s.transcript.strip(): s.pane.set_text(s.full_prompt())
        elif name == "ccopy": QApplication.clipboard().setText(s.full_prompt()); s.toast("Copied", 3)
        elif name == "cclose": s.hide_panel()
        elif ":" in name:
            d, k = name.split(":"); lo, hi, st = LIMITS[k]
            s.cfg[k] = max(lo, min(hi, s.cfg[k] + st * (1 if d == "inc" else -1)))
            if k == "cycles" and s.state == "idle": s.left = s.cfg["cycles"]

    def mousePressEvent(s, e):
        point = e.position()
        point = QPointF((point.x() - s.canvas_x) / s.canvas_scale, (point.y() - s.canvas_y) / s.canvas_scale)
        for r, n in reversed(s.hits):
            if r.contains(point):
                if n.startswith("flowdrag:"):
                    s.flow_drag_source = int(n.split(":", 1)[1]); s.flow_drag_target = s.flow_drag_source
                    s.setCursor(Qt.CursorShape.ClosedHandCursor)
                    return
                if n == "window-close": s.close()
                else: s.act(n, e.button() == Qt.MouseButton.RightButton)
                break

    def mouseMoveEvent(s, e):
        point = e.position()
        point = QPointF((point.x() - s.canvas_x) / s.canvas_scale, (point.y() - s.canvas_y) / s.canvas_scale)
        if s.flow_drag_source is not None:
            s.flow_drag_target = s.flow_card_at(point.y())
            s.setCursor(Qt.CursorShape.ClosedHandCursor)
            s.update()
            return
        hovered = next((name for rect, name in reversed(s.hits) if rect.contains(point)), None)
        if hovered != s.hover_name:
            s.hover_name = hovered
            s.setCursor(Qt.CursorShape.PointingHandCursor if hovered else Qt.CursorShape.ArrowCursor)
            s.update()

    def leaveEvent(s, e):
        s.hover_name = None
        if s.flow_drag_source is None: s.setCursor(Qt.CursorShape.ArrowCursor)
        s.update()
        super().leaveEvent(e)

    def mouseReleaseEvent(s, e):
        if s.flow_drag_source is None: return
        source, target = s.flow_drag_source, s.flow_drag_target
        s.flow_drag_source = s.flow_drag_target = None
        s.setCursor(Qt.CursorShape.ArrowCursor)
        if target is not None: s.reorder_phase(source, target)
        s.update()

    def apply_speed(s):
        for n, a in s.assets.items():
            if a.mov: a.mov.setSpeed(int(s.ov.get(n, {}).get("speed", DEF_SPEED)))

    def cat_name(s):   # recall e correzione hanno la loro animazione; finche' non l'hai creata si usa quella dello studio
        n = {"recall": "cat_recall", "correct": "cat_correct"}.get(s.state, "cat_study")
        return n if s.assets[n].pixmap() is not None else "cat_study"

    def edit_names(s):
        return {"study": [s.cat_name(), "cauldron"], "countdown": [s.cat_name(), "cauldron"], "recall": [s.cat_name(), "cauldron"], "correct": [s.cat_name(), "cauldron"],
                "break": ["cat_break", "bat"]}.get(s.state, ["cat_idle"]) + ["plate", "panel"]

    def keyPressEvent(s, e):
        k = e.key()
        if k == Qt.Key.Key_L and s.page == "main":
            s.edit = not s.edit
            if not s.edit: (ASSETS / "layout.json").write_text(json.dumps(s.ov, indent=1))
            return
        if s.edit and s.page == "main":
            names = s.edit_names(); s.sel %= len(names); n = names[s.sel]; o = s.ov.setdefault(n, {})
            st = 5 if e.modifiers() & Qt.KeyboardModifier.ShiftModifier else 1; cur = int(o.get("k") or s.autok.get(n, 1))
            if k == Qt.Key.Key_N: s.sel = (s.sel + 1) % len(names)
            elif k == Qt.Key.Key_Left: o["dx"] = o.get("dx", 0) - st
            elif k == Qt.Key.Key_Right: o["dx"] = o.get("dx", 0) + st
            elif k == Qt.Key.Key_Up: o["dy"] = o.get("dy", 0) - st
            elif k == Qt.Key.Key_Down: o["dy"] = o.get("dy", 0) + st
            elif k == Qt.Key.Key_Minus: o["k"] = max(1, cur - 1)
            elif k == Qt.Key.Key_Plus: o["k"] = min(12, cur + 1)
            elif k == Qt.Key.Key_Comma: o["speed"] = max(10, o.get("speed", DEF_SPEED) - 10); s.apply_speed()
            elif k == Qt.Key.Key_Period: o["speed"] = min(300, o.get("speed", DEF_SPEED) + 10); s.apply_speed()
            elif k == Qt.Key.Key_H: o["hide"] = not o.get("hide", False)
            elif k == Qt.Key.Key_R: s.ov[n] = {}; s.apply_speed()
        elif k == Qt.Key.Key_V and s.vocal and s.page == "main": s.act("chat")
        elif k == Qt.Key.Key_Space and s.page == "main": s.act("plate")

    def closeEvent(s, e):
        if s.rec or s.busy_tr:
            answer = QMessageBox.question(s, "Close Mewlin?", "Discard the current recall and close the app?",
                                          QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                                          QMessageBox.StandardButton.Cancel)
            if answer != QMessageBox.StandardButton.Yes: e.ignore(); return
        s.rec_stop(True)
        if s.pane:
            s.remember_chat_url(s.pane.page.url())
            s.pane.shutdown()
        if s.proc: s.proc.terminate()
        s.save(); e.accept()

    # --- disegno: slot, placeholder ---
    def inner(s, d, name):
        l, t, r, b = s.ov.get(name, {}).get("inset", INSET.get(name, (.08, .12, .08, .12)))
        return QRectF(d.x() + d.width() * l, d.y() + d.height() * t, d.width() * (1 - l - r), d.height() * (1 - t - b))

    def blit(s, p, name, r=None, flip=False):
        a = s.assets[name]; pm = a.pixmap()
        if pm is None or a.ref is None: return None
        sl, o = SLOTS[name], s.ov.get(name, {})
        r = QRectF(r or QRectF(*sl[:4])).translated(o.get("dx", 0), o.get("dy", 0))
        pw, ph = a.ref.width(), a.ref.height()
        k = min(r.width() / pw, r.height() / ph); k = int(k) if k >= 1 else k
        s.autok[name] = k; k = o.get("k") or k
        tw, th = pw * k, ph * k
        x = r.x() + (r.width() - tw) / 2; y = r.y() + (r.height() - th if sl[4] == "b" else (r.height() - th) / 2)
        if a.mov is None and name in ("cat_idle", "cat_study", "cat_recall", "cat_correct") and math.sin(s.t * 2) > 0: y += max(1, int(k))  # respiro per immagini statiche
        p.save()
        if flip: p.translate(x + tw / 2, 0); p.scale(-1, 1); p.translate(-(x + tw / 2), 0)
        p.drawPixmap(QRectF(x, y, pm.width() * k, pm.height() * k).toRect(), pm); p.restore()
        d = QRectF(x, y, tw, th); s.rects[name] = d; return d

    def blit9(s, p, name, r):
        pm = s.assets[name].pixmap()
        if pm is None: return None
        pw, ph = pm.width(), pm.height(); ks = max(1, int(r.height() // ph)); b = max(2, min(pw, ph) // 3); bs = b * ks
        xs, ys = [0, b, pw - b, pw], [0, b, ph - b, ph]
        tx, ty = [r.x(), r.x() + bs, r.right() - bs, r.right()], [r.y(), r.y() + bs, r.bottom() - bs, r.bottom()]
        for i in range(3):
            for j in range(3):
                p.drawPixmap(QRectF(tx[i], ty[j], tx[i + 1] - tx[i], ty[j + 1] - ty[j]), pm, QRectF(xs[i], ys[j], xs[i + 1] - xs[i], ys[j + 1] - ys[j]))
        return r

    def slot(s, p, name, r=None, flip=False):
        if s.ov.get(name, {}).get("hide"): return
        if s.blit(p, name, r, flip) is not None: return
        sl, o = SLOTS[name], s.ov.get(name, {}); col = sl[5]
        r = QRectF(r or QRectF(*sl[:4])).translated(o.get("dx", 0), o.get("dy", 0)); s.rects[name] = r
        p.fillRect(r, A(col, 45)); p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(C(col), 2, Qt.PenStyle.DashLine)); p.drawRect(r)
        sz = 10; p.fillRect(QRectF(r.x() + (r.width() - sz) * (.5 + .5 * math.sin(s.t * 2)),
                                   r.y() + (r.height() - sz) * (.5 + .5 * abs(math.sin(s.t * 3))), sz, sz), C(col))
        if r.height() >= 60:
            txt(p, name, r.x(), r.center().y() - 16, r.width(), 18, 13, PARCH)
            txt(p, f"{sl[2]}x{sl[3]} max", r.x(), r.center().y() + 2, r.width(), 16, 11, MUTED, False)
        else: txt(p, "BAT", r.x(), r.y(), r.width(), r.height(), 10, PARCH)

    def icon(s, p, name, cx, cy, fallback):
        sl = SLOTS[name]
        if s.blit(p, name, QRectF(cx - sl[2] / 2, cy - sl[3] / 2, sl[2], sl[3])) is None: fallback()

    def paintEvent(s, e):
        p = QPainter(s); s.hits = []
        logical_w = W + (PW if s.panel else 0)
        s.canvas_scale = max(.1, min(s.width() / logical_w, s.height() / H))
        s.canvas_x = (s.width() - logical_w * s.canvas_scale) / 2
        s.canvas_y = (s.height() - H * s.canvas_scale) / 2
        p.fillRect(0, 0, s.width(), s.height(), C("#150f22"))
        p.translate(s.canvas_x, s.canvas_y); p.scale(s.canvas_scale, s.canvas_scale)
        for y in range(0, H, 8): p.fillRect(0, y, logical_w, 1, A("#ffffff", 4))
        {"main": s.draw_main, "opts": s.draw_opts, "timers": s.draw_timers, "flow": s.draw_flow, "alerts": s.draw_alerts, "music": s.draw_music, "vopts": s.draw_vopts}[s.page](p)
        if s.panel: s.draw_panel(p)
        s.draw_close(p)
        s.draw_hover(p)
        if s.pane: s.update_pane_geometry()
        p.end()

    def draw_hover(s, p):
        """Give every canvas control a clear hover state without changing its hit target."""
        if not s.hover_name: return
        for rect, name in reversed(s.hits):
            if name != s.hover_name: continue
            color = CYAN if name.startswith("flowdrag:") else ("#ff9ec0" if name == "window-close" else GOLD)
            p.save()
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(C(color), 2))
            p.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 5, 5)
            p.restore()
            break

    def draw_close(s, p):
        x, y = W - 30, 2
        s.hits.append((QRectF(x, y, 24, 24), "window-close"))
        pbox(p, x, y, 24, 24, "#2a1d4a", "#a98af0", 4, 2)
        for i in range(8): rect(p, x + 8 + i, y + 8 + i, 2, 2, PARCH); rect(p, x + 14 - i, y + 8 + i, 2, 2, PARCH)

    def update_pane_geometry(s):
        if not s.pane: return
        k, x, y = s.canvas_scale, s.canvas_x, s.canvas_y
        s.pane.setGeometry(round(x + 444 * k), round(y + 76 * k), round((PW - 24) * k), round((H - 96) * k))

    def ambient(s, p):
        """sfondo vivo anche se statico: lanterna che sfarfalla + polvere che sale (config: layout.json -> "ambient")"""
        a = s.ov.get("ambient", {"lantern": [140, 50], "motes": 16, "glow": 60}); t = s.t
        if a.get("lantern"):
            cx, cy = 20 + a["lantern"][0], 20 + a["lantern"][1]; r = a.get("glow", 60)
            fl = .5 + .5 * math.sin(t * 9) * math.sin(t * 5.3 + 1); g = QRadialGradient(cx, cy, r)
            g.setColorAt(0, A("#ffb347", int(50 + 55 * fl))); g.setColorAt(1, A("#ffb347", 0))
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(g)); p.drawEllipse(QRectF(cx - r, cy - r, 2 * r, 2 * r))
        for i in range(int(a.get("motes", 16))):
            x = 20 + (i * 137) % 400 + 6 * math.sin(t * .7 + i); y = 320 - ((t * (5 + i % 5) + i * 41) % 300)
            p.fillRect(QRectF(int(x), int(y), 2, 2), A("#ffe9a8", int(60 + 50 * math.sin(t * 2 + i))))

    def fallback_bg(s, p):
        rect(p, 20, 20, 400, 215, "#241a3c"); rect(p, 20, 235, 400, 85, "#33264a")
        for r in range(20, 235, 36):
            rect(p, 20, r, 400, 2, "#2e2250")
            for x in range(20 + ((r - 20) // 36 % 2) * 40, 420, 80): rect(p, x, r, 2, 36, "#2e2250")
        for x in range(20, 420, 50): rect(p, x, 235, 2, 85, "#281c3b")
        rect(p, 305, 60, 60, 90, "#4a3a78"); rect(p, 309, 64, 52, 86, "#1b2a66"); rect(p, 325, 80, 20, 20, "#fff2b8")
        rect(p, 44, 120, 120, 6, "#6b4428"); [rect(p, x, 100, 14, 20, c) for x, c in ((56, "#5fe06a"), (92, "#c06aff"), (128, "#ff7a8a"))]
        txt(p, "scene_bg.gif", 20, 22, 400, 16, 11, MUTED, False)

    def pill(s, p, name, x, y, w, h, on=True):
        if on: s.hits.append((QRectF(x, y, w, h), name))
        p.setOpacity(1 if on else .4)
        d = s.blit9(p, "button", QRectF(x, y, w, h))
        if d is None: pbox(p, x, y, w, h, "#2e2150", "#7a62b8", 4, 3); d = QRectF(x, y, w, h)
        return s.inner(d, "button")

    def mic_badge(s, p):
        """solo --recall: icona microfono in alto a destra nella scena (click o tasto V = apre/chiude il pannello chat) + livello durante il recall"""
        rec = s.rec is not None and s.paused is None; cx, cy = 398, 42
        s.hits.append((QRectF(cx - 17, cy - 17, 34, 34), "chat"))
        pbox(p, cx - 15, cy - 15, 30, 30, "#2a1d4a", "#ff6a7a" if rec else "#7a62b8", 4, 2)
        for x, y, w, h in ((-3, -9, 6, 11), (-6, -3, 2, 6), (4, -3, 2, 6), (-6, 3, 12, 2), (-1, 5, 2, 4), (-4, 9, 8, 2)): rect(p, cx + x, cy + y, w, h, PARCH)
        if rec:
            for i in range(8): rect(p, cx - 62 + i * 5, cy + 6 - (3 + i), 3, 3 + i, "#ff6a7a" if s.rec.level * 8 > i else "#33295a")
        if s.busy_tr and math.sin(s.t * 6) > 0: rect(p, cx + 7, cy - 17, 7, 7, GOLD)
        elif s.transcript and not rec: rect(p, cx + 7, cy - 17, 7, 7, GREENL)
        if time.monotonic() < s.toast_until: txt(p, s.toast_txt, 24, 296, 392, 18, 12, GOLD)
        elif s.state == "recall" and s.whisper_error: txt(p, s.whisper_error, 24, 296, 392, 18, 10, "#ff8a8a", False)
        elif s.state == "recall" and s.vstat.startswith("Mic"): txt(p, s.vstat, 24, 296, 392, 18, 12, "#ff8a8a")
        if s.state == "recall" and s.live_text:
            txt(p, "Live: " + s.live_text[-150:], 28, 258, 360, 36, 10, PARCH, False,
                al=Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap)

    def draw_main(s, p):
        t, st = s.t, s.state; s.rects = {}
        p.save(); p.setClipRect(QRectF(20, 20, 400, 300))
        if s.blit(p, "scene_bg") is None: s.fallback_bg(p)
        s.ambient(p)
        if st in ("study", "countdown", "recall", "correct"):
            s.slot(p, s.cat_name())
            if s.cat_name() == "cat_study" and s.assets["cauldron"].pixmap() is not None: s.slot(p, "cauldron")   # solo se esiste un file separato
        elif st == "break":
            a = t * .9; cx = 220 + 110 * math.sin(a)
            s.slot(p, "cat_break", QRectF(cx - 85, 185, 170, 130), math.cos(a) < 0)
            for k in range(3):
                bx, by = 220 + 150 * math.sin(t * 1.1 + k * 2.1), 80 + 30 * math.sin(t * 1.7 + k * 1.3) + k * 20
                s.slot(p, "bat", QRectF(bx - 28, by - 20, 56, 40))
        else: s.slot(p, "cat_idle")
        p.restore(); p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(C("#5a4690"), 4)); p.drawRect(QRectF(18, 18, 404, 304))
        if s.vocal: s.mic_badge(p)
        # contatore: i testi stanno nel riquadro interno della cornice
        x, y, w, h = 20, 346, 400, 116; oy = 3 if t < s.press else 0
        s.hits.append((QRectF(x, y, w, h), "plate")); col = {"study": GREENL, "recall": CYAN, "correct": GOLD}.get(st, PINKL)
        d = s.blit(p, "plate", QRectF(x, y + oy, w, h))
        if d is None:
            pbox(p, x, y + oy, w, h, "#2a1d4a", "#d9b45a", 6, 4); d = QRectF(x, y + oy, w, h)
            for dx in (16, w - 24): rect(p, x + dx, y + 14 + oy, 8, 8, GOLD); rect(p, x + dx, y + h - 22 + oy, 8, 8, GOLD)
        ir = s.inner(d, "plate"); ix, iy, iw, ih = ir.x(), ir.y(), ir.width(), ir.height(); cdv = s.cd()
        if cdv is not None:
            txt(p, "Get ready..." if st == "countdown" else ("Back to the cauldron in" if s.next_phase() == "study" else s.next_label()), ix, iy, iw, ih * .26, ih * .22, PARCH, sp=1)
            txt(p, math.ceil(cdv), ix, iy + ih * .2, iw, ih * .8, ih * (.6 + .12 * (cdv % 1)), GOLD if st == "countdown" else PINKL, fit=False)
        elif st == "idle":
            l1, l2 = s.msg or (("Ready to study", "dark magic?"), ("The cauldron", "awaits..."), ("Tap to brew", "a focus potion"), ("Meow! Tap me", "to begin"))[int(t / 4) % 4]
            txt(p, l1, ix, iy, iw, ih * .5, ih * .34, GOLD); txt(p, l2, ix, iy + ih * .5, iw, ih * .5, ih * .34, PARCH)
        else:
            r = s.rem(); sec = math.ceil(r); tot = s.dur(st)
            txt(p, "Paused" if s.paused is not None else s.next_label(), ix, iy, iw, ih * .26, ih * .2, PARCH, sp=1)
            size = ih * .5; cw, cc = size * .66, size * .36; tw = 4 * cw + cc
            if tw > iw: size *= iw / tw; cw, cc = size * .66, size * .36; tw = 4 * cw + cc
            gx = ix + (iw - tw) / 2
            for ch in f"{sec // 60:02d}:{sec % 60:02d}":
                wv = cc if ch == ":" else cw; txt(p, ch, gx, iy + ih * .2, wv, ih * .62, size, col, fit=False); gx += wv
            nb = 24; bw = iw / nb; done = int(nb * (1 - r / tot))
            for i in range(nb): rect(p, ix + i * bw, iy + ih * .86, bw - 2, max(3, ih * .1), col if i < done else "#120c1c")
        # riga bottoni
        yy = 478
        ir = s.pill(p, "cycles", 20, yy, 92, 46, False); p.setOpacity(1); cy = ir.center().y(); ix0 = ir.x() + 14
        s.icon(p, "icon_book", ix0, cy, lambda: (rect(p, ix0 - 12, cy - 9, 12, 18, "#8a2d3b"), rect(p, ix0, cy - 9, 12, 18, "#efe3c4")))
        txt(p, f"x{s.left}", ix0 + 20, ir.y(), ir.right() - ix0 - 20, ir.height(), 20, GOLD)
        ir = s.pill(p, "reset", 120, yy, 100, 46, st != "idle"); cy = ir.center().y(); ix0 = ir.x() + 14
        def f_reset():
            pa = QPainterPath(); pa.moveTo(ix0 + 8, cy - 7); pa.arcTo(QRectF(ix0 - 9, cy - 9, 18, 18), 40, 280); stroke(p, pa, PARCH, 3)
            poly(p, [(ix0 + 8, cy - 14), (ix0 + 17, cy - 8), (ix0 + 7, cy - 3)], PARCH)
        s.icon(p, "icon_reset", ix0, cy, f_reset); txt(p, "Reset", ix0 + 20, ir.y(), ir.right() - ix0 - 20, ir.height(), 15, PARCH); p.setOpacity(1)
        ir = s.pill(p, "skip", 228, yy, 60, 46, st != "idle"); cy = ir.center().y(); kx = ir.center().x()
        s.icon(p, "icon_skip", kx, cy, lambda: poly(p, [(kx - 10, cy - 3), (kx + 2, cy - 3), (kx + 2, cy - 9), (kx + 12, cy), (kx + 2, cy + 9), (kx + 2, cy + 3), (kx - 10, cy + 3)], PARCH)); p.setOpacity(1)
        ir = s.pill(p, "opts", 296, yy, 124, 46); cy = ir.center().y(); ix0 = ir.x() + 14
        def f_gear():
            for i in range(4): p.save(); p.translate(ix0, cy); p.rotate(i * 45); rect(p, -2.5, -11, 5, 22, GOLD); p.restore()
            rect(p, ix0 - 7, cy - 7, 14, 14, GOLD); rect(p, ix0 - 3, cy - 3, 6, 6, "#271b45")
        s.icon(p, "icon_gear", ix0, cy, f_gear); txt(p, "Options", ix0 + 20, ir.y(), ir.right() - ix0 - 20, ir.height(), 15, PARCH)
        # player: tutto dentro il riquadro interno del pannello
        d = s.blit(p, "panel")
        if d is None: pbox(p, 20, 548, 400, 112, "#1a1230", "#5a4690", 6, 3); d = QRectF(20, 548, 400, 112)
        ir = s.inner(d, "panel"); ix, iy, iw, ih = ir.x(), ir.y(), ir.width(), ir.height(); cy = iy + ih / 2; playing = s.proc is not None
        for nm, fx, dd in (("prev", .07, 1), ("next", .35, -1)):
            cx2 = ix + iw * fx; s.hits.append((QRectF(cx2 - 18, cy - 18, 36, 36), nm))
            s.icon(p, "icon_" + nm, cx2, cy, lambda cx2=cx2, dd=dd: (poly(p, [(cx2 + dd * 7, cy - 9), (cx2 + dd * 7, cy + 9), (cx2 - dd * 5, cy)], PARCH), rect(p, cx2 - dd * 9 - 1, cy - 9, 3, 18, PARCH)))
        px = ix + iw * .21; s.hits.append((QRectF(px - 26, cy - 26, 52, 52), "play"))
        if s.assets["icon_play"].pixmap() is None: pbox(p, px - 24, cy - 24, 48, 48, "#2f9a4a", "#1f6a2c", 5, 3)
        if playing: s.icon(p, "icon_pause", px, cy, lambda: (rect(p, px - 9, cy - 12, 7, 24, "#0f2a14"), rect(p, px + 2, cy - 12, 7, 24, "#0f2a14")))
        else: s.icon(p, "icon_play", px, cy, lambda: poly(p, [(px - 7, cy - 12), (px - 7, cy + 12), (px + 14, cy)], "#0f2a14"))
        tx, tw = ix + iw * .45, iw * .55
        txt(p, s.cfg["channels"][s.cfg["channel"]][0], tx, iy, tw, ih * .36, ih * .3, PARCH, al=LEFT)
        txt(p, s.mstat, tx, iy + ih * .36, tw, ih * .2, ih * .17, "#ff8a8a" if s.merr else MUTED, False, al=LEFT)
        load = playing and s.mstat.startswith("Conn"); n = 21; pitch = tw / n; mh = ih * .42
        for i in range(n):
            hh = (.2 + .8 * (.5 + .5 * math.sin(t * (3 if load else 7) + i * .9)) * (.55 + .45 * math.sin(t * 2.3 + i * .4) ** 2)) * mh if playing else 3
            hh = max(3, hh - hh % 2)
            rect(p, tx + i * pitch, iy + ih - hh, max(2, pitch * .6), hh, "#9bf08a" if playing and i % 3 else ("#a06aff" if playing else "#33295a"))
        if s.edit:   # editor posizioni
            names = s.edit_names(); s.sel %= len(names); n = names[s.sel]; o = s.ov.get(n, {})
            if n in s.rects: p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(C("#ffd25a"), 2, Qt.PenStyle.DashLine)); p.drawRect(s.rects[n])
            rect(p, 0, 664, W, 26, "#000000")
            txt(p, f"EDIT {n}  dx{o.get('dx', 0)} dy{o.get('dy', 0)}  x{o.get('k') or s.autok.get(n, 1)}  speed {o.get('speed', DEF_SPEED)}%" + ("  HIDDEN" if o.get("hide") else ""), 0, 664, W, 13, 11, GOLD)
            txt(p, "N next  arrows move  +/- size  , . speed  H hide  R reset  L save", 0, 677, W, 12, 10, MUTED, False)

    def stepper(s, p, y, lab, k, unit):
        txt(p, lab, 0, y, W, 22, 16, MUTED, sp=2)
        for nm, cx, g in ((f"dec:{k}", 92, "-"), (f"inc:{k}", 348, "+")):
            s.hits.append((QRectF(cx - 25, y + 28, 50, 50), nm)); pbox(p, cx - 25, y + 28, 50, 50, "#2e2150", "#a98af0", 5, 3)
            rect(p, cx - 10, y + 51, 20, 4, PARCH)
            if g == "+": rect(p, cx - 2, y + 43, 4, 20, PARCH)
        txt(p, s.cfg[k], 120, y + 26, 200, 46, 42, PARCH); txt(p, unit, 120, y + 70, 200, 16, 12, MUTED, False)

    def lab(s, p):
        return lambda ir, tx, sz, c: txt(p, tx, ir.x(), ir.y(), ir.width(), ir.height(), sz, c)

    def draw_opts(s, p):   # indice delle impostazioni: ogni voce apre la sua pagina
        txt(p, "Options", 0, 16, W, 40, 30, GOLD); lab = s.lab(p); c = s.cfg; on = c["ntfy_on"]
        tm = ("/".join(str(c[PHASE[ph][1]]) for ph in c["flow"]) + " min") if s.vocal else f"{c['study']}/{c['rest']} min"
        rows = [("gtimers", "Timers", f"{c['cycles']} cycles   {tm}", PARCH)]
        if s.vocal: rows.append(("gflow", "Flow", " -> ".join(PHASE[ph][0].lower() for ph in c["flow"]), GOLD))
        rows += [("galerts", "Phone alerts", "ntfy " + ("ON" if on else "OFF"), GREENL if on else PARCH), ("gmusic", "Music", c["channels"][c["channel"]][0], PARCH)]
        if s.vocal: rows.append(("vocal", "Recall", f"{c['lang']}, Whisper {c['whisper']}", CYAN))
        for i, (a, nm, cap, col) in enumerate(rows):
            y = 84 + i * 92; lab(s.pill(p, a, 70, y, 300, 52), nm, 22, col); txt(p, cap, 0, y + 58, W, 16, 12, MUTED, False)
        lab(s.pill(p, "back", 120, 620, 200, 50), "Back", 22, PARCH)

    def draw_timers(s, p):
        txt(p, "Timers", 0, 16, W, 40, 30, GOLD); lab = s.lab(p)
        items = [("Cycles", "cycles", "pomodoros")] + [(PHASE[ph][0], PHASE[ph][1], "minutes") for ph in s.flow()]   # nell'ordine del flusso
        for i, (nm, k, unit) in enumerate(items): s.stepper(p, 66 + i * 86, nm, k, unit)
        if s.vocal: txt(p, "listed in flow order (Options -> Flow)", 0, 66 + len(items) * 86 + 6, W, 16, 12, MUTED, False)
        lab(s.pill(p, "obk", 120, 620, 200, 50), "Back", 22, PARCH)

    def draw_flow(s, p):
        txt(p, "Flow", 0, 16, W, 40, 30, GOLD); lab = s.lab(p); fl = s.cfg["flow"]
        txt(p, "Drag a card to change the order", 0, 68, W, 18, 13, MUTED, False)
        for i, ph in enumerate(fl):
            y = 100 + i * 78; nm, k, col = PHASE[ph]
            s.hits.append((QRectF(40, y, 360, 60), f"flowdrag:{i}"))
            card_col = CYAN if s.flow_drag_source == i else col
            pbox(p, 40, y, 360, 60, "#33264f" if s.flow_drag_source == i else "#2a1d4a", card_col, 5, 3)
            txt(p, str(i + 1), 50, y, 30, 60, 24, MUTED); txt(p, nm, 90, y + 6, 200, 28, 20, col, al=LEFT); txt(p, f"{s.cfg[k]} min", 90, y + 36, 200, 16, 12, MUTED, False, al=LEFT)
            if s.flow_drag_source is not None and s.flow_drag_target == i and s.flow_drag_source != i:
                p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(C(CYAN), 2, Qt.PenStyle.DashLine)); p.drawRect(QRectF(38, y - 2, 364, 64))
        txt(p, " -> ".join(PHASE[ph][0].lower() for ph in fl), 0, 420, W, 18, 14, PARCH)
        txt(p, "Study stays first; recall comes before correction.", 0, 446, W, 16, 12, MUTED, False)
        lab(s.pill(p, "freset", 110, 496, 220, 40), "Reset default", 15, PARCH)
        lab(s.pill(p, "obk", 120, 620, 200, 50), "Back", 22, PARCH)

    def draw_alerts(s, p):
        txt(p, "Phone alerts", 0, 16, W, 40, 30, GOLD); lab = s.lab(p)
        txt(p, "Get a push on phone / watch when a phase changes (ntfy)", 0, 76, W, 18, 12, MUTED, False)
        lab(s.pill(p, "alerts", 120, 112, 200, 46), "Alerts: " + ("ON" if s.cfg["ntfy_on"] else "OFF"), 18, GREENL if s.cfg["ntfy_on"] else PARCH)
        txt(p, "Topic: " + s.cfg["ntfy_topic"], 0, 176, W, 18, 13, PARCH, False)
        lab(s.pill(p, "topic", 50, 208, 160, 36), "Change topic", 13, PARCH); lab(s.pill(p, "test", 230, 208, 160, 36), "Send test", 13, PARCH)
        txt(p, s.nstat, 0, 256, W, 18, 12, "#ff8a8a" if "fail" in s.nstat else GREENL, False)
        txt(p, "Install the ntfy app and subscribe to the topic above.", 0, 300, W, 16, 12, MUTED, False)
        lab(s.pill(p, "obk", 120, 620, 200, 50), "Back", 22, PARCH)

    def draw_music(s, p):
        txt(p, "Music", 0, 16, W, 40, 30, GOLD); lab = s.lab(p); chs, i = s.cfg["channels"], s.cfg["channel"]
        txt(p, "Channels", 0, 76, W, 18, 15, MUTED, sp=1)
        for nm, bx, dd in (("prev", 56, 1), ("next", 344, -1)):
            s.hits.append((QRectF(bx, 106, 40, 32), nm)); pbox(p, bx, 106, 40, 32, "#2e2150", "#a98af0", 4, 3)
            poly(p, [(bx + 20 + dd * 5, 114), (bx + 20 + dd * 5, 130), (bx + 20 - dd * 6, 122)], PARCH)
        txt(p, f"{chs[i][0]}  ({i + 1}/{len(chs)})", 100, 106, 240, 32, 18, PARCH)
        u = chs[i][1]; txt(p, u if len(u) <= 46 else u[:45] + "...", 0, 144, W, 14, 11, MUTED, False)
        lab(s.pill(p, "madd", 40, 168, 116, 34), "Add link", 13, GREENL); lab(s.pill(p, "medit", 162, 168, 116, 34), "Edit", 13, PARCH)
        lab(s.pill(p, "mdel", 284, 168, 116, 34, len(chs) > 1), "Delete", 13, "#ff8a8a"); p.setOpacity(1)
        lab(s.pill(p, "obk", 120, 620, 200, 50), "Back", 22, PARCH)

    # --- pagine vocal ---
    def draw_vopts(s, p):
        txt(p, "Recall", 0, 16, W, 40, 30, CYAN); lab = s.lab(p); y = 76
        txt(p, "Whisper writes your recall, the chat corrects it", 0, y, W, 16, 12, MUTED, False); y += 40
        txt(p, "Speech recognition (local, Whisper)", 0, y, W, 18, 14, MUTED, sp=1)
        lab(s.pill(p, "lang", 40, y + 24, 170, 38), "Lang: " + s.cfg["lang"], 15, PARCH); lab(s.pill(p, "wmodel", 230, y + 24, 170, 38), "Model: " + s.cfg["whisper"], 15, PARCH)
        txt(p, "Mic: " + s.mic[:44], 0, y + 70, W, 16, 12, MUTED, False); y += 106
        txt(p, "Chat", 0, y, W, 18, 14, MUTED, sp=1)
        lab(s.pill(p, "curl", 40, y + 24, 360, 38), "Site: " + re.sub(r"^https?://|/.*$", "", s.cfg["chat_url"]), 15, PARCH)
        lab(s.pill(p, "pedit", 40, y + 72, 360, 38), "Edit prompt", 15, GREENL)
        chat_mode = "Continue same chat" if s.cfg["chat_mode"] == "continue" else "Start a new chat each cycle"
        lab(s.pill(p, "chatmode", 40, y + 116, 360, 38), chat_mode, 14, CYAN)
        pr = " ".join(s.cfg["prompt"].split()); txt(p, "Prompt: " + (pr if len(pr) <= 52 else pr[:51] + "..."), 0, y + 160, W, 16, 12, MUTED, False); y += 200
        txt(p, "In-app chat panel: " + ("ready" if HAVE_WE else "missing -> pip install PyQt6-WebEngine"), 0, y, W, 16, 12, GREENL if HAVE_WE else "#ff8a8a", False)
        txt(p, "The chat opens next to the timer during the correction.", 0, y + 24, W, 16, 12, MUTED, False)
        txt(p, "Mic icon in the scene (or key V) opens / closes it.", 0, y + 42, W, 16, 12, MUTED, False)
        lab(s.pill(p, "vback", 120, 620, 200, 50), "Back", 22, PARCH)

    def draw_panel(s, p):
        """riquadro verticale a destra della UI originale, stesso stile: cornice viola, scanline, pulsanti pixel"""
        x0, y0, w0, h0 = W + 2, 18, PW - 20, H - 36
        rect(p, x0, y0, w0, h0, "#1a1230"); rect(p, x0, 72, w0, 4, "#5a4690")
        p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(C("#5a4690"), 4)); p.drawRect(QRectF(x0, y0, w0, h0))
        lab = lambda ir, tx, sz, c: txt(p, tx, ir.x(), ir.y(), ir.width(), ir.height(), sz, c)
        u = s.cfg["chat_url"]; txt(p, "ChatGPT" if "chatgpt" in u else re.sub(r"^https?://|/.*$", "", u), x0 + 14, 24, 200, 24, 20, GOLD, al=LEFT)
        txt(p, s.panel_status(), x0 + 14, 48, 330, 18, 11, MUTED, False, al=LEFT)
        ok = bool(s.transcript.strip())
        lab(s.pill(p, "cnew", 742, 28, 54, 32), "New", 12, CYAN); p.setOpacity(1)
        lab(s.pill(p, "cpaste", 802, 28, 64, 32, ok), "Paste", 12, GREENL); p.setOpacity(1)
        lab(s.pill(p, "ccopy", 872, 28, 62, 32, ok), "Copy", 12, PARCH); p.setOpacity(1)
        lab(s.pill(p, "cclose", 940, 28, 34, 32), "X", 14, "#ff8a8a")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Mewlin Pomodoro", allow_abbrev=False)
    ap.add_argument("--recall", "--vocal", dest="recall", action="store_true", help="studio -> recall (trascritto con Whisper) -> correzione (ChatGPT web) -> pausa; --vocal e' un sinonimo")
    args, rest = ap.parse_known_args()
    if "--talk" in rest: ap.error("la modalita' --talk e' stata rimossa: usa --recall (o --vocal)")   # altrimenti partirebbe in silenzio la modalita' normale
    app = QApplication([sys.argv[0]] + rest)
    app.setDesktopFileName("mewlin-pomodoro")
    if not args.recall:
        chooser = QDialog()
        chooser.setWindowTitle("Mewlin Pomodoro")
        chooser.setFixedWidth(380)
        chooser.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        chooser.setStyleSheet("""
            QDialog { background: #171020; color: #f2e6c8; }
            QLabel#title { color: #f3c969; font-size: 23px; font-weight: 700; }
            QLabel#subtitle { color: #b8accd; font-size: 13px; }
            QPushButton { background: #2b2039; color: #f2e6c8; border: 1px solid #665184;
                          border-radius: 10px; padding: 13px 16px; text-align: left; font-size: 15px; }
            QPushButton:hover { background: #3b2c50; border-color: #f3c969; }
            QPushButton#pomodoro { color: #9bf08a; border-color: #547e52; }
            QPushButton#pomodoro:checked { background: #35402f; border: 2px solid #9bf08a; }
            QPushButton#pomodoro:checked:hover { background: #3f4e36; }
            QPushButton#recall { color: #7ad7ff; border-color: #416b7a; }
            QPushButton#recall:checked { background: #263a45; border: 2px solid #7ad7ff; }
            QPushButton#recall:checked:hover { background: #2d4856; }
            QPushButton#start { background: #4b3b24; color: #f3c969; border: 1px solid #665184;
                                border-radius: 10px; padding: 11px; font-size: 15px; font-weight: 700; }
            QPushButton#start:hover { background: #604c2c; border-color: #9a7740; }
            QPushButton#cancel { background: transparent; color: #9d93c4; border: 0; text-align: center; padding: 8px; }
            QPushButton#cancel:hover { color: #f2e6c8; }
        """)
        layout = QVBoxLayout(chooser)
        layout.setContentsMargins(24, 22, 24, 18)
        layout.setSpacing(12)
        title = QLabel("Choose your session")
        title.setObjectName("title")
        subtitle = QLabel("Pick a way to focus. You can change this next time.")
        subtitle.setObjectName("subtitle")
        subtitle.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(4)
        pomodoro_button = QPushButton("🍅   Pomodoro\n       Focus and rest in simple cycles")
        pomodoro_button.setObjectName("pomodoro")
        pomodoro_button.setCheckable(True)
        recall_button = QPushButton("✦   Recall + LLM chat\n       Study, recall aloud, then review")
        recall_button.setObjectName("recall")
        recall_button.setCheckable(True)
        mode_group = QButtonGroup(chooser)
        mode_group.setExclusive(True)
        mode_group.addButton(pomodoro_button)
        mode_group.addButton(recall_button)
        pomodoro_button.setChecked(True)
        for button in (pomodoro_button, recall_button):
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.setMinimumHeight(68)
            layout.addWidget(button)
        start_button = QPushButton("Begin session")
        start_button.setObjectName("start")
        start_button.setMinimumHeight(46)
        start_button.setAutoDefault(False)
        start_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        cancel_button = QPushButton("Cancel")
        cancel_button.setObjectName("cancel")
        cancel_button.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        layout.addWidget(start_button)
        layout.addSpacing(2)
        layout.addWidget(cancel_button)
        start_button.clicked.connect(chooser.accept)
        cancel_button.clicked.connect(chooser.reject)
        def move_mode(delta):
            modes = (pomodoro_button, recall_button)
            current = 0 if mode_group.checkedButton() is pomodoro_button else 1
            modes[(current + delta) % len(modes)].setChecked(True)
        for key, delta in ((Qt.Key.Key_Up, -1), (Qt.Key.Key_Down, 1)):
            shortcut = QShortcut(QKeySequence(key), chooser)
            shortcut.activated.connect(lambda delta=delta: move_mode(delta))
        begin_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Return), chooser)
        begin_shortcut.activated.connect(chooser.accept)
        enter_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Enter), chooser)
        enter_shortcut.activated.connect(chooser.accept)
        choice = chooser.exec()
        if choice != QDialog.DialogCode.Accepted: sys.exit(0)
        args.recall = recall_button.isChecked()
    write_readme()
    font_path = next((folder / "font.ttf" for folder in (ASSETS, PACKAGED_ASSETS) if (folder / "font.ttf").exists()), None)
    fid = QFontDatabase.addApplicationFont(str(font_path)) if font_path else -1
    if fid >= 0: FAM.insert(0, QFontDatabase.applicationFontFamilies(fid)[0])
    w = App(vocal=args.recall); w.show()
    sys.exit(app.exec())
