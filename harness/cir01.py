"""CIR-01 scorer. Every statement must fit the task's grammar; the deck is then rebuilt from the parsed parts alone.

Analysis and output commands and .control blocks are allowed and ignored. Nothing else in the file is ever executed."""
import json
import math
import re
import shutil

from common import run, tail

SUFFIX = {"t": 1e12, "g": 1e9, "meg": 1e6, "k": 1e3, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12, "f": 1e-15}
E24 = [10, 11, 12, 13, 15, 16, 18, 20, 22, 24, 27, 30, 33, 36, 39, 43, 47, 51, 56, 62, 68, 75, 82, 91]
E12 = [10, 12, 15, 18, 22, 27, 33, 39, 47, 56, 68, 82]
IGNORED = {".op", ".ac", ".tran", ".dc", ".tf", ".noise", ".sens", ".pz", ".disto", ".sp", ".four", ".fourier", ".print", ".plot",
           ".meas", ".measure", ".save", ".probe", ".width", ".title"}
REPORT = (("r8_ohm", 1e-6, 0), ("c4_farad", 1e-6, 0), ("v_d", 0, .05), ("v_e1", 0, .03), ("v_c1", 0, .03), ("ic_q1_ma", .02, 0),  # key, relative
          ("ic_q2_ma", .02, 0), ("gain_1k_db", 0, .1), ("f_low_hz", .05, 0), ("f_high_hz", .03, 0), ("vout_pp", .02, 0))          # and absolute limit
PINS = {"Q": ["collector", "base", "emitter"], "V": ["+", "-"], "R": ["1", "2"], "C": ["1", "2"]}


def number(token):
    m = re.fullmatch(r"([+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?)([a-z]*)", token.strip().lower().replace("µ", "u"))
    if not m or m[2].startswith("mil"):
        raise ValueError(f"not a plain SPICE number: {token!r}")
    unit = m[2]
    scale = SUFFIX["meg"] if unit.startswith("meg") else SUFFIX.get(unit[:1], 1.0)
    return float(m[1]) * scale


def source(text):
    """The settings of a voltage source as {"dc", "ac": [magnitude, phase], "sin": [...]}. Anything left over is an error."""
    words, got = re.sub(r"[(),=]", " ", text.lower()).split(), {}

    def numbers(limit):
        taken = []
        while words and len(taken) < limit and re.match(r"[-+.\d]", words[0]):
            taken.append(number(words.pop(0)))
        return taken

    while words:
        kind = "dc" if not got and re.match(r"[-+.\d]", words[0]) else words.pop(0)
        values = numbers({"dc": 1, "ac": 2, "sin": 7}.get(kind, 0))
        if kind in got or not values:
            raise ValueError(f"cannot read the source: {text!r}")
        got[kind] = values
    return got


def right_source(name, text):
    got = source(text)
    if name == "VCC":
        return got == {"dc": [12]}
    sine, ac = got.pop("sin", []), got.pop("ac", [])
    return got in ({}, {"dc": [0]}) and ac[:1] == [1] and not any(ac[1:]) and sine[:3] == [0, 0.05, 1000] and not any(sine[3:])


def logical_lines(text):
    """The deck as ngspice reads it: the first line is a title, comments go, '+' continues, .control is dropped."""
    out, control = [], False
    for raw in text.splitlines()[1:]:
        line = re.split(r"\$ |;", raw)[0].strip()
        if not line or line.startswith("*"):
            continue
        low = line.lower()
        if low.startswith(".control"):
            control = True
        elif low.startswith(".endc"):
            control = False
        elif control:
            continue
        elif low == ".end":
            break
        elif line.startswith("+") and out:
            out[-1] += " " + line[1:]
        else:
            out.append(line)
    return out


