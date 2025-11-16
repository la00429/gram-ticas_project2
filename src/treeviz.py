"""
Visualización de árboles de derivación.
Exporta árboles a formato DOT (Graphviz) y formato textual.
"""

from typing import Optional
from src.parser_type2 import ParseTree


def tree_to_dot(tree: ParseTree, output_path: Optional[str] = None) -> str:
    """
    Convierte un árbol de derivación a formato DOT (Graphviz) con formato completo.
    Muestra todos los niveles de la derivación de manera clara.
    
    Args:
        tree: Árbol de derivación
        output_path: Si se proporciona, guarda el DOT en este archivo
    
    Returns:
        String con el contenido DOT
    """
    dot_lines = [
        "digraph G {",
        "  rankdir=TB;",
        "  node [fontname=\"Arial\"];",
        "  edge [fontname=\"Arial\"];",
        "  ordering=out;"
    ]
    node_counter = [0]  # Usar lista para poder modificar en función anidada
    
    def add_node(node: ParseTree, parent_id: Optional[int] = None, depth: int = 0) -> int:
        """Añade un nodo y retorna su ID"""
        node_id = node_counter[0]
        node_counter[0] += 1
        
        # Escapar comillas y caracteres especiales para DOT
        label = str(node.symbol).replace('"', '\\"').replace('\\', '\\\\')
        
        # Estilo diferente para terminales (hojas) vs no terminales
        if not node.children:
            # Terminal o ε: estilo diferente
            if label == 'ε':
                dot_lines.append(f'  node{node_id} [label="ε", shape=ellipse, style=filled, fillcolor=lightgray, fontsize=10];')
            else:
                dot_lines.append(f'  node{node_id} [label="{label}", shape=ellipse, style=filled, fillcolor=lightblue, fontsize=10];')
        else:
            # No terminal: estilo normal con borde más grueso para mejor visibilidad
            dot_lines.append(f'  node{node_id} [label="{label}", shape=box, style="rounded,filled", fillcolor=white, fontsize=11, fontweight=bold];')
        
        if parent_id is not None:
            dot_lines.append(f'  node{parent_id} -> node{node_id};')
        
        # Procesar TODOS los hijos para mostrar la derivación completa
        for child in node.children:
            child_id = add_node(child, node_id, depth + 1)
        
        return node_id
    
    # Construir el árbol completo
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
    Usa caracteres ASCII simples para mejor compatibilidad.
    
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
        # Usar caracteres ASCII simples para mejor compatibilidad
        child_prefix = prefix + ("`-- " if is_last else "+-- ")
        child_indent = prefix + ("    " if is_last else "|   ")
        child_text = tree_to_text(child, indent, child_indent)
        # Remover el prefix duplicado si existe
        if child_text.startswith(prefix):
            child_text = child_text[len(prefix):]
        lines.append(child_text)
    
    return "\n".join(lines)


def print_tree(tree: ParseTree):
    """Imprime el árbol en formato textual"""
    print(tree_to_text(tree))

