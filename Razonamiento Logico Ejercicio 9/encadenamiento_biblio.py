from __future__ import annotations
import itertools
import re
from dataclasses import dataclass
from pathlib import Path
import yaml

ATOM_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\(([^)]*)\)$")

@dataclass(frozen=True)
class Atom:
    pred: str
    args: tuple[str, ...]
    def __str__(self) -> str:
        return f"{self.pred}({', '.join(self.args)})"
@dataclass(frozen=True)
class Rule:
    id: str
    body: tuple[Atom, ...]
    head: Atom

def parse_atom(text: str) -> Atom:
    match = ATOM_RE.match(text.strip())
    if not match:
        raise ValueError(f"Átomo inválido: {text!r}")
    pred = match.group(1)
    raw_args = match.group(2).strip()
    args = tuple(a.strip() for a in raw_args.split(",")) if raw_args else ()
    return Atom(pred=pred, args=args)

def is_variable(term: str) -> bool:
    return bool(term) and term[0].islower()

def resolve_term(term: str, theta: dict[str, str]) -> str:
    while is_variable(term) and term in theta:
        term = theta[term]
    return term

def subst(theta: dict[str, str], atom: Atom) -> Atom:
    return Atom(
        pred=atom.pred,
        args=tuple(resolve_term(arg, theta) for arg in atom.args),
    )

def unify_var(var: str, val: str, theta: dict[str, str]) -> dict[str, str] | None:
    if var in theta:
        return unify(theta[var], val, theta)
    if is_variable(val) and val in theta:
        return unify(var, theta[val], theta)
    new_theta = dict(theta)
    new_theta[var] = val
    return new_theta

def unify(x: Atom | str, y: Atom | str, theta: dict[str, str] | None) -> dict[str, str] | None:
    if theta is None:
        return None
    if x == y:
        return theta
    if isinstance(x, str) and is_variable(x):
        return unify_var(x, y, theta)  # type: ignore[arg-type]
    if isinstance(y, str) and is_variable(y):
        return unify_var(y, x, theta)  # type: ignore[arg-type]
    if isinstance(x, Atom) and isinstance(y, Atom):
        if x.pred != y.pred or len(x.args) != len(y.args):
            return None
        current_theta: dict[str, str] | None = theta
        for arg_x, arg_y in zip(x.args, y.args):
            current_theta = unify(arg_x, arg_y, current_theta)
        return current_theta
    return None

def load_kb(path: str | Path) -> tuple[list[Atom], list[Rule], list[Atom]]:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    facts = [parse_atom(f) for f in data.get("facts", [])]
    rules = [
        Rule(
            id=r["id"],
            body=tuple(parse_atom(p) for p in r["if"]),
            head=parse_atom(r["then"]),
        )
        for r in data.get("rules", [])
    ]
    queries = [parse_atom(q) for q in data.get("queries", [])]
    return facts, rules, queries

#hacia adelante
def _match_premises(
    premises: tuple[Atom, ...],
    theta: dict[str, str],
    snapshot: list[Atom],
):
    if not premises:
        yield theta
        return
    first = subst(theta, premises[0])
    for fact in snapshot:
        theta1 = unify(first, fact, theta)
        if theta1 is not None:
            yield from _match_premises(premises[1:], theta1, snapshot)

def forward_chaining(
    facts: list[Atom],
    rules: list[Rule],
    query: Atom,
) -> tuple[bool, dict[str, str] | None, list[Atom], list[str]]:
    known_list: list[Atom] = list(facts)
    known_set: set[Atom] = set(facts)
    derived_atoms: list[Atom] = []
    trace: list[str] = []

    round_num = 1
    while True:
        snapshot = list(known_list)
        new_in_round: list[Atom] = []
        round_events: list[str] = []

        for rule in rules:
            for theta in _match_premises(rule.body, {}, snapshot):
                inferred = subst(theta, rule.head)
                if inferred not in known_set and inferred not in new_in_round:
                    new_in_round.append(inferred)
                    round_events.append(f"  - {rule.id} deriva: {inferred} (θ={theta})")

        if not new_in_round:
            trace.append(f"Ronda {round_num}: sin átomos nuevos (punto fijo alcanzado).")
            break

        trace.append(f"Ronda {round_num}:")
        trace.extend(round_events)
        known_list.extend(new_in_round)
        known_set.update(new_in_round)
        derived_atoms.extend(new_in_round)
        round_num += 1

    # consulta contra los hechos en el orden en que quedaron
    for fact in known_list:
        theta_q = unify(query, fact, {})
        if theta_q is not None:
            return True, theta_q, derived_atoms, trace

    return False, None, derived_atoms, trace

