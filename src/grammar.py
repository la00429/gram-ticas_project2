"""
Módulo para representar y gestionar gramáticas formales (Tipo 2 y Tipo 3).
Incluye clases Grammar y Production, y funciones para cargar/guardar en JSON.
"""

import json
from typing import Set, List, Dict, Union, Tuple
from dataclasses import dataclass, field


@dataclass
class Production:
    """Representa una producción de la gramática: left -> right"""
    left: str
    right: List[str]
    
    def __repr__(self):
        right_str = ''.join(self.right) if self.right else 'ε'
        return f"{self.left} -> {right_str}"


@dataclass
class Grammar:
    """
    Representa una gramática formal (Tipo 2: GLC o Tipo 3: Regular).
    
    Atributos:
        N: conjunto de no terminales
        T: conjunto de terminales
        P: lista de producciones
        S: símbolo inicial
        type: tipo de gramática (2 o 3)
    """
    N: Set[str]
    T: Set[str]
    P: List[Production]
    S: str
    type: int
    
    def __post_init__(self):
        """Validaciones después de la inicialización"""
        self._validate()
    
    def _validate(self):
        """Valida que la gramática sea correcta"""
        # Validar que S esté en N
        if self.S not in self.N:
            raise ValueError(f"El símbolo inicial '{self.S}' debe estar en N")
        
        # Validar que N y T sean disjuntos
        if self.N & self.T:
            raise ValueError("N y T deben ser disjuntos (no pueden tener elementos en común)")
        
        # Validar producciones
        for prod in self.P:
            if prod.left not in self.N:
                raise ValueError(f"El lado izquierdo '{prod.left}' no está en N")
            
            for symbol in prod.right:
                if symbol == 'ε':
                    continue  # ε es especial, no necesita estar en N ni T
                if symbol not in self.N and symbol not in self.T:
                    raise ValueError(f"Símbolo '{symbol}' en producción {prod} no está en N ni T")
        
        # Validar tipo
        if self.type not in [2, 3]:
            raise ValueError(f"El tipo debe ser 2 (GLC) o 3 (Regular), se recibió {self.type}")
        
        # Si es tipo 3, validar que las producciones sean regulares
        if self.type == 3:
            self._validate_regular()
    
    def _validate_regular(self):
        """
        Valida que la gramática sea realmente regular (Tipo 3).
        Formas permitidas:
        - Derecha: A -> aB, A -> a, A -> ε
        - Izquierda: A -> Ba, A -> a, A -> ε
        No se permite mezclar ambas formas.
        """
        is_right_linear = None
        
        for prod in self.P:
            if not prod.right or prod.right == ['ε']:
                continue  # A -> ε es válido
            
            # Contar no terminales en el lado derecho
            nonterminals = [s for s in prod.right if s in self.N]
            terminals = [s for s in prod.right if s in self.T]
            
            if len(nonterminals) > 1:
                raise ValueError(f"Producción {prod} no es regular: más de un no terminal")
            
            if len(nonterminals) == 1:
                # Hay un no terminal
                nt_pos = prod.right.index(nonterminals[0])
                if nt_pos == 0:
                    # Izquierda: Ba
                    current_is_left = True
                elif nt_pos == len(prod.right) - 1:
                    # Derecha: aB
                    current_is_left = False
                else:
                    raise ValueError(f"Producción {prod} no es regular: no terminal en posición intermedia")
                
                if is_right_linear is None:
                    is_right_linear = not current_is_left
                elif is_right_linear != (not current_is_left):
                    raise ValueError("No se puede mezclar formas derecha e izquierda en gramática regular")
    
    def save_to_json(self, path: str):
        """Guarda la gramática en formato JSON"""
        data = {
            "type": self.type,
            "N": sorted(list(self.N)),
            "T": sorted(list(self.T)),
            "S": self.S,
            "P": [
                {
                    "left": prod.left,
                    "right": prod.right
                }
                for prod in self.P
            ]
        }
        
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    @classmethod
    def load_from_json(cls, path: str) -> 'Grammar':
        """Carga una gramática desde un archivo JSON"""
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Convertir listas a sets
        N = set(data['N'])
        T = set(data['T'])
        
        # Crear producciones
        P = [
            Production(left=prod['left'], right=prod['right'])
            for prod in data['P']
        ]
        
        return cls(
            N=N,
            T=T,
            P=P,
            S=data['S'],
            type=data['type']
        )
    
    def __eq__(self, other):
        """Compara dos gramáticas (útil para tests)"""
        if not isinstance(other, Grammar):
            return False
        
        return (self.N == other.N and
                self.T == other.T and
                self.S == other.S and
                self.type == other.type and
                len(self.P) == len(other.P) and
                all(p1.left == p2.left and p1.right == p2.right 
                    for p1, p2 in zip(sorted(self.P, key=str), sorted(other.P, key=str))))

