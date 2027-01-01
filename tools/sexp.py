"""Minimaler S-Expression-Parser/-Schreiber fuer KiCad-Dateien."""


class Q(str):
    """Zeichenkette in Anfuehrungszeichen."""


def parse(text):
    i, n = 0, len(text)
    stack = [[]]
    while i < n:
        c = text[i]
        if c in " \t\r\n":
            i += 1
        elif c == "(":
            new = []
            stack[-1].append(new)
            stack.append(new)
            i += 1
        elif c == ")":
            stack.pop()
            i += 1
        elif c == '"':
            j = i + 1
            buf = []
            while text[j] != '"':
                if text[j] == "\\":
                    buf.append(text[j:j + 2])
                    j += 2
                else:
                    buf.append(text[j])
                    j += 1
            stack[-1].append(Q("".join(buf)))
            i = j + 1
        else:
            j = i
            while j < n and text[j] not in " \t\r\n()":
                j += 1
            stack[-1].append(text[i:j])
            i = j
    return stack[0][0]


def dump(node):
    if isinstance(node, list):
        return "(" + " ".join(dump(x) for x in node) + ")"
    if isinstance(node, Q):
        return '"' + str(node) + '"'
    return str(node)


def dump_top(tree):
    out = ["(" + " ".join(dump(x) for x in tree if not isinstance(x, list))]
    for x in tree:
        if isinstance(x, list):
            if x and x[0] in ("lib_symbols",):
                out.append("(" + x[0])
                for y in x[1:]:
                    out.append("  " + dump(y))
                out.append(")")
            else:
                out.append(dump(x))
    out.append(")")
    return "\n".join(out) + "\n"


def find(node, key):
    for x in node:
        if isinstance(x, list) and x and x[0] == key:
            return x
    return None


def findall(node, key):
    return [x for x in node if isinstance(x, list) and x and x[0] == key]
