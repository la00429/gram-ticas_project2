# Analizador Sintáctico (Parser) y Generador de Lenguajes

## Gramáticas Tipo 2 (GLC) y Tipo 3 (Regulares)

Este proyecto implementa un analizador sintáctico completo para gramáticas formales de Tipo 2 (Gramáticas Libres de Contexto - GLC) y Tipo 3 (Gramáticas Regulares), junto con un generador de cadenas válidas y visualización de árboles de derivación.

## Características

- ✅ **Parser para Gramáticas Tipo 3 (Regulares)**: Implementado usando autómatas finitos (NFA)
- ✅ **Parser para Gramáticas Tipo 2 (GLC)**: Implementado usando el algoritmo de Earley
- ✅ **Generador de cadenas**: BFS para generar las primeras N cadenas válidas ordenadas por longitud
- ✅ **Visualización de árboles**: Exportación a formato DOT (Graphviz) y visualización textual
- ✅ **Persistencia**: Guardar y cargar gramáticas en formato JSON
- ✅ **CLI completa**: Interfaz de línea de comandos para todas las funcionalidades
- ✅ **Interfaz Gráfica Web**: Interfaz moderna y atractiva desarrollada con Streamlit

## Requisitos

- Python 3.10 o superior
- Graphviz (para visualizar árboles en formato PNG)

### Instalación de Graphviz

**Windows:**
```bash
# Opción 1: Descargar desde https://graphviz.org/download/
# Opción 2: Usar chocolatey
choco install graphviz
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get install graphviz
```

**macOS:**
```bash
brew install graphviz
```

## Instalación

1. Clonar o descargar el repositorio

2. Crear un entorno virtual (recomendado):
```bash
python -m venv venv
```

3. Activar el entorno virtual:

**Windows:**
```bash
venv\Scripts\activate
```

**Linux/macOS:**
```bash
source venv/bin/activate
```

4. Instalar dependencias:
```bash
pip install -r requirements.txt
```

## Uso

### Interfaz Gráfica Web (Recomendado)

La forma más fácil de usar el proyecto es a través de la interfaz web interactiva:

```bash
# Instalar dependencias (si no lo has hecho)
pip install -r requirements.txt

# Ejecutar la interfaz
streamlit run app.py
```

O usar los scripts incluidos(recomendado):

**Windows:**
```bash
run_app.bat
```

**Linux/macOS:**
```bash
chmod +x run_app.sh
./run_app.sh
```

La interfaz web incluye:
- **Inicio**: Información general y estado de la gramática
- **Cargar Gramática**: Cargar desde archivo, crear manualmente o desde JSON
- **Parsear Cadena**: Verificar si una cadena es válida con visualización del árbol
- **Generar Cadenas**: Generar automáticamente las primeras N cadenas válidas
- **Visualizar Árbol**: Visualización interactiva de árboles de derivación
- **Exportar**: Descargar gramáticas y resultados

**Características de la interfaz:**
- Diseño moderno y profesional con colores personalizados
- Interfaz responsive que se adapta a diferentes tamaños de pantalla
- Visualización interactiva de árboles de derivación con Graphviz
- Métricas y estadísticas en tiempo real
- Descarga de resultados (DOT, JSON, texto)
- Fácil de usar con navegación intuitiva

### Interfaz de Línea de Comandos (CLI)

#### 1. Cargar una gramática

```bash
python -m src.cli load examples/grammar_type2.json
```

#### 2. Parsear una cadena

```bash
# Después de cargar una gramática
python -m src.cli parse "id + id * id"
```

Para guardar el árbol en formato DOT:
```bash
python -m src.cli parse "id + id * id" --output tree.dot
```

#### 3. Generar cadenas válidas

```bash
python -m src.cli gen --count 10 --max-len 20
```

#### 4. Generar árbol de derivación

```bash
python -m src.cli tree --input "id+id" --out tree.dot
```

#### 5. Exportar gramática

```bash
python -m src.cli export --output mi_gramatica.json
```

### Visualizar árboles con Graphviz

Después de generar un archivo `.dot`:

```bash
dot -Tpng tree.dot -o tree.png
```

## Formato JSON de Gramática

Las gramáticas se representan en formato JSON con la siguiente estructura:

```json
{
  "type": 2,
  "N": ["S", "E", "T", "F"],
  "T": ["+", "*", "(", ")", "id"],
  "S": "S",
  "P": [
    {"left": "S", "right": ["E"]},
    {"left": "E", "right": ["E", "+", "T"]},
    {"left": "E", "right": ["T"]},
    {"left": "T", "right": ["T", "*", "F"]},
    {"left": "T", "right": ["F"]},
    {"left": "F", "right": ["(", "E", ")"]},
    {"left": "F", "right": ["id"]}
  ]
}
```

### Campos

- `type`: Tipo de gramática (2 para GLC, 3 para Regular)
- `N`: Lista de no terminales
- `T`: Lista de terminales
- `S`: Símbolo inicial
- `P`: Lista de producciones, cada una con:
  - `left`: Lado izquierdo (no terminal)
  - `right`: Lado derecho (lista de símbolos, puede incluir `["ε"]` para producción vacía)

### Ejemplos de Gramáticas

El directorio `examples/` contiene varios ejemplos:

- `grammar_type2.json`: Expresiones aritméticas (GLC)
- `grammar_type2_palindrome.json`: Palíndromos (GLC)
- `grammar_type3.json`: Lenguaje regular a*b+
- `grammar_type3_simple.json`: Lenguaje regular a*

