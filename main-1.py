#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Proyecto No. 1 — (Extendido)
1) Modo REGEX (igual que tu original):
   - Convierte una regex r (infix) a postfix (Shunting Yard con concatenación explícita '·').
   - Desazucara operadores + y ?.
   - Construye un AFN con Thompson y lo simula para una cadena w.
   - Construye un AFD por subconjuntos, lo minimiza y lo simula.
   - Dibuja imágenes de AFN, AFD y AFD minimizado.

2) Modo GRAMÁTICA (nuevo):
   - Carga una CFG desde archivo de texto (una producción por línea).
   - Valida las líneas por REGEX (si hay error, aborta).
   - Calcula símbolos anulables y elimina ε-producciones mostrando pasos.
   - Devuelve gramática equivalente SIN ε (salvo S0->ε si el inicio original es anulable).

Uso:
  # Modo REGEX (como antes)
  python main-1.py -r "(a|b)*abb(a|b)*" -w "babbaaaaa" -o out
  python main-1.py -f expresiones.txt -w "babbaaaaa" -o out

  # Modo GRAMÁTICA (nuevo)
  python main-1.py -g g1.txt --steps
  python main-1.py -g g2.txt --steps

Requiere:
  - Python 3.9+
  - Paquetes opcionales para dibujar: graphviz (binding) o CLI 'dot'; networkx, matplotlib, rich (como en tu original)
