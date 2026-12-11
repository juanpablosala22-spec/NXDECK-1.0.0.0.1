# -*- coding: utf-8 -*-
"""
Catalogo del mini eShop de NXDeck: 75 ports de PC a Android (catalogo del 10/12/2026).
Cada entrada: nombre, URL del proyecto o ficha, requisito de archivos originales y tipo.
El catalogo no aloja ni distribuye juegos: solo enlaza a los proyectos y a las fichas oficiales.
"""
import re
import unicodedata
from urllib.parse import quote

KIND_COMMUNITY = "comunitario"
KIND_OFFICIAL = "oficial"

SEARCH = "https://play.google.com/store/search?q=%s&c=apps"
PLAY = "https://play.google.com/store/apps/details?id="
OFICIAL = "Compra/instalación oficial"
OFICIAL_REG = "Instalación oficial (buscar ficha regional)"


def _c(name, url, req):
    return {"name": name, "url": url, "req": req, "kind": KIND_COMMUNITY}


def _o(name, pkg, req=OFICIAL):
    return {"name": name, "url": PLAY + pkg, "req": req, "kind": KIND_OFFICIAL}


def _s(name, query, req=OFICIAL_REG):
    return {"name": name, "url": SEARCH % quote(query), "req": req, "kind": KIND_OFFICIAL}


