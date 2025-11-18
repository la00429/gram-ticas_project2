"""
Interfaz gráfica web para el Analizador Sintáctico y Generador de Lenguajes.
Desarrollada con Streamlit para una experiencia de usuario moderna y atractiva.
"""

import streamlit as st
import json
import tempfile
import os
import re
from pathlib import Path
from typing import Optional, List
import graphviz

from src.grammar import Grammar, Production
from src.parser_type2 import EarleyParser
from src.parser_type3 import parse_type3, build_nfa
from src.generator import generate_strings
from src.treeviz import tree_to_dot, tree_to_text
from src.utils import tokenize

# Configuración de la página
st.set_page_config(
    page_title="Analizador Sintáctico",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS personalizado para mejorar la apariencia
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.5rem;
        color: #667eea;
        margin-top: 1rem;
        margin-bottom: 0.5rem;
    }
    .success-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        color: #155724;
        margin: 1rem 0;
    }
    .error-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        color: #721c24;
        margin: 1rem 0;
    }
    .info-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d1ecf1;
        border: 1px solid #bee5eb;
        color: #0c5460;
        margin: 1rem 0;
    }
    .grammar-display {
        background-color: #f8f9fa;
        padding: 1.5rem;
        border-radius: 0.5rem;
        border-left: 4px solid #667eea;
        margin: 1rem 0;
    }
    .production-item {
        font-family: 'Courier New', monospace;
        padding: 0.3rem;
        margin: 0.2rem 0;
    }
    .stButton>button {
        background-color: #667eea;
        color: white;
        border-radius: 0.5rem;
        border: none;
        padding: 0.5rem 1.5rem;
        font-weight: 600;
    }
    .stButton>button:hover {
        background-color: #764ba2;
    }
