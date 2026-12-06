"""
Nintendo Switch Qlaunch UI — Launcher Android / Multiplataforma
Diseño fiel a Horizon OS (qlaunch):
- Pantalla principal con tarjetas cuadradas 1:1, título flotante superior y borde pulsante cyan
- Barra superior con Hora, Fecha (Calendario), Clima y Batería en tiempo real
- Importación real de apps instaladas en Android + filtro/ocultar + fallback PC
- Navegación completa por mando y táctil
- Pantalla de Configuración y Prueba de Controles interactiva
"""

import datetime
import subprocess
import os
import platform
import webbrowser
import math
import shutil
import json
import urllib.request
import threading

from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen, FadeTransition
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget
from kivy.uix.button import Button
from kivy.uix.checkbox import CheckBox
from kivy.uix.slider import Slider
from kivy.core.window import Window
from kivy.core.image import Image as CoreImage
from kivy.core.audio import SoundLoader
from kivy.clock import Clock
from kivy.animation import Animation
from kivy.graphics import (
    Color, RoundedRectangle, Rectangle, Line,
    Ellipse, Triangle
)
from kivy.properties import NumericProperty, BooleanProperty
from kivy.utils import get_color_from_hex
from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior

def _detect_android():
    # platform.system() devuelve "Linux" tambien en Android, asi que no sirve
    # para distinguir celular de PC (por eso las apps abrian paginas web).
    if "ANDROID_ARGUMENT" in os.environ or "P4A_BOOTSTRAP" in os.environ:
        return True
    return "ANDROID_ROOT" in os.environ and "ANDROID_DATA" in os.environ


IS_ANDROID = _detect_android()
IS_PC = (not IS_ANDROID) and platform.system() in ("Windows", "Darwin", "Linux")

if IS_PC:
    Window.fullscreen = "auto"
    Window.borderless = True

APP_DIR = os.path.dirname(os.path.abspath(__file__))
ICON_DIR = os.path.join(APP_DIR, "assets", "icons")
_ICON_TEX_CACHE = {}
_ANDROID_PKG_TEX_CACHE = {}


def _get_app_config():
    try:
        app = App.get_running_app()
        if app and hasattr(app, "config_data"):
            return app.config_data or {}
    except Exception:
        pass
    return {}


_SOUND_CACHE = {}

def play_sound(filename):
    cfg = _get_app_config()
    if not cfg.get("sound_enabled", True):
        return
    try:
        if filename not in _SOUND_CACHE:
            p = os.path.join(APP_DIR, "assets", "sounds", filename)
            if os.path.exists(p):
                snd = SoundLoader.load(p)
                if snd:
                    _SOUND_CACHE[filename] = snd
        snd = _SOUND_CACHE.get(filename)
        if snd:
            snd.stop()
            snd.play()
    except Exception:
        pass


def is_pc_mode():
    cfg = _get_app_config()
    force = (cfg.get("force_mode") or "auto").lower()
    if force == "pc":
        return True
    if force in ("android", "celular", "mobile"):
        return False
    return IS_PC


# ── Paleta Qlaunch Horizon OS (Basic White / Basic Black) ─────────────────────
BG          = get_color_from_hex("#ebebeb")
SURFACE     = get_color_from_hex("#ffffff")
CARD_BG     = get_color_from_hex("#ffffff")
DIVIDER     = get_color_from_hex("#cdcdcd")
TEXT_MAIN   = get_color_from_hex("#2d2d2d")
TEXT_SUB    = get_color_from_hex("#6e6e6e")
SEL_CYAN    = get_color_from_hex("#0ab9e6")
SEL_PULSE   = get_color_from_hex("#4ee2ff")
NRED        = get_color_from_hex("#e60012")
NBLU        = get_color_from_hex("#0ab9e6")
NYLW        = get_color_from_hex("#ffcc00")
NGRN        = get_color_from_hex("#00c851")
NORG        = get_color_from_hex("#ff6600")
WHITE       = (1, 1, 1, 1)
BLACK       = (0, 0, 0, 1)


def apply_theme_from_config():
    cfg = _get_app_config()
    dark_mode = bool(cfg.get("dark_mode", False))

    global BG, SURFACE, CARD_BG, DIVIDER, TEXT_MAIN, TEXT_SUB, SEL_CYAN, SEL_PULSE

    if not dark_mode:
        BG        = get_color_from_hex("#ebebeb")
        SURFACE   = get_color_from_hex("#ffffff")
        CARD_BG   = get_color_from_hex("#ffffff")
        DIVIDER   = get_color_from_hex("#cccccc")
        TEXT_MAIN = get_color_from_hex("#2d2d2d")
        TEXT_SUB  = get_color_from_hex("#6e6e6e")
        SEL_CYAN  = get_color_from_hex("#0ab9e6")
        SEL_PULSE = get_color_from_hex("#5ce6ff")
    else:
        BG        = get_color_from_hex("#2d2d2d")
        SURFACE   = get_color_from_hex("#383838")
        CARD_BG   = get_color_from_hex("#1f1f1f")
        DIVIDER   = get_color_from_hex("#4d4d4d")
        TEXT_MAIN = get_color_from_hex("#ffffff")
        TEXT_SUB  = get_color_from_hex("#b0b0b0")
        SEL_CYAN  = get_color_from_hex("#14d4ff")
        SEL_PULSE = get_color_from_hex("#80ecff")

    try:
        Window.clearcolor = BG
    except Exception:
        pass


# ─────────────────────────────────────────────────────────────────────────────
# TEXTURAS Y UTILIDADES NATIVAS (ANDROID + CLIMA)
# ─────────────────────────────────────────────────────────────────────────────

def _icon_texture(name):
    if not name:
        return None
    if name in _ICON_TEX_CACHE:
        return _ICON_TEX_CACHE[name]
    try:
        for ext in (".png", ".jpg", ".jpeg"):
            p = os.path.join(ICON_DIR, f"{name}{ext}")
            if os.path.exists(p):
                tex = CoreImage(p).texture
                _ICON_TEX_CACHE[name] = tex
                return tex
    except Exception:
        pass
    _ICON_TEX_CACHE[name] = None
    return None


def _android_package_texture(pkg_name):
    if not pkg_name:
        return None
    base_pkg = pkg_name.split("/", 1)[0]
    if base_pkg in _ANDROID_PKG_TEX_CACHE:
        return _ANDROID_PKG_TEX_CACHE[base_pkg]

    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Bitmap = autoclass("android.graphics.Bitmap")
        BitmapConfig = autoclass("android.graphics.Bitmap$Config")
        Canvas = autoclass("android.graphics.Canvas")
        ByteArrayOutputStream = autoclass("java.io.ByteArrayOutputStream")
        CompressFormat = autoclass("android.graphics.Bitmap$CompressFormat")

        context = PythonActivity.mActivity
        pm = context.getPackageManager()
        drawable = pm.getApplicationIcon(base_pkg)

        size = 192
        bmp = Bitmap.createBitmap(size, size, BitmapConfig.ARGB_8888)
        canvas = Canvas(bmp)
        drawable.setBounds(0, 0, size, size)
        drawable.draw(canvas)

        stream = ByteArrayOutputStream()
        bmp.compress(CompressFormat.PNG, 100, stream)
        byte_arr = bytes(stream.toByteArray())

        from io import BytesIO
        im = CoreImage(BytesIO(byte_arr), ext="png")
        _ANDROID_PKG_TEX_CACHE[base_pkg] = im.texture
        return im.texture
    except Exception:
        _ANDROID_PKG_TEX_CACHE[base_pkg] = None
        return None


def get_battery_info():
    """Obtiene el porcentaje real de batería en Android o simula en PC."""
    if IS_PC:
        return 85, True
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        IntentFilter = autoclass("android.content.IntentFilter")

        context = PythonActivity.mActivity
        ifilter = IntentFilter(Intent.ACTION_BATTERY_CHANGED)
        bat_intent = context.registerReceiver(None, ifilter)
        level = bat_intent.getIntExtra("level", -1)
        scale = bat_intent.getIntExtra("scale", -1)
        status = bat_intent.getIntExtra("status", -1)
        BatteryManager = autoclass("android.os.BatteryManager")
        is_charging = (status == BatteryManager.BATTERY_STATUS_CHARGING or status == BatteryManager.BATTERY_STATUS_FULL)

        if level >= 0 and scale > 0:
            pct = int((level / float(scale)) * 100)
            return pct, is_charging
    except Exception:
        pass
    return 100, False


def fetch_weather_data(callback):
    """Consulta el clima en segundo plano para no congelar la UI."""
    def worker():
        try:
            # Coordenadas por defecto (ej. San Juan / Argentina o genéricas). Se pueden ajustar.
            url = "https://api.open-meteo.com/v1/forecast?latitude=-31.5374&longitude=-68.5364&current_weather=true"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=4) as resp:
                data = json.loads(resp.read().decode())
                cw = data.get("current_weather", {})
                temp = cw.get("temperature", 22)
                code = cw.get("weathercode", 0)
                icon = "☀️" if code == 0 else ("⛅" if code in [1, 2, 3] else ("🌧️" if code >= 50 else "🌤️"))
                res = f"{icon} {int(temp)}°C"
                Clock.schedule_once(lambda dt: callback(res), 0)
        except Exception:
            Clock.schedule_once(lambda dt: callback("⛅ 22°C"), 0)

    threading.Thread(target=worker, daemon=True).start()


def get_installed_android_apps():
    apps = []
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")

        context = PythonActivity.mActivity
        pm = context.getPackageManager()
        my_pkg = context.getPackageName()

        intent = Intent(Intent.ACTION_MAIN, None)
        intent.addCategory(Intent.CATEGORY_LAUNCHER)
        resolve_list = pm.queryIntentActivities(intent, 0)

        seen = set()
        palette = [
            [0.12, 0.36, 0.78, 1],
            [0.10, 0.52, 0.72, 1],
            [0.24, 0.24, 0.30, 1],
            [0.36, 0.25, 0.72, 1],
            [0.08, 0.55, 0.36, 1],
            [0.78, 0.16, 0.24, 1],
            [0.85, 0.42, 0.08, 1],
        ]

        count = resolve_list.size()
        for i in range(count):
            ri = resolve_list.get(i)
            act_info = ri.activityInfo
            pkg = act_info.packageName
            if not pkg or pkg == my_pkg or pkg in seen:
                continue
            seen.add(pkg)

            label = str(ri.loadLabel(pm))
            activity = act_info.name
            full_component = f"{pkg}/{activity}" if activity else pkg
            col = palette[len(apps) % len(palette)]

            apps.append({
                "name": label,
                "icon": "android_app",
                "color": col,
                "pkg": full_component,
                "pc": None,
                "imported": True,
            })

        apps.sort(key=lambda x: x["name"].lower())
    except Exception:
        pass
    return apps


# ─────────────────────────────────────────────────────────────────────────────
# LANZADOR DE APLICACIONES
# ─────────────────────────────────────────────────────────────────────────────

