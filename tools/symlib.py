"""Liest Symbole aus den KiCad-Bibliotheken und macht sie fuer das Schaltbild fertig (Vererbung aufgeloest)."""
import copy
import os

from sexp import Q, find, findall, parse

KICAD = os.path.expanduser("~/Applications/KiCad/KiCad.app/Contents")
SYMDIR = KICAD + "/SharedSupport/symbols/"
_cache = {}


def _lib(lib):
    if lib not in _cache:
        tree = parse(open(SYMDIR + lib + ".kicad_sym", encoding="utf-8").read())
        _cache[lib] = {str(s[1]): s for s in findall(tree, "symbol")}
    return _cache[lib]


def load(lib, name):
    """Symbol als Baum mit dem Namen 'lib:name', Untersymbole passend umbenannt."""
    sym = copy.deepcopy(_lib(lib)[name])
    ext = find(sym, "extends")
    if ext is not None:
        parent = load(lib, str(ext[1]))
        pname = str(ext[1])
        props = {str(p[1]): p for p in findall(sym, "property")}
        out = []
        for x in parent:
            if isinstance(x, list) and x[0] == "property" and str(x[1]) in props:
                out.append(props.pop(str(x[1])))
            elif isinstance(x, list) and x[0] == "symbol":
                x[1] = Q(str(x[1]).replace(pname, name, 1))
                out.append(x)
            else:
                out.append(x)
        sym = out
    sym[1] = Q(lib + ":" + name)
    return sym


def custom(full, ref, left, right, width=20.32):
    """Einfaches Kaestchen-Symbol. left/right: Listen (Nummer, Name, Typ)."""
    name = full.split(":")[1]
    n = max(len(left), len(right))
    h = (n + 1) * 2.54
    top = h / 2

    def prop(k, v, y, hide=False):
        p = ["property", Q(k), Q(v), ["at", 0, y, 0], ["effects", ["font", ["size", 1.27, 1.27]]]]
        if hide:
            p[-1].append(["hide", "yes"])
        return p

    body = ["symbol", Q(name + "_0_1"),
            ["rectangle", ["start", -width / 2, top], ["end", width / 2, -top],
             ["stroke", ["width", 0.254], ["type", "default"]], ["fill", ["type", "background"]]]]
    pins = ["symbol", Q(name + "_1_1")]
    for side, lst in ((0, left), (1, right)):
        for i, (num, pname, typ) in enumerate(lst):
            y = top - 2.54 * (i + 1)
            x = -width / 2 - 5.08 if side == 0 else width / 2 + 5.08
            pins.append(["pin", typ, "line", ["at", x, y, 0 if side == 0 else 180], ["length", 5.08],
                         ["name", Q(pname), ["effects", ["font", ["size", 1.27, 1.27]]]],
                         ["number", Q(str(num)), ["effects", ["font", ["size", 1.27, 1.27]]]]])
    return ["symbol", Q(full), ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"],
            prop("Reference", ref, top + 1.27), prop("Value", name, -top - 1.27),
            prop("Footprint", "", 0, True), prop("Datasheet", "", 0, True), prop("Description", "", 0, True),
            body, pins]


def pins(sym, unit=1):
    """Liste (Nummer, Name, x, y, Winkel, Typ) der Anschluesse einer Einheit."""
    out = []
    for sub in findall(sym, "symbol"):
        u = int(str(sub[1]).rsplit("_", 2)[1])
        if u not in (0, unit):
            continue
        for p in findall(sub, "pin"):
            at = find(p, "at")
            hidden = any(x == "hide" or (isinstance(x, list) and x[0] == "hide" and x[1] == "yes") for x in p)
            out.append((str(find(p, "number")[1]), str(find(p, "name")[1]), float(at[1]), float(at[2]),
                        int(float(at[3])), p[1], hidden))
    return out


if __name__ == "__main__":
    import sys
    for arg in sys.argv[1:]:
        lib, name = arg.split(":")
        s = load(lib, name)
        print("==", arg, "| Footprint:", [str(p[2]) for p in findall(s, "property") if p[1] == "Footprint"])
        for p in sorted(pins(s), key=lambda p: (len(p[0]), p[0])):
            print("  ", p)