#hacia atras
def backward_chaining(
    facts: list[Atom],
    rules: list[Rule],
    query: Atom,
) -> tuple[bool, dict[str, str] | None, list[str]]:
    trace: list[str] = []
    counter = itertools.count(1)

    def standardize_rule(rule: Rule) -> Rule:
        idx = next(counter)
        var_map: dict[str, str] = {}
        for atom in (*rule.body, rule.head):
            for arg in atom.args:
                if is_variable(arg) and arg not in var_map:
                    var_map[arg] = f"{arg}_{idx}"
        return Rule(
            id=rule.id,
            body=tuple(subst(var_map, p) for p in rule.body),
            head=subst(var_map, rule.head),
        )

    def bc_or(goal: Atom, theta: dict[str, str], visited: frozenset[Atom], depth: int):
        g = subst(theta, goal)
        indent = "  " * depth
        trace.append(f"{indent}Meta: {g}")

        if g in visited:
            trace.append(f"{indent}  [CORTADO] Ciclo detectado para {g}")
            return
        # hechos primero en el orden de la base
        for fact in facts:
            theta1 = unify(fact, g, theta)
            if theta1 is not None:
                trace.append(f"{indent}  [HECHO] {g} coincide con {fact}")
                yield theta1
                return  # Acepta la primera prueba exitosa

        #reglas despues en el orden de la tabla
        matched_rule = False
        for rule in rules:
            std_rule = standardize_rule(rule)
            theta1 = unify(std_rule.head, g, theta)
            if theta1 is not None:
                matched_rule = True
                premises_txt = " y ".join(str(subst(theta1, p)) for p in std_rule.body)
                trace.append(f"{indent}  [REGLA] {std_rule.id}: si {premises_txt} -> {g}")
                for theta2 in bc_and(std_rule.body, theta1, visited | {g}, depth + 1):
                    trace.append(f"{indent}  [ÉXITO] {g} probada con {std_rule.id}")
                    yield theta2
                    return  # Acepta la primera prueba exitosa
                trace.append(f"{indent}  [FALLO] {std_rule.id} no probó {g}")

        if not matched_rule:
            trace.append(f"{indent}  [FALLO] {g} no es un hecho ni cabeza de regla aplicable")

    def bc_and(
        goals: tuple[Atom, ...],
        theta: dict[str, str],
        visited: frozenset[Atom],
        depth: int,
    ):
        if not goals:
            yield theta
            return
        first, rest = goals[0], goals[1:]
        for theta1 in bc_or(subst(theta, first), theta, visited, depth):
            yield from bc_and(rest, theta1, visited, depth)

    for solution in bc_or(query, {}, frozenset(), 0):
        return True, solution, trace
    return False, None, trace

#pruebas
def run_suite(title: str, facts: list[Atom], rules: list[Rule], queries: list[Atom]) -> None:
    print(title)
    for q in queries:
        print(f"\n>>> CONSULTA: {q}")

        # Forward
        fc_ok, _, fc_derived, fc_trace = forward_chaining(facts, rules, q)
        print(f"[Hacia Adelante] Probada: {'SÍ' if fc_ok else 'NO'}")
        print("Átomos nuevos derivados (en orden):")
        for idx, atom in enumerate(fc_derived, 1):
            print(f"  {idx}. {atom}")
        print("Traza:")
        for line in fc_trace:
            print(line)
        # Backward
        bc_ok, _, bc_trace = backward_chaining(facts, rules, q)
        print(f"\n[Hacia Atrás] Probada: {'SÍ' if bc_ok else 'NO'}")
        print("Traza:")
        for line in bc_trace:
            print(line)
        print("-" * 72)


if __name__ == "__main__":
    base_facts, base_rules, base_queries = load_kb("biblioteca.yaml")
    run_suite("Ej.1 Conocimiento de la Biblioteca", base_facts, base_rules, base_queries)

    extended_facts = [*base_facts, parse_atom("TieneCredencial(Luis)")]
    run_suite(
        "Comprobacion de funcionamiento: AÑADIENDO TieneCredencial(Luis)",
        extended_facts,
        base_rules,
        [parse_atom("AccesoNoche(Luis)")],
    )