PC_APPS = {
    "retroarch": {
        "paths": [
            r"C:\Program Files\RetroArch\retroarch.exe",
            r"C:\Program Files (x86)\RetroArch\retroarch.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\RetroArch\retroarch.exe"),
        ],
        "which": ["retroarch", "retroarch.exe"],
        "url": "https://www.retroarch.com/",
    },
    "dolphin": {
        "paths": [
            r"C:\Program Files\Dolphin Emulator\Dolphin.exe",
            r"C:\Program Files (x86)\Dolphin Emulator\Dolphin.exe",
        ],
        "which": ["dolphin-emu", "dolphin", "Dolphin.exe"],
        "url": "https://dolphin-emu.org/",
    },
    "ppsspp": {
        "paths": [
            r"C:\Program Files\PPSSPP\PPSSPPWindows64.exe",
            r"C:\Program Files\PPSSPP\PPSSPPWindows.exe",
            r"C:\Program Files (x86)\PPSSPP\PPSSPPWindows.exe",
        ],
        "which": ["ppsspp", "PPSSPPWindows64.exe", "PPSSPPWindows.exe"],
        "url": "https://www.ppsspp.org/",
    },
    "mupen": {
        "paths": [],
        "which": ["mupen64plus-ui-console", "mupen64plus"],
        "url": "https://mupen64plus.org/",
    },
    "mgba": {
        "paths": [
            r"C:\Program Files\mGBA\mGBA.exe",
            r"C:\Program Files (x86)\mGBA\mGBA.exe",
        ],
        "which": ["mgba", "mGBA.exe"],
        "url": "https://mgba.io/",
    },
    "steamlink": {
        "paths": [],
        "which": ["steam", "steam.exe"],
        "url": "https://store.steampowered.com/remoteplay",
    },
    "moonlight": {
        "paths": [
            r"C:\Program Files\Moonlight Game Streaming\Moonlight.exe",
            r"C:\Program Files (x86)\Moonlight Game Streaming\Moonlight.exe",
        ],
        "which": ["moonlight", "moonlight.exe", "moonlight-qt"],
        "url": "https://moonlight-stream.org/",
    },
}


def _launch_pc_app(app_key):
    spec = PC_APPS.get(app_key) or {}
    for p in spec.get("paths", []):
        if p and os.path.isabs(p) and os.path.exists(p):
            try:
                subprocess.Popen([p])
                return True
            except Exception:
                pass
    for n in spec.get("which", []):
        exe = shutil.which(n) if n else None
        if exe:
            try:
                subprocess.Popen([exe])
                return True
            except Exception:
                pass
    url = spec.get("url")
    if url:
        try:
            webbrowser.open(url)
            return True
        except Exception:
            pass
    play_sound("Error.wav")
    return False


def launch(data):
    action = data.get("action")
    if action:
        try:
            app = App.get_running_app()
            if app and hasattr(app, "handle_action"):
                if app.handle_action(action, data):
                    return
        except Exception:
            pass

    if is_pc_mode():
        pc = data.get("pc")
        if not pc:
            play_sound("Error.wav")
            return
        if pc.startswith("http"):
            webbrowser.open(pc)
        elif pc in PC_APPS:
            _launch_pc_app(pc)
        elif pc == "discord":
            paths = [
                os.path.expandvars(r"%LOCALAPPDATA%\Discord\Update.exe"),
                "/usr/bin/discord",
                "/Applications/Discord.app/Contents/MacOS/Discord",
            ]
            for p in paths:
                if os.path.exists(p):
                    if "Update.exe" in p:
                        subprocess.Popen([p, "--processStart", "Discord.exe"])
                    else:
                        subprocess.Popen([p])
                    return
            play_sound("Error.wav")
        elif pc == "explorer":
            if platform.system() == "Windows":
                subprocess.Popen(["explorer"])
            elif platform.system() == "Darwin":
                subprocess.Popen(["open", os.path.expanduser("~")])
            else:
                subprocess.Popen(["xdg-open", os.path.expanduser("~")])
    else:
        pkg = data.get("pkg")
        if not pkg:
            play_sound("Error.wav")
            return
        try:
            from jnius import autoclass
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Intent = autoclass("android.content.Intent")
            context = PythonActivity.mActivity
            pm = context.getPackageManager()

            if "/" in pkg:
                package_name, activity = pkg.split("/", 1)
                if activity.startswith("."):
                    activity = package_name + activity
            else:
                package_name = pkg
                activity = None

            intent = pm.getLaunchIntentForPackage(package_name)
            if intent is None and activity:
                ComponentName = autoclass("android.content.ComponentName")
                intent = Intent(Intent.ACTION_MAIN)
                intent.addCategory(Intent.CATEGORY_LAUNCHER)
                intent.setComponent(ComponentName(package_name, activity))

            if intent is not None:
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_RESET_TASK_IF_NEEDED)
                context.startActivity(intent)
            else:
                play_sound("Error.wav")
        except Exception:
            try:
                subprocess.Popen(
                    ["am", "start", "-n", pkg],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except Exception:
                play_sound("Error.wav")


# ─────────────────────────────────────────────────────────────────────────────
# DIBUJO VECTORIAL DE ÍCONOS
# ─────────────────────────────────────────────────────────────────────────────

def draw_icon_on(canvas, name, cx, cy, size, light=False, pkg=None):
    s = size
    h = s * 0.50
    q = s * 0.25
    e = s * 0.11
    fg = get_color_from_hex("#2d2d2d") if light else WHITE

    if pkg and not is_pc_mode():
        native_tex = _android_package_texture(pkg)
        if native_tex is not None:
            with canvas:
                Color(1, 1, 1, 1)
                RoundedRectangle(texture=native_tex, pos=(cx - h, cy - h), size=(s, s), radius=[dp(8)])
            return

    tex = _icon_texture(name)
    with canvas:
        if tex is not None:
            Color(1, 1, 1, 1)
            Rectangle(texture=tex, pos=(cx - h, cy - h), size=(s, s))
            return

        if name == "retroarch":
            Color(*WHITE)
            Triangle(points=[cx-q*0.65, cy-h*0.55, cx-q*0.65, cy+h*0.55, cx+h*0.65, cy])
        elif name == "dolphin":
            Color(*WHITE)
            Ellipse(pos=(cx-q*1.0, cy-e*1.0), size=(s*0.62, e*2.1))
            Color(0.07, 0.55, 0.90, 1)
            Ellipse(pos=(cx-q*0.52, cy-e*0.55), size=(s*0.32, e*1.1))
            Color(*WHITE)
            Line(points=[cx-q*0.10, cy-e*0.15, cx+h*0.48, cy+e*0.48], width=dp(2.4))
        elif name == "ppsspp":
            Color(*WHITE)
            for xo in [-q*0.85, 0, q*0.85]:
                Rectangle(pos=(cx+xo-e, cy-h*0.45), size=(e*2, s*0.55))
            Rectangle(pos=(cx-q*0.85, cy+e*0.8), size=(s*0.50, e*1.4))
        elif name == "mupen":
            Color(0.92, 0.15, 0.15, 1)
            Ellipse(pos=(cx-e*1.2, cy-e*0.4), size=(e*2.4, e*2.4))
            Color(*WHITE)
            Ellipse(pos=(cx-h*0.65, cy+e*0.5), size=(e*2.0, e*2.0))
            Ellipse(pos=(cx+h*0.30, cy+e*0.5), size=(e*2.0, e*2.0))
        elif name == "mgba":
            Color(*WHITE)
            Rectangle(pos=(cx-q*0.75, cy-e*0.3), size=(s*0.42, e*1.5))
            Color(0.15, 0.85, 0.35, 1)
            Ellipse(pos=(cx+q*0.20, cy-e*1.4), size=(e*2.6, e*2.6))
        elif name == "drastic":
            Color(0.05, 0.78, 0.95, 1)
            RoundedRectangle(pos=(cx-h+e*2, cy+e*1.1), size=(s-e*4, h*0.64), radius=[dp(6)])
            RoundedRectangle(pos=(cx-h+e*2, cy-h*0.60), size=(s-e*4, h*0.64), radius=[dp(6)])
        elif name == "yuzu":
            Color(*WHITE)
            Line(circle=(cx-q*0.32, cy, q*0.70), width=dp(2.8))
            Line(circle=(cx+q*0.32, cy, q*0.70), width=dp(2.8))
        elif name == "steam":
            Color(*WHITE)
            Ellipse(pos=(cx-q*0.78, cy-q*0.78), size=(s*0.52, s*0.52))
            Color(0.10, 0.17, 0.27, 1)
            Ellipse(pos=(cx-q*0.40, cy-q*0.40), size=(s*0.26, s*0.26))
            Color(*WHITE)
            Line(points=[cx-q*0.02, cy+q*0.10, cx+h*0.42, cy+h*0.22], width=dp(3.0))
            Ellipse(pos=(cx+h*0.18, cy+h*0.04), size=(s*0.22, s*0.22))
        elif name == "moonlight":
            Color(0.95, 0.88, 0.30, 1)
            Ellipse(pos=(cx-q*0.85, cy-q*0.85), size=(s*0.56, s*0.56))
            Color(0.08, 0.08, 0.22, 1)
            Ellipse(pos=(cx-q*0.22, cy-q*0.88), size=(s*0.52, s*0.52))
        elif name == "discord":
            Color(*WHITE)
            RoundedRectangle(pos=(cx-h*0.72, cy-h*0.52), size=(s*0.72, s*0.52), radius=[dp(10)])
            Color(0.32, 0.37, 0.85, 1)
            Ellipse(pos=(cx-q*0.75, cy-e*0.3), size=(e*2.2, e*2.2))
            Ellipse(pos=(cx+q*0.22, cy-e*0.3), size=(e*2.2, e*2.2))
        elif name == "android_app":
            Color(1, 1, 1, 0.90)
            RoundedRectangle(pos=(cx-h*0.72, cy-h*0.72), size=(s*0.72, s*0.72), radius=[dp(12)])
            Color(0.15, 0.15, 0.20, 0.85)
            Triangle(points=[cx-q*0.45, cy-q*0.55, cx-q*0.45, cy+q*0.55, cx+q*0.65, cy])
        elif name == "news":
            Color(*NRED)
            RoundedRectangle(pos=(cx-h*0.78, cy-h*0.55), size=(s*0.78, s*0.62), radius=[dp(6)])
            Triangle(points=[cx-q*0.5, cy-h*0.55, cx-q*0.1, cy-h*0.55, cx-q*0.55, cy-h*0.85])
            Color(*WHITE)
            Rectangle(pos=(cx-q*0.9, cy+e*0.2), size=(s*0.44, e*1.2))
            Rectangle(pos=(cx-q*0.9, cy-e*1.4), size=(s*0.30, e*1.2))
        elif name == "shop":
            Color(*NORG)
            RoundedRectangle(pos=(cx-h*0.72, cy-h*0.78), size=(s*0.72, s*0.68), radius=[dp(5)])
            Line(points=[cx-q*0.48, cy+e*0.6, cx-q*0.48, cy+h*0.68,
                         cx+q*0.48, cy+h*0.68, cx+q*0.48, cy+e*0.6], width=dp(2.4))
        elif name == "gallery_dock":
            Color(*NBLU)
            RoundedRectangle(pos=(cx-h*0.76, cy-h*0.76), size=(s*0.76, s*0.76), radius=[dp(6)])
            Color(*WHITE)
            Ellipse(pos=(cx-q*0.85, cy+e*0.8), size=(e*2.4, e*2.4))
            Triangle(points=[cx-h*0.56, cy-h*0.48, cx-e*0.4, cy+e*1.4, cx+q*0.5, cy-h*0.48])
            Triangle(points=[cx-e*0.2, cy-h*0.48, cx+q*0.6, cy+e*0.6, cx+h*0.56, cy-h*0.48])
        elif name == "controllers":
            Color(*fg)
            RoundedRectangle(pos=(cx-h*0.76, cy-h*0.72), size=(h*0.64, s*0.72), radius=[dp(7), 0, 0, dp(7)])
            RoundedRectangle(pos=(cx+h*0.12, cy-h*0.72), size=(h*0.64, s*0.72), radius=[0, dp(7), dp(7), 0])
            col_in = SURFACE if light else BG
            Color(*col_in)
            Ellipse(pos=(cx-h*0.54, cy+e*1.2), size=(e*1.8, e*1.8))
            Ellipse(pos=(cx+h*0.26, cy-e*1.4), size=(e*1.8, e*1.8))
        elif name == "apps_import":
            Color(*NGRN)
            Line(points=[cx-h*0.62, cy, cx+h*0.62, cy], width=dp(3.0))
            Line(points=[cx, cy-h*0.62, cx, cy+h*0.62], width=dp(3.0))
        elif name == "settings":
            Color(*fg)
            Ellipse(pos=(cx-h*0.68, cy-h*0.68), size=(s*0.68, s*0.68))
            for ang in range(0, 360, 45):
                r = math.radians(ang)
                tx = cx + math.cos(r) * h * 0.72
                ty = cy + math.sin(r) * h * 0.72
                Ellipse(pos=(tx-e*1.1, ty-e*1.1), size=(e*2.2, e*2.2))
            col_in = SURFACE if light else BG
            Color(*col_in)
            Ellipse(pos=(cx-q*0.62, cy-q*0.62), size=(s*0.31, s*0.31))
        elif name == "power_blue":
            Color(*fg)
            Line(circle=(cx, cy, h*0.62), width=dp(2.6), angle_start=45, angle_end=315)
            Line(points=[cx, cy+e*0.8, cx, cy+h*0.75], width=dp(2.6))
        else:
            Color(*fg)
            RoundedRectangle(pos=(cx-h*0.7, cy-h*0.7), size=(s*0.7, s*0.7), radius=[dp(6)])


# ─────────────────────────────────────────────────────────────────────────────
# DATOS BASE DE APPS Y DOCK
# ─────────────────────────────────────────────────────────────────────────────

DEFAULT_GAMES = []

DOCK = [
    {"name": "Noticias",       "icon": "news",         "pkg": "com.google.android.apps.magazines", "pc": "https://news.google.com", "action": "news"},
    {"name": "Nintendo eShop", "icon": "shop",         "pkg": "com.android.vending",               "pc": "https://play.google.com"},
    {"name": "Álbum",          "icon": "gallery_dock", "pkg": "com.google.android.apps.photos",    "pc": "explorer"},
    {"name": "Mandos",         "icon": "controllers",  "pkg": None, "pc": None, "action": "controller_test"},
    {"name": "Importar Apps",  "icon": "apps_import",  "pkg": None, "pc": None, "action": "import_apps"},
    {"name": "Configuración",  "icon": "settings",     "pkg": None, "pc": None, "action": "settings"},
    {"name": "Modo reposo",    "icon": "power_blue",   "pkg": None, "pc": None, "action": "quit"},
]


# ─────────────────────────────────────────────────────────────────────────────
# COMPONENTES UI (GAME TILE Y DOCK ICON)
# ─────────────────────────────────────────────────────────────────────────────

class GameTile(ButtonBehavior, Widget):
    selected = BooleanProperty(False)
    pulse_alpha = NumericProperty(1.0)

    BASE_SIZE = dp(215)
    SEL_SIZE  = dp(232)

    def __init__(self, data, **kwargs):
        super().__init__(**kwargs)
        self.data = data
        self.size_hint = (None, None)
        self.size = (self.BASE_SIZE, self.BASE_SIZE)
        self._pulse_anim = None
        self.bind(
            pos=self._redraw,
            size=self._redraw,
            selected=self._redraw,
            pulse_alpha=self._redraw,
        )

    def _redraw(self, *a):
        self.canvas.before.clear()
        cx = self.center_x
        cy = self.center_y
        pad_out = dp(6)

        with self.canvas.before:
            Color(0, 0, 0, 0.16 if not self.selected else 0.26)
            RoundedRectangle(
                pos=(self.x + dp(2), self.y - dp(4)),
                size=(self.width, self.height),
                radius=[dp(6)],
            )

            if self.selected:
                Color(SEL_CYAN[0], SEL_CYAN[1], SEL_CYAN[2], 0.30 * self.pulse_alpha)
                RoundedRectangle(
                    pos=(self.x - pad_out - dp(3), self.y - pad_out - dp(3)),
                    size=(self.width + (pad_out + dp(3)) * 2, self.height + (pad_out + dp(3)) * 2),
                    radius=[dp(10)],
                )
                Color(SEL_CYAN[0], SEL_CYAN[1], SEL_CYAN[2], 0.75 + 0.25 * self.pulse_alpha)
                Line(
                    rounded_rectangle=[
                        self.x - pad_out,
                        self.y - pad_out,
                        self.width + pad_out * 2,
                        self.height + pad_out * 2,
                        dp(8),
                    ],
                    width=dp(3.2),
                )

            Color(*self.data.get("color", [0.15, 0.35, 0.75, 1]))
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(5)])

            icon_sz = min(self.width, self.height) * (0.72 if self.data.get("pkg") and not is_pc_mode() else 0.48)
            draw_icon_on(
                self.canvas.before,
                self.data.get("icon", "android_app"),
                cx,
                cy,
                size=icon_sz,
                pkg=self.data.get("pkg"),
            )

    def on_selected(self, *a):
        if self._pulse_anim:
            self._pulse_anim.cancel(self)
            self._pulse_anim = None

        if self.selected:
            Animation(size=(self.SEL_SIZE, self.SEL_SIZE), duration=0.12, t="out_quad").start(self)
            self._pulse_anim = (
                Animation(pulse_alpha=0.35, duration=0.65, t="in_out_sine")
                + Animation(pulse_alpha=1.0, duration=0.65, t="in_out_sine")
            )
            self._pulse_anim.repeat = True
            self._pulse_anim.start(self)
        else:
            self.pulse_alpha = 1.0
            Animation(size=(self.BASE_SIZE, self.BASE_SIZE), duration=0.10, t="out_quad").start(self)


