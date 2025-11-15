"""
Utilidades generales para el proyecto.
"""

from typing import List
from src.grammar import Grammar


def tokenize(input_str: str, grammar: Grammar) -> List[str]:
    """
    Tokeniza una cadena de entrada según los terminales de la gramática.
    
    Estrategia simple: si los terminales son caracteres simples, los separa.
    Si son tokens más complejos, intenta hacer matching.
    
    Args:
        input_str: Cadena de entrada
        grammar: Gramática con los terminales
    
    Returns:
        Lista de tokens
    """
    if not input_str:
        return []
    
    # Estrategia 1: si todos los terminales son de un solo carácter
    single_char_terminals = all(len(t) == 1 for t in grammar.T)
    
    if single_char_terminals:
        # Separar por caracteres
        tokens = list(input_str)
        # Filtrar solo los que están en T
        return [t for t in tokens if t in grammar.T]
    
    # Estrategia 2: matching de tokens más largos primero
    tokens = []
    i = 0
    while i < len(input_str):
        matched = False
        # Intentar hacer match con el token más largo posible
        for length in range(min(len(input_str) - i, max(len(t) for t in grammar.T)), 0, -1):
            candidate = input_str[i:i+length]
            if candidate in grammar.T:
                tokens.append(candidate)
                i += length
                matched = True
                break
        
        if not matched:
            # Si no hay match, avanzar un carácter (o podría ser un error)
            # Por ahora, incluimos el carácter de todas formas
            tokens.append(input_str[i])
            i += 1
    
    return tokens


def normalize_grammar(grammar: Grammar) -> Grammar:
    """
    Normaliza una gramática (elimina duplicados, ordena, etc.).
    Útil para comparaciones y depuración.
    """
    # Eliminar producciones duplicadas
    unique_productions = []
    seen_productions = set()
    
    for prod in grammar.P:
        key = (prod.left, tuple(prod.right))
        if key not in seen_productions:
            seen_productions.add(key)
            unique_productions.append(prod)
    
    return Grammar(
        N=grammar.N,
        T=grammar.T,
        P=unique_productions,
        S=grammar.S,
        type=grammar.type
    )

