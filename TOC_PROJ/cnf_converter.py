from typing import List, Dict, Tuple
from transformation_steps import build_cnf_steps

Grammar = Dict[str, set[tuple[str, ...]]]


def convert_to_cnf(grammar: Grammar, start_symbol: str) -> List[Dict[str, object]]:
    return build_cnf_steps(grammar, start_symbol)