class DockIcon(ButtonBehavior, Widget):
    selected = BooleanProperty(False)

    def __init__(self, data, **kwargs):
        super().__init__(**kwargs)
        self.data = data
        self.size_hint = (None, None)
        self.size = (dp(62), dp(62))
        self.bind(pos=self._redraw, size=self._redraw, selected=self._redraw)

    def _redraw(self, *a):
        self.canvas.before.clear()
        r  = dp(26) if not self.selected else dp(28)
        cx = self.center_x
        cy = self.center_y

        with self.canvas.before:
            Color(0, 0, 0, 0.14)
            Ellipse(pos=(cx - r + dp(1), cy - r - dp(2)), size=(r * 2, r * 2))

            Color(*SURFACE)
            Ellipse(pos=(cx - r, cy - r), size=(r * 2, r * 2))

            if self.selected:
                Color(*SEL_CYAN)
                Line(circle=(cx, cy, r + dp(3)), width=dp(2.6))

            is_light = not bool(_get_app_config().get("dark_mode", False))
            draw_icon_on(
                self.canvas.before,
                self.data["icon"],
                cx,
                cy,
                size=r * 1.05,
                light=is_light,
            )


# ─────────────────────────────────────────────────────────────────────────────
# HOME SCREEN (QLAUNCH) CON HORA, CALENDARIO, CLIMA Y BATERÍA
# ─────────────────────────────────────────────────────────────────────────────

