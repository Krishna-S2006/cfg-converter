from typing import List, Dict, Tuple
from transformation_steps import build_gnf_steps

Grammar = Dict[str, set[tuple[str, ...]]]


def convert_to_gnf(grammar: Grammar, start_symbol: str) -> List[Dict[str, object]]:
    return build_gnf_steps(grammar, start_symbol)
