from copy import deepcopy
from typing import Dict, List, Set, Tuple
from utils import diff_productions, format_production

Grammar = Dict[str, Set[Tuple[str, ...]]]


def is_nonterminal(symbol: str) -> bool:
    return symbol != "ε" and symbol[0].isupper()


def deep_copy_grammar(grammar: Grammar) -> Grammar:
    return {lhs: set(productions) for lhs, productions in grammar.items()}


def unique_nonterminal(base: str, existing: Set[str]) -> str:
    candidate = base
    suffix = 1
    while candidate in existing:
        candidate = f"{base}_{suffix}"
        suffix += 1
    return candidate


def extract_symbols(grammar: Grammar) -> Tuple[Set[str], Set[str]]:
    nonterminals = set(grammar.keys())
    terminals: Set[str] = set()
    for productions in grammar.values():
        for production in productions:
            for symbol in production:
                if symbol == "ε":
                    continue
                if is_nonterminal(symbol):
                    nonterminals.add(symbol)
                else:
                    terminals.add(symbol)
    return nonterminals, terminals


def remove_epsilon_productions(grammar: Grammar, start_symbol: str) -> Tuple[Grammar, str]:
    grammar = deep_copy_grammar(grammar)
    nullable: Set[str] = set()
    changed = True
    while changed:
        changed = False
        for lhs, productions in grammar.items():
            if lhs in nullable:
                continue
            for production in productions:
                if production == ("ε",):
                    nullable.add(lhs)
                    changed = True
                    break
                if all(symbol in nullable for symbol in production if symbol != "ε"):
                    nullable.add(lhs)
                    changed = True
                    break

    result: Grammar = {}
    for lhs, productions in grammar.items():
        expanded: Set[Tuple[str, ...]] = set()
        for production in productions:
            if production == ("ε",):
                continue
            nullable_positions = [index for index, symbol in enumerate(production) if symbol in nullable]
            combinations = 1 << len(nullable_positions)
            for mask in range(combinations):
                new_prod = [symbol for symbol in production]
                for pos_index, symbol_index in enumerate(nullable_positions):
                    if mask & (1 << pos_index):
                        new_prod[symbol_index] = None
                final_prod = tuple(sym for sym in new_prod if sym is not None)
                if final_prod:
                    expanded.add(final_prod)
                else:
                    expanded.add(("ε",))
        result[lhs] = expanded

    if start_symbol in nullable:
        new_start = unique_nonterminal(f"{start_symbol}_S0", set(result.keys()))
        result[new_start] = {(start_symbol,), ("ε",)}
        start_symbol = new_start

    for lhs in list(result.keys()):
        if lhs == start_symbol:
            continue
        result[lhs] = {production for production in result[lhs] if production != ("ε",)}

    return result, start_symbol


def remove_unit_productions(grammar: Grammar) -> Grammar:
    grammar = deep_copy_grammar(grammar)
    nonterminals = set(grammar.keys())
    unit_pairs: Set[Tuple[str, str]] = set((lhs, lhs) for lhs in nonterminals)
    changed = True
    while changed:
        changed = False
        for lhs in nonterminals:
            for production in grammar.get(lhs, set()):
                if len(production) == 1 and is_nonterminal(production[0]):
                    symbol = production[0]
                    if (lhs, symbol) not in unit_pairs:
                        unit_pairs.add((lhs, symbol))
                        changed = True
    result: Grammar = {lhs: set() for lhs in nonterminals}
    for lhs, rhs in unit_pairs:
        for production in grammar.get(rhs, set()):
            if len(production) == 1 and is_nonterminal(production[0]):
                continue
            result[lhs].add(production)
    return result


