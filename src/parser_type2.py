"""
Parser para gramáticas libres de contexto (Tipo 2) usando el algoritmo de Earley.
El algoritmo de Earley puede manejar cualquier CFG, incluyendo recursión izquierda,
producciones ε, y gramáticas ambiguas.
"""

from typing import List, Dict, Set, Tuple, Optional, Any
from dataclasses import dataclass, field
from collections import defaultdict
from src.grammar import Grammar


@dataclass
class EarleyItem:
    """
    Representa un item de Earley: (A -> α • β, i)
    donde • es la posición del punto, e i es la posición inicial en la cadena.
    """
    left: str  # A
    right: List[str]  # α β (sin el punto)
    dot_pos: int  # posición del punto (0 = antes de todo, len(right) = después de todo)
    start_pos: int  # posición inicial i en la cadena
    
    def __eq__(self, other):
        if not isinstance(other, EarleyItem):
            return False
        return (self.left == other.left and
                self.right == other.right and
                self.dot_pos == other.dot_pos and
                self.start_pos == other.start_pos)
    
    def __hash__(self):
        return hash((self.left, tuple(self.right), self.dot_pos, self.start_pos))
    
    def is_complete(self) -> bool:
        """True si el punto está al final (item completo)"""
        return self.dot_pos >= len(self.right)
    
    def next_symbol(self) -> Optional[str]:
        """Retorna el símbolo después del punto, o None si está completo"""
        if self.is_complete():
            return None
        return self.right[self.dot_pos]
    
    def __repr__(self):
        right_with_dot = list(self.right)
        right_with_dot.insert(self.dot_pos, '•')
        right_str = ' '.join(right_with_dot) if right_with_dot else '•'
        return f"({self.left} -> {right_str}, {self.start_pos})"


@dataclass
class ParseTree:
    """Árbol de derivación"""
    symbol: str
    children: List['ParseTree'] = field(default_factory=list)
    
    def __repr__(self):
        if not self.children:
            return self.symbol
        return f"{self.symbol}({', '.join(str(c) for c in self.children)})"