class HomeScreen(Screen):
    game_sel = NumericProperty(0)
    dock_sel = NumericProperty(0)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._gtiles = []
        self._dicons = []
        self._games_data = []
        self._focus  = "games"
        self._root = None
        self._stick_cooldown = 0.0
        self._build()
        Window.bind(on_key_down=self._key)
        Window.bind(on_joy_button_down=self._joy_down,
                    on_joy_hat=self._joy_hat,
                    on_joy_axis=self._joy_axis)
        Window.bind(size=lambda *a: self._reflow())

    def _build(self):
        W = Window.width
        H = Window.height
        root = FloatLayout()
        self._root = root

        with root.canvas.before:
            self._bg_col = Color(*BG)
            self._bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda *a: setattr(self._bg, "pos", root.pos),
                  size=lambda *a: setattr(self._bg, "size", root.size))

        self._build_topbar(root, W, H)

        self._sel_title = Label(
            text="",
            font_size=dp(20),
            bold=True,
            color=SEL_CYAN,
            halign="left",
            valign="middle",
            size_hint=(None, None),
            size=(W - dp(120), dp(34)),
        )
        self._sel_title.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        root.add_widget(self._sel_title)

        self.scroll = ScrollView(
            size_hint=(None, None),
            do_scroll_x=True,
            do_scroll_y=False,
            bar_width=0,
        )
        self.grid = GridLayout(
            rows=1,
            spacing=dp(18),
            padding=[dp(64), dp(18), dp(64), dp(18)],
            size_hint=(None, 1),
        )
        self.grid.bind(minimum_width=self.grid.setter("width"))
        self.scroll.add_widget(self.grid)
        root.add_widget(self.scroll)

        self._dock_tooltip = Label(
            text="",
            font_size=dp(13),
            bold=True,
            color=SEL_CYAN,
            halign="center",
            size_hint=(None, None),
            size=(dp(240), dp(24)),
            opacity=0,
        )
        root.add_widget(self._dock_tooltip)

        self._build_dock(root, W, H)

        self._footer_line = Widget(size_hint=(None, None))
        root.add_widget(self._footer_line)

        self._con_icon = Widget(size_hint=(None, None), size=(dp(34), dp(22)))
        root.add_widget(self._con_icon)

        self._hints = Label(
            text="(Y) Importar Apps    (A) Iniciar",
            font_size=dp(13),
            bold=True,
            color=TEXT_MAIN,
            halign="right",
            valign="middle",
            size_hint=(None, None),
            size=(dp(360), dp(28)),
        )
        self._hints.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        root.add_widget(self._hints)

        self.add_widget(root)
        self.reload_games()
        self._reflow()

    def reload_games(self):
        cfg = _get_app_config()
        imported = cfg.get("imported_apps") or []
        hidden = set(cfg.get("hidden_apps") or [])

        combined = []
        seen_pkgs = set()

        for g in DEFAULT_GAMES:
            key = g.get("pkg") or g.get("name")
            if key in hidden:
                continue
            combined.append(g)
            if g.get("pkg"):
                seen_pkgs.add(g["pkg"].split("/", 1)[0])

        for imp in imported:
            pkg = imp.get("pkg") or ""
            base = pkg.split("/", 1)[0]
            if pkg in hidden or base in hidden or base in seen_pkgs:
                continue
            seen_pkgs.add(base)
            combined.append(imp)

        self._games_data = combined
        self.grid.clear_widgets()
        self._gtiles.clear()

        for g in self._games_data:
            t = GameTile(data=g)
            t.bind(on_press=lambda tile=t: self._game_press(tile))
            self._gtiles.append(t)
            self.grid.add_widget(t)

        if self._gtiles:
            self.game_sel = min(self.game_sel, len(self._gtiles) - 1)
        else:
            self.game_sel = 0

        self._update_games()
        self._update_dock()

    def _reflow(self):
        if not self._root:
            return

        W = Window.width
        H = Window.height
        TOP_H    = dp(58)
        FOOTER_H = dp(44)
        DOCK_H   = dp(84)
        TITLE_H  = dp(36)

        if hasattr(self, "_avatar"):
            self._avatar.pos = (dp(28), H - TOP_H + dp(8))
            self._redraw_avatar()
        if hasattr(self, "_clk"):
            self._clk.pos = (W - dp(145), H - TOP_H + dp(14))
            self._clk.color = TEXT_MAIN
        if hasattr(self, "_date_lbl"):
            self._date_lbl.pos = (W - dp(260), H - TOP_H + dp(14))
            self._date_lbl.color = TEXT_SUB
        if hasattr(self, "_weather_lbl"):
            self._weather_lbl.pos = (W - dp(380), H - TOP_H + dp(14))
            self._weather_lbl.color = TEXT_MAIN
        if hasattr(self, "_wifi_w"):
            self._wifi_w.pos = (W - dp(85), H - TOP_H + dp(16))
            self._redraw_wifi()
        if hasattr(self, "_bat_w"):
            self._bat_w.pos = (W - dp(52), H - TOP_H + dp(17))
            self._redraw_bat()

        tile_area_h = GameTile.SEL_SIZE + dp(36)
        scroll_y = FOOTER_H + DOCK_H + dp(14)
        if scroll_y + tile_area_h + TITLE_H > H - TOP_H:
            scroll_y = max(FOOTER_H + DOCK_H, (H - TOP_H - tile_area_h) * 0.5)

        if hasattr(self, "scroll"):
            self.scroll.size = (W, tile_area_h)
            self.scroll.pos = (0, scroll_y)

        if hasattr(self, "_sel_title"):
            self._sel_title.size = (W - dp(128), TITLE_H)
            self._sel_title.pos = (dp(64), scroll_y + tile_area_h + dp(2))
            self._sel_title.color = SEL_CYAN

        if self._dicons:
            n = len(self._dicons)
            gap = dp(76)
            x0 = W / 2 - (n - 1) * gap / 2
            dock_y = FOOTER_H + dp(14)
            for i, ic in enumerate(self._dicons):
                ic.pos = (x0 + i * gap - ic.width / 2, dock_y)
            self._update_dock_tooltip()

        if hasattr(self, "_footer_line"):
            self._footer_line.canvas.clear()
            with self._footer_line.canvas:
                Color(*DIVIDER)
                Line(points=[dp(24), FOOTER_H, W - dp(24), FOOTER_H], width=dp(1.2))

        if hasattr(self, "_con_icon"):
            self._con_icon.pos = (dp(32), dp(11))
            self._redraw_console_icon()

        if hasattr(self, "_hints"):
            self._hints.pos = (W - dp(392), dp(8))
            self._hints.color = TEXT_MAIN

    def _redraw_avatar(self):
        self._avatar.canvas.clear()
        with self._avatar.canvas:
            Color(*WHITE)
            Ellipse(pos=(self._avatar.x - dp(2), self._avatar.y - dp(2)),
                    size=(self._avatar.width + dp(4), self._avatar.height + dp(4)))
            Color(*NYLW)
            Ellipse(pos=self._avatar.pos, size=self._avatar.size)
            cx = self._avatar.center_x
            cy = self._avatar.center_y
            Color(0.22, 0.12, 0.02, 1)
            Ellipse(pos=(cx - dp(6), cy + dp(2)), size=(dp(4.5), dp(4.5)))
            Ellipse(pos=(cx + dp(2), cy + dp(2)), size=(dp(4.5), dp(4.5)))
            Line(points=[cx - dp(6), cy - dp(4), cx - dp(2), cy - dp(8), cx + dp(2), cy - dp(8), cx + dp(6), cy - dp(4)], width=dp(1.6))

    def _redraw_wifi(self):
        self._wifi_w.canvas.clear()
        with self._wifi_w.canvas:
            Color(*TEXT_MAIN)
            Line(circle=(self._wifi_w.center_x, self._wifi_w.y + dp(3), dp(14)), width=dp(1.6),
                 angle_start=25, angle_end=155)
            Line(circle=(self._wifi_w.center_x, self._wifi_w.y + dp(3), dp(9)), width=dp(1.6),
                 angle_start=30, angle_end=150)
            Line(circle=(self._wifi_w.center_x, self._wifi_w.y + dp(3), dp(4)), width=dp(1.6),
                 angle_start=35, angle_end=145)
            Ellipse(pos=(self._wifi_w.center_x - dp(2), self._wifi_w.y), size=(dp(4), dp(4)))

    def _redraw_bat(self):
        self._bat_w.canvas.clear()
        pct, charging = get_battery_info()
        with self._bat_w.canvas:
            Color(*TEXT_MAIN)
            Line(rounded_rectangle=[self._bat_w.x, self._bat_w.y + dp(2),
                                    dp(24), dp(13), dp(2)], width=dp(1.5))
            Rectangle(pos=(self._bat_w.x + dp(24), self._bat_w.y + dp(5.5)), size=(dp(3), dp(6)))
            Color(0.15, 0.78, 0.25, 1) if not charging else Color(0.10, 0.60, 0.95, 1)
            fill_w = max(dp(2), dp(19) * (pct / 100.0))
            RoundedRectangle(pos=(self._bat_w.x + dp(2.5), self._bat_w.y + dp(4.5)),
                             size=(fill_w, dp(8)), radius=[dp(1)])

    def _redraw_console_icon(self):
        self._con_icon.canvas.clear()
        x, y = self._con_icon.pos
        with self._con_icon.canvas:
            Color(*TEXT_MAIN)
            RoundedRectangle(pos=(x, y), size=(dp(7), dp(20)), radius=[dp(3), 0, 0, dp(3)])
            Line(rectangle=[x + dp(9), y + dp(1), dp(16), dp(18)], width=dp(1.3))
            RoundedRectangle(pos=(x + dp(27), y), size=(dp(7), dp(20)), radius=[0, dp(3), dp(3), 0])

    def _build_topbar(self, root, W, H):
        TOP_H = dp(58)
        self._avatar = Widget(size_hint=(None, None), size=(dp(42), dp(42)),
                              pos=(dp(28), H - TOP_H + dp(8)))
        self._redraw_avatar()
        root.add_widget(self._avatar)

        # Clima
        self._weather_lbl = Label(
            text="☀️ --°C",
            font_size=dp(14),
            bold=True,
            color=TEXT_MAIN,
            pos=(W - dp(380), H - TOP_H + dp(14)),
            size=(dp(100), dp(24)),
            halign="right"
        )
        self._weather_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        root.add_widget(self._weather_lbl)

        # Calendario (Fecha)
        self._date_lbl = Label(
            text="",
            font_size=dp(14),
            bold=True,
            color=TEXT_SUB,
            pos=(W - dp(260), H - TOP_H + dp(14)),
            size=(dp(100), dp(24)),
            halign="right"
        )
        self._date_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        root.add_widget(self._date_lbl)

        # Hora
        self._clk = Label(
            text="00:00",
            font_size=dp(18),
            bold=True,
            color=TEXT_MAIN,
            pos=(W - dp(145), H - TOP_H + dp(14)),
            size=(dp(64), dp(24)),
        )
        root.add_widget(self._clk)

        # Wi-Fi & Batería
        self._wifi_w = Widget(size_hint=(None, None), size=(dp(24), dp(20)),
                              pos=(W - dp(85), H - TOP_H + dp(16)))
        self._redraw_wifi()

        self._bat_w = Widget(size_hint=(None, None), size=(dp(30), dp(18)),
                             pos=(W - dp(52), H - TOP_H + dp(17)))
        self._redraw_bat()

        for w in [self._wifi_w, self._bat_w]:
            root.add_widget(w)

        Clock.schedule_interval(self._tick, 1)
        # Actualizar clima cada 15 minutos
        fetch_weather_data(self._update_weather_text)
        Clock.schedule_interval(lambda dt: fetch_weather_data(self._update_weather_text), 900)
        self._tick(0)

    def _update_weather_text(self, text):
        if hasattr(self, "_weather_lbl"):
            self._weather_lbl.text = text

    def _tick(self, dt):
        now = datetime.datetime.now()
        self._clk.text = now.strftime("%H:%M")
        
        # Formato de calendario / fecha (ej: Lun. 6 dic.)
        days = ["Lun.", "Mar.", "Mié.", "Jue.", "Vie.", "Sáb.", "Dom."]
        months = ["ene.", "feb.", "mar.", "abr.", "may.", "jun.", "jul.", "ago.", "sep.", "oct.", "nov.", "dic."]
        d_name = days[now.weekday()]
        m_name = months[now.month - 1]
        self._date_lbl.text = f"{d_name} {now.day} {m_name}"

    def _build_dock(self, root, W, H):
        for d in DOCK:
            ic = DockIcon(data=d)
            ic.bind(on_press=lambda ico=ic: self._dock_press(ico))
            self._dicons.append(ic)
            root.add_widget(ic)

    def _update_games(self):
        for i, t in enumerate(self._gtiles):
            t.selected = (i == self.game_sel) and (self._focus == "games")

        if self._gtiles and self._focus == "games":
            self._sel_title.text = self._gtiles[self.game_sel].data.get("name", "")
            self._sel_title.opacity = 1
        else:
            self._sel_title.opacity = 0

        tile_w = GameTile.BASE_SIZE + dp(18)
        total  = len(self._gtiles) * tile_w + dp(128)
        vis    = self.scroll.width
        if total > vis and len(self._gtiles) > 1:
            target = max(0.0, self.game_sel * tile_w - vis * 0.30)
            sv = min(max(target / (total - vis), 0.0), 1.0)
            Animation(scroll_x=sv, duration=0.16, t="out_quad").start(self.scroll)

    def _update_dock(self):
        for i, ic in enumerate(self._dicons):
            ic.selected = (i == self.dock_sel) and (self._focus == "dock")
        self._update_dock_tooltip()

    def _update_dock_tooltip(self):
        if not hasattr(self, "_dock_tooltip") or not self._dicons:
            return
        if self._focus == "dock":
            ic = self._dicons[self.dock_sel]
            self._dock_tooltip.text = ic.data.get("name", "")
            self._dock_tooltip.center_x = ic.center_x
            self._dock_tooltip.y = ic.top + dp(6)
            self._dock_tooltip.opacity = 1
        else:
            self._dock_tooltip.opacity = 0

    def _game_press(self, tile):
        play_sound("Run Title.wav")
        self.game_sel = self._gtiles.index(tile)
        self._focus = "games"
        self._update_games()
        self._update_dock()
        launch(tile.data)

    def _dock_press(self, icon):
        action = icon.data.get("action")
        if action == "news":
            play_sound("News.wav")
        elif action == "quit":
            play_sound("Turn Off.wav")
            Clock.schedule_once(lambda dt: launch(icon.data), 0.5)
            return
        elif action == "controller_test":
            play_sound("Controller.wav")
        else:
            play_sound("Enter & Back.wav")

        self.dock_sel = self._dicons.index(icon)
        self._focus = "dock"
        self._update_games()
        self._update_dock()
        launch(icon.data)

    def _nav_left(self):
        play_sound("moverse entre tarjetas.wav")
        if self._focus == "games" and self._gtiles:
            self.game_sel = max(self.game_sel - 1, 0)
            self._update_games()
        elif self._focus == "dock":
            self.dock_sel = max(self.dock_sel - 1, 0)
            self._update_dock()

    def _nav_right(self):
        play_sound("moverse entre tarjetas.wav")
        if self._focus == "games" and self._gtiles:
            self.game_sel = min(self.game_sel + 1, len(self._gtiles) - 1)
            self._update_games()
        elif self._focus == "dock":
            self.dock_sel = min(self.dock_sel + 1, len(self._dicons) - 1)
            self._update_dock()

    def _nav_down(self):
        play_sound("moverse entre tarjetas.wav")
        if self._focus == "games":
            self._focus = "dock"
            self._update_games()
            self._update_dock()

    def _nav_up(self):
        play_sound("moverse entre tarjetas.wav")
        if self._focus == "dock":
            self._focus = "games"
            self._update_games()
            self._update_dock()

    def _activate_selected(self):
        if self._focus == "games" and self._gtiles:
            launch(self._gtiles[self.game_sel].data)
        elif self._focus == "dock" and self._dicons:
            launch(self._dicons[self.dock_sel].data)

    def _key(self, window, key, scancode, codepoint, modifier):
        if self.manager and self.manager.current != "home":
            return False

        if key in (275, ord('d'), 1073741931):
            self._nav_right()
        elif key in (276, ord('a'), 1073741930):
            self._nav_left()
        elif key in (274, ord('s'), 1073741929):
            self._nav_down()
        elif key in (273, ord('w'), 1073741928):
            self._nav_up()
        elif key in (13, ord('z'), ord(' '), 1073741925):
            self._activate_selected()
        elif key in (ord('y'), 1073741921):
            launch({"action": "import_apps"})
        elif key in (ord('q'), 1073741939):
            if self._focus == "games" and self._gtiles:
                self.game_sel = max(self.game_sel - 3, 0)
                self._update_games()
        elif key in (ord('e'), 1073741940):
            if self._focus == "games" and self._gtiles:
                self.game_sel = min(self.game_sel + 3, len(self._gtiles) - 1)
                self._update_games()
        elif key in (27, 1073741924):
            if self._focus == "dock":
                self._nav_up()
        else:
            return False
        return True

    def _joy_down(self, window, stickid, buttonid):
        if self.manager and self.manager.current != "home":
            return
        if buttonid == 0:
            self._activate_selected()
        elif buttonid == 1:
            self._nav_up()
        elif buttonid == 3:
            launch({"action": "import_apps"})
        elif buttonid == 4:
            if self._focus == "games" and self._gtiles:
                self.game_sel = max(self.game_sel - 3, 0)
                self._update_games()
        elif buttonid == 5:
            if self._focus == "games" and self._gtiles:
                self.game_sel = min(self.game_sel + 3, len(self._gtiles) - 1)
                self._update_games()
        elif buttonid == 11:
            self._nav_up()
        elif buttonid == 12:
            self._nav_down()
        elif buttonid == 13:
            self._nav_left()
        elif buttonid == 14:
            self._nav_right()

    def _joy_hat(self, window, stickid, hatid, value):
        if self.manager and self.manager.current != "home":
            return
        x, y = value
        if x < 0:
            self._nav_left()
        elif x > 0:
            self._nav_right()
        if y > 0:
            self._nav_up()
        elif y < 0:
            self._nav_down()

    def _joy_axis(self, window, stickid, axisid, value):
        if self.manager and self.manager.current != "home":
            return
        norm = value / 32768.0 if abs(value) > 1.5 else float(value)
        if abs(norm) < 0.55:
            return

        now = Clock.get_time()
        if now - self._stick_cooldown < 0.18:
            return
        self._stick_cooldown = now

        if axisid == 0:
            if norm < 0:
                self._nav_left()
            else:
                self._nav_right()
        elif axisid == 1:
            if norm < 0:
                self._nav_up()
            else:
                self._nav_down()

    def on_enter(self):
        play_sound("Home.wav")
        self.reload_games()
        self.opacity = 0
        Animation(opacity=1, duration=0.35).start(self)

    def apply_theme(self):
        try:
            self._bg_col.rgba = BG
        except Exception:
            pass
        for t in self._gtiles:
            t._redraw()
        for ic in self._dicons:
            ic._redraw()
        self._reflow()