def remove_useless_symbols(grammar: Grammar, start_symbol: str) -> Grammar:
    grammar = deep_copy_grammar(grammar)
    nonterminals, terminals = extract_symbols(grammar)
    generating: Set[str] = set()
    changed = True
    while changed:
        changed = False
        for lhs, productions in grammar.items():
            if lhs in generating:
                continue
            for production in productions:
                if production == ("ε",):
                    generating.add(lhs)
                    changed = True
                    break
                if all(symbol == "ε" or symbol in terminals or symbol in generating for symbol in production):
                    generating.add(lhs)
                    changed = True
                    break

    reachable: Set[str] = {start_symbol}
    changed = True
    while changed:
        changed = False
        for lhs in list(reachable):
            for production in grammar.get(lhs, set()):
                for symbol in production:
                    if is_nonterminal(symbol) and symbol not in reachable:
                        reachable.add(symbol)
                        changed = True

    useful = reachable & generating
    cleaned: Grammar = {}
    for lhs in useful:
        cleaned[lhs] = {
            production for production in grammar[lhs]
            if all(symbol == "ε" or not is_nonterminal(symbol) or symbol in useful for symbol in production)
        }
    return cleaned


def convert_long_productions(grammar: Grammar) -> Grammar:
    result: Grammar = {}
    existing = set(grammar.keys())
    for lhs, productions in grammar.items():
        for production in productions:
            if len(production) <= 2:
                result.setdefault(lhs, set()).add(production)
                continue
            chain: List[str] = []
            for index in range(len(production) - 2):
                chain.append(unique_nonterminal(f"{lhs}_X{index + 1}", existing))
                existing.add(chain[-1])
            for index, symbol in enumerate(production[:-2]):
                left = lhs if index == 0 else chain[index - 1]
                right = (symbol, chain[index])
                result.setdefault(left, set()).add(right)
            result.setdefault(chain[-1], set()).add(tuple(production[-2:]))
    return result


def replace_terminals_in_mixed_rules(grammar: Grammar) -> Grammar:
    grammar = deep_copy_grammar(grammar)
    terminals_map: Dict[str, str] = {}
    existing = set(grammar.keys())
    for lhs, productions in list(grammar.items()):
        transformed: Set[Tuple[str, ...]] = set()
        for production in productions:
            if len(production) > 1:
                updated: List[str] = []
                for symbol in production:
                    if not is_nonterminal(symbol):
                        replacement = terminals_map.get(symbol)
                        if replacement is None:
                            replacement = unique_nonterminal(f"T_{symbol}", existing)
                            existing.add(replacement)
                            terminals_map[symbol] = replacement
                            grammar[replacement] = {(symbol,)}
                        updated.append(replacement)
                    else:
                        updated.append(symbol)
                transformed.add(tuple(updated))
            else:
                transformed.add(production)
        grammar[lhs] = transformed
    return grammar


def build_cnf_steps(grammar: Grammar, start_symbol: str) -> List[Dict[str, object]]:
    steps: List[Dict[str, object]] = []
    current = deep_copy_grammar(grammar)
    steps.append({
        "title": "Original grammar",
        "description": "User-provided grammar before normalization.",
        "grammar": current,
        "diff": [],
    })

    step1, current_start = remove_epsilon_productions(current, start_symbol)
    steps.append({
        "title": "Remove ε-productions",
        "description": "Eliminate nullable productions while preserving the language.",
        "grammar": step1,
        "diff": diff_productions(step1, current),
    })
    step2 = remove_unit_productions(step1)
    steps.append({
        "title": "Remove unit productions",
        "description": "Replace single nonterminal productions with equivalent alternatives.",
        "grammar": step2,
        "diff": diff_productions(step2, step1),
    })
    step3 = remove_useless_symbols(step2, current_start)
    steps.append({
        "title": "Remove useless symbols",
        "description": "Drop symbols that are unreachable or cannot generate terminal strings.",
        "grammar": step3,
        "diff": diff_productions(step3, step2),
    })
    step4 = replace_terminals_in_mixed_rules(step3)
    steps.append({
        "title": "Replace terminals in mixed rules",
        "description": "Introduce new helper nonterminals for terminals in long productions.",
        "grammar": step4,
        "diff": diff_productions(step4, step3),
    })
    step5 = convert_long_productions(step4)
    step5_clean = remove_useless_symbols(step5, current_start)
    steps.append({
        "title": "Convert long productions",
        "description": "Break long right-hand sides into binary productions for CNF.",
        "grammar": step5_clean,
        "diff": diff_productions(step5_clean, step4),
    })
    return steps