"""
from __future__ import annotations

import argparse
import subprocess
import os
import re
from dataclasses import dataclass
from typing import List, Dict, Set, Tuple, Optional, Iterable
from itertools import chain, combinations

# ===== Pretty print opcional =====
try:
    from rich import print as rprint
except Exception:
    def rprint(*a, **k): print(*a, **k)

# =====================================================================================
# =====================  MODO REGEX (tu código original)  =============================
# =====================================================================================

PREC = {'|': 2, '·': 3, '?': 4, '*': 4, '+': 4, '^': 5, '(': 1}
RIGHT_ASSOC = {'^'}

def es_operador(tok: str) -> bool:
    return tok in PREC and tok != '('

def tokenizar(regex: str) -> List[str]:
    tokens: List[str] = []
    i = 0
    while i < len(regex):
        c = regex[i]
        if c == '\\' and i + 1 < len(regex):
            tokens.append(regex[i:i+2]); i += 2
        else:
            if not c.isspace(): tokens.append(c)
            i += 1
    return tokens

def necesita_concat(c1: str, c2: str) -> bool:
    if c1 == '(' or c2 == ')': return False
    if c2 == '|': return False
    if c2 in {'?', '*', '+'}: return False
    if es_operador(c1) and PREC[c1] != 4: return False
    return True

def format_regex(regex: str) -> List[str]:
    toks = tokenizar(regex)
    if not toks: return []
    res: List[str] = []
    for i, t1 in enumerate(toks[:-1]):
        t2 = toks[i+1]
        res.append(t1)
        c1 = t1[-1]; c2 = t2[0]
        if necesita_concat(c1, c2): res.append('·')
    res.append(toks[-1])
    return res

@dataclass
class PasoSY:
    paso: int; token: str; accion: str; pila: str; salida: str

@dataclass
class ResultadoSY:
    postfix: str; postfix_tokens: List[str]; error_msg: Optional[str]; pasos: List[PasoSY]

def infix_to_postfix(regex: str) -> ResultadoSY:
    tokens = format_regex(regex)
    salida: List[str] = []; pila: List[str] = []; pasos: List[PasoSY] = []
    step = 1; error: Optional[str] = None

    def push(tok: str):
        nonlocal step
        pila.append(tok); pasos.append(PasoSY(step, tok, 'push', ''.join(pila), ''.join(salida))); step += 1
    def pop_to_output():
        nonlocal step
        tok = pila.pop(); salida.append(tok)
        pasos.append(PasoSY(step, tok, 'pop→out', ''.join(pila), ''.join(salida))); step += 1

    for tok in tokens:
        if error: break
        if tok == '(':
            push(tok)
        elif tok == ')':
            if not pila:
                error = "Paréntesis de cierre sin apertura."
                pasos.append(PasoSY(step, tok, 'error', ''.join(pila), ''.join(salida))); step += 1
                break
            while pila and pila[-1] != '(':
                pop_to_output()
            if not pila or pila[-1] != '(':
                error = "Paréntesis de cierre sin apertura."
                pasos.append(PasoSY(step, tok, 'error', ''.join(pila), ''.join(salida))); step += 1
                break
            pila.pop(); pasos.append(PasoSY(step, ')', 'pop (', ''.join(pila), ''.join(salida))); step += 1
        elif es_operador(tok):
            while (pila and es_operador(pila[-1]) and
                   ((PREC[pila[-1]] > PREC[tok]) or
                    (PREC[pila[-1]] == PREC[tok] and tok not in RIGHT_ASSOC))):
                pop_to_output()
            push(tok)
        else:
            salida.append(tok); pasos.append(PasoSY(step, tok, 'output', ''.join(pila), ''.join(salida))); step += 1

    if not error:
        while pila and pila[-1] != '(': pop_to_output()
        if pila and pila[-1] == '(':
            error = "Paréntesis de apertura sin cierre."
            pasos.append(PasoSY(step, '', 'error', ''.join(pila), ''.join(salida))); step += 1

    postfix_tokens = salida[:]; postfix_str = ''.join(salida)
    return ResultadoSY(postfix=postfix_str, postfix_tokens=postfix_tokens, error_msg=error, pasos=pasos)

def desugar_postfix_extensions(postfix_tokens: List[str]) -> List[str]:
    stack: List[List[str]] = []
    for tok in postfix_tokens:
        if tok == '·':
            if len(stack) < 2: raise ValueError("Postfix inválido: faltan operandos para '·'.")
            b = stack.pop(); a = stack.pop(); stack.append(a + b + ['·'])
        elif tok == '|':
            if len(stack) < 2: raise ValueError("Postfix inválido: faltan operandos para '|'.")
            b = stack.pop(); a = stack.pop(); stack.append(a + b + ['|'])
        elif tok == '*':
            if not stack: raise ValueError("Postfix inválido: falta operando para '*'.")
            a = stack.pop(); stack.append(a + ['*'])
        elif tok == '+':
            if not stack: raise ValueError("Postfix inválido: falta operando para '+'.")
            a = stack.pop(); stack.append(a + a + ['*', '·'])
        elif tok == '?':
            if not stack: raise ValueError("Postfix inválido: falta operando para '?'.")
            a = stack.pop(); stack.append(a + ['ε', '|'])
        else:
            stack.append([tok])
    if len(stack) != 1: raise ValueError("Postfix inválido: sobran elementos tras la desazucaración.")
    return stack[0]

def tok_label(tok: str) -> str:
    if len(tok) == 2 and tok[0] == '\\': return tok[1]
    return tok

def build_alphabet_from_tokens(tokens: List[str], epsilon: str = 'ε') -> List[str]:
    ops = {'·','|','*'}; alphabet = []
    for t in tokens:
        if t in ops or t == epsilon: continue
        sym = tok_label(t)
        if sym not in alphabet: alphabet.append(sym)
    return alphabet

@dataclass
class NFAFragment: start: int; accept: int

class NFABuilder:
    def __init__(self, epsilon: str = 'ε'):
        self.epsilon = epsilon; self.next_id = 0; self.trans: Dict[int, Dict[str, Set[int]]] = {}
    def new_state(self) -> int:
        s = self.next_id; self.next_id += 1
        if s not in self.trans: self.trans[s] = {}
        return s
    def add_edge(self, u: int, symbol: str, v: int) -> None:
        self.trans.setdefault(u, {}).setdefault(symbol, set()).add(v)
    def literal(self, a: str) -> NFAFragment:
        s = self.new_state(); t = self.new_state(); self.add_edge(s, a, t)
        return NFAFragment(s, t)
    def epsilon_edge(self) -> NFAFragment:
        s = self.new_state(); t = self.new_state(); self.add_edge(s, self.epsilon, t)
        return NFAFragment(s, t)
    def concat(self, A: NFAFragment, B: NFAFragment) -> NFAFragment:
        self.add_edge(A.accept, self.epsilon, B.start); return NFAFragment(A.start, B.accept)
    def union(self, A: NFAFragment, B: NFAFragment) -> NFAFragment:
        s = self.new_state(); t = self.new_state()
        self.add_edge(s, self.epsilon, A.start); self.add_edge(s, self.epsilon, B.start)
        self.add_edge(A.accept, self.epsilon, t); self.add_edge(B.accept, self.epsilon, t)
        return NFAFragment(s, t)
    def star(self, A: NFAFragment) -> NFAFragment:
        s = self.new_state(); t = self.new_state()
        self.add_edge(s, self.epsilon, A.start); self.add_edge(s, self.epsilon, t)
        self.add_edge(A.accept, self.epsilon, A.start); self.add_edge(A.accept, self.epsilon, t)
        return NFAFragment(s, t)

@dataclass
class NFA:
    start: int; accept: int; trans: Dict[int, Dict[str, Set[int]]]; alphabet: List[str]; epsilon: str = 'ε'

def postfix_to_nfa(tokens: List[str], epsilon: str = 'ε') -> NFA:
    builder = NFABuilder(epsilon=epsilon); stack: List[NFAFragment] = []
    for tok in tokens:
        if tok == '·':
            b = stack.pop(); a = stack.pop(); stack.append(builder.concat(a, b))
        elif tok == '|':
            b = stack.pop(); a = stack.pop(); stack.append(builder.union(a, b))
        elif tok == '*':
            a = stack.pop(); stack.append(builder.star(a))
        elif tok == epsilon:
            stack.append(builder.epsilon_edge())
        else:
            stack.append(builder.literal(tok_label(tok)))
    assert len(stack) == 1, "Error al construir AFN: pila inválida."
    frag = stack.pop(); alpha = build_alphabet_from_tokens(tokens, epsilon=epsilon)
    return NFA(start=frag.start, accept=frag.accept, trans=builder.trans, alphabet=alpha, epsilon=epsilon)

def eclosure(states: Set[int], trans: Dict[int, Dict[str, Set[int]]], epsilon: str) -> Set[int]:
    stack = list(states); closure = set(states)
    while stack:
        s = stack.pop()
        for t in trans.get(s, {}).get(epsilon, set()):
            if t not in closure: closure.add(t); stack.append(t)
    return closure

def move(states: Set[int], a: str, trans: Dict[int, Dict[str, Set[int]]]) -> Set[int]:
    out: Set[int] = set()
    for s in states: out |= trans.get(s, {}).get(a, set())
    return out

def simulate_nfa(nfa: NFA, w: str) -> bool:
    current = eclosure({nfa.start}, nfa.trans, nfa.epsilon)
    for ch in w: current = eclosure(move(current, ch, nfa.trans), nfa.trans, nfa.epsilon)
    return nfa.accept in current

@dataclass
class DFA:
    start: int; accept_states: Set[int]; trans: Dict[int, Dict[str, int]]; alphabet: List[str]

def nfa_to_dfa(nfa: NFA) -> DFA:
    epsilon = nfa.epsilon
    start_set = frozenset(eclosure({nfa.start}, nfa.trans, epsilon))
    unmarked: List[frozenset[int]] = [start_set]; dfa_states: List[frozenset[int]] = [start_set]
    index: Dict[frozenset[int], int] = {start_set: 0}; trans: Dict[int, Dict[str, int]] = {}

    while unmarked:
        S = unmarked.pop(); Sid = index[S]; trans.setdefault(Sid, {})
        for a in nfa.alphabet:
            U = eclosure(move(set(S), a, nfa.trans), nfa.trans, epsilon); Ufs = frozenset(U)
            if not U: continue
            if Ufs not in index:
                index[Ufs] = len(dfa_states); dfa_states.append(Ufs); unmarked.append(Ufs)
            trans[Sid][a] = index[Ufs]

    accept_states = { index[S] for S in dfa_states if nfa.accept in S }
    return DFA(start=0, accept_states=accept_states, trans=trans, alphabet=list(nfa.alphabet))

def complete_dfa(dfa: DFA) -> DFA:
    trans = {s: dict(dfa.trans.get(s, {})) for s in dfa.trans.keys()}
    states = set(trans.keys())
    for m in dfa.trans.values():
        for t in m.values(): states.add(t)
    sink_needed = False; sink_id = max(states) + 1 if states else 1
    for s in list(states):
        trans.setdefault(s, {})
        for a in dfa.alphabet:
            if a not in trans[s]:
                trans[s][a] = sink_id; sink_needed = True
    if sink_needed:
        trans[sink_id] = {a: sink_id for a in dfa.alphabet}; states.add(sink_id)
    accepts = set(dfa.accept_states); start = dfa.start
    return DFA(start=start, accept_states=accepts, trans=trans, alphabet=list(dfa.alphabet))

def partitions_minimize(dfa: DFA) -> DFA:
    dfa = complete_dfa(dfa); alphabet = list(dfa.alphabet)
    states = set(dfa.trans.keys())
    for m in dfa.trans.values(): states.update(m.values())
    F = set(dfa.accept_states); NF = states - F
    P: List[Set[int]] = [B for B in [F, NF] if B]
    changed = True
    while changed:
        changed = False
        block_id: Dict[int, int] = {}
        for i, block in enumerate(P):
            for s in block: block_id[s] = i
        newP: List[Set[int]] = []
        for block in P:
            groups: Dict[Tuple[int, ...], Set[int]] = {}
            for s in block:
                sig = tuple(block_id[dfa.trans[s][a]] for a in alphabet)
                groups.setdefault(sig, set()).add(s)
            if len(groups) > 1: changed = True; newP.extend(groups.values())
            else: newP.append(block)
        P = newP
    block_id: Dict[int, int] = {}
    for i, block in enumerate(P):
        for s in block: block_id[s] = i
    new_start = block_id[dfa.start]; new_accepts = { block_id[s] for s in F }
    new_trans: Dict[int, Dict[str, int]] = {}
    for i, block in enumerate(P):
        rep = next(iter(block)); new_trans[i] = {}
        for a in alphabet:
            t = dfa.trans[rep][a]; new_trans[i][a] = block_id[t]
    return DFA(start=new_start, accept_states=new_accepts, trans=new_trans, alphabet=alphabet)

def simulate_dfa(dfa: DFA, w: str) -> bool:
    s = dfa.start
    for ch in w:
        s = dfa.trans.get(s, {}).get(ch, None)
        if s is None: return False
    return s in dfa.accept_states

def _aggregate_edge_labels_nfa(nfa: NFA):
    labels: Dict[Tuple[int,int], Set[str]] = {}
    for u, m in nfa.trans.items():
        for a, dests in m.items():
            for v in dests: labels.setdefault((u, v), set()).add(a)
    def _key(s: str): return (s != 'ε', s)
    return {k: ",".join(sorted(v, key=_key)) for k, v in labels.items()}

def _aggregate_edge_labels_dfa(dfa: DFA):
    labels: Dict[Tuple[int,int], Set[str]] = {}
    for u, m in dfa.trans.items():
        for a, v in m.items(): labels.setdefault((u, v), set()).add(a)
    return {k: ",".join(sorted(v)) for k, v in labels.items()}

def _render_dot(dot_src: str, out_png: str) -> bool:
    base = out_png.rsplit(".", 1)[0]; dot_path = base + ".dot"
    with open(dot_path, "w", encoding="utf-8") as f: f.write(dot_src)
    try:
        import graphviz  # type: ignore
        g = graphviz.Source(dot_src, format="png"); g.render(filename=base, cleanup=True)
        return True
    except Exception:
        pass
    try:
        subprocess.run(["dot", "-Tpng", dot_path, "-o", out_png], check=True)
        return True
    except Exception as e:
        rprint(f"[yellow]No se pudo usar Graphviz (dot): {e}[/yellow]")
        return False

def draw_nfa(nfa: NFA, path_png: str) -> None:
    edge_labels = _aggregate_edge_labels_nfa(nfa)
    nodes = set(nfa.trans.keys())
    for m in nfa.trans.values():
        for dests in m.values(): nodes |= dests
    lines = [
        "digraph NFA {",
        '  rankdir=LR; layout=dot; splines=true; overlap=false; concentrate=true; '
        'outputorder=edgesfirst; nodesep=0.7; ranksep=1.1; margin=0.25;',
        '  labelloc="t"; label="AFN (Thompson)"; fontsize=20; fontname="Helvetica";',
        '  node [shape=circle, width=0.6, height=0.6, fontname="Helvetica"];',
        '  edge [fontname="Helvetica", fontsize=11, arrowsize=0.9, penwidth=1.2, labeldistance=1.6];',
        '  __start [shape=point, width=0.1, label=""];',
        f'  __start -> {nfa.start};',
        f'  {nfa.accept} [shape=doublecircle];'
    ]
    for (u, v), lab in edge_labels.items():
        safe = lab.replace('"', r'\"'); lines.append(f'  {u} -> {v} [label="{safe}"];')
    lines.append("}")
    _render_dot("\n".join(lines), path_png)

def draw_dfa(dfa: DFA, path_png: str, title: str = "AFD") -> None:
    edge_labels = _aggregate_edge_labels_dfa(dfa)
    nodes = set(dfa.trans.keys())
    for m in dfa.trans.values():
        for t in m.values(): nodes.add(t)
    lines = [
        "digraph DFA {",
        '  rankdir=LR; layout=dot; splines=true; overlap=false; concentrate=true; '
        'outputorder=edgesfirst; nodesep=0.7; ranksep=1.1; margin=0.25;',
        f'  labelloc="t"; label="{title}"; fontsize=20; fontname="Helvetica";',
        '  node [shape=circle, width=0.6, height=0.6, fontname="Helvetica"];',
        '  edge [fontname="Helvetica", fontsize=11, arrowsize=0.9, penwidth=1.2, labeldistance=1.6];',
        '  __start [shape=point, width=0.1, label=""];',
        f'  __start -> {dfa.start};'
    ]
    for acc in sorted(dfa.accept_states): lines.append(f'  {acc} [shape=doublecircle];')
    for (u, v), lab in edge_labels.items():
        safe = lab.replace('"', r'\"'); lines.append(f'  {u} -> {v} [label="{safe}"];')
    lines.append("}")
    _render_dot("\n".join(lines), path_png)

def process_regex(r: str, w: str, out_dir: str, epsilon: str = 'ε', show_steps: bool = False) -> Dict[str, str]:
    rprint(f"[bold cyan]Regex:[/bold cyan] {r}")
    res = infix_to_postfix(r)
    if res.error_msg:
        rprint(f"[red]Error Shunting Yard:[/red] {res.error_msg}"); return {}
    try:
        simple = desugar_postfix_extensions(res.postfix_tokens)
    except Exception as e:
        rprint(f"[red]Error desazucarando:[/red] {e}"); return {}
    rprint(f"Postfix simplificado: [green]{''.join(simple)}[/green]  Alfabeto: {build_alphabet_from_tokens(simple, epsilon)}")
    nfa = postfix_to_nfa(simple, epsilon=epsilon); ok_nfa = simulate_nfa(nfa, w)
    nfa_img = f"{out_dir}/afn.png"; draw_nfa(nfa, nfa_img)
    rprint(f"AFN acepta '{w}'? -> [bold]{'sí' if ok_nfa else 'no'}[/bold]. Imagen: {nfa_img}")
    dfa = nfa_to_dfa(nfa); ok_dfa = simulate_dfa(dfa, w)
    dfa_img = f"{out_dir}/afd.png"; draw_dfa(dfa, dfa_img, title="AFD (Subconjuntos)")
    rprint(f"AFD acepta '{w}'? -> [bold]{'sí' if ok_dfa else 'no'}[/bold]. Imagen: {dfa_img}")
    mdfa = partitions_minimize(dfa); ok_mdfa = simulate_dfa(mdfa, w)
    mdfa_img = f"{out_dir}/afd_min.png"; draw_dfa(mdfa, mdfa_img, title="AFD Minimizado (partitions)")
    rprint(f"AFD minimizado acepta '{w}'? -> [bold]{'sí' if ok_mdfa else 'no'}[/bold]. Imagen: {mdfa_img}")
    if show_steps:
        rprint("[bold]Pasos shunting yard:[/bold]")
        for p in res.pasos:
            rprint(f" {p.paso:>3}  tok='{p.token}'  {p.accion:>8}  pila='{p.pila}'  salida='{p.salida}'")
    return {"nfa_img": nfa_img, "dfa_img": dfa_img, "dfa_min_img": mdfa_img}

# =====================================================================================
# ======================  MODO GRAMÁTICA (nuevo)  ====================================
# =====================================================================================

# Producción: A -> α1 | α2 | ... | αk, donde αi ∈ ({A..Z} ∪ {a..z} ∪ {0..9})*
# ε puede escribirse como 'ε' o 'e' o 'eps'
PROD_RE = re.compile(
    r"""^\s*
        (?P<LHS>[A-Z])\s*
        (?:->|→)\s*
        (?P<RHS>
            (?:ε|e|eps|[A-Za-z0-9]+)
            (?:\s*\|\s*(?:ε|e|eps|[A-Za-z0-9]+))*
        )
        \s*$""",
    re.VERBOSE
)

def normalize_epsilon(s: str) -> str:
    return 'ε' if s in {'ε','e','eps'} else s

def parse_grammar_file(path: str) -> Tuple[str, Dict[str, Set[Tuple[str, ...]]]]:
    """
    Devuelve (start_symbol, productions_dict)
    productions_dict[A] = { tuple(symbols) , ... }   # ε se representa por tupla vacía ()
    """
    if not os.path.exists(path):
        raise FileNotFoundError(f"No existe el archivo: {path}")

    prods: Dict[str, Set[Tuple[str, ...]]] = {}
    start_symbol: Optional[str] = None

    with open(path, "r", encoding="utf-8") as f:
        for ln, raw in enumerate(f, 1):
            line = raw.strip()
            if not line:  # permite líneas vacías
                continue
            m = PROD_RE.match(line)
            if not m:
                raise ValueError(f"Línea {ln} inválida: «{line}».\n"
                                 f"Formato esperado: A -> cuerpo1 | cuerpo2 | ...  (A mayúscula, símbolos [A-Za-z0-9] o ε)")

            A = m.group("LHS")
            RHS = m.group("RHS")

            if start_symbol is None:
                start_symbol = A

            alts = [normalize_epsilon(x.strip()) for x in RHS.split("|")]

            for alt in alts:
                if alt == 'ε':
                    prods.setdefault(A, set()).add(tuple())  # ε = tupla vacía
                    continue
                # Verifica símbolos válidos y convierte en tupla de símbolos (1 char c/u)
                if not re.fullmatch(r"[A-Za-z0-9]+", alt):
                    raise ValueError(f"Línea {ln}: el cuerpo «{alt}» contiene símbolos inválidos.")
                prods.setdefault(A, set()).add(tuple(alt))

    if start_symbol is None:
        raise ValueError("El archivo no contiene producciones.")

    return start_symbol, prods

def pprint_grammar(start: str, P: Dict[str, Set[Tuple[str, ...]]]) -> str:
    """Devuelve un string con la gramática ordenada y bonita."""
    lines: List[str] = []
    nts = sorted(P.keys(), key=lambda x: (x != start, x))
    for A in nts:
        bodies = []
        for beta in sorted(P[A], key=lambda t: (len(t), ''.join(t))):
            bodies.append('ε' if len(beta) == 0 else ''.join(beta))
        lines.append(f"{A} -> " + " | ".join(bodies) if bodies else f"{A} -> (sin producciones)")
    return "\n".join(lines)

def powerset(iterable):
    """Devuelve todas las subconjuntos de iterable (como listas)."""
    s = list(iterable)
    return chain.from_iterable(combinations(s, r) for r in range(len(s)+1))

def compute_nullable(P: Dict[str, Set[Tuple[str, ...]]]) -> List[Set[str]]:
    """
    Devuelve lista de niveles de descubrimiento:
    [N0, N1, ..., Nk] donde Nk es el conjunto final de anulables.
    N0 = {A | A -> ε}
    Paso i: agrega A si existe A->X1...Xm con Xi anulables (y m>=1, todos no terminales)
    """
    levels: List[Set[str]] = []
    N: Set[str] = {A for A, alts in P.items() if tuple() in alts}
    levels.append(set(N))

    changed = True
    while changed:
        changed = False
        for A, alts in P.items():
            if A in N: 
                continue
            for beta in alts:
                if len(beta) == 0:
                    N.add(A); changed = True; break
                # solo es anulable si TODOS los símbolos son no terminales y están en N
                if all((sym.isupper() and sym in N) for sym in beta):
                    N.add(A); changed = True; break
        if changed:
            levels.append(set(N))
    return levels

def eliminate_epsilon(start: str, P: Dict[str, Set[Tuple[str, ...]]], show_steps: bool = True)\
        -> Tuple[str, Dict[str, Set[Tuple[str, ...]]]]:
    """
    Algoritmo clásico de eliminación de ε-producciones:
    - Calcula anulables.
    - Para cada A->β, genera todas las variantes eliminando opcionalmente
      posiciones cuya variable sea anulable (2^m variantes).
    - Elimina A->ε en todas, y si el inicio original S es anulable, crea S0:
        S0 -> S | ε  (nuevo símbolo de inicio)
    """
    # 1) Anulables
    levels = compute_nullable(P)
    nullable = set() if not levels else set(levels[-1])

    if show_steps:
        rprint("[bold cyan]Cálculo de símbolos anulables (niveles):[/bold cyan]")
        for i, Ni in enumerate(levels):
            rprint(f"  Nivel {i}: " + ("∅" if not Ni else "{" + ", ".join(sorted(Ni)) + "}"))

    # 2) Expansión por combinatoria de posiciones anulables
    newP: Dict[str, Set[Tuple[str, ...]]] = {A: set() for A in P.keys()}
    for A, alts in P.items():
        for beta in alts:
            if len(beta) == 0:
                # A -> ε (se eliminará después)
                if show_steps:
                    rprint(f"[yellow]{A} -> ε[/yellow]  (marcada para eliminación)")
                continue

            # Encuentra índices anulables (no terminales en 'nullable')
            idx_nullable = [i for i, sym in enumerate(beta) if (sym.isupper() and sym in nullable)]
            m = len(idx_nullable)

            if show_steps:
                cuerpo = ''.join(beta)
                rprint(f"[white]{A} -> {cuerpo}[/white]  | posiciones anulables: {idx_nullable} (m={m})")
                if m > 0:
                    rprint(f"   Se generarán hasta 2^{m} variantes (incluye conservar todas).")

            # Para cada subconjunto de posiciones anulables, eliminarlas
            seen: Set[Tuple[str, ...]] = set()
            for subset in powerset(idx_nullable):
                subset = set(subset)
                gamma = tuple(sym for i, sym in enumerate(beta) if i not in subset)
                if gamma == tuple():   # resultado ε -> solo se mantiene luego si A es el nuevo inicio
                    if show_steps:
                        rprint(f"   Variante: ε  (se descarta aquí; solo se permitiría en el nuevo inicio)")
                    continue
                if gamma not in seen:
                    seen.add(gamma)
                    newP[A].add(gamma)
                    if show_steps:
                        rprint(f"   Variante: {''.join(gamma)}")

    # 3) Si el inicio original es anulable, crear S0
    new_start = start
    if start in nullable:
        new_start = "S0"
        while new_start in newP:  # evitar colisiones
            new_start += "0"
        newP[new_start] = { (start,), tuple() }  # S0 -> S | ε
        if show_steps:
            rprint(f"[bold green]El inicio {start} es anulable. Se crea {new_start} -> {start} | ε[/bold green]")

    # 4) Limpia producciones vacías que hayan quedado (no deben existir)
    for A in list(newP.keys()):
        newP[A] = { beta for beta in newP[A] if len(beta) > 0 }
        if len(newP[A]) == 0:
            # Mantener no terminal sin producciones no tiene sentido; lo dejamos con set vacío
            pass

    return new_start, newP

def run_grammar_mode(grammar_file: str, show_steps: bool):
    start, P = parse_grammar_file(grammar_file)
    rprint(f"[bold]Gramática cargada desde[/bold] {grammar_file}  (símbolo inicial: [cyan]{start}[/cyan])")
    rprint("\n[bold]Producciones originales:[/bold]")
    rprint(pprint_grammar(start, P))

    new_start, newP = eliminate_epsilon(start, P, show_steps=show_steps)

    rprint("\n[bold green]Gramática SIN ε-producciones:[/bold green]")
    rprint(pprint_grammar(new_start, newP))

    rprint("\n[dim]Nota:[/dim] Si el inicio original era anulable, solo queda ε en la producción del nuevo inicio "
           "(p. ej., S0 -> S | ε). Las demás ε-producciones fueron eliminadas.")

# =====================================================================================
# ===============================  CLI  ===============================================
# =====================================================================================

def main():
    ap = argparse.ArgumentParser(description="Proyecto 1 (extendido): regex→AFN/AFD y simplificación de CFGs")
    # Grupo de modos mutuamente excluyentes
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("-r", "--regex", type=str, help="Expresión regular r (infix)")
    group.add_argument("-f", "--file", type=str, help="Archivo con expresiones regulares (una por línea)")
    group.add_argument("-g", "--grammar-file", type=str, help="Archivo de gramática (una producción por línea)")

    ap.add_argument("-w", "--word", type=str, help="Cadena w a evaluar (solo para modo regex)")
    ap.add_argument("-o", "--outdir", type=str, default="out", help="Directorio de salida para imágenes (modo regex)")
    ap.add_argument("--epsilon", type=str, default="ε", help="Símbolo para epsilon en modo regex (default: ε)")
    ap.add_argument("--steps", action="store_true", help="Mostrar pasos (Shunting Yard o simplificación de CFG)")
    args = ap.parse_args()

    # ==== Modo GRAMÁTICA ====
    if args.grammar_file:
        run_grammar_mode(args.grammar_file, show_steps=args.steps)
        return

    # ==== Modo REGEX ====
    if not args.word:
        ap.error("En modo regex debe proporcionar --word.")

    out_base = args.outdir; os.makedirs(out_base, exist_ok=True)

    if args.regex:
        out_dir = f"{out_base}/single"; os.makedirs(out_dir, exist_ok=True)
        process_regex(args.regex.strip(), args.word, out_dir, epsilon=args.epsilon, show_steps=args.steps)

    if args.file:
        with open(args.file, "r", encoding="utf-8") as f:
            for i, line in enumerate(f, 1):
                rx = (line or "").strip()
                if not rx: continue
                subdir = f"{out_base}/linea_{i}"; os.makedirs(subdir, exist_ok=True)
                rprint("\n" + "═" * 80)
                rprint(f"[yellow]Línea {i}:[/yellow] {rx}")
                process_regex(rx, args.word, subdir, epsilon=args.epsilon, show_steps=args.steps)

if __name__ == "__main__":
    main()
