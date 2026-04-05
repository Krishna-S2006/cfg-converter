from typing import Dict, List, Set, Tuple
import streamlit as st
import streamlit.components.v1 as components

Grammar = Dict[str, Set[Tuple[str, ...]]]


def format_symbol(symbol: str) -> str:
    return symbol if symbol != "ε" else "ε"


def format_production(production: Tuple[str, ...]) -> str:
    if not production:
        return "ε"
    return " ".join(format_symbol(token) for token in production)


def format_rule(lhs: str, rhs_set: Set[Tuple[str, ...]]) -> str:
    rhs_strings = [format_production(prod) for prod in sorted(rhs_set, key=format_production)]
    return f"**{lhs}** → {' | '.join(rhs_strings)}"


def format_grammar(grammar: Grammar) -> str:
    lines = [format_rule(lhs, rhs) for lhs, rhs in sorted(grammar.items())]
    return "\n".join(lines)


def grammar_to_markdown(grammar: Grammar) -> str:
    lines = [format_rule(lhs, rhs) for lhs, rhs in sorted(grammar.items())]
    return "\n\n".join(lines)


def download_grammar_text(grammar: Grammar) -> str:
    return format_grammar(grammar)


def diff_productions(current: Grammar, previous: Grammar) -> List[Tuple[str, Tuple[str, ...], str]]:
    previous_set = {(lhs, prod) for lhs, rhs in previous.items() for prod in rhs}
    current_set = {(lhs, prod) for lhs, rhs in current.items() for prod in rhs}
    added = current_set - previous_set
    removed = previous_set - current_set
    unchanged = current_set & previous_set
    diff: List[Tuple[str, Tuple[str, ...], str]] = []
    for lhs, prod in sorted(unchanged):
        diff.append((lhs, prod, "unchanged"))
    for lhs, prod in sorted(added):
        diff.append((lhs, prod, "added"))
    for lhs, prod in sorted(removed):
        diff.append((lhs, prod, "removed"))
    return diff


def render_copy_button(text: str, label: str = "Copy grammar") -> None:
    escaped = text.replace("\\", "\\\\").replace("`", "\\`").replace("\n", "\\n").replace("\"", "\\\"")
    html = f"""
    <div style='display:flex; justify-content:flex-start; margin-bottom: 12px;'>
        <button onclick="navigator.clipboard.writeText(`{escaped}`)" 
            style='padding: 0.65rem 1rem; border:none; border-radius:8px; background:#2f72ff; color:#ffffff; font-weight:600; cursor:pointer;'>
            {label}
        </button>
    </div>
    """
    components.html(html, height=50)