def parse(text):
    """Returns (elements, problems, whether models.lib is included). An element is {kind, nodes, value}."""
    elements, problems, included = {}, [], False
    for line in logical_lines(text):
        low = line.lower()
        if low.startswith("."):
            word = low.split()[0]
            if re.fullmatch(r"\.inc(lude)?\s+[\"']?(\./)?models\.lib[\"']?", low):
                included = True
            elif word not in IGNORED:
                problems.append(f"statement that is not allowed: {line}")
            continue
        tok = re.sub(r"\s*=\s*", "=", line).split()
        name, kind = tok[0].upper(), tok[0][0].upper()
        if kind not in PINS or len(tok) < len(PINS[kind]) + 2:
            problems.append(f"unexpected element: {line}")
            continue
        if name in elements:
            problems.append(f"duplicate element {name}")
            continue
        n = len(PINS[kind])
        nodes = ["0" if t.lower() == "gnd" else t.lower() for t in tok[1:n + 1]]
        if kind != "V" and len(tok) > n + 2:
            problems.append(f"something follows the value: {line}")
            tok = tok[:n + 2]
        elements[name] = {"kind": kind, "nodes": nodes, "value": " ".join(tok[n + 1:])}
    return elements, problems, included


def eseries(value, series):
    if not value or value <= 0:
        return False
    d = 10 ** (math.log10(value) % 1 + 1)
    return any(abs(d / e - 1) < 1e-4 or abs(d / (10 * e) - 1) < 1e-4 for e in series)


def simulate(elements, models, work):
    deck = ["* CIR-01 evaluator deck"]
    for name, e in elements.items():
        value = {"VCC": "DC 12", "VIN": "DC 0 AC 1 SIN(0 50m 1k)"}.get(name, e["value"])
        if e["kind"] in "RC":
            value = repr(number(value.split()[0]))
        deck.append(" ".join([name, *e["nodes"], value]))
    deck += [models, """.control
set noaskquit
op
print v(d) v(e1) v(c1) @q1[ic] @q2[ic]
ac dec 200 0.5 100meg
let g = vdb(out)
meas ac gain find g at=1k
let t = gain - 3.0103
meas ac f_low when g=t rise=1
meas ac f_high when g=t fall=1
tran 1u 220m 200m 1u
meas tran vout_pp pp v(out) from=200m to=220m
fourier 1k v(out)
quit
.endc
.end"""]
    (work / "eval.cir").write_text("\n".join(deck) + "\n")
    code, out, err = run(["ngspice", "-b", "eval.cir"], work, 60)
    got = {}
    for key, pattern in {
        "v_d": r"v\(d\)", "v_e1": r"v\(e1\)", "v_c1": r"v\(c1\)", "ic_q1_ma": r"@q1\[ic\]", "ic_q2_ma": r"@q2\[ic\]",
        "gain_1k_db": "gain", "f_low_hz": "f_low", "f_high_hz": "f_high", "vout_pp": "vout_pp",
    }.items():
        m = re.search(rf"(?m)^{pattern}\s*=\s*([-+\d.eE]+)", out)
        if m:
            got[key] = float(m[1])
    for key in ("ic_q1_ma", "ic_q2_ma"):
        if key in got:
            got[key] = abs(got[key]) * 1000
    m = re.search(r"THD:\s*([\d.eE+-]+)", out)
    if m:
        got["thd_pct"] = float(m[1])
    return got, tail(err + out) if code != 0 else ""