## Tests

Ejecutar todos los tests:

```bash
pytest tests/
```

Ejecutar tests específicos:

```bash
pytest tests/test_parsers.py
pytest tests/test_grammars.py
pytest tests/test_generator.py
```

## Estructura del Proyecto

```
parser-project/
├── src/
│   ├── __init__.py
│   ├── grammar.py          # Clases Grammar y Production
│   ├── parser_type3.py     # Parser para gramáticas regulares
│   ├── parser_type2.py     # Parser Earley para GLC
│   ├── generator.py        # Generador de cadenas (BFS)
│   ├── treeviz.py          # Visualización de árboles
│   ├── utils.py            # Utilidades (tokenización, etc.)
│   └── cli.py              # Interfaz de línea de comandos
├── tests/
│   ├── test_grammars.py
│   ├── test_parsers.py
│   └── test_generator.py
├── examples/
│   ├── grammar_type2.json
│   ├── grammar_type2_palindrome.json
│   ├── grammar_type3.json
│   └── grammar_type3_simple.json
├── requirements.txt
└── README.md
```

## Decisiones Técnicas

### Parser Tipo 2: Algoritmo de Earley

Se eligió el algoritmo de Earley sobre CYK por las siguientes razones:

- ✅ Maneja cualquier CFG sin necesidad de convertir a CNF
- ✅ Soporta recursión izquierda nativamente
- ✅ Maneja producciones ε sin transformaciones adicionales
- ✅ Complejidad O(n³) en el peor caso (similar a CYK)
- ✅ Más simple de implementar y mantener

### Parser Tipo 3: NFA con cierre ε

- Implementación de autómata finito no determinista con transiciones ε
- Simulación directa sobre la cadena de entrada
- Soporta gramáticas regulares derechas e izquierdas (con validación)

### Generador: BFS

- Búsqueda en amplitud garantiza cadenas ordenadas por longitud
- Prevención de loops mediante:
  - Set de estados vistos (`seen`)
  - Límite de longitud máxima (`max_len`)
  - Límite de expansiones (`max_expansions`)

## Casos Especiales

### Manejo de ε (épsilon)

- Representado como `["ε"]` en el JSON
- En el parser, se trata como producción vacía
- En el generador, se elimina el no terminal sin reemplazo

### Ambigüedad

El parser de Earley puede detectar gramáticas ambiguas (múltiples derivaciones). La implementación actual retorna la primera derivación encontrada. Para obtener todas las derivaciones, se requeriría una modificación adicional.

### Recursión Izquierda

El algoritmo de Earley maneja recursión izquierda sin problemas, a diferencia de parsers recursivos descendentes.

## Ejemplos de Uso Completo

### Ejemplo 1: Parsear expresión aritmética

```bash
# Cargar gramática
python -m src.cli load examples/grammar_type2.json

# Parsear cadena
python -m src.cli parse "id + id * id" --output expr.dot

# Visualizar
dot -Tpng expr.dot -o expr.png
```

### Ejemplo 2: Generar palíndromos

```bash
# Cargar gramática de palíndromos
python -m src.cli load examples/grammar_type2_palindrome.json

# Generar 10 palíndromos
python -m src.cli gen --count 10
```

### Ejemplo 3: Verificar cadena regular

```bash
# Cargar gramática regular
python -m src.cli load examples/grammar_type3.json

# Verificar si "aabbb" es válida
python -m src.cli parse "aabbb"
```

## Generalización

**IMPORTANTE**: Este proyecto está diseñado para funcionar con **cualquier gramática válida**, no solo con los ejemplos proporcionados. Los ejemplos (`grammar_type2.json`, etc.) son solo casos de prueba.

Para más detalles sobre cómo el proyecto garantiza la generalización, consulta [GENERALIZACION.md](GENERALIZACION.md).

### Características de Generalización

El proyecto está diseñado para funcionar con **cualquier gramática válida**, no solo con ejemplos específicos:

- **Parser Tipo 2 (Earley)**: Funciona con cualquier GLC, incluyendo:
  - Recursión izquierda y derecha
  - Producciones ε
  - Gramáticas ambiguas
  - Cualquier número de no terminales y terminales
  - Terminales de cualquier longitud (no solo caracteres simples)

- **Parser Tipo 3 (NFA)**: Funciona con cualquier gramática regular:
  - Formas derechas e izquierdas
  - Producciones ε
  - Cualquier alfabeto de terminales

- **Tokenizador Generalizado**: 
  - Maneja terminales de un carácter y multi-carácter
  - Usa longest match para evitar ambigüedades
  - Funciona con cualquier conjunto de terminales

- **Generador BFS**: 
  - Funciona con cualquier gramática (Tipo 2 o 3)
  - Genera cadenas ordenadas por longitud
  - Maneja recursión y loops infinitos

- **Validación Robusta**:
  - Valida que N y T sean disjuntos
  - Verifica que todas las producciones usen símbolos válidos
  - Valida forma de gramáticas regulares (Tipo 3)
  - Acepta cualquier símbolo válido (letras, números, caracteres especiales)

## Limitaciones Conocidas

- El generador puede no encontrar todas las cadenas si hay límites muy restrictivos
- El tokenizador requiere que los terminales estén correctamente definidos en la gramática
- Para gramáticas ambiguas, se muestra una sola derivación (la primera encontrada)

## Contribuciones

Este proyecto fue desarrollado como parte de un trabajo académico sobre lenguajes formales y compiladores.

## Licencia

Este proyecto es de uso educativo.

