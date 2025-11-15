"""
Interfaz de línea de comandos (CLI) para el analizador sintáctico.
"""

import argparse
import sys
from pathlib import Path
from typing import Optional

from src.grammar import Grammar
from src.parser_type2 import EarleyParser
from src.parser_type3 import parse_type3
from src.generator import generate_strings
from src.treeviz import tree_to_dot, print_tree
from src.utils import tokenize


class GrammarManager:
    """Gestiona la gramática cargada actualmente"""
    _instance: Optional['GrammarManager'] = None
    _grammar: Optional[Grammar] = None
    
    @classmethod
    def get_instance(cls) -> 'GrammarManager':
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
    
    def load_grammar(self, path: str):
        """Carga una gramática desde un archivo JSON"""
        self._grammar = Grammar.load_from_json(path)
        print(f"✓ Gramática cargada: Tipo {self._grammar.type}")
        print(f"  No terminales: {sorted(self._grammar.N)}")
        print(f"  Terminales: {sorted(self._grammar.T)}")
        print(f"  Producciones: {len(self._grammar.P)}")
    
    def get_grammar(self) -> Grammar:
        """Obtiene la gramática cargada"""
        if self._grammar is None:
            raise ValueError("No hay gramática cargada. Use 'load' primero.")
        return self._grammar
    
    def has_grammar(self) -> bool:
        """Verifica si hay una gramática cargada"""
        return self._grammar is not None


def cmd_load(args):
    """Comando para cargar una gramática"""
    manager = GrammarManager.get_instance()
    manager.load_grammar(args.grammar_file)


def cmd_parse(args):
    """Comando para parsear una cadena"""
    manager = GrammarManager.get_instance()
    grammar = manager.get_grammar()
    
    # Tokenizar la entrada
    tokens = tokenize(args.input, grammar)
    if args.debug:
        print(f"Tokens: {tokens}")
    
    # Seleccionar parser según el tipo
    if grammar.type == 3:
        accepted, _ = parse_type3(grammar, args.input)
        if accepted:
            print(f"✓ Cadena aceptada: '{args.input}'")
        else:
            print(f"✗ Cadena rechazada: '{args.input}'")
            sys.exit(1)
    elif grammar.type == 2:
        parser = EarleyParser(grammar)
        accepted, tree = parser.parse(tokens)
        
        if accepted:
            print(f"✓ Cadena aceptada: '{args.input}'")
            if tree:
                if args.output:
                    tree_to_dot(tree, args.output)
                    print(f"✓ Árbol guardado en: {args.output}")
                else:
                    print("\nÁrbol de derivación:")
                    print_tree(tree)
        else:
            print(f"✗ Cadena rechazada: '{args.input}'")
            sys.exit(1)
    else:
        print(f"Error: Tipo de gramática no soportado: {grammar.type}")
        sys.exit(1)


def cmd_gen(args):
    """Comando para generar cadenas"""
    manager = GrammarManager.get_instance()
    grammar = manager.get_grammar()
    
    count = args.count if args.count else 10
    max_len = args.max_len if args.max_len else 20
    
    print(f"Generando {count} cadenas (max_len={max_len})...")
    strings = generate_strings(grammar, count=count, max_len=max_len)
    
    if strings:
        print(f"\n✓ Generadas {len(strings)} cadenas:")
        for i, s in enumerate(strings, 1):
            print(f"  {i}. {s}")
    else:
        print("✗ No se pudieron generar cadenas (posiblemente límites muy restrictivos)")


def cmd_tree(args):
    """Comando para generar árbol de una cadena"""
    manager = GrammarManager.get_instance()
    grammar = manager.get_grammar()
    
    if grammar.type != 2:
        print("Error: El comando 'tree' solo funciona con gramáticas Tipo 2 (GLC)")
        sys.exit(1)
    
    tokens = tokenize(args.input, grammar)
    parser = EarleyParser(grammar)
    accepted, tree = parser.parse(tokens)
    
    if not accepted:
        print(f"✗ La cadena '{args.input}' no es válida")
        sys.exit(1)
    
    if not tree:
        print("✗ No se pudo construir el árbol")
        sys.exit(1)
    
    output_path = args.out if args.out else "tree.dot"
    tree_to_dot(tree, output_path)
    print(f"✓ Árbol guardado en: {output_path}")
    print("\nÁrbol de derivación (textual):")
    print_tree(tree)


def cmd_export(args):
    """Comando para exportar la gramática"""
    manager = GrammarManager.get_instance()
    grammar = manager.get_grammar()
    
    output_path = args.output if args.output else "grammar_export.json"
    grammar.save_to_json(output_path)
    print(f"✓ Gramática exportada a: {output_path}")


def main():
    """Función principal de la CLI"""
    parser = argparse.ArgumentParser(
        description="Analizador Sintáctico y Generador de Lenguajes (Gramáticas Tipo 2 y 3)",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Comandos disponibles')
    
    # Comando load
    load_parser = subparsers.add_parser('load', help='Cargar una gramática desde JSON')
    load_parser.add_argument('grammar_file', help='Ruta al archivo JSON de la gramática')
    
    # Comando parse
    parse_parser = subparsers.add_parser('parse', help='Parsear una cadena')
    parse_parser.add_argument('input', help='Cadena a parsear')
    parse_parser.add_argument('--output', '-o', help='Archivo de salida para el árbol (DOT)')
    parse_parser.add_argument('--debug', action='store_true', help='Mostrar información de depuración')
    
    # Comando gen
    gen_parser = subparsers.add_parser('gen', help='Generar cadenas válidas')
    gen_parser.add_argument('--count', '-c', type=int, default=10, help='Número de cadenas a generar (default: 10)')
    gen_parser.add_argument('--max-len', type=int, default=20, help='Longitud máxima de cadenas (default: 20)')
    
    # Comando tree
    tree_parser = subparsers.add_parser('tree', help='Generar árbol de derivación')
    tree_parser.add_argument('--input', '-i', required=True, help='Cadena de entrada')
    tree_parser.add_argument('--out', '-o', help='Archivo de salida DOT (default: tree.dot)')
    
    # Comando export
    export_parser = subparsers.add_parser('export', help='Exportar gramática a JSON')
    export_parser.add_argument('--output', '-o', help='Archivo de salida (default: grammar_export.json)')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    try:
        if args.command == 'load':
            cmd_load(args)
        elif args.command == 'parse':
            cmd_parse(args)
        elif args.command == 'gen':
            cmd_gen(args)
        elif args.command == 'tree':
            cmd_tree(args)
        elif args.command == 'export':
            cmd_export(args)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        if args.debug if hasattr(args, 'debug') else False:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()