# ─────────────────────────────────────────────────────────────────────────────
# OTRAS PANTALLAS (IMPORT APPS, SETTINGS, BOOT, CONTROLLER TEST)
# ─────────────────────────────────────────────────────────────────────────────

class ImportAppsScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._installed = []
        self._selected_idx = 0
        self._rows = []
        self._build()
        Window.bind(on_key_down=self._key, on_joy_button_down=self._joy_down, on_joy_hat=self._joy_hat)

    def _build(self):
        root = FloatLayout()
        with root.canvas.before:
            self._bg_col = Color(*BG)
            self._bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda *a: setattr(self._bg, "pos", root.pos),
                  size=lambda *a: setattr(self._bg, "size", root.size))

        top = BoxLayout(orientation="horizontal", size_hint=(1, None), height=dp(56),
                        padding=[dp(24), dp(10)], pos_hint={"top": 1})
        self._title = Label(text="Importar Aplicaciones Instaladas", font_size=dp(18), bold=True,
                            color=TEXT_MAIN, halign="left", valign="middle")
        self._title.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        top.add_widget(self._title)

        btn_back = Button(text="(B) Volver", size_hint=(None, 1), width=dp(130),
                          background_normal="", background_color=SEL_CYAN, color=WHITE, bold=True)
        btn_back.bind(on_release=lambda *a: self._go_back())
        top.add_widget(btn_back)
        root.add_widget(top)

        self._info = Label(
            text="Selecciona las aplicaciones que deseas mostrar en el menú principal:",
            font_size=dp(13), color=TEXT_SUB, size_hint=(1, None), height=dp(28),
            pos_hint={"x": 0, "top": 0.89}, halign="center",
        )
        root.add_widget(self._info)

        self._scroll = ScrollView(size_hint=(0.88, 0.72), pos_hint={"center_x": 0.5, "y": 0.10})
        self._list_box = GridLayout(cols=1, spacing=dp(8), size_hint_y=None, padding=[dp(8), dp(8)])
        self._list_box.bind(minimum_height=self._list_box.setter("height"))
        self._scroll.add_widget(self._list_box)
        root.add_widget(self._scroll)

        self.add_widget(root)

    def apply_theme(self):
        self._bg_col.rgba = BG
        self._title.color = TEXT_MAIN
        self._info.color = TEXT_SUB
        self._populate()

    def on_enter(self):
        play_sound("enter-User.wav")
        self._scan_apps()

    def _scan_apps(self):
        if is_pc_mode():
            self._installed = [
                {"name": "Google Chrome", "icon": "android_app", "color": [0.15, 0.45, 0.85, 1],
                 "pkg": "com.android.chrome", "pc": "https://google.com", "imported": True},
                {"name": "YouTube", "icon": "android_app", "color": [0.85, 0.10, 0.12, 1],
                 "pkg": "com.google.android.youtube", "pc": "https://youtube.com", "imported": True},
                {"name": "Spotify", "icon": "android_app", "color": [0.10, 0.72, 0.35, 1],
                 "pkg": "com.spotify.music", "pc": "https://open.spotify.com", "imported": True},
            ]
        else:
            self._installed = get_installed_android_apps()

        self._selected_idx = 0
        self._populate()

    def _populate(self):
        self._list_box.clear_widgets()
        self._rows.clear()

        if not self._installed:
            self._list_box.add_widget(Label(
                text="No se encontraron aplicaciones adicionales instaladas.",
                font_size=dp(14), color=TEXT_SUB, size_hint_y=None, height=dp(60)
            ))
            return

        cfg = _get_app_config()
        imported_pkgs = {x.get("pkg") for x in (cfg.get("imported_apps") or [])}

        for idx, app_item in enumerate(self._installed):
            is_added = app_item["pkg"] in imported_pkgs
            is_sel = (idx == self._selected_idx)

            row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(52),
                            padding=[dp(14), dp(6)], spacing=dp(12))
            with row.canvas.before:
                Color(*(SEL_CYAN if is_sel else SURFACE))
                bg_rect = RoundedRectangle(pos=row.pos, size=row.size, radius=[dp(8)])
            row.bind(pos=lambda inst, val, r=bg_rect: setattr(r, "pos", val),
                     size=lambda inst, val, r=bg_rect: setattr(r, "size", val))

            lbl = Label(
                text=app_item["name"],
                font_size=dp(15),
                bold=is_sel,
                color=WHITE if is_sel else TEXT_MAIN,
                halign="left",
                valign="middle",
            )
            lbl.bind(size=lambda inst, val: setattr(inst, "text_size", val))
            row.add_widget(lbl)

            status_btn = Button(
                text="✓ En el menú" if is_added else "+ Añadir",
                size_hint=(None, 1),
                width=dp(135),
                background_normal="",
                background_color=NGRN if is_added else (0.30, 0.30, 0.36, 1),
                color=WHITE,
                bold=True,
            )
            status_btn.bind(on_release=lambda *a, i=idx: self._toggle_app(i))
            row.add_widget(status_btn)

            self._list_box.add_widget(row)
            self._rows.append(row)

    def _toggle_app(self, idx):
        if idx < 0 or idx >= len(self._installed):
            return
        self._selected_idx = idx
        item = self._installed[idx]
        app = App.get_running_app()
        if not app:
            return

        imported = list(app.config_data.get("imported_apps") or [])
        exists = [x for x in imported if x.get("pkg") == item["pkg"]]
        if exists:
            imported = [x for x in imported if x.get("pkg") != item["pkg"]]
        else:
            imported.append(item)

        app.config_data["imported_apps"] = imported
        app.save_config()
        self._populate()

    def _key(self, window, key, scancode, codepoint, modifier):
        play_sound("moverse entre tarjetas.wav")
        if self.manager and self.manager.current != "import_apps":
            return False
        if key in (274, ord('s')):
            if self._installed:
                self._selected_idx = min(self._selected_idx + 1, len(self._installed) - 1)
                self._populate()
        elif key in (273, ord('w')):
            if self._installed:
                self._selected_idx = max(self._selected_idx - 1, 0)
                self._populate()
        elif key in (13, ord('z'), ord(' ')):
            self._toggle_app(self._selected_idx)
        elif key in (27,):
            self._go_back()
        else:
            return False
        return True

    def _joy_down(self, window, stickid, buttonid):
        if self.manager and self.manager.current != "import_apps":
            return
        if buttonid == 0:
            self._toggle_app(self._selected_idx)
        elif buttonid == 1:
            self._go_back()
        elif buttonid == 11 and self._installed:
            play_sound("moverse entre tarjetas.wav")
            self._selected_idx = max(self._selected_idx - 1, 0)
            self._populate()
        elif buttonid == 12 and self._installed:
            play_sound("moverse entre tarjetas.wav")
            self._selected_idx = min(self._selected_idx + 1, len(self._installed) - 1)
            self._populate()

    def _joy_hat(self, window, stickid, hatid, value):
        if self.manager and self.manager.current != "import_apps":
            return
        _, y = value
        if y > 0 and self._installed:
            play_sound("moverse entre tarjetas.wav")
            self._selected_idx = max(self._selected_idx - 1, 0)
            self._populate()
        elif y < 0 and self._installed:
            play_sound("moverse entre tarjetas.wav")
            self._selected_idx = min(self._selected_idx + 1, len(self._installed) - 1)
            self._populate()

    def _go_back(self):
        play_sound("Enter & Back.wav")
        if self.manager:
            self.manager.current = "home"


