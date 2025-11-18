"""
Generador de cadenas usando BFS (Breadth-First Search).
Genera las primeras N cadenas válidas de la gramática, ordenadas por longitud.
"""

from typing import List, Set, Deque
from collections import deque
from src.grammar import Grammar


def generate_strings(grammar: Grammar, count: int = 10, max_len: int = 20, max_expansions: int = 10000) -> List[str]:
    """
    Genera las primeras 'count' cadenas válidas de la gramática usando BFS.
    
    Args:
        grammar: Gramática a usar
        count: Número de cadenas a generar
        max_len: Longitud máxima de terminales permitida
        max_expansions: Número máximo de expansiones para evitar loops infinitos
    
    Returns:
        Lista de cadenas (strings) generadas, ordenadas por longitud y alfabéticamente
    """
    results: List[str] = []
    queue: Deque[List[str]] = deque()
    seen: Set[tuple] = set()
    expansions = 0
    
    # Inicializar con el símbolo inicial
    initial = [grammar.S]
    queue.append(initial)
    seen.add(tuple(initial))
    
    while queue and len(results) < count and expansions < max_expansions:
        seq = queue.popleft()
        expansions += 1
        
        # Contar terminales en la secuencia actual
        terminal_count = sum(1 for s in seq if s in grammar.T)
        
        # Si la secuencia solo tiene terminales, es una cadena válida
        if all(symbol in grammar.T for symbol in seq):
            # Convertir a string
            result_str = ''.join(seq)
            if result_str not in results:  # Evitar duplicados
                results.append(result_str)
            continue
        
        # Si ya excedimos la longitud máxima, saltar
        if terminal_count > max_len:
            continue
        
        # Encontrar el primer no terminal (leftmost derivation)
        first_nt_index = -1
        for i, symbol in enumerate(seq):
            if symbol in grammar.N:
                first_nt_index = i
                break
        
        if first_nt_index == -1:
            continue  # No hay no terminales (no debería pasar)
        
        # Expandir el primer no terminal con todas sus producciones
        nt = seq[first_nt_index]
        for prod in grammar.P:
            if prod.left == nt:
                # Crear nueva secuencia reemplazando el no terminal
                if not prod.right or prod.right == ['ε']:
                    # Producción ε: eliminar el no terminal
                    new_seq = seq[:first_nt_index] + seq[first_nt_index + 1:]
                else:
                    # Reemplazar el no terminal con el lado derecho de la producción
                    new_seq = seq[:first_nt_index] + prod.right + seq[first_nt_index + 1:]
                
                # Crear clave canónica para evitar duplicados
                key = tuple(new_seq)
                
                # Verificar que no hayamos visto esta secuencia antes
                if key not in seen:
                    # Verificar límite de longitud
                    new_terminal_count = sum(1 for s in new_seq if s in grammar.T)
                    if new_terminal_count <= max_len:
                        seen.add(key)
                        queue.append(new_seq)
    
    # Ordenar resultados: primero por longitud, luego alfabéticamente
    results.sort(key=lambda x: (len(x), x))
    
    return results


def count_terminals(seq: List[str], grammar: Grammar) -> int:
    """Cuenta el número de terminales en una secuencia"""
    return sum(1 for s in seq if s in grammar.T)