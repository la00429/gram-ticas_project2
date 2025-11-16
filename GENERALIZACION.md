# Generalización del Proyecto

Este documento explica cómo el proyecto está diseñado para funcionar con **cualquier gramática válida**, no solo con ejemplos específicos.

## Principios de Diseño

### 1. Sin Asunciones Hardcodeadas

El código **no asume**:
- Nombres específicos de símbolos (S, E, T, F, etc.)
- Terminales específicos (+, *, id, etc.)
- Estructura específica de producciones
- Longitud de terminales (acepta tanto caracteres simples como tokens multi-carácter)

### 2. Validación Dinámica

Todas las validaciones se basan en:
- Los conjuntos N y T proporcionados por el usuario
- Las producciones definidas dinámicamente
- La estructura de la gramática, no valores específicos

## Componentes Generalizados

### Parser Tipo 2 (Earley)

**Funciona con cualquier GLC válida:**

- ✅ **Cualquier número de no terminales**: No hay límite en el tamaño de N
- ✅ **Cualquier alfabeto de terminales**: Acepta cualquier conjunto T
- ✅ **Cualquier estructura de producciones**: 
  - Recursión izquierda: `E -> E + T`
  - Recursión derecha: `E -> T + E`
  - Ambas: `E -> E + E`
- ✅ **Producciones ε**: Maneja `A -> ε` correctamente
- ✅ **Terminales multi-carácter**: Funciona con `"id"`, `"while"`, `"=="`, etc.
- ✅ **Gramáticas ambiguas**: Detecta y maneja ambigüedad

**Ejemplo de gramática completamente diferente:**
```json
{
  "type": 2,
  "N": ["PROG", "STMT", "EXPR", "VAR"],
  "T": ["if", "then", "else", "=", "x", "y", "z"],
  "S": "PROG",
  "P": [
    {"left": "PROG", "right": ["STMT"]},
    {"left": "STMT", "right": ["if", "EXPR", "then", "STMT"]},
    {"left": "STMT", "right": ["VAR", "=", "EXPR"]},
    {"left": "EXPR", "right": ["VAR"]},
    {"left": "VAR", "right": ["x"]},
    {"left": "VAR", "right": ["y"]},
    {"left": "VAR", "right": ["z"]}
  ]
}
```

### Parser Tipo 3 (NFA)

**Funciona con cualquier gramática regular válida:**

- ✅ **Formas derechas**: `A -> aB`, `A -> a`
- ✅ **Formas izquierdas**: `A -> Ba`, `A -> a`
- ✅ **Producciones ε**: `A -> ε`
- ✅ **Cualquier alfabeto**: No restringido a {a, b} o similares
- ✅ **Validación automática**: Rechaza gramáticas que no son regulares

**Ejemplo de gramática regular diferente:**
```json
{
  "type": 3,
  "N": ["NUM", "DIGIT"],
  "T": ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"],
  "S": "NUM",
  "P": [
    {"left": "NUM", "right": ["DIGIT", "NUM"]},
    {"left": "NUM", "right": ["DIGIT"]},
    {"left": "DIGIT", "right": ["0"]},
    {"left": "DIGIT", "right": ["1"]},
    {"left": "DIGIT", "right": ["2"]}
    // ... más dígitos
  ]
}
```

### Tokenizador Generalizado

**Estrategia adaptativa:**

1. **Terminales de un carácter**: Si todos los terminales son de longitud 1, separa carácter por carácter
2. **Terminales multi-carácter**: Usa **longest match** (greedy matching) para evitar ambigüedades
3. **Manejo de substrings**: Si `"id"` y `"i"` están en T, siempre prefiere `"id"` (más largo)

**Ejemplos:**
- Terminales: `{"a", "b"}` → `"ab"` → `['a', 'b']`
- Terminales: `{"id", "i", "d", "+"}` → `"id+i"` → `['id', '+', 'i']` (no `['i', 'd', '+', 'i']`)
- Terminales: `{"if", "then", "else"}` → `"ifthen"` → `['if', 'then']`

### Generador BFS

**Funciona con cualquier gramática:**

- ✅ **Sin límites en estructura**: Funciona con cualquier conjunto de producciones
- ✅ **Manejo de recursión**: Detecta y evita loops infinitos
- ✅ **Ordenamiento por longitud**: Garantiza cadenas más cortas primero
- ✅ **Producciones ε**: Maneja correctamente `A -> ε`

**Características:**
- Usa `seen` set para evitar estados duplicados
- Límite de longitud configurable (`max_len`)
- Límite de expansiones para evitar loops (`max_expansions`)
- Leftmost derivation (expande el primer no terminal encontrado)

### Validación Robusta

**Validaciones generales (no específicas):**

1. **N y T disjuntos**: Verifica que no haya símbolos en común
2. **S en N**: El símbolo inicial debe estar en los no terminales
3. **Producciones válidas**: Todos los símbolos en producciones deben estar en N ∪ T ∪ {ε}
4. **Tipo 3**: Valida forma de gramática regular (pero acepta cualquier alfabeto)

## Casos de Uso Generales

### Gramática de Expresiones Booleanas
```json
{
  "type": 2,
  "N": ["EXPR", "TERM", "FACTOR"],
  "T": ["and", "or", "not", "true", "false", "(", ")"],
  "S": "EXPR",
  "P": [
    {"left": "EXPR", "right": ["EXPR", "or", "TERM"]},
    {"left": "EXPR", "right": ["TERM"]},
    {"left": "TERM", "right": ["TERM", "and", "FACTOR"]},
    {"left": "TERM", "right": ["FACTOR"]},
    {"left": "FACTOR", "right": ["not", "FACTOR"]},
    {"left": "FACTOR", "right": ["(", "EXPR", ")"]},
    {"left": "FACTOR", "right": ["true"]},
    {"left": "FACTOR", "right": ["false"]}
  ]
}
```

### Gramática de Palabras con Patrón
```json
{
  "type": 3,
  "N": ["WORD", "VOWEL", "CONSONANT"],
  "T": ["a", "e", "i", "o", "u", "b", "c", "d", "f", "g"],
  "S": "WORD",
  "P": [
    {"left": "WORD", "right": ["CONSONANT", "VOWEL", "WORD"]},
    {"left": "WORD", "right": ["CONSONANT", "VOWEL"]},
    {"left": "VOWEL", "right": ["a"]},
    {"left": "VOWEL", "right": ["e"]},
    {"left": "CONSONANT", "right": ["b"]}
    // ... más producciones
  ]
}
```

## Garantías de Generalización

1. **No hay valores hardcodeados**: Todo se lee de la gramática proporcionada
2. **Algoritmos generales**: Earley y NFA funcionan para cualquier gramática válida de su tipo
3. **Validación estricta**: Rechaza gramáticas inválidas, pero acepta cualquier válida
4. **Interfaz flexible**: Permite definir cualquier gramática a través de JSON o UI
5. **Sin límites artificiales**: No hay restricciones en tamaño de N, T, o número de producciones

## Conclusión

El proyecto está diseñado desde cero para ser **completamente general**. Los ejemplos proporcionados (`grammar_type2.json`, etc.) son solo casos de prueba, pero el sistema funciona igualmente bien con cualquier gramática válida que el usuario defina.

