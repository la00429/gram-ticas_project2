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
                
                for item in self.chart[i]:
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
        
        # Buscar en chart[start_pos] items que esperan item.left
        for prev_item in self.chart[item.start_pos]:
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
        Reconstruye el árbol de derivación desde los backpointers.
        Si hay ambigüedad, retorna la primera derivación encontrada.
        """
        # Si el item es completo y empezó en start_pos, necesitamos reconstruir
        # recursivamente los hijos
        
        # Caso base: item que deriva directamente un terminal o ε
        if item.start_pos == end_pos:
            # Producción vacía (ε)
            return ParseTree(symbol=item.left, children=[])
        
        # Buscar cómo se completó este item
        # Necesitamos encontrar la secuencia de items que llevaron a este
        
        # Estrategia simplificada: buscar items completos que terminan en end_pos
        # y que fueron usados para completar este item
        
        # Para simplificar, vamos a reconstruir de manera recursiva
        # Buscamos items en chart que fueron completados para formar este
        
        # Algoritmo más directo: recorrer hacia atrás desde el item final
        return self._build_tree_recursive(item, item.start_pos, end_pos)
    
    def _build_tree_recursive(self, item: EarleyItem, start: int, end: int) -> ParseTree:
        """
        Construye el árbol recursivamente.
        Busca en el chart los items que completaron cada símbolo del lado derecho.
        """
        if start == end:
            # Caso base: producción ε
            return ParseTree(symbol=item.left, children=[])
        
        # Si el item tiene right vacío, es ε
        if not item.right:
            return ParseTree(symbol=item.left, children=[])
        
        children = []
        current_pos = start
        
        # Reconstruir basándose en los símbolos del lado derecho
        for symbol in item.right:
            if symbol in self.grammar.T:
                # Terminal: crear nodo hoja
                children.append(ParseTree(symbol=symbol, children=[]))
                current_pos += 1
            else:
                # No terminal: buscar item completo que derive este símbolo
                # Buscar en el chart desde current_pos hasta end
                found = False
                for check_pos in range(current_pos, end + 1):
                    for check_item in self.chart[check_pos]:
                        if (check_item.left == symbol and 
                            check_item.is_complete() and 
                            check_item.start_pos == current_pos):
                            # Encontramos un item que deriva este símbolo
                            child_tree = self._build_tree_recursive(check_item, current_pos, check_pos)
                            children.append(child_tree)
                            current_pos = check_pos
                            found = True
                            break
                    if found:
                        break
                
                if not found:
                    # Si no encontramos, puede ser que el símbolo no se expandió
                    # (caso raro, pero creamos un nodo para mantener la estructura)
                    children.append(ParseTree(symbol=symbol, children=[]))
        
        return ParseTree(symbol=item.left, children=children)

