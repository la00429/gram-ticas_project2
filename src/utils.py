"""
Utilidades generales para el proyecto.
"""

from typing import List
from src.grammar import Grammar


def tokenize(input_str: str, grammar: Grammar) -> List[str]:
    """
    Tokeniza una cadena de entrada según los terminales de la gramática.
    Implementación generalizada que funciona con cualquier conjunto de terminales.
    
    Estrategia:
    1. Si todos los terminales son de un carácter: separar carácter por carácter
    2. Si hay terminales multi-carácter: usar longest match (greedy matching)
    3. Maneja casos donde terminales pueden ser substrings de otros
    
    Args:
        input_str: Cadena de entrada
        grammar: Gramática con los terminales
    
    Returns:
        Lista de tokens si todos los caracteres pueden ser tokenizados, None si hay caracteres inválidos
    """
    if not input_str:
        return []
    
    if not grammar.T:
        # Si no hay terminales definidos, retornar lista vacía
        return []
    
    # Estrategia 1: si todos los terminales son de un solo carácter
    single_char_terminals = all(len(t) == 1 for t in grammar.T)
    
    if single_char_terminals:
        # Separar por caracteres y filtrar solo terminales válidos
        tokens = []
        for char in input_str:
            if char in grammar.T:
                tokens.append(char)
        return tokens
    
    # Estrategia 2: matching de tokens más largos primero (longest match)
    # Esto es necesario cuando hay terminales multi-carácter
    tokens = []
    i = 0
    max_terminal_length = max(len(t) for t in grammar.T) if grammar.T else 1
    
    while i < len(input_str):
        matched = False
        # Intentar hacer match con el token más largo posible (longest match)
        # Esto maneja casos como "id" vs "i" y "d"
        for length in range(min(len(input_str) - i, max_terminal_length), 0, -1):
            candidate = input_str[i:i+length]
            if candidate in grammar.T:
                tokens.append(candidate)
                i += length
                matched = True
                break
        
        if not matched:
            # Si no hay match, el carácter no es un terminal válido
            # Esto es un error: la cadena contiene símbolos que no están en la gramática
            # Retornar None para indicar error de tokenización
            return None
    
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

