"""
Tests para el módulo grammar.py
"""

import pytest
import json
import tempfile
import os
from src.grammar import Grammar, Production


def test_grammar_creation():
    """Test creación básica de gramática"""
    grammar = Grammar(
        N={"S", "A"},
        T={"a", "b"},
        P=[
            Production(left="S", right=["a", "A"]),
            Production(left="A", right=["b"])
        ],
        S="S",
        type=2
    )
    
    assert grammar.S == "S"
    assert grammar.type == 2
    assert len(grammar.P) == 2


def test_grammar_validation():
    """Test validaciones de gramática"""
    # Test: S debe estar en N
    with pytest.raises(ValueError):
        Grammar(
            N={"A"},
            T={"a"},
            P=[Production(left="A", right=["a"])],
            S="S",  # S no está en N
            type=2
        )
    
    # Test: N y T deben ser disjuntos
    with pytest.raises(ValueError):
        Grammar(
            N={"S", "a"},  # "a" está en ambos
            T={"a", "b"},
            P=[Production(left="S", right=["a"])],
            S="S",
            type=2
        )


def test_grammar_save_load():
    """Test guardar y cargar gramática desde JSON"""
    grammar = Grammar(
        N={"S", "E"},
        T={"+", "id"},
        P=[
            Production(left="S", right=["E"]),
            Production(left="E", right=["E", "+", "E"]),
            Production(left="E", right=["id"])
        ],
        S="S",
        type=2
    )
    
    # Guardar en archivo temporal
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        temp_path = f.name
    
    try:
        grammar.save_to_json(temp_path)
        
        # Cargar desde archivo
        loaded_grammar = Grammar.load_from_json(temp_path)
        
        # Verificar que son iguales
        assert loaded_grammar.S == grammar.S
        assert loaded_grammar.type == grammar.type
        assert loaded_grammar.N == grammar.N
        assert loaded_grammar.T == grammar.T
        assert len(loaded_grammar.P) == len(grammar.P)
    finally:
        os.unlink(temp_path)


def test_epsilon_production():
    """Test manejo de producciones ε"""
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
    
    assert len(grammar.P) == 2
    # Verificar que la producción ε se guarda correctamente
    epsilon_prods = [p for p in grammar.P if p.right == ["ε"]]
    assert len(epsilon_prods) == 1


def test_grammar_type3_validation():
    """Test validación de gramática regular"""
    # Gramática regular válida (derecha)
    grammar = Grammar(
        N={"S", "A"},
        T={"a", "b"},
        P=[
            Production(left="S", right=["a", "S"]),
            Production(left="S", right=["a", "A"]),
            Production(left="A", right=["b"])
        ],
        S="S",
        type=3
    )
    # No debe lanzar error
    
    # Gramática no regular (más de un no terminal)
    with pytest.raises(ValueError):
        Grammar(
            N={"S", "A", "B"},
            T={"a", "b"},
            P=[
                Production(left="S", right=["A", "B"])  # No es regular
            ],
            S="S",
            type=3
        )

