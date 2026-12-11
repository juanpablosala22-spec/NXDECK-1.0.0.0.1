# -*- coding: utf-8 -*-
"""
Catalogo del mini eShop de NXDeck: 150 juegos y ports para Android (catalogo del 11/12/2026).
Volumen 1: 75 ports de PC a Android. Volumen 2: 75 recompilaciones, decompilaciones y source ports (PDF "Samsung Switch eShop Vol. 2").
Cada entrada: nombre, URL del proyecto o ficha, requisito de archivos originales y tipo
(y opcionalmente "q": titulo exacto para buscar la caratula).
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


def _c(name, url, req, q=None):
    d = {"name": name, "url": url, "req": req, "kind": KIND_COMMUNITY}
    if q:
        d["q"] = q
    return d


def _v(name, repo, req, estado="Playable", q=None):
    """Entrada del Volumen 2 (repositorio de GitHub). El estado se muestra si no es Playable/Completo."""
    if estado not in ("Playable", "Completo"):
        req = "%s · %s" % (req, estado)
    return _c(name, "https://github.com/" + repo, req, q)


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

    # ── Volumen 2: recompilaciones, decompilaciones y source ports (75) ───
    _v("ActRaiser", "DerrickGold/ar-recomp", "Necesita ROM de SNES"),
    _v("Aerofoil / Glider PRO", "elasota/Aerofoil", "Revisar el README del proyecto", "Completo", "Glider PRO"),
    _v("Alone in the Dark: Re-Haunted", "spacefarergames/AloneInTheDarkReHaunted", "Necesita datos del juego"),
    _v("Ambermoon", "Pyrdacor/Ambermoon.net", "Necesita datos originales", "Completo"),
    _v("Asura's Wrath", "PauloUbirajara/asuras-wrath-recomp", "Necesita archivos de Xbox 360", "En desarrollo"),
    _v("Automobili Lamborghini", "alondero/automobililamborghini-recomp", "Necesita ROM de N64"),
    _v("Banjo-Kazooie", "AurelioB/BanjoRecomp-Android", "Necesita ROM de N64"),
    _v("Barony", "DifferentNet/barony-android-port", "Necesita archivos de PC", q="Barony (video game)"),
    _v("Pilotwings 64", "NoahVl/Birdman64", "Necesita ROM de N64"),
    _v("Bloodborne", "ducvd89/Bloodborne-Android", "Necesita archivos de PS4", "Experimental"),
    _v("Burnout 3: Takedown", "xenophobentx/takedawn", "Necesita archivos de Xbox"),
    _v("Burnout Revenge", "shipa-2/Xerenge", "Necesita archivos de Xbox 360"),
    _v("Conker's Bad Fur Day", "codepdbh/CBFD-Recompiled-Android-Evolved", "Necesita ROM de N64"),
    _v("Knuckles' Chaotix", "YuutaTsubasa/ChaotixRecompiled", "Necesita ROM de 32X"),
    _v("Crash Bandicoot", "Matteo842/CrashBandicoot-Launcher", "Necesita ROM de PS1", q="Crash Bandicoot (video game)"),
    _v("Dante's Inferno", "florinp93/hells-gate-recomp", "Necesita archivos de Xbox 360"),
    _v("Donkey Kong 64", "deivid22srk/dk64-recomp-android", "Necesita ROM de N64"),
    _v("Cave Story", "doukutsu-rs/doukutsu-rs", "Necesita datos del juego", "Completo"),
    _v("Dragon Ball: Raging Blast 2", "moddedrounds/RB2-Android", "Necesita archivos de Xbox 360"),
    _v("Mario Kart Wii / Retro Rewind (DriftDroid)", "dorPXP/driftdroid", "Necesita archivos de Wii", q="Mario Kart Wii"),
    _v("Pokémon Emerald", "mstan/EmeraldRecomp", "Necesita ROM de GBA"),
    _v("Eternal Sonata", "birabittoh/EternalSonataReprise", "Necesita archivos de Xbox 360"),
    _v("Ultima VII (Exult)", "exult/exult", "Necesita archivos de PC", "Completo", "Ultima VII: The Black Gate"),
    _v("Fable II", "Fable2Recomp/Fable-Return-to-Albion", "Necesita archivos de Xbox 360", "En desarrollo"),
    _v("Sonic Free Riders", "YuutaTsubasa/Free-Riders-Recompiled", "Necesita archivos de Xbox 360"),
    _v("Galaxy on Fire 2 Remake", "JoppieToppie/Galaxy-on-Fire-2-Unity-Remake", "Revisar el README del proyecto", q="Galaxy on Fire 2"),
    _v("Pokémon Rojo/Azul/Amarillo", "bryanthaboi/gen1recomp", "Necesita ROM de GB", "Completo", "Pokémon Red and Blue"),
    _v("Pokémon Oro/Plata/Cristal", "UNDERdecoded/Gen2Recomped", "Necesita ROM de GBC", q="Pokémon Gold and Silver"),
    _v("Command & Conquer: Generals – Zero Hour", "MYSOREZ/GeneralsZH-Android-Port", "Necesita archivos de PC",
       q="Command & Conquer: Generals – Zero Hour"),
    _v("Super Mario 64 (Ghostship)", "HarbourMasters/Ghostship", "Necesita ROM de N64", "Completo", "Super Mario 64"),
    _v("God of War III Remastered", "zFitness/gow3_android", "Necesita archivos de PS4", "Exigente", "God of War III"),
    _v("GoldenEye 007", "jeffory/GoldenEye-Recomp", "Necesita ROM de N64", "Playable / WIP"),
    _v("Gran Turismo 2", "dubrovskiy-yevhen-stakelogic/gt-2-pc", "Necesita discos de PS1"),
    _v("Guitar Hero (gd-game-01)", "mbracali/prj-gd-engine", "Necesita datos propios", q="Guitar Hero (video game)"),
    _v("Selaco", "danillogical/GZSelaco-android", "Necesita archivos de PC"),
    _v("Harvest Moon 64", "igawa6/HarvestMoon64Recomp", "Necesita ROM de N64"),
    _v("Metroid Prime Hunters", "aabrole/HuntersRecomp", "Necesita ROM de DS"),
    _v("Hybrid Heaven", "ogdanimal/HybridHeaven-Recomp", "Necesita ROM de N64"),
    _v("ICO", "nathanialf/ico-pc", "Necesita disco de PS2", q="Ico (video game)"),
    _v("iPod Click Wheel Games", "DogParty/iPodClickWheelRecomps", "Necesita archivos de juegos"),
    _v("International Superstar Soccer Deluxe", "sergiomanzur/issd-native", "Necesita ROM de SNES"),
    _v("Jagged Alliance 2", "ja2-stracciatella/ja2-stracciatella", "Necesita archivos de PC"),
    _v("Jedi Knight: Jedi Academy / Outcast (JKXR)", "Team-Beef-Studios/JKXR", "Necesita archivos de PC + visor VR",
       "Completo (VR)", "Star Wars Jedi Knight: Jedi Academy"),
    _v("Jet Set Radio Future", "JuMatt/JetSetRadioFuture-Unleashed", "Necesita archivos de Xbox"),
    _v("Mario Kart Wii / Retro Rewind (KartPad)", "chrissotraidis/kartpad", "Necesita archivos de Wii", q="Mario Kart Wii"),
    _v("LEGO Island", "isledecomp/isle-portable", "Necesita archivos de PC", "Completo"),
    _v("American McGee's Alice (Looking Glass)", "Player124413/Looking-Glass-android-edition", "Necesita datos del juego",
       "Experimental", "American McGee's Alice"),
    _v("Lost Odyssey", "freefrank/LostOdysseyRecomp", "Necesita archivos de Xbox 360", "En desarrollo"),
    _v("Marble Blast (Gold/Platinum)", "RandomityGuy/MBHaxe", "Depende de la edición", "Completo", "Marble Blast Gold"),
    _v("Mega Man 64", "DevZer0D4Y/MegaMan64Recompiled-Mobile", "Necesita ROM de N64"),
    _v("Super Smash Bros. Melee", "999sian/melee-pc", "Necesita disco de GameCube"),
    _v("Mortal Kombat vs. DC Universe", "lemooz/MKVDCU-Android", "Necesita archivos de Xbox 360", "Experimental"),
    _v("Monster Hunter Generations Ultimate", "morerokk/MHGURecomp", "Necesita archivos de Switch"),
    _v("The Legend of Zelda: A Link to the Past", "DoutorRaposo/moonpearl", "Necesita ROM de SNES"),
    _v("Perfect Dark", "izzy2lost/perfect_dark", "Necesita ROM de N64", "En desarrollo"),
    _v("Naruto: Rise of a Ninja", "Masterllgod/naruto-rise-of-a-ninja-port-nativo", "Necesita archivos de Xbox 360"),
    _v("Super Mario Galaxy (Nebula)", "keepvaibin/nebula", "Necesita archivos de Wii", "En desarrollo", "Super Mario Galaxy"),
    _v("Need for Speed III: Hot Pursuit", "ZloiKILLER/nfs3recompiled-android", "Necesita archivos de PC"),
    _v("Need for Speed II: Special Edition", "zaps166/NFSIISE", "Necesita archivos de PC"),
    _v("Ninja Gaiden Black", "gamboozino/ngbrecomp", "Necesita archivos de Xbox"),
    _v("Castlevania: Symphony of the Night (Nocturne)", "birabittoh/NocturneRecomp", "Necesita archivos de Xbox 360",
       q="Castlevania: Symphony of the Night"),
    _v("Pikmin (Open Nectar)", "SSunnKing/Open-Nectar---Pikmin-Native-PC-Mobile-Port", "Necesita disco de GameCube",
       "En desarrollo", "Pikmin (video game)"),
    _v("Starbound (OpenStarbound Mobile)", "RohanBhattacharyya/oSBM", "Necesita archivos de PC", q="Starbound"),
    _v("Halo: Combat Evolved (OpenCE)", "OpenCommunityEdition/OpenCE", "Necesita archivos de Xbox", q="Halo: Combat Evolved"),
    _v("Might and Magic VI, VII y VIII", "OpenEnroth/OpenEnroth", "Necesita archivos de PC",
       q="Might and Magic VII: For Blood and Honor"),
    _v("Jazz Jackrabbit", "AlisterT/openjazz", "Necesita datos del juego", "Completo"),
    _v("Jedi Knight: Dark Forces II", "shinyquagsire23/OpenJKDF2", "Necesita archivos de PC", "Completo",
       "Star Wars Jedi Knight: Dark Forces II"),
    _v("RollerCoaster Tycoon 2", "OpenRCT2/OpenRCT2", "Necesita archivos de PC", "Completo"),
    _v("Sonic Adventure 2 (OpenSA2)", "kittycache9/OpenSA2", "Necesita archivos del juego", "Experimental", "Sonic Adventure 2"),
    _v("X-COM: UFO Defense (OpenXcom)", "sfalexrog/openxcom-android", "Necesita archivos originales", q="X-COM: UFO Defense"),
    _v("Pinball Fantasies", "wootbeer/pbfandroid", "Necesita datos originales"),
    _v("Forza Horizon (Pinyon Shift)", "arcanite24/pinyon-shift", "Necesita archivos de Xbox 360", "Preview", "Forza Horizon"),
    _v("Pokémon Reloaded", "Klisee/pokemon-reloaded-android", "Necesita datos del juego"),
    _v("Post Void", "SanGraphic/PostVoidMobile", "Necesita archivos de PC"),
    _v("Prison Architect (Pridroid)", "udarmolota/pridroid", "Necesita instalación de PC", q="Prison Architect"),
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


assert len(ESHOP_ITEMS) == 150, len(ESHOP_ITEMS)
assert sum(1 for i in ESHOP_ITEMS if i["kind"] == KIND_COMMUNITY) == 102
assert sum(1 for i in ESHOP_ITEMS if i["kind"] == KIND_OFFICIAL) == 48
assert len({slug(i["name"]) for i in ESHOP_ITEMS}) == len(ESHOP_ITEMS), "nombres de caratula repetidos"
