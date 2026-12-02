#!/usr/bin/env python3
"""Genera los tres dispositivos .amxd de OpenCreativa usando py2max.

Ejecutar con:  py -3.13 build_devices.py
"""
import os
import json

from py2max import Patcher, Box
from py2max.m4l import write_amxd, add_to_presentation, read_amxd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEV = os.path.join(ROOT, "devices")
os.makedirs(DEV, exist_ok=True)


# --------------------------------------------------------------------------
# helpers de interfaz
# --------------------------------------------------------------------------
def ui(p, *, maxclass, longname, valueof, numoutlets, outlettype,
       rect, pres, comment=None, crect=None, **extra):
    """Crea un objeto de interfaz con su parametro de Live y lo pone en presentation."""
    v = {
        "parameter_linknames": 1,
        "parameter_longname": longname,
        "parameter_shortname": longname,
    }
    v.update(valueof)
    box = Box(
        maxclass=maxclass,
        numinlets=1,
        numoutlets=numoutlets,
        id=p.get_id(maxclass),
        outlettype=list(outlettype),
        parameter_enable=1,
        patching_rect=list(rect),
        saved_attribute_attributes={"valueof": v},
        varname=longname,
        **extra,
    )
    p.add_box(box)
    add_to_presentation(box, list(pres))
    if comment:
        c = p.add_comment(
            comment,
            patching_rect=[rect[0], rect[1] + rect[3] + 4, max(rect[2], 70), 14],
        )
        add_to_presentation(c, list(crect or pres))
    return box


def title(p, text, w=150):
    c = p.add_comment(text, patching_rect=[10, 10, w, 22], fontsize=16, fontface=1)
    add_to_presentation(c, [10, 6, w, 22])
    return c


def note(p, text, rect, pres):
    c = p.add_comment(text, patching_rect=list(rect))
    add_to_presentation(c, list(pres))
    return c


def dial(p, longname, minimum, maximum, initial, rect, pres, annotation=""):
    return ui(
        p, maxclass="live.dial", longname=longname,
        valueof={
            "parameter_type": 0,
            "parameter_mmin": float(minimum),
            "parameter_mmax": float(maximum),
            "parameter_initial": [float(initial)],
            "parameter_initial_enable": 1,
        },
        numoutlets=2, outlettype=["", "float"],
        rect=rect, pres=pres, comment=longname,
        crect=[pres[0], pres[1] + pres[3] + 4, 80, 14],
        annotation=annotation,
    )


def menu(p, longname, items, rect, pres, initial=0):
    return ui(
        p, maxclass="live.menu", longname=longname,
        valueof={
            "parameter_type": 2,
            "parameter_enum": list(items),
            "parameter_initial": [initial],
            "parameter_initial_enable": 1,
            "parameter_speedlim": 0.0,
        },
        numoutlets=3, outlettype=["", "", "float"],
        rect=rect, pres=pres, comment=longname,
        crect=[pres[0], pres[1] + pres[3] + 4, max(pres[2], 80), 14],
    )


def runtoggle(p, rect, pres):
    return ui(
        p, maxclass="live.toggle", longname="Run",
        valueof={
            "parameter_type": 2,
            "parameter_enum": ["off", "on"],
            "parameter_mmax": 1.0,
            "parameter_initial": [0],
            "parameter_initial_enable": 1,
        },
        numoutlets=1, outlettype=[""],
        rect=rect, pres=pres, comment="Run",
        crect=[pres[0] + 22, pres[1] + 1, 50, 14],
        rounded=32.0,
        annotation="Arranca y detiene la secuencia.",
    )


def coll_box(p, name, entries):
    """coll con datos incrustados: entries = {clave: [valores...]}"""
    data = {
        "count": len(entries),
        "data": [{"key": k, "value": list(v)} for k, v in sorted(entries.items())],
    }
    return p.add(
        "coll %s" % name,
        coll_data=data,
        saved_object_attributes={"embed": 1},
    )


def link(p, src, dst, inlet=0, outlet=0):
    return p.link(src, dst, inlet=inlet, outlet=outlet)