</style>
""", unsafe_allow_html=True)

# Inicializar estado de sesión
if 'grammar' not in st.session_state:
    st.session_state.grammar = None
if 'grammar_history' not in st.session_state:
    st.session_state.grammar_history = []


def load_grammar_from_file(file_path: str) -> Optional[Grammar]:
    """Carga una gramática desde un archivo JSON"""
    try:
        return Grammar.load_from_json(file_path)
    except Exception as e:
        st.error(f"Error al cargar gramática: {e}")
        return None


def create_grammar_from_json(json_str: str) -> Optional[Grammar]:
    """Crea una gramática desde un string JSON"""
    try:
        data = json.loads(json_str)
        N = set(data['N'])
        T = set(data['T'])
        P = [Production(left=p['left'], right=p['right']) for p in data['P']]
        return Grammar(N=N, T=T, P=P, S=data['S'], type=data['type'])
    except Exception as e:
        st.error(f"Error al crear gramática desde JSON: {e}")
        return None


def parse_production_right_side(alt: str, known_symbols: set) -> List[str]:
    """
    Parsea el lado derecho de una producción de manera generalizada.
    
    Estrategia:
    1. Si hay espacios, separar por espacios
    2. Si no hay espacios, usar los símbolos conocidos para hacer matching inteligente
    3. Si un símbolo coincide con uno conocido, mantenerlo junto
    4. Si no, intentar separar de manera inteligente
    
    Args:
        alt: String con el lado derecho de la producción (ej: "E+T", "id", "a b c")
        known_symbols: Set con todos los símbolos conocidos (terminales y no terminales)
    
    Returns:
        Lista de símbolos parseados
    """
    alt = alt.strip()
    
    # Caso especial: epsilon
    if alt == 'ε' or alt == '':
        return ['ε']
    
    # Estrategia 1: Si hay espacios, separar por espacios
    if ' ' in alt:
        return [s.strip() for s in alt.split() if s.strip()]
    
    # Estrategia 2: Si no hay espacios, hacer parsing inteligente
    # Primero, intentar encontrar símbolos conocidos en el string
    result = []
    i = 0
    
    while i < len(alt):
        # Intentar encontrar el símbolo conocido más largo que empiece en la posición i
        matched = False
        longest_match = ""
        longest_length = 0
        
        # Buscar todos los símbolos conocidos que podrían empezar en esta posición
        for symbol in known_symbols:
            if alt[i:].startswith(symbol):
                if len(symbol) > longest_length:
                    longest_match = symbol
                    longest_length = len(symbol)
                    matched = True
        
        if matched:
            # Encontramos un símbolo conocido
            result.append(longest_match)
            i += longest_length
        else:
            # No encontramos un símbolo conocido, intentar separar de manera inteligente
            # Buscar el siguiente carácter que podría ser el inicio de un símbolo conocido
            # o un operador/símbolo especial
            
            # Intentar encontrar un identificador (letras y números)
            if alt[i].isalnum() or alt[i] == '_':
                # Es el inicio de un identificador, tomar hasta el final o hasta un símbolo especial
                j = i
                while j < len(alt) and (alt[j].isalnum() or alt[j] == '_'):
                    j += 1
                identifier = alt[i:j]
                result.append(identifier)
                i = j
            else:
                # Es un símbolo especial (operador, paréntesis, etc.)
                # Tomar un carácter a la vez, pero intentar agrupar operadores comunes
                char = alt[i]
                
                # Intentar agrupar operadores de dos caracteres comunes (==, !=, <=, >=, etc.)
                if i + 1 < len(alt):
                    two_char = alt[i:i+2]
                    if two_char in known_symbols:
                        result.append(two_char)
                        i += 2
                    else:
                        result.append(char)
                        i += 1
                else:
                    result.append(char)
                    i += 1
    
    return result if result else [alt]


def display_grammar_info(grammar: Grammar):
    """Muestra información de la gramática de forma atractiva"""
    st.markdown('<div class="grammar-display">', unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Tipo de Gramática", f"Tipo {grammar.type}", 
                 "GLC" if grammar.type == 2 else "Regular")
    
    with col2:
        st.metric("No Terminales", len(grammar.N), 
                 f"Símbolo inicial: {grammar.S}")
    
    with col3:
        st.metric("Terminales", len(grammar.T), 
                 f"Producciones: {len(grammar.P)}")
    
    st.markdown("</div>", unsafe_allow_html=True)
    
    # Mostrar detalles
    with st.expander("Detalles de la Gramática", expanded=False):
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**No Terminales:**")
            st.code(", ".join(sorted(grammar.N)))
            
            st.write("**Terminales:**")
            st.code(", ".join(sorted(grammar.T)))
        
        with col2:
            st.write("**Símbolo Inicial:**")
            st.code(grammar.S)
            
            st.write("**Tipo:**")
            st.code(f"Tipo {grammar.type} ({'GLC' if grammar.type == 2 else 'Regular'})")
    
    # Mostrar producciones
    st.markdown("### Producciones")
    for i, prod in enumerate(grammar.P, 1):
        right_str = ''.join(prod.right) if prod.right and prod.right != ['ε'] else 'ε'
        st.markdown(f'<div class="production-item">{i}. **{prod.left}** → {right_str}</div>', 
                   unsafe_allow_html=True)


def visualize_tree_dot(tree, grammar):
    """Visualiza el árbol usando Graphviz"""
    try:
        dot_content = tree_to_dot(tree)
        graph = graphviz.Source(dot_content)
        return graph
    except Exception as e:
        st.error(f"Error al visualizar árbol: {e}")
        return None


def main():
    # Header principal
    st.markdown('<h1 class="main-header">Analizador Sintáctico</h1>', unsafe_allow_html=True)
    st.markdown('<p style="text-align: center; color: #666; font-size: 1.2rem;">Gramáticas Tipo 2 (GLC) y Tipo 3 (Regulares)</p>', 
                unsafe_allow_html=True)
    
    # Sidebar para navegación
    with st.sidebar:
        st.markdown("### Analizador Sintáctico")
        st.markdown("---")
        
        page = st.radio(
            "Navegación",
            ["Inicio", "Cargar Gramática", "Parsear Cadena", "Generar Cadenas", "Visualizar Árbol", "Exportar"],
            key="nav"
        )
        
        st.markdown("---")
        
        if st.session_state.grammar:
            st.success("Gramática cargada")
            st.caption(f"Tipo: {st.session_state.grammar.type} | Producciones: {len(st.session_state.grammar.P)}")
        else:
            st.warning("No hay gramática cargada")
            st.caption("Carga una gramática para comenzar")
    
    # Página: Inicio
    if page == "Inicio":
        st.markdown("## Analizador Sintáctico (Parser) y Generador de Lenguajes")
        st.markdown("### Gramáticas Tipo 2 y Tipo 3")
        
        st.markdown("""
        Este proyecto implementa un sistema completo para el análisis sintáctico y generación de lenguajes 
        formales basado en gramáticas de **Tipo 2 (Libres de Contexto - GLC)** y **Tipo 3 (Regulares)**.
        """)
        
        st.markdown("---")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("""
            ### Funcionalidades Principales
            
            #### Analizador Sintáctico (Parser)
            - **Parser Tipo 3**: Análisis de gramáticas regulares mediante autómatas finitos no deterministas (NFA)
            - **Parser Tipo 2**: Análisis de gramáticas libres de contexto mediante algoritmo de Earley
            - **Validación de cadenas**: Determina si una cadena pertenece al lenguaje definido por la gramática
            - **Árboles de derivación**: Construcción y visualización de árboles de derivación completos
            
            #### Generador de Lenguajes
            - **Generación de cadenas**: Algoritmo BFS para generar las primeras N cadenas válidas del lenguaje
            - **Prevención de loops**: Mecanismos para evitar bucles infinitos en la generación
            """)
        
        with col2:
            st.markdown("""
            ### Características Técnicas
            
            - **Visualización**: Árboles de derivación en formato DOT (Graphviz) y textual
            - **Persistencia**: Guardado y carga de gramáticas en formato JSON
            - **Interfaz gráfica**: Aplicación web desarrollada con Streamlit
            - **Validación robusta**: Verificación completa de la estructura de gramáticas
            
            ### Tipos de Gramáticas Soportadas
            
            - **Tipo 2 (GLC)**: Gramáticas libres de contexto con soporte para:
              - Recursión izquierda y derecha
              - Producciones ε (epsilon)
              - Gramáticas ambiguas
            
            - **Tipo 3 (Regular)**: Gramáticas regulares con soporte para:
              - Formas derechas e izquierdas
              - Producciones ε
            """)
        
        st.markdown("---")
        
        st.markdown("""
        ### Inicio Rápido
        
        1. **Cargar Gramática**: Ve a la sección "Cargar Gramática" para cargar una gramática desde archivo JSON, 
           crear una manualmente, o seleccionar un ejemplo incluido.
        
        2. **Parsear Cadena**: Usa "Parsear Cadena" para validar si una cadena pertenece a tu gramática y ver 
           su árbol de derivación.
        
        3. **Generar Cadenas**: Utiliza "Generar Cadenas" para generar automáticamente las primeras N cadenas 
           válidas del lenguaje definido por tu gramática.
        
        4. **Visualizar Árbol**: Explora la visualización de árboles de derivación en diferentes formatos.
        """)
    
    # Página: Cargar Gramática
    elif page == "Cargar Gramática":
        st.markdown("## Cargar Gramática")
        
        tab1, tab2, tab3 = st.tabs(["Desde Archivo", "Crear Manualmente", "Desde JSON Texto"])
        
        with tab1:
            st.markdown("### Cargar desde archivo JSON")
            
            # Selector de archivos de ejemplo
            example_files = list(Path("examples").glob("*.json"))
            if example_files:
                st.markdown("**Archivos de ejemplo disponibles:**")
                selected_example = st.selectbox(
                    "Selecciona un archivo de ejemplo",
                    [""] + [str(f) for f in example_files],
                    key="example_select"
                )
                
                if selected_example and st.button("Cargar Ejemplo", key="load_example"):
                    grammar = load_grammar_from_file(selected_example)
                    if grammar:
                        st.session_state.grammar = grammar
                        st.session_state.last_grammar_source = 'file'
                        # Limpiar los inputs cuando se carga una nueva gramática
                        if 'parse_input' in st.session_state:
                            del st.session_state.parse_input
                        # Limpiar también el input de visualizar árbol
                        for key in list(st.session_state.keys()):
                            if key.startswith('tree_input_'):
                                del st.session_state[key]
                        st.success(f"Gramática cargada desde {selected_example}")
            
            st.markdown("---")
            st.markdown("**O carga tu propio archivo:**")
            uploaded_file = st.file_uploader("Selecciona un archivo JSON", type=['json'])
            
            if uploaded_file is not None:
                # Guardar temporalmente
                with tempfile.NamedTemporaryFile(delete=False, suffix='.json', mode='w', encoding='utf-8') as tmp_file:
                    tmp_file.write(uploaded_file.read().decode('utf-8'))
                    tmp_path = tmp_file.name
                
                try:
                    grammar = load_grammar_from_file(tmp_path)
                    if grammar:
                        st.session_state.grammar = grammar
                        st.session_state.last_grammar_source = 'file'
                        # Limpiar los inputs cuando se carga una nueva gramática
                        if 'parse_input' in st.session_state:
                            del st.session_state.parse_input
                        # Limpiar también el input de visualizar árbol
                        for key in list(st.session_state.keys()):
                            if key.startswith('tree_input_'):
                                del st.session_state[key]
                        st.success("Gramática cargada exitosamente")
                finally:
                    # Intentar eliminar el archivo temporal
                    try:
                        os.unlink(tmp_path)
                    except (OSError, PermissionError):
                        # Si no se puede eliminar, no es crítico
                        pass
        
        with tab2:
            st.markdown("### Crear gramática manualmente")
            st.info("Esta funcionalidad permite crear una gramática paso a paso")
            
            # Detectar si hay una gramática cargada desde otra pestaña
            # Si la hay, limpiar los campos del formulario manual
            if 'last_grammar_source' not in st.session_state:
                st.session_state.last_grammar_source = None
            
            # Si la gramática actual fue cargada desde archivo/JSON (no desde este formulario)
            # resetear los valores por defecto
            current_grammar_id = id(st.session_state.grammar) if st.session_state.grammar else None
            
            # Valores por defecto (vacíos si hay gramática cargada desde otra fuente)
            if st.session_state.grammar and st.session_state.last_grammar_source != 'manual':
                default_nt = ""
                default_t = ""
                default_prods = ""
            else:
                default_nt = "S"
                default_t = ""
                default_prods = ""
            
            grammar_type = st.selectbox("Tipo de gramática", [2, 3], 
                                       format_func=lambda x: f"Tipo {x} ({'GLC' if x == 2 else 'Regular'})",
                                       key="grammar_type_select")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("#### No Terminales")
                nt_input = st.text_input("Ingresa no terminales separados por comas", 
                                        value=default_nt, key="nt_input")
                non_terminals = [nt.strip() for nt in nt_input.split(",") if nt.strip()]
                if non_terminals:
                    st.write(f"No terminales: {non_terminals}")
            
            with col2:
                st.markdown("#### Terminales")
                t_input = st.text_input("Ingresa terminales separados por comas", 
                                       value=default_t, key="t_input")
                terminals = [t.strip() for t in t_input.split(",") if t.strip()]
                if terminals:
                    st.write(f"Terminales: {terminals}")
            
            start_symbol = st.selectbox("Símbolo inicial", non_terminals if non_terminals else ["S"], 
                                        key="start_symbol")
            
            st.markdown("#### Producciones")
            st.caption("Formato: A -> aB | a | ε (una por línea)")
            
            productions_text = st.text_area(
                "Ingresa las producciones",
                value=default_prods,
                height=150,
                key="prods_text"
            )
            
            if st.button("Crear Gramática", key="create_grammar"):
                try:
                    # Crear conjunto de símbolos conocidos (terminales y no terminales)
                    known_symbols = set(non_terminals) | set(terminals)
                    
                    P = []
                    for line in productions_text.strip().split('\n'):
                        if '->' in line:
                            left, right = line.split('->', 1)
                            left = left.strip()
                            for alt in right.split('|'):
                                alt = alt.strip()
                                # Usar función generalizada para parsear el lado derecho
                                right_list = parse_production_right_side(alt, known_symbols)
                                P.append(Production(left=left, right=right_list))
                    
                    grammar = Grammar(
                        N=set(non_terminals),
                        T=set(terminals),
                        P=P,
                        S=start_symbol,
                        type=grammar_type
                    )
                    
                    st.session_state.grammar = grammar
                    st.session_state.last_grammar_source = 'manual'  # Marcar que vino del formulario manual
                    
                    # Limpiar los inputs de otras páginas
                    if 'parse_input' in st.session_state:
                        del st.session_state.parse_input
                    for key in list(st.session_state.keys()):
                        if key.startswith('tree_input_'):
                            del st.session_state[key]
                    
                    st.success("Gramática creada exitosamente")
                    st.rerun()  # Forzar recarga para mostrar campos vacíos
                except Exception as e:
                    st.error(f"Error al crear gramática: {e}")
        
        with tab3:
            st.markdown("### Cargar desde texto JSON")
            json_text = st.text_area(
                "Pega el contenido JSON de la gramática",
                height=300,
                key="json_text"
            )
            
            if st.button("Cargar desde JSON", key="load_json"):
                if json_text:
                    grammar = create_grammar_from_json(json_text)
                    if grammar:
                        st.session_state.grammar = grammar
                        st.session_state.last_grammar_source = 'file'
                        # Limpiar los inputs cuando se carga una nueva gramática
                        if 'parse_input' in st.session_state:
                            del st.session_state.parse_input
                        # Limpiar también el input de visualizar árbol
                        for key in list(st.session_state.keys()):
                            if key.startswith('tree_input_'):
                                del st.session_state[key]
                        st.success("Gramática cargada desde JSON")
        
        # No mostrar gramática cargada en el inicio (solo información general)
    
    # Página: Parsear Cadena
    elif page == "Parsear Cadena":
        st.markdown("## Parsear y Validar Cadena")
        st.markdown("""
        Esta sección permite validar si una cadena pertenece a la gramática cargada.
        """)
        st.markdown("---")
        
        if not st.session_state.grammar:
            st.warning("Por favor, carga una gramática primero en la sección 'Cargar Gramática'")
        else:
            grammar = st.session_state.grammar
            
            # Mostrar información de la gramática que se está usando
            #st.info(f"**Gramática activa**: Tipo {grammar.type} | Símbolo inicial: {grammar.S} | Terminales: {', '.join(sorted(grammar.T))}")
            # Mostrar información de la gramática que se está usando
            st.markdown("### Gramática Activa")

            # Información básica en columnas
            col_info1, col_info2, col_info3 = st.columns(3)

            with col_info1:
                st.info(f"**Tipo**: {grammar.type} ({'GLC' if grammar.type == 2 else 'Regular'})")

            with col_info2:
                st.info(f"**Símbolo inicial**: {grammar.S}")

            with col_info3:
                st.info(f"**Terminales**: {', '.join(sorted(grammar.T))}")

            # Mostrar producciones agrupadas por símbolo
            st.markdown("#### Producciones")

            # Agrupar producciones por símbolo no terminal
            productions_by_symbol = {}
            for prod in grammar.P:
                if prod.left not in productions_by_symbol:
                    productions_by_symbol[prod.left] = []
                right_str = ''.join(prod.right) if prod.right and prod.right != ['ε'] else 'ε'
                productions_by_symbol[prod.left].append(right_str)

            # Construir string con todas las producciones
            prods_list = []
            for i, symbol in enumerate(sorted(productions_by_symbol.keys()), 1):
                alternatives = ' | '.join(productions_by_symbol[symbol])
                prods_list.append(f"{i}. **{symbol}** → {alternatives}")

            # Mostrar en un info box con separador más visible
            productions_text = " &nbsp;&nbsp;-&nbsp;&nbsp; ".join(prods_list)
            st.info(productions_text)

            st.markdown("---")

            col1, col2 = st.columns([2, 1])
            
            with col1:
                # Usar una key única basada en la gramática para que se resetee cuando cambia
                # Esto evita que se mantenga el valor anterior cuando se carga una nueva gramática
                grammar_hash = hash((grammar.S, tuple(sorted(grammar.T)), len(grammar.P)))
                input_key = f"parse_input_{grammar_hash}"
                
                input_string = st.text_input(
                    "Ingresa la cadena a parsear",
                    value="",
                    key=input_key,
                    help=f"La cadena debe contener solo símbolos de: {', '.join(sorted(grammar.T))}"
                )
            
            with col2:
                show_tree = st.checkbox("Mostrar árbol de derivación", value=True, key="show_tree")
                show_tokens = st.checkbox("Mostrar tokens", value=False, key="show_tokens")
            
            if st.button("Parsear", type="primary", use_container_width=True):
                if not input_string:
                    st.warning("Por favor ingresa una cadena")
                else:
                    with st.spinner("Parseando..."):
                        try:
                            if grammar.type == 3:
                                # Parser tipo 3
                                accepted, _ = parse_type3(grammar, input_string)
                                
                                # Mostrar resultado de validación de manera clara
                                st.markdown("### Resultado de la Validación")
                                
                                if accepted:
                                    st.success(f"**CADENA VÁLIDA**: '{input_string}' pertenece a la gramática")
                                    st.info("La cadena fue aceptada porque puede ser derivada usando las producciones de la gramática regular.")
                                    
                                    # Mostrar NFA si es posible
                                    with st.expander("Información del NFA", expanded=False):
                                        try:
                                            nfa = build_nfa(grammar)
                                            st.write(f"Estados: {len(nfa.states)}")
                                            st.write(f"Estado inicial: {nfa.start_state}")
                                            st.write(f"Estados finales: {nfa.final_states}")
                                        except Exception as e:
                                            st.error(f"Error al construir NFA: {e}")
                                else:
                                    st.error(f"**CADENA INVÁLIDA**: '{input_string}' NO pertenece a la gramática")
                                    st.warning("La cadena fue rechazada porque no puede ser derivada usando las producciones de la gramática regular.")
                                    
                                    # Mostrar información útil para el usuario
                                    with st.expander("¿Por qué fue rechazada?", expanded=False):
                                        st.markdown("""
                                        Posibles razones:
                                        - La cadena no sigue las reglas de la gramática regular
                                        - Faltan o sobran símbolos
                                        - El orden de los símbolos no es válido
                                        - Los símbolos usados no están en el alfabeto de la gramática
                                        
                                        **Sugerencia**: Revisa las producciones de la gramática y verifica que la cadena pueda ser generada aplicando esas reglas.
                                        """)
                            
                            elif grammar.type == 2:
                                # Parser tipo 2
                                tokens = tokenize(input_string, grammar)
                                
                                # Validar que la tokenización fue exitosa
                                if tokens is None:
                                    st.error(f"**ERROR DE TOKENIZACIÓN**: La cadena '{input_string}' contiene símbolos que no están en el alfabeto de la gramática.")
                                    st.warning(f"**Terminales válidos de la gramática**: {', '.join(sorted(grammar.T))}")
                                    st.info("La cadena debe contener solo símbolos que estén definidos como terminales en la gramática.")
                                else:
                                    if show_tokens:
                                        st.info(f"Tokens: {tokens}")
                                    
                                    parser = EarleyParser(grammar)
                                    accepted, tree = parser.parse(tokens)
                                    
                                    # Mostrar resultado de validación de manera clara
                                    st.markdown("### Resultado de la Validación")
                                    
                                    if accepted:
                                        st.success(f"**CADENA VÁLIDA**: '{input_string}' pertenece a la gramática")
                                        st.info("La cadena fue aceptada porque puede ser derivada usando las producciones de la gramática.")
                                        
                                        if tree and show_tree:
                                            st.markdown("### Árbol de Derivación")
                                            
                                            # Visualización con Graphviz
                                            try:
                                                graph = visualize_tree_dot(tree, grammar)
                                                if graph:
                                                    st.graphviz_chart(graph.source)
                                            except Exception as e:
                                                st.warning(f"No se pudo renderizar el gráfico: {e}")
                                            
                                            # Visualización textual
                                            with st.expander("Árbol en formato textual", expanded=False):
                                                tree_text = tree_to_text(tree)
                                                st.text(tree_text)
                                                st.download_button(
                                                    label="Descargar árbol (texto)",
                                                    data=tree_text,
                                                    file_name="tree.txt",
                                                    mime="text/plain",
                                                    key="download_tree_text"
                                                )
                                            
                                            # Descargar DOT
                                            dot_content = tree_to_dot(tree)
                                            st.download_button(
                                                label="Descargar árbol (DOT)",
                                                data=dot_content,
                                                file_name="tree.dot",
                                                mime="text/plain"
                                            )
                                    else:
                                        st.error(f"**CADENA INVÁLIDA**: '{input_string}' NO pertenece a la gramática")
                                        st.warning("La cadena fue rechazada porque no puede ser derivada usando las producciones de la gramática.")
                                        
                                        # Mostrar información útil para el usuario
                                        with st.expander("¿Por qué fue rechazada?", expanded=False):
                                            st.markdown("""
                                            Posibles razones:
                                            - La cadena no sigue las reglas de la gramática
                                            - Faltan o sobran símbolos
                                            - El orden de los símbolos no es válido
                                            - Los símbolos usados no están en el alfabeto de la gramática
                                            
                                            **Sugerencia**: Revisa las producciones de la gramática y verifica que la cadena pueda ser generada aplicando esas reglas.
                                            """)
                            
                        except Exception as e:
                            st.error(f"Error al parsear: {e}")
                            if st.checkbox("Mostrar detalles del error"):
                                st.exception(e)
    
    # Página: Generar Cadenas
    elif page == "Generar Cadenas":
        st.markdown("## Generar Cadenas Válidas")
        
        if not st.session_state.grammar:
            st.warning("Por favor, carga una gramática primero")
        else:
            grammar = st.session_state.grammar
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                count = st.number_input("Número de cadenas", min_value=1, max_value=100, value=10, key="gen_count")
            
            with col2:
                max_len = st.number_input("Longitud máxima", min_value=1, max_value=50, value=20, key="gen_max_len")
            
            with col3:
                max_expansions = st.number_input("Máx. expansiones", min_value=100, max_value=100000, 
                                                value=10000, step=1000, key="gen_max_exp")
            
            if st.button("Generar Cadenas", type="primary", use_container_width=True):
                with st.spinner("Generando cadenas..."):
                    try:
                        strings = generate_strings(grammar, count=count, max_len=max_len, 
                                                   max_expansions=max_expansions)
                        
                        if strings:
                            st.success(f"Generadas {len(strings)} cadenas")
                            
                            # Mostrar en columnas
                            cols = st.columns(min(5, len(strings)))
                            for i, s in enumerate(strings):
                                with cols[i % len(cols)]:
                                    st.code(s if s else "ε", language=None)
                            
                            # Descargar como texto
                            strings_text = "\n".join(f"{i+1}. {s}" for i, s in enumerate(strings))
                            st.download_button(
                                label="Descargar cadenas",
                                data=strings_text,
                                file_name="generated_strings.txt",
                                mime="text/plain"
                            )
                        else:
                            st.warning("No se pudieron generar cadenas. Intenta aumentar los límites.")
                    except Exception as e:
                        st.error(f"Error al generar cadenas: {e}")
                        if st.checkbox("Mostrar detalles del error"):
                            st.exception(e)
    
    # Página: Visualizar Árbol
    elif page == "Visualizar Árbol":
        st.markdown("## Visualizar Árbol de Derivación")
        
        if not st.session_state.grammar:
            st.warning("Por favor, carga una gramática primero")
        elif st.session_state.grammar.type != 2:
            st.warning("La visualización de árboles solo está disponible para gramáticas Tipo 2 (GLC)")
        else:
            grammar = st.session_state.grammar
            
            # Mostrar información de la gramática
            #st.info(f"**Gramática activa**: Tipo {grammar.type} | Símbolo inicial: {grammar.S} | Terminales: {', '.join(sorted(grammar.T))}")
            st.markdown("### Gramática Activa")

            # Información básica en columnas
            col_info1, col_info2, col_info3 = st.columns(3)

            with col_info1:
                st.info(f"**Tipo**: {grammar.type} ({'GLC' if grammar.type == 2 else 'Regular'})")

            with col_info2:
                st.info(f"**Símbolo inicial**: {grammar.S}")

            with col_info3:
                st.info(f"**Terminales**: {', '.join(sorted(grammar.T))}")

            # Mostrar producciones agrupadas por símbolo
            st.markdown("#### Producciones")

            # Agrupar producciones por símbolo no terminal
            productions_by_symbol = {}
            for prod in grammar.P:
                if prod.left not in productions_by_symbol:
                    productions_by_symbol[prod.left] = []
                right_str = ''.join(prod.right) if prod.right and prod.right != ['ε'] else 'ε'
                productions_by_symbol[prod.left].append(right_str)

            # Construir string con todas las producciones
            prods_list = []
            for i, symbol in enumerate(sorted(productions_by_symbol.keys()), 1):
                alternatives = ' | '.join(productions_by_symbol[symbol])
                prods_list.append(f"{i}. **{symbol}** → {alternatives}")

            # Mostrar en un info box con separador más visible
            productions_text = " &nbsp;&nbsp;-&nbsp;&nbsp; ".join(prods_list)
            st.info(productions_text)

            st.markdown("---")
            # Usar una key única basada en la gramática para que se resetee cuando cambia
            grammar_hash = hash((grammar.S, tuple(sorted(grammar.T)), len(grammar.P)))
            input_key = f"tree_input_{grammar_hash}"
            
            input_string = st.text_input(
                "Ingresa la cadena para generar el árbol",
                value="",
                key=input_key,
                help=f"La cadena debe contener solo símbolos de: {', '.join(sorted(grammar.T))}"
            )
            
            if st.button("Generar Árbol", type="primary", use_container_width=True):
                if not input_string:
                    st.warning("Por favor ingresa una cadena")
                else:
                    with st.spinner("Generando árbol..."):
                        try:
                            tokens = tokenize(input_string, grammar)
                            
                            # Validar que la tokenización fue exitosa
                            if tokens is None:
                                st.error(f"**ERROR DE TOKENIZACIÓN**: La cadena '{input_string}' contiene símbolos que no están en el alfabeto de la gramática.")
                                st.warning(f"**Terminales válidos de la gramática**: {', '.join(sorted(grammar.T))}")
                                st.info("La cadena debe contener solo símbolos que estén definidos como terminales en la gramática.")
                            else:
                                parser = EarleyParser(grammar)
                                accepted, tree = parser.parse(tokens)
                                
                                if accepted and tree:
                                    st.success(f"Árbol generado para: '{input_string}'")
                                    
                                    # Gráfico principal
                                    graph = visualize_tree_dot(tree, grammar)
                                    if graph:
                                        st.graphviz_chart(graph.source)
                                    
                                    # Información adicional
                                    col1, col2 = st.columns(2)
                                    
                                    with col1:
                                        st.markdown("### Representación Textual")
                                        tree_text = tree_to_text(tree)
                                        st.text(tree_text)
                                    
                                    with col2:
                                        st.markdown("### Exportar")
                                        dot_content = tree_to_dot(tree)
                                        st.download_button(
                                            label="Descargar DOT",
                                            data=dot_content,
                                            file_name="tree.dot",
                                            mime="text/plain"
                                        )
                                        
                                        st.caption("Usa Graphviz para convertir a PNG:")
                                        st.code("dot -Tpng tree.dot -o tree.png", language="bash")
                                else:
                                    st.error(f"**CADENA INVÁLIDA**: '{input_string}' NO pertenece a la gramática")
                                    st.warning("La cadena fue rechazada porque no puede ser derivada usando las producciones de la gramática.")
                        except Exception as e:
                            st.error(f"Error: {e}")
    
    # Página: Exportar
    elif page == "Exportar":
        st.markdown("## Exportar Gramática")
        
        if not st.session_state.grammar:
            st.warning("No hay gramática cargada para exportar")
        else:
            grammar = st.session_state.grammar
            
            st.markdown("### Vista Previa")
            display_grammar_info(grammar)
            
            st.markdown("### Descargar")
            
            # Exportar como JSON
            with tempfile.NamedTemporaryFile(delete=False, suffix='.json', mode='w', encoding='utf-8') as tmp_file:
                grammar.save_to_json(tmp_file.name)
                tmp_path = tmp_file.name
            
            # Leer el contenido después de cerrar el archivo
            try:
                with open(tmp_path, 'r', encoding='utf-8') as f:
                    json_content = f.read()
            finally:
                # Intentar eliminar el archivo temporal
                try:
                    os.unlink(tmp_path)
                except (OSError, PermissionError):
                    # Si no se puede eliminar (Windows a veces mantiene el archivo abierto),
                    # no es crítico, se eliminará más tarde
                    pass
            
            st.download_button(
                label="Descargar Gramática (JSON)",
                data=json_content,
                file_name="grammar.json",
                mime="application/json"
            )
            
            # Mostrar JSON
            with st.expander("Ver JSON", expanded=False):
                st.code(json_content, language="json")


if __name__ == "__main__":
    main()

