DEFAULT_GRAMMAR = """S -> AB | b
A -> aA | ε
B -> b"""

EXAMPLE_GRAMMARS = {
    "Classic CNF Example": DEFAULT_GRAMMAR,
    "Simple Arithmetic": """E -> E + T | T
T -> T * F | F
F -> ( E ) | id""",
    "Balanced Parentheses": """S -> ( S ) S | ε""",
    "Palindrome with a/b": """S -> aSa | bSb | a | b | ε""",
    "Left Recursive Grammar": """S -> S a | S b | a | b""",
}