def finish(p, path, device_type, width):
    p.enable_presentation(devicewidth=width)
    data = p.to_dict()
    write_amxd(path, data, device_type=device_type,
               patcher_filename=os.path.basename(path))
    # tambien la version .maxpat (se abre en Max sin Live)
    maxpat = os.path.splitext(path)[0] + ".maxpat"
    with open(maxpat, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    return path


def verify(path, device_type):
    d, dt = read_amxd(path)
    inner = d["patcher"]
    boxes = inner.get("boxes", [])
    lines = inner.get("lines", [])
    ui_boxes = [b["box"] for b in boxes if b["box"].get("presentation")]
    bad = [b.get("varname") for b in ui_boxes
           if "saved_attribute_attributes" not in b]
    ids = [b["box"].get("id") for b in boxes]
    return {
        "file": os.path.basename(path),
        "type": dt,
        "ok_type": dt == device_type,
        "boxes": len(boxes),
        "lines": len(lines),
        "ids_unicos": len(ids) == len(set(ids)),
        "ui_presentacion": len(ui_boxes),
        "ui_sin_param": bad,
        "openinpresentation": inner.get("openinpresentation"),
        "devicewidth": inner.get("devicewidth"),
        "bytes": os.path.getsize(path),
    }


# ==========================================================================
# 1) OpenDrummer  --  efecto MIDI, secuenciador de bateria de 16 pasos
# ==========================================================================
def build_drummer():
    p = Patcher()

    PATTERNS = ["Rock", "Funk", "Techno", "Hip Hop", "Breaks"]
    NOTES = {"kick": 36, "snare": 38, "chat": 42, "ohat": 46}
    STEPS = [
        {"kick": [0, 8],         "snare": [4, 12],    "chat": [0, 2, 4, 6, 8, 10, 12, 14], "ohat": []},
        {"kick": [0, 6, 10],     "snare": [4, 12],    "chat": [0, 2, 4, 6, 8, 10, 12, 14], "ohat": [14]},
        {"kick": [0, 4, 8, 12],  "snare": [8],        "chat": [2, 6, 10, 14],              "ohat": []},
        {"kick": [0, 7, 10],     "snare": [4, 12],    "chat": [0, 2, 4, 6, 8, 10, 12, 14], "ohat": []},
        {"kick": [0, 10],        "snare": [4, 11, 12],"chat": [0, 2, 4, 6, 8, 10, 12, 14], "ohat": [14]},
    ]

    # ---- interfaz -------------------------------------------------------
    title(p, "OpenDrummer")
    m_pat = menu(p, "Pattern", PATTERNS, rect=[20, 60, 120, 15], pres=[10, 38, 120, 15])
    m_run = runtoggle(p, rect=[170, 58, 16, 16], pres=[150, 36, 16, 16])
    d_vel = dial(p, "Velocity", 1, 127, 100, rect=[220, 58, 44, 47], pres=[210, 34, 44, 47])
    d_dec = dial(p, "Decay", 10, 1000, 100, rect=[290, 58, 44, 47], pres=[280, 34, 44, 47])
    note(p, "Sincronizado con el transporte de Live:\npulsa Play y Run para que suene.",
         rect=[20, 130, 240, 34], pres=[10, 112, 300, 34])

    # ---- logica ---------------------------------------------------------
    metro = p.add("metro 16n")
    cnt = p.add("counter 0 15")
    mul = p.add("* 16")
    add = p.add("+ 0")
    sel = p.add("select 0")
    mn = p.add("makenote 100 100")
    pk = p.add("pack 0 0")
    mf = p.add("midiformat")
    mo = p.add("midiout")

    link(p, m_run, metro, inlet=0, outlet=0)      # Run (0/1) -> arranque
    link(p, metro, cnt, inlet=0, outlet=0)        # reloj -> contador
    link(p, m_pat, mul, inlet=0, outlet=0)        # patron -> *16
    link(p, mul, add, inlet=1, outlet=0)          # desplazamiento (inlet derecho)
    link(p, cnt, add, inlet=0, outlet=0)          # paso -> suma -> clave

    colls = []
    for voice in ("kick", "snare", "chat", "ohat"):
        entries = {}
        for pi, pat in enumerate(STEPS):
            for st in range(16):
                entries[pi * 16 + st] = [NOTES[voice] if st in pat[voice] else 0]
        colls.append(coll_box(p, voice, entries))

    for c in colls:
        link(p, add, c, inlet=0, outlet=0)        # clave -> coll
        link(p, c, sel, inlet=0, outlet=0)        # nota (0 = nada) -> select

    link(p, sel, mn, inlet=0, outlet=1)           # select: distinto de 0 -> makenote
    link(p, d_vel, mn, inlet=1, outlet=0)
    link(p, d_dec, mn, inlet=2, outlet=0)
    link(p, mn, pk, inlet=0, outlet=0)            # pitch
    link(p, mn, pk, inlet=1, outlet=1)            # velocidad
    link(p, pk, mf, inlet=0, outlet=0)
    link(p, mf, mo, inlet=0, outlet=0)

    path = os.path.join(DEV, "OpenDrummer.amxd")
    finish(p, path, "midi_effect", 440)
    return verify(path, "midi_effect")


# ==========================================================================
# 2) OpenSynth  --  instrumento, sintetizador sustractivo monofonico
# ==========================================================================
def build_synth():
    p = Patcher()

    title(p, "OpenSynth")
    m_wave = menu(p, "Wave", ["Saw", "Sine"], rect=[20, 60, 80, 15], pres=[10, 38, 80, 15])
    d_cut = dial(p, "Cutoff", 20, 18000, 2500, rect=[120, 58, 44, 47], pres=[110, 34, 44, 47])
    d_res = dial(p, "Resonance", 0, 1, 0.15, rect=[190, 58, 44, 47], pres=[180, 34, 44, 47])
    d_lvl = dial(p, "Level", 0, 1, 0.7, rect=[260, 58, 44, 47], pres=[250, 34, 44, 47])
    note(p, "Instrumento: colocalo en una pista MIDI\ny toca con tu teclado.",
         rect=[20, 130, 260, 34], pres=[10, 112, 320, 34])

    # ---- oscilador / filtro --------------------------------------------
    ni = p.add("notein")
    mf2f = p.add("mtof")
    saw = p.add("saw~")
    cyc = p.add("cycle~")
    wsel = p.add("+ 1")                 # menu 0/1 -> selector~ 1/2
    ssel = p.add("selector~ 2")
    ini = p.add("loadmess 1")           # arranque en Saw por defecto
    lo = p.add("lores~ 2500 0.15")

    link(p, ni, mf2f, inlet=0, outlet=0)     # altura -> frecuencia
    link(p, mf2f, saw, inlet=0, outlet=0)
    link(p, mf2f, cyc, inlet=0, outlet=0)
    link(p, m_wave, wsel, inlet=0, outlet=0)
    link(p, wsel, ssel, inlet=0, outlet=0)
    link(p, ini, ssel, inlet=0, outlet=0)
    link(p, saw, ssel, inlet=1, outlet=0)
    link(p, cyc, ssel, inlet=2, outlet=0)
    link(p, ssel, lo, inlet=0, outlet=0)
    link(p, d_cut, lo, inlet=1, outlet=0)
    link(p, d_res, lo, inlet=2, outlet=0)

    # ---- envolvente (velocidad -> attack, vel 0 -> release) -------------
    scl = p.add("scale 0 127 0. 1.")
    pkA = p.add("pack 0 10")
    selz = p.add("select 0")
    msgOff = p.add_message("0 100")
    ln = p.add("line~")

    link(p, ni, selz, inlet=0, outlet=1)      # velocidad -> select 0
    link(p, selz, msgOff, inlet=0, outlet=0)  # nota apagada -> mensaje
    link(p, msgOff, ln, inlet=0, outlet=0)
    link(p, selz, scl, inlet=0, outlet=1)     # nota encendida -> escala
    link(p, scl, pkA, inlet=0, outlet=0)
    link(p, pkA, ln, inlet=0, outlet=0)

    # ---- VCA + salida ---------------------------------------------------
    va = p.add("*~ 0.7")       # envolvente * nivel
    aud = p.add("*~")          # audio * envolvente
    po = p.add("plugout~")

    link(p, ln, va, inlet=0, outlet=0)
    link(p, d_lvl, va, inlet=1, outlet=0)
    link(p, lo, aud, inlet=0, outlet=0)
    link(p, va, aud, inlet=1, outlet=0)
    link(p, aud, po, inlet=0, outlet=0)
    link(p, aud, po, inlet=1, outlet=0)

    path = os.path.join(DEV, "OpenSynth.amxd")
    finish(p, path, "instrument", 470)
    return verify(path, "instrument")


# ==========================================================================
# 3) OpenChord  --  efecto MIDI, convierte notas en acordes
# ==========================================================================
def build_chord():
    p = Patcher()

    CHORDS = ["Major", "Minor", "Dom 7", "Major 7", "Minor 7", "Sus 4", "Dim", "Aug"]
    INTERVALS = [
        [4, 7, 12],    # Major
        [3, 7, 12],    # Minor
        [4, 7, 10],    # Dom 7
        [4, 7, 11],    # Major 7
        [3, 7, 10],    # Minor 7
        [5, 7, 12],    # Sus 4
        [3, 6, 9],     # Dim
        [4, 8, 12],    # Aug
    ]

    title(p, "OpenChord")
    m_ch = menu(p, "Chord", CHORDS, rect=[20, 60, 130, 15], pres=[10, 38, 130, 15])
    d_vel = dial(p, "Velocity", 1, 127, 100, rect=[180, 58, 44, 47], pres=[170, 34, 44, 47])
    d_hld = dial(p, "Hold", 50, 4000, 600, rect=[250, 58, 44, 47], pres=[240, 34, 44, 47])
    note(p, "La nota original pasa tal cual; se anaden\n3 notas superiores con el acorde elegido.",
         rect=[20, 130, 320, 34], pres=[10, 112, 360, 34])

    # ---- la nota original pasa intacta ---------------------------------
    mi = p.add("midiin")
    mo = p.add("midiout")
    link(p, mi, mo, inlet=0, outlet=0)

    # ---- rama de acordes: filtra note-offs con stripnote ---------------
    mp = p.add("midiparse")
    un = p.add("unpack 0 0")
    st = p.add("stripnote")
    link(p, mi, mp, inlet=0, outlet=0)
    link(p, mp, un, inlet=0, outlet=0)          # out0 = lista [pitch, vel]
    link(p, un, st, inlet=0, outlet=0)          # pitch
    link(p, un, st, inlet=1, outlet=1)          # velocidad (solo note-on pasa)

    cch = coll_box(p, "chords", {i: iv for i, iv in enumerate(INTERVALS)})
    un3 = p.add("unpack 0 0 0")
    link(p, m_ch, cch, inlet=0, outlet=0)
    link(p, cch, un3, inlet=0, outlet=0)

    mf = p.add("midiformat")
    pk = p.add("pack 0 0")
    link(p, pk, mf, inlet=0, outlet=0)
    link(p, mf, mo, inlet=0, outlet=0)

    # args = intervalos de Major (coincide con el menu en initial 0)
    for i, iv in enumerate([4, 7, 12]):
        adder = p.add("+ %d" % iv)
        mn = p.add("makenote 100 600")
        link(p, un3, adder, inlet=1, outlet=i)  # intervalo i desde coll
        link(p, st, adder, inlet=0, outlet=0)   # pitch (solo note-on)
        link(p, adder, mn, inlet=0, outlet=0)
        link(p, d_vel, mn, inlet=1, outlet=0)
        link(p, d_hld, mn, inlet=2, outlet=0)
        link(p, mn, pk, inlet=0, outlet=0)
        link(p, mn, pk, inlet=1, outlet=1)

    path = os.path.join(DEV, "OpenChord.amxd")
    finish(p, path, "midi_effect", 470)
    return verify(path, "midi_effect")


if __name__ == "__main__":
    for fn in (build_drummer, build_synth, build_chord):
        try:
            info = fn()
            print(json.dumps(info, ensure_ascii=False))
        except Exception as e:
            import traceback
            print("ERROR en %s: %s" % (fn.__name__, e))
            traceback.print_exc()
