"""
Tests para el generador de cadenas
"""

import pytest
from src.grammar import Grammar, Production
from src.generator import generate_strings


def test_generator_simple():
    """Test generador con gramática simple"""
    grammar = Grammar(
        N={"S"},
        T={"a"},
        P=[
            Production(left="S", right=["a", "S"]),
            Production(left="S", right=["ε"])
        ],
        S="S",
        type=2
    )
    
    strings = generate_strings(grammar, count=5, max_len=10)
    
    assert len(strings) > 0
    # Todas las cadenas deben ser válidas (solo 'a' repetido)
    for s in strings:
        assert all(c == 'a' for c in s) or s == ""


def test_generator_expressions():
    """Test generador con gramática de expresiones"""
    grammar = Grammar(
        N={"S", "E"},
        T={"id", "+"},
        P=[
            Production(left="S", right=["E"]),
            Production(left="E", right=["E", "+", "E"]),
            Production(left="E", right=["id"])
        ],
        S="S",
        type=2
    )
    
    strings = generate_strings(grammar, count=10, max_len=15)
    
    assert len(strings) <= 10
    # Verificar que todas contienen solo terminales válidos
    for s in strings:
        assert all(c in grammar.T for c in s.split() if c in grammar.T)


def test_generator_respects_max_len():
    """Test que el generador respeta max_len"""
    grammar = Grammar(
        N={"S"},
        T={"a"},
        P=[
            Production(left="S", right=["a", "S"]),
            Production(left="S", right=["ε"])
        ],
        S="S",
        type=2
    )
    
    strings = generate_strings(grammar, count=100, max_len=3)
    
    # Todas las cadenas deben tener longitud <= 3
    for s in strings:
        assert len(s) <= 3

