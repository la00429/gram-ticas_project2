"""
Visualización de árboles de derivación.
Exporta árboles a formato DOT (Graphviz) y formato textual.
"""

from typing import Optional
from src.parser_type2 import ParseTree


def tree_to_dot(tree: ParseTree, output_path: Optional[str] = None) -> str:
    """
    Convierte un árbol de derivación a formato DOT (Graphviz).
    
    Args:
        tree: Árbol de derivación
        output_path: Si se proporciona, guarda el DOT en este archivo
    
    Returns:
        String con el contenido DOT
    """
    dot_lines = ["digraph G {", "  rankdir=TB;", "  node [shape=box];"]
    node_counter = [0]  # Usar lista para poder modificar en función anidada
    
    def add_node(node: ParseTree, parent_id: Optional[int] = None) -> int:
        """Añade un nodo y retorna su ID"""
        node_id = node_counter[0]
        node_counter[0] += 1
        
        # Escapar comillas y caracteres especiales para DOT
        label = str(node.symbol).replace('"', '\\"').replace('\\', '\\\\')
        dot_lines.append(f'  node{node_id} [label="{label}"];')
        
        if parent_id is not None:
            dot_lines.append(f'  node{parent_id} -> node{node_id};')
        
        # Procesar hijos
        for child in node.children:
            child_id = add_node(child, node_id)
        
        return node_id
    
    # Construir el árbol
    add_node(tree)
    
    dot_lines.append("}")
    dot_content = "\n".join(dot_lines)
    
    if output_path:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(dot_content)
    
    return dot_content


def tree_to_text(tree: ParseTree, indent: str = "  ", prefix: str = "") -> str:
    """
    Convierte un árbol de derivación a formato textual con indentación.
    
    Args:
        tree: Árbol de derivación
        indent: String de indentación para cada nivel
        prefix: Prefijo para la línea actual
    
    Returns:
        String con representación textual del árbol
    """
    lines = [f"{prefix}{tree.symbol}"]
    
    for i, child in enumerate(tree.children):
        is_last = (i == len(tree.children) - 1)
        child_prefix = prefix + ("└── " if is_last else "├── ")
        child_indent = prefix + ("    " if is_last else "│   ")
        lines.append(tree_to_text(child, indent, child_indent).replace(prefix, "", 1))
    
    return "\n".join(lines)


def print_tree(tree: ParseTree):
    """Imprime el árbol en formato textual"""
    print(tree_to_text(tree))