class SettingsScreen(Screen):
    CATEGORIES = [
        ("internet",  "Internet"),
        ("bluetooth", "Bluetooth"),
        ("pantalla",  "Pantalla y Tema"),
        ("sistema",   "Sistema y Modo"),
    ]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._cat_idx = 0
        self._toast = None
        self._cat_buttons = []
        self._build()
        Window.bind(size=lambda *a: self._reflow())
        Window.bind(on_key_down=self._key, on_joy_button_down=self._joy_down, on_joy_hat=self._joy_hat)

    def on_enter(self):
        play_sound("enter-Settings.wav")

    def _build(self):
        root = FloatLayout()

        with root.canvas.before:
            self._bg_col = Color(*BG)
            self._bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda *a: setattr(self._bg, "pos", root.pos),
                  size=lambda *a: setattr(self._bg, "size", root.size))

        TOP_H = dp(56)
        self._title = Label(
            text="Configuración de la consola",
            font_size=dp(19),
            bold=True,
            color=TEXT_MAIN,
            size_hint=(None, None),
            size=(dp(360), TOP_H),
            pos=(dp(32), Window.height - TOP_H),
            halign="left",
            valign="middle",
        )
        self._title.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        root.add_widget(self._title)

        self._btn_back = Button(
            text="(B) Volver",
            size_hint=(None, None),
            size=(dp(124), dp(38)),
            pos=(Window.width - dp(156), Window.height - TOP_H + dp(9)),
            background_normal="",
            background_color=SEL_CYAN,
            color=WHITE,
            bold=True,
        )
        self._btn_back.bind(on_release=lambda *a: self._go_back())
        root.add_widget(self._btn_back)

        self._body = BoxLayout(
            orientation="horizontal",
            spacing=dp(20),
            padding=[dp(32), dp(14), dp(32), dp(24)],
            size_hint=(1, None),
        )
        root.add_widget(self._body)

        self._left = BoxLayout(orientation="vertical", spacing=dp(8), size_hint=(None, 1), width=dp(260))
        self._body.add_widget(self._left)

        self._right = BoxLayout(orientation="vertical", spacing=dp(12), padding=[dp(22), dp(20), dp(22), dp(20)])
        with self._right.canvas.before:
            self._right_col = Color(*SURFACE)
            self._right_bg = RoundedRectangle(pos=self._right.pos, size=self._right.size, radius=[dp(10)])
        self._right.bind(pos=lambda *a: setattr(self._right_bg, "pos", self._right.pos),
                         size=lambda *a: setattr(self._right_bg, "size", self._right.size))
        self._body.add_widget(self._right)

        for idx, (_, label) in enumerate(self.CATEGORIES):
            b = Button(
                text=label,
                size_hint=(1, None),
                height=dp(48),
                background_normal="",
                bold=True,
                font_size=dp(15),
            )
            b.bind(on_release=lambda btn, i=idx: self._select_cat_idx(i))
            self._left.add_widget(b)
            self._cat_buttons.append(b)

        self._toast = Label(
            text="",
            font_size=dp(13),
            bold=True,
            color=WHITE,
            size_hint=(None, None),
            size=(dp(460), dp(36)),
            pos=(Window.width / 2 - dp(230), dp(18)),
            opacity=0,
        )
        with self._toast.canvas.before:
            Color(0.10, 0.10, 0.14, 0.85)
            self._toast_bg = RoundedRectangle(pos=self._toast.pos, size=self._toast.size, radius=[dp(8)])
        self._toast.bind(pos=lambda *a: setattr(self._toast_bg, "pos", self._toast.pos),
                         size=lambda *a: setattr(self._toast_bg, "size", self._toast.size))
        root.add_widget(self._toast)

        self.add_widget(root)
        self._select_cat_idx(0)
        self._reflow()

    def _reflow(self):
        W = Window.width
        H = Window.height
        TOP_H = dp(56)
        self._body.size = (W, max(H - TOP_H - dp(8), dp(10)))
        self._body.pos = (0, 0)
        self._title.pos = (dp(32), H - TOP_H)
        self._btn_back.pos = (W - dp(156), H - TOP_H + dp(9))
        self._toast.pos = (W / 2 - self._toast.width / 2, dp(18))

    def apply_theme(self):
        self._bg_col.rgba = BG
        self._right_col.rgba = SURFACE
        self._title.color = TEXT_MAIN
        self._select_cat_idx(self._cat_idx)

    def _toast_msg(self, msg):
        Animation.cancel_all(self._toast)
        self._toast.text = msg
        self._toast.opacity = 1
        Animation(opacity=0, duration=1.8).start(self._toast)

    def _select_cat_idx(self, idx):
        self._cat_idx = idx % len(self.CATEGORIES)
        play_sound("moverse entre tarjetas.wav")
        for i, b in enumerate(self._cat_buttons):
            active = (i == self._cat_idx)
            b.background_color = SEL_CYAN if active else SURFACE
            b.color = WHITE if active else TEXT_MAIN
        self._build_detail(self.CATEGORIES[self._cat_idx][0])

    def _build_detail(self, cat):
        self._right.clear_widgets()

        def header(text):
            lbl = Label(text=text, font_size=dp(18), bold=True, color=TEXT_MAIN,
                        size_hint=(1, None), height=dp(32), halign="left", valign="middle")
            lbl.bind(size=lambda inst, val: setattr(inst, "text_size", val))
            self._right.add_widget(lbl)

        def row_button(text, on_press, accent=False):
            b = Button(
                text=text,
                size_hint=(1, None),
                height=dp(46),
                background_normal="",
                background_color=SEL_CYAN if accent else (0.26, 0.28, 0.34, 1),
                color=WHITE,
                bold=True,
            )
            b.bind(on_release=lambda *a: on_press())
            self._right.add_widget(b)
            return b

        def row_toggle(text, value, on_change):
            row = BoxLayout(orientation="horizontal", size_hint=(1, None), height=dp(42), spacing=dp(10))
            lbl = Label(text=text, font_size=dp(15), color=TEXT_MAIN, size_hint=(1, 1), halign="left", valign="middle")
            lbl.bind(size=lambda inst, val: setattr(inst, "text_size", val))
            row.add_widget(lbl)
            cb = CheckBox(active=bool(value), size_hint=(None, None), size=(dp(32), dp(32)))
            cb.bind(active=lambda inst, v: on_change(bool(v)))
            row.add_widget(cb)
            self._right.add_widget(row)

        def row_slider(text, value_0_1, on_change):
            box = BoxLayout(orientation="vertical", size_hint=(1, None), height=dp(72), spacing=dp(4))
            lbl = Label(text=text, font_size=dp(14), color=TEXT_MAIN, size_hint=(1, None), height=dp(24), halign="left")
            lbl.bind(size=lambda inst, val: setattr(inst, "text_size", val))
            box.add_widget(lbl)
            sld = Slider(min=0.0, max=1.0, value=float(value_0_1), step=0.02, size_hint=(1, None), height=dp(38))
            sld.bind(value=lambda inst, v: on_change(float(v)))
            box.add_widget(sld)
            self._right.add_widget(box)

        cfg = _get_app_config()

        if cat == "internet":
            header("Configuración de Internet")
            row_button("Abrir ajustes Wi-Fi del dispositivo", lambda: self._open_system("wifi"), accent=True)
            row_button("Abrir ajustes de red", lambda: self._open_system("network"))

        elif cat == "bluetooth":
            header("Mandos y sensores / Bluetooth")
            row_button("Abrir ajustes Bluetooth del dispositivo", lambda: self._open_system("bluetooth"), accent=True)
            row_button("Probar botones y sticks del mando", lambda: launch({"action": "controller_test"}))

        elif cat == "pantalla":
            header("Temas y Pantalla")
            row_toggle("Tema Básico Negro (Modo Oscuro)", cfg.get("dark_mode", False), self._set_launcher_dark)
            row_toggle("Efectos de sonido", cfg.get("sound_enabled", True), self._set_sound_enabled)

            def _br(v):
                app = App.get_running_app()
                if app:
                    app.config_data["brightness"] = float(v)
                    app.set_system_brightness(v)

            row_slider("Brillo de pantalla", float(cfg.get("brightness", 0.80)), _br)
            row_button("Abrir ajustes de pantalla del sistema", lambda: self._open_system("display"))

        elif cat == "sistema":
            header("Consola y Plataforma")
            row_button("Escanear e importar apps instaladas", lambda: launch({"action": "import_apps"}), accent=True)

            lbl = Label(text="Plataforma de lanzamiento:", font_size=dp(14), color=TEXT_SUB,
                        size_hint=(1, None), height=dp(24), halign="left")
            lbl.bind(size=lambda inst, val: setattr(inst, "text_size", val))
            self._right.add_widget(lbl)

            row = BoxLayout(orientation="horizontal", size_hint=(1, None), height=dp(44), spacing=dp(10))
            for m_key, m_lbl in [("auto", "Automático"), ("pc", "Modo PC"), ("android", "Modo Android (APK)")]:
                active = (cfg.get("force_mode") or "auto").lower() == m_key
                btn = Button(
                    text=m_lbl,
                    background_normal="",
                    background_color=SEL_CYAN if active else (0.26, 0.28, 0.34, 1),
                    color=WHITE,
                    bold=True,
                )
                btn.bind(on_release=lambda *a, mk=m_key: self._set_mode(mk))
                row.add_widget(btn)
            self._right.add_widget(row)
            row_button("Guardar configuración", lambda: self._save(), accent=True)

    def _open_system(self, kind):
        app = App.get_running_app()
        if not app or not app.open_system_settings(kind):
            play_sound("Error.wav")
            self._toast_msg("Acceso directo no disponible en este sistema.")

    def _set_sound_enabled(self, v):
        play_sound("Enter & Back.wav")
        app = App.get_running_app()
        if not app:
            return
        app.config_data["sound_enabled"] = bool(v)
        app.save_config()
        self._toast_msg(f"Efectos de sonido: {'ACTIVADOS' if v else 'DESACTIVADOS'}")

    def _set_launcher_dark(self, v):
        play_sound("Enter & Back.wav")
        app = App.get_running_app()
        if not app:
            return
        app.config_data["dark_mode"] = bool(v)
        app.save_config()
        apply_theme_from_config()
        app.refresh_screens()

    def _set_mode(self, mode):
        play_sound("Enter & Back.wav")
        app = App.get_running_app()
        if not app:
            return
        app.config_data["force_mode"] = mode
        app.save_config()
        self._select_cat_idx(self._cat_idx)
        self._toast_msg(f"Modo cambiado a: {mode.upper()}")

    def _save(self):
        play_sound("Enter & Back.wav")
        app = App.get_running_app()
        if app:
            app.save_config()
            self._toast_msg("Configuración guardada.")

    def _key(self, window, key, scancode, codepoint, modifier):
        if self.manager and self.manager.current != "settings":
            return False
        if key in (274, ord('s')):
            self._select_cat_idx(self._cat_idx + 1)
        elif key in (273, ord('w')):
            self._select_cat_idx(self._cat_idx - 1)
        elif key == 27:
            self._go_back()
        else:
            return False
        return True

    def _joy_down(self, window, stickid, buttonid):
        if self.manager and self.manager.current != "settings":
            return
        if buttonid == 1:
            self._go_back()
        elif buttonid == 11:
            self._select_cat_idx(self._cat_idx - 1)
        elif buttonid == 12:
            self._select_cat_idx(self._cat_idx + 1)

    def _joy_hat(self, window, stickid, hatid, value):
        if self.manager and self.manager.current != "settings":
            return
        _, y = value
        if y > 0:
            self._select_cat_idx(self._cat_idx - 1)
        elif y < 0:
            self._select_cat_idx(self._cat_idx + 1)

    def _go_back(self):
        play_sound("Enter & Back.wav")
        if self.manager:
            self.manager.current = "home"


class BootScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = FloatLayout()
        with root.canvas.before:
            Color(0.90, 0.00, 0.07, 1)
            self._bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda *a: setattr(self._bg, "pos", root.pos),
                  size=lambda *a: setattr(self._bg, "size", root.size))

        self._logo = Widget(size_hint=(None, None), size=(dp(92), dp(92)),
                            pos_hint={"center_x": 0.5, "center_y": 0.55},
                            opacity=0)
        self._logo.bind(pos=self._redraw_logo, size=self._redraw_logo)

        self._txt = Label(text="NINTENDO SWITCH", font_size=dp(20), bold=True,
                          color=WHITE, pos_hint={"center_x": 0.5, "center_y": 0.36},
                          opacity=0)

        root.add_widget(self._logo)
        root.add_widget(self._txt)
        self.add_widget(root)

    def _redraw_logo(self, *a):
        self._logo.canvas.clear()
        x, y = self._logo.pos
        w, h = self._logo.size
        with self._logo.canvas:
            Color(*WHITE)
            Line(rounded_rectangle=[x + dp(4), y + dp(6), w * 0.40, h - dp(12), dp(14), 0, 0, dp(14)], width=dp(4.0))
            Ellipse(pos=(x + dp(14), y + h * 0.62), size=(dp(12), dp(12)))
            RoundedRectangle(pos=(x + w * 0.52, y + dp(6)), size=(w * 0.40, h - dp(12)), radius=[0, dp(14), dp(14), 0])
            Color(0.90, 0.00, 0.07, 1)
            Ellipse(pos=(x + w * 0.65, y + h * 0.34), size=(dp(12), dp(12)))

    def on_enter(self):
        Clock.schedule_once(self._anim, 0.25)

    def _anim(self, dt):
        Animation(opacity=1, duration=0.45, t="out_back").start(self._logo)
        Clock.schedule_once(lambda dt: Animation(opacity=1, duration=0.35).start(self._txt), 0.35)
        Clock.schedule_once(self._go, 1.8)

    def _go(self, dt):
        anim = Animation(opacity=0, duration=0.35)
        anim.bind(on_complete=lambda *a: setattr(self.manager, "current", "home"))
        anim.start(self)


class ButtonBehaviorLabel(ButtonBehavior, Label):
    pass


class ControllerTestScreen(Screen):
    KEYMAP = {
        273: "up",    274: "down",  275: "right", 276: "left",
        13:  "a",     27:  "b",     ord('x'): "x", ord('y'): "y",
        ord(' '): "a",
        1073741928: "up",   1073741929: "down",
        1073741930: "left", 1073741931: "right",
        1073741925: "a",    1073741924: "b",
        1073741922: "x",    1073741921: "y",
        1073741939: "lb",   1073741940: "rb",
        1073741941: "lt",   1073741942: "rt",
        1073741943: "select", 1073741944: "start",
        1073741945: "l3",   1073741946: "r3",
    }

    BUTTONS = {
        "a":      {"cx": 0.780, "cy": 0.48, "r": 0.038, "label": "A", "active": (0.90,0.10,0.15,1), "idle": (0.25,0.25,0.30,1)},
        "b":      {"cx": 0.740, "cy": 0.58, "r": 0.038, "label": "B", "active": (0.95,0.60,0.05,1), "idle": (0.25,0.25,0.30,1)},
        "x":      {"cx": 0.740, "cy": 0.38, "r": 0.038, "label": "X", "active": (0.05,0.55,0.95,1), "idle": (0.25,0.25,0.30,1)},
        "y":      {"cx": 0.700, "cy": 0.48, "r": 0.038, "label": "Y", "active": (0.10,0.80,0.25,1), "idle": (0.25,0.25,0.30,1)},
        "up":     {"cx": 0.255, "cy": 0.36, "r": 0.028, "label": "▲", "active": (0.20,0.70,1.0,1), "idle": (0.25,0.25,0.30,1)},
        "down":   {"cx": 0.255, "cy": 0.56, "r": 0.028, "label": "▼", "active": (0.20,0.70,1.0,1), "idle": (0.25,0.25,0.30,1)},
        "left":   {"cx": 0.215, "cy": 0.46, "r": 0.028, "label": "◀", "active": (0.20,0.70,1.0,1), "idle": (0.25,0.25,0.30,1)},
        "right":  {"cx": 0.295, "cy": 0.46, "r": 0.028, "label": "▶", "active": (0.20,0.70,1.0,1), "idle": (0.25,0.25,0.30,1)},
        "lb":     {"cx": 0.200, "cy": 0.22, "r": 0.030, "label": "L",  "active": (0.90,0.10,0.15,1), "idle": (0.25,0.25,0.30,1)},
        "rb":     {"cx": 0.800, "cy": 0.22, "r": 0.030, "label": "R",  "active": (0.05,0.55,0.95,1), "idle": (0.25,0.25,0.30,1)},
        "lt":     {"cx": 0.155, "cy": 0.12, "r": 0.030, "label": "ZL", "active": (0.90,0.10,0.15,1), "idle": (0.20,0.20,0.25,1)},
        "rt":     {"cx": 0.845, "cy": 0.12, "r": 0.030, "label": "ZR", "active": (0.05,0.55,0.95,1), "idle": (0.20,0.20,0.25,1)},
        "select": {"cx": 0.440, "cy": 0.42, "r": 0.022, "label": "–",  "active": (0.80,0.80,0.85,1), "idle": (0.25,0.25,0.30,1)},
        "start":  {"cx": 0.560, "cy": 0.42, "r": 0.022, "label": "+",  "active": (0.80,0.80,0.85,1), "idle": (0.25,0.25,0.30,1)},
        "l3":     {"cx": 0.310, "cy": 0.60, "r": 0.030, "label": "L3", "active": (0.80,0.80,0.85,1), "idle": (0.18,0.18,0.22,1)},
        "r3":     {"cx": 0.620, "cy": 0.60, "r": 0.030, "label": "R3", "active": (0.80,0.80,0.85,1), "idle": (0.18,0.18,0.22,1)},
    }

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._pressed = set()
        self._btn_widgets = {}
        self._last_pressed = ""
        self._ls = [0.0, 0.0]
        self._rs = [0.0, 0.0]
        self._build()
        Window.bind(on_key_down=self._kdown, on_key_up=self._kup)
        try:
            Window.bind(on_joy_button_down=self._joy_down,
                        on_joy_button_up=self._joy_up,
                        on_joy_hat=self._joy_hat,
                        on_joy_axis=self._joy_axis)
        except Exception:
            pass

    def on_enter(self):
        play_sound("Controller.wav")
        self._pressed.clear()
        self._ls = [0.0, 0.0]
        self._rs = [0.0, 0.0]
        self._status.text = "Pulsa los botones o mueve las palancas para comprobarlos."
        self._status.color = TEXT_MAIN
        self._redraw_pad()

    def _build(self):
        root = FloatLayout()

        with root.canvas.before:
            self._bg_col = Color(*BG)
            self._bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda *a: setattr(self._bg, "pos", root.pos),
                  size=lambda *a: setattr(self._bg, "size", root.size))

        topbar = BoxLayout(orientation="horizontal", size_hint=(1, None),
                           height=dp(52), padding=[dp(24), dp(8)],
                           pos_hint={"top": 1})
        with topbar.canvas.before:
            self._tb_col = Color(*BG)
            self._tb = Rectangle(pos=topbar.pos, size=topbar.size)
        topbar.bind(pos=lambda *a: setattr(self._tb, "pos", topbar.pos),
                    size=lambda *a: setattr(self._tb, "size", topbar.size))

        back_btn = ButtonBehaviorLabel(text="◀  Volver", font_size=dp(14), bold=True,
                                       color=SEL_CYAN,
                                       size_hint=(None, 1), width=dp(110),
                                       halign="left")
        back_btn.bind(on_press=lambda *a: self._go_back())
        topbar.add_widget(back_btn)

        self._title = Label(text="Probar dispositivos de control", font_size=dp(18), bold=True,
                            color=TEXT_MAIN, size_hint=(1, 1), halign="center")
        topbar.add_widget(self._title)
        topbar.add_widget(Widget(size_hint=(None, 1), width=dp(110)))
        root.add_widget(topbar)

        self._status = Label(
            text="Pulsa los botones o mueve las palancas para comprobarlos.",
            font_size=dp(14), color=TEXT_MAIN, halign="center",
            size_hint=(1, None), height=dp(28),
            pos_hint={"center_x": 0.5, "top": 0.90},
        )
        root.add_widget(self._status)

        self._pad_widget = Widget(size_hint=(0.85, 0.72),
                                  pos_hint={"center_x": 0.5, "center_y": 0.46})
        self._pad_widget.bind(pos=self._redraw_pad, size=self._redraw_pad)
        root.add_widget(self._pad_widget)

        for name, cfg in self.BUTTONS.items():
            lbl = Label(
                text=cfg["label"], font_size=dp(10), bold=True,
                color=WHITE, halign="center",
                size_hint=(None, None), size=(dp(30), dp(30)),
            )
            root.add_widget(lbl)
            self._btn_widgets[name] = lbl

        self._info = Label(
            text="Compatible con mandos Bluetooth / USB y teclado",
            font_size=dp(11), color=TEXT_SUB, halign="center",
            size_hint=(1, None), height=dp(28),
            pos_hint={"center_x": 0.5, "y": 0.02},
        )
        root.add_widget(self._info)

        self._pad_widget.bind(pos=self._update_btn_pos, size=self._update_btn_pos)
        self.add_widget(root)

    def apply_theme(self):
        self._bg_col.rgba = BG
        self._tb_col.rgba = BG
        self._title.color = TEXT_MAIN
        self._status.color = TEXT_MAIN
        self._info.color = TEXT_SUB

    def _redraw_pad(self, *a):
        pw = self._pad_widget
        self._pad_widget.canvas.clear()
        W2 = pw.width
        H2 = pw.height
        cx = pw.x + W2 / 2
        cy = pw.y + H2 / 2

        with pw.canvas:
            Color(0.18, 0.18, 0.22, 1)
            RoundedRectangle(pos=(pw.x + W2*0.05, pw.y + H2*0.15),
                             size=(W2*0.90, H2*0.72), radius=[dp(30)])

            Color(0.14, 0.14, 0.18, 1)
            Ellipse(pos=(pw.x + W2*0.03, pw.y + H2*0.10), size=(W2*0.28, H2*0.55))
            Ellipse(pos=(pw.x + W2*0.69, pw.y + H2*0.10), size=(W2*0.28, H2*0.55))

            sr = min(W2, H2) * 0.07
            scx = pw.x + W2 * 0.31
            scy = pw.y + H2 * 0.60
            Color(0.12, 0.12, 0.16, 1)
            Ellipse(pos=(scx - sr*1.25, scy - sr*1.25), size=(sr*2.5, sr*2.5))
            ox_l = self._ls[0] * sr * 0.55
            oy_l = -self._ls[1] * sr * 0.55
            Color(*((SEL_CYAN) if ("l3" in self._pressed or abs(self._ls[0]) > 0.15 or abs(self._ls[1]) > 0.15) else (0.24, 0.24, 0.30, 1)))
            Ellipse(pos=(scx + ox_l - sr, scy + oy_l - sr), size=(sr*2, sr*2))

            scx2 = pw.x + W2 * 0.62
            scy2 = pw.y + H2 * 0.60
            Color(0.12, 0.12, 0.16, 1)
            Ellipse(pos=(scx2 - sr*1.25, scy2 - sr*1.25), size=(sr*2.5, sr*2.5))
            ox_r = self._rs[0] * sr * 0.55
            oy_r = -self._rs[1] * sr * 0.55
            Color(*((SEL_CYAN) if ("r3" in self._pressed or abs(self._rs[0]) > 0.15 or abs(self._rs[1]) > 0.15) else (0.24, 0.24, 0.30, 1)))
            Ellipse(pos=(scx2 + ox_r - sr, scy2 + oy_r - sr), size=(sr*2, sr*2))

            dcx = pw.x + W2 * 0.255
            dcy = pw.y + H2 * 0.46
            dw  = min(W2, H2) * 0.055
            for btn, (ox, oy) in [("up",(0,dw*1.4)), ("down",(0,-dw*1.4)),
                                  ("left",(-dw*1.4,0)), ("right",(dw*1.4,0))]:
                col = self.BUTTONS[btn]["active"] if btn in self._pressed else (0.22,0.22,0.28,1)
                Color(*col)
                RoundedRectangle(pos=(dcx+ox-dw, dcy+oy-dw),
                                 size=(dw*2, dw*2), radius=[dp(4)])
            Color(0.16, 0.16, 0.20, 1)
            RoundedRectangle(pos=(dcx-dw, dcy-dw), size=(dw*2, dw*2), radius=[dp(2)])

            brad = min(W2, H2) * 0.048
            for btn in ["a", "b", "x", "y"]:
                cfg = self.BUTTONS[btn]
                bx = pw.x + W2 * cfg["cx"]
                by = pw.y + H2 * cfg["cy"]
                col = cfg["active"] if btn in self._pressed else cfg["idle"]
                Color(0.10, 0.10, 0.14, 1)
                Ellipse(pos=(bx-brad*1.15, by-brad*1.15), size=(brad*2.3, brad*2.3))
                Color(*col)
                Ellipse(pos=(bx-brad, by-brad), size=(brad*2, brad*2))

            bumpw = W2 * 0.14
            bumph = H2 * 0.09
            for btn, bx in [("lb", pw.x + W2*0.13), ("rb", pw.x + W2*0.73)]:
                col = self.BUTTONS[btn]["active"] if btn in self._pressed else (0.22,0.22,0.28,1)
                Color(*col)
                RoundedRectangle(pos=(bx, pw.y + H2*0.78), size=(bumpw, bumph), radius=[dp(8)])

            for btn, bx in [("lt", pw.x + W2*0.08), ("rt", pw.x + W2*0.73)]:
                col = self.BUTTONS[btn]["active"] if btn in self._pressed else (0.18,0.18,0.22,1)
                Color(*col)
                RoundedRectangle(pos=(bx, pw.y + H2*0.87), size=(bumpw, bumph*0.8), radius=[dp(6)])

            for btn in ["select", "start"]:
                cfg = self.BUTTONS[btn]
                bx = pw.x + W2 * cfg["cx"]
                by = pw.y + H2 * cfg["cy"]
                r2 = min(W2, H2) * cfg["r"]
                col = cfg["active"] if btn in self._pressed else cfg["idle"]
                Color(*col)
                Ellipse(pos=(bx-r2, by-r2), size=(r2*2, r2*2))

            Color(0.14, 0.14, 0.18, 1)
            Ellipse(pos=(cx - min(W2,H2)*0.06, cy + H2*0.08),
                    size=(min(W2,H2)*0.12, min(W2,H2)*0.12))

        self._update_btn_pos()

    def _update_btn_pos(self, *a):
        pw = self._pad_widget
        W2 = pw.width
        H2 = pw.height
        for name, cfg in self.BUTTONS.items():
            if name not in self._btn_widgets:
                continue
            lbl = self._btn_widgets[name]
            bx = pw.x + W2 * cfg["cx"]
            by = pw.y + H2 * cfg["cy"]
            lbl.pos  = (bx - dp(15), by - dp(15))
            lbl.size = (dp(30), dp(30))
            lbl.color = WHITE if name in self._pressed else (0.68, 0.68, 0.74, 1)

    def _press(self, name):
        if not name:
            return
        self._pressed.add(name)
        self._last_pressed = name.upper()
        self._status.text = f"✓  Botón activo:  {self._last_pressed}"
        self._status.color = SEL_CYAN
        self._redraw_pad()

    def _release(self, name):
        if not name:
            return
        self._pressed.discard(name)
        if not self._pressed:
            self._status.text = f"Último botón: {self._last_pressed}   — Pulsa otro botón..."
            self._status.color = TEXT_MAIN
        self._redraw_pad()

    def _kdown(self, window, key, scancode, codepoint, modifier):
        if self.manager and self.manager.current != "controller_test":
            return False
        if key == 27 and "b" not in self._pressed:
            Clock.schedule_once(lambda dt: self._go_back(), 0.05)
            return True
        self._press(self.KEYMAP.get(key))
        return True

    def _kup(self, window, key, *a):
        if self.manager and self.manager.current != "controller_test":
            return False
        self._release(self.KEYMAP.get(key))
        return False

    _JOY_BTN = {
        0: "a", 1: "b", 2: "x", 3: "y",
        4: "lb", 5: "rb", 6: "lt", 7: "rt",
        8: "select", 9: "start",
        10: "l3", 11: "r3",
        12: "up", 13: "down", 14: "left", 15: "right",
    }

    def _joy_down(self, window, stickid, buttonid):
        if self.manager and self.manager.current != "controller_test":
            return
        self._press(self._JOY_BTN.get(buttonid))

    def _joy_up(self, window, stickid, buttonid):
        if self.manager and self.manager.current != "controller_test":
            return
        self._release(self._JOY_BTN.get(buttonid))

    def _joy_hat(self, window, stickid, hatid, value):
        if self.manager and self.manager.current != "controller_test":
            return
        x, y = value
        for btn, cond in [("left", x < 0), ("right", x > 0),
                          ("up",   y > 0), ("down",  y < 0)]:
            if cond:
                self._press(btn)
            else:
                self._release(btn)

    def _joy_axis(self, window, stickid, axisid, value):
        if self.manager and self.manager.current != "controller_test":
            return
        norm = max(-1.0, min(1.0, value / 32768.0 if abs(value) > 1.5 else float(value)))
        if abs(norm) < 0.08:
            norm = 0.0

        if axisid == 0:
            self._ls[0] = norm
        elif axisid == 1:
            self._ls[1] = norm
        elif axisid == 2:
            self._rs[0] = norm
        elif axisid == 3:
            self._rs[1] = norm
        elif axisid == 4:
            if norm > 0.45:
                self._press("lt")
            else:
                self._release("lt")
        elif axisid == 5:
            if norm > 0.45:
                self._press("rt")
            else:
                self._release("rt")
        self._redraw_pad()

    def _go_back(self):
        play_sound("Enter & Back.wav")
        if self.manager:
            self.manager.current = "home"


