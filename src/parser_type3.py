"""
Parser para gramáticas regulares (Tipo 3) usando autómatas finitos (NFA/DFA).
"""

from typing import Dict, Set, List, Tuple, Optional
from collections import defaultdict, deque
from dataclasses import dataclass
from src.grammar import Grammar


@dataclass
class NFAState:
    """Estado de un NFA"""
    id: int
    is_final: bool = False


class NFA:
    """Autómata Finito No Determinista con transiciones ε"""
    
    def __init__(self, start_state: int, final_states: Set[int]):
        self.start_state = start_state
        self.final_states = final_states
        self.transitions: Dict[Tuple[int, str], Set[int]] = defaultdict(set)
        self.epsilon_transitions: Dict[int, Set[int]] = defaultdict(set)
        self.states: Set[int] = {start_state} | final_states
    
    def add_transition(self, from_state: int, symbol: str, to_state: int):
        """Añade una transición con símbolo"""
        self.transitions[(from_state, symbol)].add(to_state)
        self.states.add(from_state)
        self.states.add(to_state)
    
    def add_epsilon_transition(self, from_state: int, to_state: int):
        """Añade una transición ε"""
        self.epsilon_transitions[from_state].add(to_state)
        self.states.add(from_state)
        self.states.add(to_state)
    
    def epsilon_closure(self, states: Set[int]) -> Set[int]:
        """Calcula el cierre ε de un conjunto de estados"""
        closure = set(states)
        queue = deque(states)
        
        while queue:
            state = queue.popleft()
            for next_state in self.epsilon_transitions.get(state, set()):
                if next_state not in closure:
                    closure.add(next_state)
                    queue.append(next_state)
        
        return closure
    
    def accepts(self, input_str: str) -> bool:
        """
        Determina si el NFA acepta la cadena de entrada.
        Usa simulación con cierre ε.
        """
        current_states = self.epsilon_closure({self.start_state})
        
        for char in input_str:
            next_states = set()
            for state in current_states:
                # Transiciones con el símbolo actual
                for next_state in self.transitions.get((state, char), set()):
                    next_states.add(next_state)
            
            # Aplicar cierre ε
            current_states = self.epsilon_closure(next_states)
            
            if not current_states:
                return False
        
        # Verificar si algún estado actual es final
        return bool(current_states & self.final_states)


def build_nfa(grammar: Grammar) -> NFA:
    """
    Construye un NFA a partir de una gramática regular (Tipo 3).
    
    Estrategia:
    - Cada no terminal se convierte en un estado
    - El estado inicial corresponde al símbolo inicial S
    - Se añade un estado final adicional
    - Las producciones se convierten en transiciones
    """
    if grammar.type != 3:
        raise ValueError("La gramática debe ser de tipo 3 (regular)")
    
    # Crear mapeo de no terminales a IDs de estado
    nt_to_state: Dict[str, int] = {}
    state_counter = 0
    
    for nt in grammar.N:
        nt_to_state[nt] = state_counter
        state_counter += 1
    
    # Estado final adicional
    final_state = state_counter
    start_state = nt_to_state[grammar.S]
    
    nfa = NFA(start_state=start_state, final_states={final_state})
    
    # Procesar producciones
    for prod in grammar.P:
        from_state = nt_to_state[prod.left]
        
        if not prod.right or prod.right == ['ε']:
            # A -> ε: transición ε al estado final
            nfa.add_epsilon_transition(from_state, final_state)
        elif len(prod.right) == 1:
            # A -> a (un solo terminal)
            symbol = prod.right[0]
            if symbol in grammar.T:
                nfa.add_transition(from_state, symbol, final_state)
        elif len(prod.right) == 2:
            # A -> aB o A -> Ba
            # Determinar si es derecha o izquierda
            if prod.right[0] in grammar.T and prod.right[1] in grammar.N:
                # Derecha: A -> aB
                symbol = prod.right[0]
                to_nt = prod.right[1]
                to_state = nt_to_state[to_nt]
                nfa.add_transition(from_state, symbol, to_state)
            elif prod.right[0] in grammar.N and prod.right[1] in grammar.T:
                # Izquierda: A -> Ba (menos común, pero válido)
                from_nt = prod.right[0]
                symbol = prod.right[1]
                from_state_nt = nt_to_state[from_nt]
                nfa.add_transition(from_state_nt, symbol, from_state)
            else:
                raise ValueError(f"Producción {prod} no es válida para gramática regular")
        else:
            raise ValueError(f"Producción {prod} tiene más de 2 símbolos, no es regular")
    
    # Si el símbolo inicial puede derivar ε, el estado inicial también es final
    # (verificar si hay producción S -> ε)
    for prod in grammar.P:
        if prod.left == grammar.S and (not prod.right or prod.right == ['ε']):
            nfa.final_states.add(start_state)
            break
    
    return nfa


def parse_type3(grammar: Grammar, input_str: str) -> Tuple[bool, Optional[object]]:
    """
    Parsea una cadena usando una gramática regular (Tipo 3).
    
    Retorna:
        (accepted, None) - accepted indica si la cadena es aceptada
        Para gramáticas regulares, no construimos árbol de derivación
        (aunque es posible, no es requerido típicamente)
    """
    nfa = build_nfa(grammar)
    accepted = nfa.accepts(input_str)
    return (accepted, None)

