"""
Interfaz gráfica web para el Analizador Sintáctico y Generador de Lenguajes.
Desarrollada con Streamlit para una experiencia de usuario moderna y atractiva.
"""

import streamlit as st
import json
import tempfile
import os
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
        st.markdown("## Bienvenido al Analizador Sintáctico")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("""
            ### Características
            
            - **Parser Tipo 3**: Gramáticas regulares usando autómatas finitos (NFA)
            - **Parser Tipo 2**: Gramáticas libres de contexto usando algoritmo de Earley
            - **Generador de Cadenas**: BFS para generar las primeras N cadenas válidas
            - **Visualización**: Árboles de derivación en formato DOT y textual
            - **Persistencia**: Guardar y cargar gramáticas en formato JSON
            
            ### Inicio Rápido
            
            1. Ve a **"Cargar Gramática"** y selecciona un archivo JSON
            2. Usa **"Parsear Cadena"** para verificar si una cadena es válida
            3. Genera cadenas automáticamente con **"Generar Cadenas"**
            4. Visualiza árboles de derivación en **"Visualizar Árbol"**
            """)
        
        with col2:
            st.markdown("""
            ### Ejemplos Incluidos
            
            El proyecto incluye varios ejemplos de gramáticas:
            
            - `grammar_type2.json`: Expresiones aritméticas (GLC)
            - `grammar_type2_palindrome.json`: Palíndromos (GLC)
            - `grammar_type3.json`: Lenguaje regular a*b+
            - `grammar_type3_simple.json`: Lenguaje regular a*
            
            ### Tecnologías
            
            - **Python 3.10+**
            - **Streamlit** para la interfaz web
            - **Graphviz** para visualización de árboles
            - **Algoritmo de Earley** para parsing GLC
            - **NFA/DFA** para parsing regular
            """)
        
        if st.session_state.grammar:
            st.markdown("---")
            st.markdown("### Gramática Actualmente Cargada")
            display_grammar_info(st.session_state.grammar)
    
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
                        st.success(f"Gramática cargada desde {selected_example}")
            
            st.markdown("---")
            st.markdown("**O carga tu propio archivo:**")
            uploaded_file = st.file_uploader("Selecciona un archivo JSON", type=['json'])
            
            if uploaded_file is not None:
                # Guardar temporalmente
                with tempfile.NamedTemporaryFile(delete=False, suffix='.json', mode='w') as tmp_file:
                    tmp_file.write(uploaded_file.read().decode('utf-8'))
                    tmp_path = tmp_file.name
                
                grammar = load_grammar_from_file(tmp_path)
                if grammar:
                    st.session_state.grammar = grammar
                    st.success("Gramática cargada exitosamente")
                
                os.unlink(tmp_path)
        
        with tab2:
            st.markdown("### Crear gramática manualmente")
            st.info("Esta funcionalidad permite crear una gramática paso a paso")
            
            grammar_type = st.selectbox("Tipo de gramática", [2, 3], 
                                       format_func=lambda x: f"Tipo {x} ({'GLC' if x == 2 else 'Regular'})")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("#### No Terminales")
                nt_input = st.text_input("Ingresa no terminales separados por comas", 
                                        value="S,E,T,F", key="nt_input")
                non_terminals = [nt.strip() for nt in nt_input.split(",") if nt.strip()]
                st.write(f"No terminales: {non_terminals}")
            
            with col2:
                st.markdown("#### Terminales")
                t_input = st.text_input("Ingresa terminales separados por comas", 
                                       value="+,*,(,),id", key="t_input")
                terminals = [t.strip() for t in t_input.split(",") if t.strip()]
                st.write(f"Terminales: {terminals}")
            
            start_symbol = st.selectbox("Símbolo inicial", non_terminals if non_terminals else ["S"], 
                                        key="start_symbol")
            
            st.markdown("#### Producciones")
            st.caption("Formato: A -> aB | a | ε (una por línea)")
            
            productions_text = st.text_area(
                "Ingresa las producciones",
                value="S -> E\nE -> E+T | T\nT -> T*F | F\nF -> (E) | id",
                height=150,
                key="prods_text"
            )
            
            if st.button("Crear Gramática", key="create_grammar"):
                try:
                    P = []
                    for line in productions_text.strip().split('\n'):
                        if '->' in line:
                            left, right = line.split('->', 1)
                            left = left.strip()
                            for alt in right.split('|'):
                                alt = alt.strip()
                                if alt == 'ε' or alt == '':
                                    right_list = ['ε']
                                else:
                                    right_list = [s.strip() for s in alt.split() if s.strip()]
                                P.append(Production(left=left, right=right_list))
                    
                    grammar = Grammar(
                        N=set(non_terminals),
                        T=set(terminals),
                        P=P,
                        S=start_symbol,
                        type=grammar_type
                    )
                    
                    st.session_state.grammar = grammar
                    st.success("Gramática creada exitosamente")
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
                        st.success("Gramática cargada desde JSON")
        
        # Mostrar gramática cargada
        if st.session_state.grammar:
            st.markdown("---")
            st.markdown("### Gramática Cargada")
            display_grammar_info(st.session_state.grammar)
    
    # Página: Parsear Cadena
    elif page == "Parsear Cadena":
        st.markdown("## Parsear Cadena")
        
        if not st.session_state.grammar:
            st.warning("Por favor, carga una gramática primero en la sección 'Cargar Gramática'")
        else:
            grammar = st.session_state.grammar
            
            col1, col2 = st.columns([2, 1])
            
            with col1:
                input_string = st.text_input(
                    "Ingresa la cadena a parsear",
                    value="id + id * id" if grammar.type == 2 else "aabbb",
                    key="parse_input"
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
                                
                                if accepted:
                                    st.success(f"**Cadena ACEPTADA**: '{input_string}'")
                                    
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
                                    st.error(f"**Cadena RECHAZADA**: '{input_string}'")
                            
                            elif grammar.type == 2:
                                # Parser tipo 2
                                tokens = tokenize(input_string, grammar)
                                
                                if show_tokens:
                                    st.info(f"Tokens: {tokens}")
                                
                                parser = EarleyParser(grammar)
                                accepted, tree = parser.parse(tokens)
                                
                                if accepted:
                                    st.success(f"**Cadena ACEPTADA**: '{input_string}'")
                                    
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
                                            st.code(tree_text, language=None)
                                        
                                        # Descargar DOT
                                        dot_content = tree_to_dot(tree)
                                        st.download_button(
                                            label="Descargar árbol (DOT)",
                                            data=dot_content,
                                            file_name="tree.dot",
                                            mime="text/plain"
                                        )
                                else:
                                    st.error(f"**Cadena RECHAZADA**: '{input_string}'")
                            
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
            input_string = st.text_input(
                "Ingresa la cadena para generar el árbol",
                value="id + id * id",
                key="tree_input"
            )
            
            if st.button("Generar Árbol", type="primary", use_container_width=True):
                if not input_string:
                    st.warning("Por favor ingresa una cadena")
                else:
                    with st.spinner("Generando árbol..."):
                        try:
                            tokens = tokenize(input_string, grammar)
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
                                    st.code(tree_text, language=None)
                                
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
                                st.error(f"La cadena '{input_string}' no es válida")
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
            with tempfile.NamedTemporaryFile(delete=False, suffix='.json', mode='w') as tmp_file:
                grammar.save_to_json(tmp_file.name)
                with open(tmp_file.name, 'r') as f:
                    json_content = f.read()
                os.unlink(tmp_file.name)
            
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

