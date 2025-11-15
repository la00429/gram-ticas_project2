"""
Script de ejemplo para demostrar el uso del analizador sintáctico.
"""

from src.grammar import Grammar, Production
from src.parser_type2 import EarleyParser
from src.parser_type3 import parse_type3
from src.generator import generate_strings
from src.treeviz import print_tree, tree_to_dot
from src.utils import tokenize


def ejemplo_tipo3():
    """Ejemplo con gramática regular (Tipo 3)"""
    print("=" * 60)
    print("EJEMPLO: Gramática Regular (Tipo 3) - L = a*b+")
    print("=" * 60)
    
    grammar = Grammar(
        N={"S", "A"},
        T={"a", "b"},
        P=[
            Production(left="S", right=["a", "S"]),
            Production(left="S", right=["a", "A"]),
            Production(left="A", right=["b", "A"]),
            Production(left="A", right=["b"])
        ],
        S="S",
        type=3
    )
    
    # Probar cadenas
    test_strings = ["ab", "aab", "abbb", "aabbb", "ba", "a"]
    print("\nProbando cadenas:")
    for s in test_strings:
        accepted, _ = parse_type3(grammar, s)
        status = "✓ ACEPTADA" if accepted else "✗ RECHAZADA"
        print(f"  '{s}': {status}")


def ejemplo_tipo2():
    """Ejemplo con gramática libre de contexto (Tipo 2)"""
    print("\n" + "=" * 60)
    print("EJEMPLO: Gramática Libre de Contexto (Tipo 2) - Expresiones")
    print("=" * 60)
    
    grammar = Grammar(
        N={"S", "E", "T", "F"},
        T={"+", "*", "(", ")", "id"},
        P=[
            Production(left="S", right=["E"]),
            Production(left="E", right=["E", "+", "T"]),
            Production(left="E", right=["T"]),
            Production(left="T", right=["T", "*", "F"]),
            Production(left="T", right=["F"]),
            Production(left="F", right=["(", "E", ")"]),
            Production(left="F", right=["id"])
        ],
        S="S",
        type=2
    )
    
    parser = EarleyParser(grammar)
    
    # Probar cadenas
    test_strings = ["id", "id+id", "id*id", "id+id*id", "(id)", "(id+id)"]
    print("\nProbando cadenas:")
    for s in test_strings:
        tokens = tokenize(s, grammar)
        accepted, tree = parser.parse(tokens)
        status = "✓ ACEPTADA" if accepted else "✗ RECHAZADA"
        print(f"  '{s}': {status}")
        if accepted and tree:
            print(f"    Árbol: {tree}")
    
    # Generar cadenas
    print("\nGenerando primeras 5 cadenas:")
    strings = generate_strings(grammar, count=5, max_len=15)
    for i, s in enumerate(strings, 1):
        print(f"  {i}. {s}")


def ejemplo_palindromos():
    """Ejemplo con gramática de palíndromos"""
    print("\n" + "=" * 60)
    print("EJEMPLO: Palíndromos (Tipo 2)")
    print("=" * 60)
    
    grammar = Grammar(
        N={"S"},
        T={"a", "b"},
        P=[
            Production(left="S", right=["a", "S", "a"]),
            Production(left="S", right=["b", "S", "b"]),
            Production(left="S", right=["a"]),
            Production(left="S", right=["b"]),
            Production(left="S", right=["ε"])
        ],
        S="S",
        type=2
    )
    
    parser = EarleyParser(grammar)
    
    # Probar palíndromos
    test_strings = ["", "a", "aa", "aba", "abba", "ab", "aab"]
    print("\nProbando palíndromos:")
    for s in test_strings:
        tokens = list(s) if s else []
        accepted, tree = parser.parse(tokens)
        status = "✓ PALÍNDROMO" if accepted else "✗ NO PALÍNDROMO"
        print(f"  '{s}': {status}")
    
    # Mostrar árbol para "aba"
    print("\nÁrbol de derivación para 'aba':")
    tokens = list("aba")
    accepted, tree = parser.parse(tokens)
    if accepted and tree:
        print_tree(tree)


if __name__ == "__main__":
    ejemplo_tipo3()
    ejemplo_tipo2()
    ejemplo_palindromos()
    
    print("\n" + "=" * 60)
    print("Ejemplos completados!")
    print("=" * 60)