def score(sub, checks, public, private, work):
    ref = json.loads((public / "connectivity.json").read_text())["components"]
    models = (public / "models.lib").read_text()
    path = sub / "amp.cir"
    text = path.read_text(errors="replace") if path.is_file() else ""
    elements, problems, included = parse(text)

    # The submitted elements must load in ngspice as they are written, with the file's own .include and nothing else of it.
    shutil.copy(public / "models.lib", work / "models.lib")
    body = ["* submitted elements", *([".include models.lib"] if included else []),
            *(" ".join([name, *e["nodes"], e["value"]]) for name, e in elements.items()), ".op", ".end"]
    (work / "own.cir").write_text("\n".join(body) + "\n")
    code, out, err = run(["ngspice", "-b", "own.cir"], work, 60) if elements else (1, "", "not run")
    bad = re.search(r"(?i)\berror\b|singular matrix|unknown model|can't find", out + err)
    checks.add("functional", "netlist_runs", code == 0 and not bad, tail(err) if code or bad else "")
    checks.add("functional", "only_allowed_statements", text and not problems, "; ".join(problems[:4]) or "" if text else "amp.cir missing")

    missing, extra = sorted(set(ref) - set(elements)), sorted(set(elements) - set(ref))
    checks.add("functional", "components_present", not missing and not extra, f"missing {missing} extra {extra}" if missing or extra else "")
    nets, pins, values = [], [], []
    for name, r in ref.items():
        e = elements.get(name)
        if not e:
            continue
        want = [r["pins"][p] for p in PINS[name[0]]]
        if sorted(want) != sorted(e["nodes"]):
            nets.append(f"{name} {e['nodes']}")
            if name[0] in "QV":
                pins.append(f"{name} {e['nodes']}")
        elif name[0] in "QV" and want != e["nodes"]:
            pins.append(f"{name} {e['nodes']}")
        try:
            if name[0] == "Q" and e["value"].split()[0].upper() != ("QN1" if name == "Q1" else "QP1"):
                values.append(f"{name} model {e['value']}")
            elif name[0] in "RC" and r["value"] and abs(number(e["value"].split()[0]) / number(r["value"]) - 1) > 1e-6:
                values.append(f"{name} {e['value']}")
            elif name[0] == "V" and not right_source(name, e["value"]):
                values.append(f"{name} {e['value']}")
        except (ValueError, IndexError) as exc:
            values.append(f"{name}: {exc}")
    full = not missing
    checks.add("functional", "connectivity", full and not nets, "; ".join(nets) or ("incomplete" if not full else ""))
    checks.add("functional", "pin_assignment", full and not pins, "; ".join(pins) or ("incomplete" if not full else ""))
    checks.add("functional", "given_values", full and not values, "; ".join(values) or ("incomplete" if not full else ""))

    chosen = {}
    for name in ("R8", "C4"):
        try:
            chosen[name] = number(elements[name]["value"].split()[0])
        except (KeyError, ValueError, IndexError):
            chosen[name] = None
    r8, c4 = chosen["R8"], chosen["C4"]
    checks.add("functional", "preferred_values", eseries(r8, E24) and 100 <= r8 <= 1e4 and eseries(c4, E12) and 0.99e-12 <= c4 <= 1.01e-9, chosen)

    got, why = {}, "netlist could not be rebuilt"
    if elements:
        try:
            got, why = simulate(elements, models, work)
        except ValueError as exc:
            why = str(exc)
    nan = float("nan")
    for name, key, inside in (  # the task says "26.0 +- 0.3", "280 to 340" and "5.0 to 6.0", but "below 12" and "below 0.5"
            ("dc_operating_point", "v_d", lambda v: 5.0 <= v <= 6.0), ("gain_1k", "gain_1k_db", lambda v: abs(v - 26.0) <= 0.3),
            ("upper_corner", "f_high_hz", lambda v: 280e3 <= v <= 340e3), ("lower_corner", "f_low_hz", lambda v: 0 < v < 12.0),
            ("distortion", "thd_pct", lambda v: 0 <= v < 0.5)):
        v = got.get(key, nan)
        checks.add("functional", name, inside(v), f"{key}={v:.6g}" if v == v else why)

    try:
        rep = json.loads((sub / "report.json").read_text())
        assert isinstance(rep, dict)
    except (OSError, ValueError, AssertionError) as exc:
        rep = {}
        why = f"report.json unreadable: {type(exc).__name__}"
    keys = {key for key, _, _ in REPORT}
    checks.add("functional", "report_keys", set(rep) == keys, f"missing {sorted(keys - set(rep))} extra {sorted(set(rep) - keys)}" if set(rep) != keys else "")
    truth = {**got, "r8_ohm": r8, "c4_farad": c4}
    for key, rel, absolute in REPORT:
        said, real = rep.get(key), truth.get(key)
        ok = type(said) in (int, float) and real is not None and abs(said - real) <= rel * abs(real) + absolute
        checks.add("numerical", f"report_{key}", ok, f"reported {said}, measured {real if real is None else format(real, '.6g')}")