# ─────────────────────────────────────────────────────────────────────────────
# APLICACIÓN PRINCIPAL
# ─────────────────────────────────────────────────────────────────────────────

class SwitchLauncherApp(App):
    title = "Switch Qlaunch"

    def _config_path(self):
        return os.path.join(self.user_data_dir, "config.json")

    def load_config(self):
        default = {
            "force_mode": "auto",
            "dark_mode": False,
            "brightness": 0.80,
            "imported_apps": [],
            "hidden_apps": [],
            "sound_enabled": True,
        }
        try:
            with open(self._config_path(), "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                default.update(data)
        except Exception:
            pass
        self.config_data = default

    def save_config(self):
        try:
            os.makedirs(self.user_data_dir, exist_ok=True)
            with open(self._config_path(), "w", encoding="utf-8") as f:
                json.dump(self.config_data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def refresh_screens(self):
        try:
            for name in ("home", "settings", "controller_test", "import_apps"):
                s = self.root.get_screen(name)
                if hasattr(s, "apply_theme"):
                    s.apply_theme()
        except Exception:
            pass

    def handle_action(self, action, data=None):
        if action in ("settings", "controller_test", "import_apps"):
            try:
                self.root.current = action
                return True
            except Exception:
                return False
        if action == "quit":
            try:
                self.stop()
                return True
            except Exception:
                return False
        return False

    def open_system_settings(self, kind):
        kind = (kind or "").lower()
        if not kind:
            return False

        if platform.system() == "Windows":
            uri_map = {
                "wifi": "ms-settings:network-wifi",
                "network": "ms-settings:network",
                "bluetooth": "ms-settings:bluetooth",
                "display": "ms-settings:display",
            }
            uri = uri_map.get(kind)
            if uri:
                try:
                    os.startfile(uri)
                    return True
                except Exception:
                    return False

        if not IS_PC:
            action_map = {
                "wifi": "android.settings.WIFI_SETTINGS",
                "network": "android.settings.WIRELESS_SETTINGS",
                "bluetooth": "android.settings.BLUETOOTH_SETTINGS",
                "display": "android.settings.DISPLAY_SETTINGS",
            }
            act = action_map.get(kind)
            if act:
                try:
                    from jnius import autoclass
                    PythonActivity = autoclass("org.kivy.android.PythonActivity")
                    Intent = autoclass("android.content.Intent")
                    intent = Intent(act)
                    intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    PythonActivity.mActivity.startActivity(intent)
                    return True
                except Exception:
                    try:
                        subprocess.Popen(["am", "start", "-a", act],
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        return True
                    except Exception:
                        return False
        return False

    def set_system_brightness(self, value_0_1):
        try:
            v = max(0.0, min(1.0, float(value_0_1)))
        except Exception:
            return False

        if not IS_PC:
            level = int(round(255 * v))
            try:
                subprocess.Popen(
                    ["settings", "put", "system", "screen_brightness", str(level)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                return True
            except Exception:
                return False
        return False

    def build(self):
        self.load_config()
        apply_theme_from_config()
        sm = ScreenManager(transition=FadeTransition(duration=0.28))
        sm.add_widget(BootScreen(name="boot"))
        sm.add_widget(HomeScreen(name="home"))
        sm.add_widget(SettingsScreen(name="settings"))
        sm.add_widget(ControllerTestScreen(name="controller_test"))
        sm.add_widget(ImportAppsScreen(name="import_apps"))
        sm.current = "boot"
        return sm

    def on_start(self):
        try:
            from android.runnable import run_on_ui_thread
            from jnius import autoclass
            View = autoclass("android.view.View")

            @run_on_ui_thread
            def _fs():
                act = autoclass("org.kivy.android.PythonActivity").mActivity
                d = act.getWindow().getDecorView()
                f = (View.SYSTEM_UI_FLAG_FULLSCREEN
                     | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                     | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY)
                d.setSystemUiVisibility(f)

            _fs()
        except Exception:
            pass


if __name__ == "__main__":
    SwitchLauncherApp().run()