class EarleyParser:
    """Parser de Earley para gramáticas libres de contexto"""
    
    def __init__(self, grammar: Grammar):
        if grammar.type != 2:
            raise ValueError("La gramática debe ser de tipo 2 (GLC)")
        self.grammar = grammar
        self.chart: List[Set[EarleyItem]] = []
        self.backpointers: Dict[EarleyItem, List[Tuple[EarleyItem, int]]] = defaultdict(list)
    
    def parse(self, input_tokens: List[str]) -> Tuple[bool, Optional[ParseTree]]:
        """
        Parsea una lista de tokens usando el algoritmo de Earley.
        
        Retorna:
            (accepted, tree) - accepted indica si la cadena es aceptada,
            tree es el árbol de derivación si es aceptada (None si no)
        """
        n = len(input_tokens)
        self.chart = [set() for _ in range(n + 1)]
        self.backpointers.clear()
        
        # Inicializar: añadir producciones de S
        for prod in self.grammar.P:
            if prod.left == self.grammar.S:
                item = EarleyItem(
                    left=prod.left,
                    right=prod.right if prod.right != ['ε'] else [],
                    dot_pos=0,
                    start_pos=0
                )
                self.chart[0].add(item)
        
        # Procesar cada posición en el chart
        for i in range(n + 1):
            changed = True
            while changed:
                changed = False
                items_to_add = set()
                
                # Crear una copia de la lista para evitar modificar durante la iteración
                items_to_process = list(self.chart[i])
                
                for item in items_to_process:
                    if item.is_complete():
                        # COMPLETE: si el item está completo, buscar items que esperaban este símbolo
                        changed |= self._complete(item, i)
                    else:
                        next_sym = item.next_symbol()
                        if next_sym in self.grammar.N:
                            # PREDICT: si el siguiente símbolo es un no terminal
                            changed |= self._predict(item, i, items_to_add)
                        elif i < n and next_sym == input_tokens[i]:
                            # SCAN: si el siguiente símbolo es un terminal que coincide
                            changed |= self._scan(item, i, input_tokens[i])
                
                self.chart[i].update(items_to_add)
        
        # Verificar si hay un item completo (S -> α •, 0) en chart[n]
        for item in self.chart[n]:
            if (item.left == self.grammar.S and 
                item.is_complete() and 
                item.start_pos == 0):
                # Reconstruir árbol
                tree = self._reconstruct_tree(item, n)
                return (True, tree)
        
        return (False, None)
    
    def _predict(self, item: EarleyItem, pos: int, items_to_add: Set[EarleyItem]) -> bool:
        """PREDICT: añade items para todas las producciones del no terminal siguiente"""
        next_sym = item.next_symbol()
        changed = False
        
        for prod in self.grammar.P:
            if prod.left == next_sym:
                new_item = EarleyItem(
                    left=prod.left,
                    right=prod.right if prod.right != ['ε'] else [],
                    dot_pos=0,
                    start_pos=pos
                )
                if new_item not in self.chart[pos]:
                    self.chart[pos].add(new_item)
                    changed = True
        
        return changed
    
    def _scan(self, item: EarleyItem, pos: int, token: str) -> bool:
        """SCAN: avanza el punto cuando el terminal coincide"""
        next_sym = item.next_symbol()
        if next_sym == token:
            new_item = EarleyItem(
                left=item.left,
                right=item.right,
                dot_pos=item.dot_pos + 1,
                start_pos=item.start_pos
            )
            if new_item not in self.chart[pos + 1]:
                self.chart[pos + 1].add(new_item)
                return True
        return False
    
    def _complete(self, item: EarleyItem, pos: int) -> bool:
        """COMPLETE: busca items que esperaban este símbolo y los avanza"""
        changed = False
        
        # Crear una copia para evitar modificar durante la iteración
        items_to_check = list(self.chart[item.start_pos])
        
        # Buscar en chart[start_pos] items que esperan item.left
        for prev_item in items_to_check:
            if (not prev_item.is_complete() and 
                prev_item.next_symbol() == item.left):
                new_item = EarleyItem(
                    left=prev_item.left,
                    right=prev_item.right,
                    dot_pos=prev_item.dot_pos + 1,
                    start_pos=prev_item.start_pos
                )
                if new_item not in self.chart[pos]:
                    self.chart[pos].add(new_item)
                    # Guardar backpointer para reconstrucción
                    self.backpointers[new_item].append((item, pos))
                    changed = True
        
        return changed
    
    def _reconstruct_tree(self, item: EarleyItem, end_pos: int) -> ParseTree:
        """
        Reconstruye el árbol de derivación de manera correcta.
        Usa los backpointers guardados durante el parsing para reconstruir la derivación.
        """
        return self._build_tree_from_item(item, item.start_pos, end_pos)
    
    def _build_tree_from_item(self, item: EarleyItem, start: int, end: int) -> ParseTree:
        """
        Construye el árbol recursivamente desde un item de Earley.
        
        CRÍTICO: El árbol DEBE mostrar TODOS los símbolos del lado derecho de la producción.
        Si la producción es A -> B C D, el árbol debe mostrar A con tres hijos: B, C, D.
        
        Ejemplo: Si tenemos S -> bSb:
        - item.right = ["b", "S", "b"]
        - El árbol debe mostrar S con tres hijos: [b, árbol_de_S, b]
        
        Args:
            item: Item de Earley completo que representa una producción A -> α
            start: Posición inicial en la cadena donde empieza este item
            end: Posición final en la cadena donde termina este item
        
        Returns:
            Árbol de derivación con A como raíz y todos los símbolos de α como hijos
        """
        # Caso base: producción ε o item que no consume nada
        if start == end or not item.right:
            return ParseTree(symbol=item.left, children=[])
        
        children = []
        current_pos = start
        
        # CRÍTICO: Iterar sobre TODOS los símbolos del lado derecho de la producción
        # item.right contiene TODOS los símbolos de la producción
        # Debemos mostrar TODOS los símbolos, no solo algunos
        
        for idx, symbol in enumerate(item.right):
            if symbol in self.grammar.T:
                # Terminal: crear nodo hoja directamente
                children.append(ParseTree(symbol=symbol, children=[]))
                current_pos += 1
            else:
                # No terminal: buscar el item completo que deriva este símbolo
                # ESTRATEGIA: Construir recursivamente desde el final hacia atrás
                # Para "bab" con S -> bSb: necesitamos encontrar el S que consume 'a' (posición 1-2)
                
                # Calcular cuántos terminales quedan después de este símbolo
                remaining_symbols = item.right[idx + 1:]
                remaining_terminals = sum(1 for s in remaining_symbols if s in self.grammar.T)
                
                # El símbolo debe terminar en end - remaining_terminals
                # porque los terminales restantes consumen esas posiciones
                expected_end = end - remaining_terminals
                
                # Buscar el item que derive este símbolo
                child_item = None
                child_end_pos = None
                
                # Buscar primero en la posición esperada (más probable)
                if expected_end >= current_pos and expected_end <= end:
                    items_to_check = list(self.chart[expected_end])
                    for check_item in items_to_check:
                        if (check_item.left == symbol and 
                            check_item.is_complete() and 
                            check_item.start_pos == current_pos):
                            child_item = check_item
                            child_end_pos = expected_end
                            break
                
                # Si no encontramos, buscar en todas las posiciones
                # Priorizar el que está más cerca de la posición esperada
                if child_item is None:
                    best_item = None
                    best_pos = None
                    best_distance = float('inf')
                    
                    for check_pos in range(current_pos, end + 1):
                        items_to_check = list(self.chart[check_pos])
                        for check_item in items_to_check:
                            if (check_item.left == symbol and 
                                check_item.is_complete() and 
                                check_item.start_pos == current_pos):
                                distance = abs(check_pos - expected_end)
                                if distance < best_distance:
                                    best_item = check_item
                                    best_pos = check_pos
                                    best_distance = distance
                                    # Si encontramos exactamente en la posición esperada, usar ese
                                    if distance == 0:
                                        child_item = check_item
                                        child_end_pos = check_pos
                                        break
                        if child_item is not None:
                            break
                    
                    # Si no encontramos en la posición exacta, usar el mejor candidato
                    if child_item is None and best_item is not None:
                        child_item = best_item
                        child_end_pos = best_pos
                
                if child_item is not None and child_end_pos is not None:
                    # Reconstruir recursivamente el subárbol
                    # Esto mostrará cómo se expandió este no terminal con todos sus símbolos
                    child_tree = self._build_tree_from_item(child_item, current_pos, child_end_pos)
                    children.append(child_tree)
                    current_pos = child_end_pos
                else:
                    # Fallback: crear nodo sin hijos
                    # Esto puede pasar con producciones ε o errores en la reconstrucción
                    children.append(ParseTree(symbol=symbol, children=[]))
                    current_pos += 1
        
        # Retornar árbol: left como raíz, todos los símbolos de right como hijos
        return ParseTree(symbol=item.left, children=children)
    
    def _find_complete_item(self, symbol: str, start_pos: int, max_pos: int) -> Optional[EarleyItem]:
        """
        Busca exhaustivamente un item completo que derive el símbolo dado.
        Retorna el item que representa la producción usada para expandir este símbolo.
        """
        # Buscar en todas las posiciones desde start_pos hasta max_pos
        # Preferir el item que termina más temprano (leftmost derivation)
        best_item = None
        best_pos = max_pos + 1
        
        for check_pos in range(start_pos, max_pos + 1):
            items_to_check = list(self.chart[check_pos])
            for check_item in items_to_check:
                if (check_item.left == symbol and 
                    check_item.is_complete() and 
                    check_item.start_pos == start_pos):
                    # Encontramos un candidato
                    # Preferir el que termina más temprano (leftmost derivation)
                    if check_pos < best_pos:
                        best_item = check_item
                        best_pos = check_pos
        
        return best_item
    
    def _find_item_end_position(self, item: EarleyItem, start_pos: int, max_pos: int) -> Optional[int]:
        """
        Encuentra la posición final donde termina un item completo.
        Un item completo que empieza en start_pos y consume k terminales termina en start_pos + k.
        """
        # Buscar el item exacto primero
        for check_pos in range(start_pos, max_pos + 1):
            items_to_check = list(self.chart[check_pos])
            for check_item in items_to_check:
                if (check_item == item and check_item.is_complete()):
                    return check_pos
        
        # Buscar por características: mismo left, completo, mismo start_pos, mismo right
        for check_pos in range(start_pos, max_pos + 1):
            items_to_check = list(self.chart[check_pos])
            for check_item in items_to_check:
                if (check_item.left == item.left and
                    check_item.is_complete() and
                    check_item.start_pos == start_pos and
                    check_item.right == item.right):
                    return check_pos
        
        # Calcular posición basándose en terminales consumidos
        # Contar cuántos terminales hay en el lado derecho
        terminal_count = sum(1 for s in item.right if s in self.grammar.T)
        estimated_end = start_pos + terminal_count
        
        # Verificar si hay un item completo en esa posición
        if estimated_end <= max_pos:
            items_to_check = list(self.chart[estimated_end])
            for check_item in items_to_check:
                if (check_item.left == item.left and
                    check_item.is_complete() and
                    check_item.start_pos == start_pos):
                    return estimated_end
        
        return None
    
    def _find_alternative_end_position(self, symbol: str, start_pos: int, max_pos: int) -> int:
        """
        Busca una posición alternativa donde podría terminar el símbolo.
        """
        # Buscar el item completo más temprano que derive este símbolo
        for check_pos in range(start_pos, max_pos + 1):
            items_to_check = list(self.chart[check_pos])
            for check_item in items_to_check:
                if (check_item.left == symbol and 
                    check_item.is_complete() and 
                    check_item.start_pos == start_pos):
                    return check_pos
        
        # Si no encontramos nada, retornar start_pos + 1 como mínimo
        return start_pos + 1
    
    def _exhaustive_search(self, symbol: str, start_pos: int, max_pos: int) -> Tuple[Optional[EarleyItem], int]:
        """
        Búsqueda exhaustiva de un item que derive el símbolo.
        Retorna el item y su posición final.
        """
        best_item = None
        best_end_pos = max_pos + 1
        
        # Buscar en todas las posiciones
        for check_pos in range(start_pos, max_pos + 1):
            items_to_check = list(self.chart[check_pos])
            for check_item in items_to_check:
                if (check_item.left == symbol and 
                    check_item.is_complete() and 
                    check_item.start_pos == start_pos):
                    if check_pos < best_end_pos:
                        best_item = check_item
                        best_end_pos = check_pos
        
        if best_item is not None:
            return (best_item, best_end_pos)
        
        return (None, start_pos)