def substitute_nonterminal_productions(grammar: Grammar, target: str, source: str) -> Grammar:
    result = deep_copy_grammar(grammar)
    produced: Set[Tuple[str, ...]] = set()
    for production in result[target]:
        if production and production[0] == source:
            for inner_prod in result[source]:
                produced.add(tuple(inner_prod + production[1:]))
        else:
            produced.add(production)
    result[target] = produced
    return result


def eliminate_left_recursion(grammar: Grammar, order: List[str]) -> Grammar:
    grammar = deep_copy_grammar(grammar)
    existing = set(grammar.keys())
    for index, nonterminal in enumerate(order):
        for earlier in order[:index]:
            grammar = substitute_nonterminal_productions(grammar, nonterminal, earlier)
        direct: List[Tuple[str, ...]] = []
        indirect: List[Tuple[str, ...]] = []
        for production in grammar[nonterminal]:
            if production and production[0] == nonterminal:
                direct.append(production[1:])
            else:
                indirect.append(production)
        if direct:
            new_nonterminal = unique_nonterminal(f"{nonterminal}_R", existing)
            existing.add(new_nonterminal)
            grammar[nonterminal] = set()
            for production in indirect:
                grammar[nonterminal].add(tuple(production + (new_nonterminal,)))
            grammar[new_nonterminal] = set()
            for tail in direct:
                grammar[new_nonterminal].add(tuple(tail + (new_nonterminal,)))
            grammar[new_nonterminal].add(("ε",))
    return grammar


def expand_to_terminal(production: Tuple[str, ...], grammar: Grammar, limit: int = 8) -> Set[Tuple[str, ...]]:
    if not production:
        return set()
    if not is_nonterminal(production[0]):
        return {production}
    results: Set[Tuple[str, ...]] = set()
    if limit <= 0:
        return results
    head = production[0]
    tail = production[1:]
    for production_body in grammar.get(head, set()):
        if production_body == ("ε",):
            results.update(expand_to_terminal(tail, grammar, limit - 1))
        else:
            results.update(expand_to_terminal(tuple(production_body + tail), grammar, limit - 1))
    return results


def build_gnf_steps(grammar: Grammar, start_symbol: str) -> List[Dict[str, object]]:
    steps: List[Dict[str, object]] = []
    current = deep_copy_grammar(grammar)
    steps.append({
        "title": "Original grammar",
        "description": "Starting grammar before GNF conversion.",
        "grammar": current,
        "diff": [],
    })

    cleaned, start_symbol = remove_epsilon_productions(current, start_symbol)
    steps.append({
        "title": "Remove ε-productions",
        "description": "Eliminate nullable productions as a first cleanup step.",
        "grammar": cleaned,
        "diff": diff_productions(cleaned, current),
    })
    unit_removed = remove_unit_productions(cleaned)
    steps.append({
        "title": "Remove unit productions",
        "description": "Replace direct nonterminal chains with equivalent productions.",
        "grammar": unit_removed,
        "diff": diff_productions(unit_removed, cleaned),
    })
    useful = remove_useless_symbols(unit_removed, start_symbol)
    steps.append({
        "title": "Remove useless symbols",
        "description": "Keep only reachable and generating symbols.",
        "grammar": useful,
        "diff": diff_productions(useful, unit_removed),
    })
    order = sorted(useful.keys())
    left_recursion_removed = eliminate_left_recursion(useful, order)
    steps.append({
        "title": "Eliminate left recursion",
        "description": "Restructure productions so GNF is possible.",
        "grammar": left_recursion_removed,
        "diff": diff_productions(left_recursion_removed, useful),
    })

    final: Grammar = {}
    for nonterminal in sorted(left_recursion_removed.keys()):
        final[nonterminal] = set()
        for production in left_recursion_removed[nonterminal]:
            if production and not is_nonterminal(production[0]):
                final[nonterminal].add(production)
            else:
                final[nonterminal].update(expand_to_terminal(production, left_recursion_removed))

    final = remove_useless_symbols(final, start_symbol)
    steps.append({
        "title": "Final GNF grammar",
        "description": "Productions begin with a terminal and are ready for Greibach Normal Form demonstration.",
        "grammar": final,
        "diff": diff_productions(final, left_recursion_removed),
    })
    return steps
