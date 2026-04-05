import re
from typing import Dict, List, Optional, Set, Tuple
from utils import format_production

Grammar = Dict[str, Set[Tuple[str, ...]]]

RULE_PATTERN = re.compile(r"^\s*([A-Za-z][A-Za-z0-9_]*)\s*->\s*(.+)$")


def is_nonterminal(symbol: str) -> bool:
    return bool(re.fullmatch(r"[A-Z][A-Za-z0-9_]*", symbol))


def parse_production(text: str) -> Optional[Tuple[str, ...]]:
    cleaned = text.strip()
    if not cleaned:
        return None
    if cleaned in {"ε", "EPS", "epsilon"}:
        return ("ε",)
    if " " in cleaned:
        tokens = [token for token in cleaned.split() if token]
        return tuple(tokens)
    if cleaned.isupper():
        return tuple(cleaned)

    tokens: List[str] = []
    index = 0
    while index < len(cleaned):
        char = cleaned[index]
        if char.isspace():
            index += 1
            continue
        if char == "ε":
            tokens.append("ε")
            index += 1
            continue
        if char.isupper():
            tokens.append(char)
            index += 1
            continue
        if char.islower() or char.isdigit() or char in "_+-*/()[]{}":
            start = index
            while index < len(cleaned) and (
                cleaned[index].islower()
                or cleaned[index].isdigit()
                or cleaned[index] in "_+-*/()[]{}"
            ):
                index += 1
            tokens.append(cleaned[start:index])
            continue
        tokens.append(char)
        index += 1
    return tuple(tokens)


def parse_grammar(text: str) -> Tuple[Optional[Grammar], List[str], Optional[str]]:
    lines = [line.split("#")[0].strip() for line in text.splitlines()]
    lines = [line for line in lines if line]
    errors: List[str] = []
    grammar: Grammar = {}
    start_symbol: Optional[str] = None

    if not lines:
        errors.append("Grammar input is empty. Please enter at least one production.")
        return None, errors, None

    for lineno, line in enumerate(lines, start=1):
        match = RULE_PATTERN.match(line)
        if not match:
            errors.append(f"Line {lineno} is not a valid production: '{line}'")
            continue

        lhs = match.group(1).strip()
        if not is_nonterminal(lhs):
            errors.append(f"Line {lineno}: left-hand side '{lhs}' must be a nonterminal starting with a capital letter.")
            continue

        if start_symbol is None:
            start_symbol = lhs

        rhs_text = match.group(2)
        alternatives = [alternative.strip() for alternative in re.split(r"\s*\|\s*", rhs_text) if alternative.strip()]
        if not alternatives:
            errors.append(f"Line {lineno}: no right-hand side found for '{lhs}'.")
            continue

        grammar.setdefault(lhs, set())
        for alt in alternatives:
            production = parse_production(alt)
            if production is None:
                errors.append(f"Line {lineno}: could not parse production '{alt}'.")
                continue
            grammar[lhs].add(production)

    if errors:
        return None, errors, start_symbol

    defined_nonterminals = set(grammar.keys())
    referenced_nonterminals: Set[str] = set()
    for lhs, productions in grammar.items():
        for production in productions:
            for symbol in production:
                if symbol != "ε" and is_nonterminal(symbol):
                    referenced_nonterminals.add(symbol)

    undefined = referenced_nonterminals - defined_nonterminals
    if undefined:
        errors.append(
            "The grammar references undefined nonterminals: " + ", ".join(sorted(undefined))
        )

    return grammar, errors, start_symbol


def pretty_grammar(grammar: Grammar) -> str:
    lines: List[str] = []
    for lhs, productions in sorted(grammar.items()):
        rhs_text = " | ".join(format_production(prod) for prod in sorted(productions, key=format_production))
        lines.append(f"{lhs} -> {rhs_text}")
    return "\n".join(lines)