ESHOP_ITEMS = [
    # ── Ports comunitarios y proyectos nativos (27) ───────────────────────
    _c("Balatro", "https://github.com/blake502/balatro-mobile-maker", "Necesita archivos de Steam"),
    _c("Celeste", "https://github.com/BelmanteGu/CelesteAndroid", "Necesita archivos de PC"),
    _c("Diablo y Hellfire (DevilutionX)", "https://github.com/diasurgical/devilutionX/releases", "Necesita archivos de Diablo"),
    _c("DOOM / DOOM II / Heretic / Hexen (Delta Touch)", PLAY + "com.opentouchgaming.deltatouch", "Necesita WADs (algunos shareware)"),
    _c("DOOM 3 / Quake 4 / Prey (idTech4A++)", "https://github.com/glKarin/com.n0n3m4.diii4a", "Necesita datos de cada juego"),
    _c("Fallout 1 (Community Edition)", "https://github.com/alexbatalov/fallout1-ce", "Necesita datos de Fallout 1"),
    _c("Fallout 2 (Community Edition)", "https://github.com/alexbatalov/fallout2-ce", "Necesita datos de Fallout 2"),
    _c("Factorio (Pocket Foundry)", "https://github.com/JulioFerrero/PocketFoundry", "Necesita build Linux ARM64 de Factorio"),
    _c("FTL: Faster Than Light (Pocket Wormhole)", "https://github.com/adamkulik/Project-Wormhole", "Necesita archivos de FTL"),
    _c("Half-Life / Counter-Strike 1.6 (Xash3D)", "https://github.com/FWGS/xash3d-fwgs", "Necesita archivos de PC"),
    _c("Half-Life 2 / Portal (Source Engine Android)", "https://github.com/nillerusr/srceng-android", "Necesita archivos de PC"),
    _c("Medal of Honor: Allied Assault (OpenMoHAA)", "https://github.com/openmoh/openmohaa", "Necesita datos de PC"),
    _c("Morrowind (OpenMW Android)", "https://github.com/xyzz/openmw-android/releases", "Necesita archivos de Morrowind"),
    _c("Need for Speed: Underground 2", "https://github.com/codepdbh/nfsu2-recompiled", "Necesita archivos de PC"),
    _c("OpenTTD", "https://github.com/OpenTTD/OpenTTD", "Necesita archivos de Transport Tycoon Deluxe (o datos libres compatibles)"),
    _c("Quake / Quake II / Quake III Arena (Quad Touch)", PLAY + "com.opentouchgaming.quadtouch", "Necesita archivos PAK/PK3"),
    _c("Sonic 3 A.I.R.", "https://github.com/Eukaryot/sonic3air", "Necesita ROM de Sonic 3 & Knuckles"),
    _c("The Elder Scrolls II: Daggerfall (Daggerfall Unity)", "https://github.com/Interkarma/daggerfall-unity", "Necesita datos de Daggerfall"),
    _c("The Elder Scrolls III: Morrowind (OpenMW)", "https://github.com/xyzz/openmw-android/releases", "Necesita archivos de Morrowind"),
    _c("Tomb Raider I / II (OpenLara)", "https://github.com/XProger/OpenLara", "Necesita archivos originales"),
    _c("UFO: Alien Invasion", "https://github.com/ufoai/ufoai", "No: datos libres incluidos"),
    _c("Warcraft II (Wargus)", "https://wargus.github.io/", "Necesita datos de Warcraft II"),
    _c("OpenRA (Command & Conquer / Red Alert / Dune 2000)", "https://github.com/OpenRA/OpenRA",
       "No para el motor; requiere archivos originales o paquetes libres según el juego"),
    _c("ScummVM (Monkey Island, Day of the Tentacle, Sam & Max…)", "https://www.scummvm.org/", "Necesita archivos de cada aventura"),
    _c("OpenMW (Android launcher / builds)", "https://github.com/xyzz/openmw-android", "Necesita archivos de Morrowind"),
    _c("CorsixTH (Theme Hospital)", "https://github.com/CorsixTH/CorsixTH", "Necesita archivos de Theme Hospital"),
    _c("OpenTTD (Transport Tycoon Deluxe)", "https://www.openttd.org/downloads/openttd-releases/latest.html",
       "No para el motor; datos libres o archivos de TTD"),

    # ── Ports y versiones oficiales en Google Play (48) ───────────────────
    _o("Alien: Isolation", "com.feralinteractive.alienisolation_android"),
    _o("Baldur's Gate: Enhanced Edition", "com.beamdog.baldursgateenhancededition"),
    _o("Baldur's Gate II: Enhanced Edition", "com.beamdog.baldursgateIIenhancededition"),
    _o("Bully: Anniversary Edition", "com.rockstargames.bully"),
    _o("Company of Heroes", "com.feralinteractive.companyofheroes_android"),
    _o("Civilization VI", "com.aspyr.civvi"),
    _o("Dead Cells", "com.playdigious.deadcells.mobile"),
    _o("Don't Starve: Pocket Edition", "com.kleientertainment.doNotStarvePocket"),
    _o("GRID Autosport", "com.feralinteractive.gridautosport"),
    _o("Hitman: Blood Money — Reprisal", "com.feralinteractive.hitmanbloodmoney"),
    _o("Human: Fall Flat", "com.and.games505.humanfallflat"),
    _o("Kingdom: Two Crowns", "com.rawfury.kingdom2crowns"),
    _o("LIMBO", "com.playdead.limbo.full"),
    _o("Max Payne Mobile", "com.rockstar.maxpayne"),
    _o("Minecraft", "com.mojang.minecraftpe"),
    _o("Northgard", "com.playdigious.northgard"),
    _o("Papers, Please", "com.llc3909.papersplease"),
    _o("ROME: Total War", "com.feralinteractive.rometw"),
    _o("Saints Row: The Third", "com.feralinteractive.saintsrow3"),
    _o("Stardew Valley", "com.chucklefish.stardewvalley"),
    _o("Terraria", "com.and.games505.TerrariaPaid"),
    _o("This War of Mine", "com.elevenbitstudios.twommobile"),
    _o("Titan Quest: Legendary Edition", "com.hg.titanquestedition"),
    _o("Tropico", "com.feralinteractive.tropico"),
    _o("XCOM: Enemy Within", "com.tt2kgames.xcomew"),
    _o("XCOM 2 Collection", "com.feralinteractive.xcom2_android"),
    _o("Wreckfest", "com.hg.wreckfest"),
    _o("GTA III – Definitive Edition / classic", "com.rockstar.gta3"),
    _o("GTA: Vice City", "com.rockstargames.gtavc"),
    _o("GTA: San Andreas", "com.rockstargames.gtasa"),
    _s("GTA: Liberty City Stories", "GTA Liberty City Stories"),
    _s("GTA: Chinatown Wars", "GTA Chinatown Wars"),
    _o("Icewind Dale: Enhanced Edition", "com.beamdog.icewinddale"),
    _o("Planescape: Torment: Enhanced Edition", "com.beamdog.pstee"),
    _o("Neverwinter Nights: Enhanced Edition", "com.beamdog.nwnandroid"),
    _o("Star Wars: Knights of the Old Republic", "com.aspyr.swkotor"),
    _o("Star Wars: Knights of the Old Republic II", "com.aspyr.swkotorii"),
    _o("Slay the Spire", "com.humble.SlayTheSpire"),
    _s("Life is Strange", "Life is Strange"),
    _s("The Walking Dead: Season One", "The Walking Dead Season One", "Disponibilidad regional variable"),
    _s("Beholder", "Beholder game"),
    _s("This Is the Police", "This Is the Police"),
    _s("Door Kickers", "Door Kickers"),
    _s("Cultist Simulator", "Cultist Simulator"),
    _s("Evoland", "Evoland"),
    _s("Evoland 2", "Evoland 2"),
    _s("Bridge Constructor Portal", "Bridge Constructor Portal"),
    _s("Talisman: Digital Edition", "Talisman Digital Edition"),
]


def slug(name):
    """Nombre de archivo de caratula: 'Half-Life 2 / Portal' -> 'half-life-2-portal'."""
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def store_of(url):
    if "play.google.com" in url:
        return "Google Play"
    if "github.com" in url:
        return "GitHub"
    return "Web"


def needs_files(item):
    r = item["req"].lower()
    return r.startswith("necesita") or r.startswith("no para el motor")


assert len(ESHOP_ITEMS) == 75, len(ESHOP_ITEMS)
assert sum(1 for i in ESHOP_ITEMS if i["kind"] == KIND_COMMUNITY) == 27
assert sum(1 for i in ESHOP_ITEMS if i["kind"] == KIND_OFFICIAL) == 48
