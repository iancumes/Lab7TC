# Lab7TC

Descripción
-----------
Proyecto de laboratorio (Trabajo Catedra) que implementa herramientas para el análisis y procesamiento de expresiones regulares y gramáticas libres de contexto (CFG). El script principal `main-1.py` soporta dos modos:

- Modo REGEX: convierte una expresión regular infija a notación postfix (Shunting Yard), construye un AFN (Thompson), convierte a AFD por subconjuntos, minimiza el AFD y permite simular cadenas; puede generar imágenes (PNG) de los autómatas si Graphviz está disponible.
- Modo GRAMÁTICA: carga una gramática desde un archivo, valida su sintaxis, calcula símbolos anulables y elimina producciones epsilon mostrando los pasos (opcionalmente con detalle).

Características principales
-------------------------

- Conversión infix -> postfix con pasos (algoritmo Shunting Yard).
- Construcción de AFN por Thompson y simulación.
- Conversión AFN -> AFD (subconjuntos), completado y minimización de AFD.
- Dibujo opcional de AFN/AFD/AFD minimizado en PNG usando Graphviz (binding o CLI `dot`).
- Carga y validación de gramáticas en formato textual, detección de producciones inválidas y eliminación de producciones epsilon con pasos intermedios.

Requisitos
----------

- Python 3.9 o superior.
- Dependencias Python (ver `requirements.txt`). Por ejemplo:

```bash
pip install -r requirements.txt
```

- (Opcional) Graphviz (CLI) para generar imágenes si no se usa el binding de Python:

```bash
# En Debian/Ubuntu
sudo apt-get install graphviz
```

Instalación
-----------

1. Clona o descarga el repositorio.
2. Crea un entorno virtual (recomendado) y activa:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Uso
---

Ejemplos de uso del script principal `main-1.py`:

Modo REGEX (simulación y generación de autómatas)

```bash
python3 main-1.py -r "(a|b)*abb(a|b)*" -w "babbaaaaa" -o out
# O usando un archivo con expresiones
python3 main-1.py -f expresiones.txt -w "babbaaaaa" -o out
```

Notas:
- El parámetro `-r` recibe una expresión regular en infija.
- `-f` carga expresiones desde un archivo (una por línea).
- `-w` especifica la cadena a probar sobre el autómata.
- `-o` indica prefijo/directorio de salida para imágenes y reportes.

Modo GRAMÁTICA (análisis y eliminación de ε-producciones)

```bash
python3 main-1.py -g g1.txt --steps
python3 main-1.py -g g2.txt --steps
```

- `-g` indica el archivo que contiene la gramática (una producción por línea).
- `--steps` muestra los pasos intermedios (símbolos anulables, transformaciones, etc.).

Ejemplos de archivos de gramática
--------------------------------

En el directorio del proyecto hay ejemplos incluidos:

- `g1.txt` (gramática válida):

```
S -> 0A0 | 1B1 | BB
A -> C
B -> S | A
C -> S | ε
```

- `g2.txt` (gramática válida, incluye ε-producciones y producciones más complejas):

```
S -> aAa | bBb | ε
A -> C | a
B -> C | b
C -> CDE | ε
D -> A | B | ab
```

- `g1_bad.txt` (ejemplo de gramática inválida):

```
S -> 0A0 | 1B1 | BB
A -> C
B -> S | A
c -> S
```

`g1_bad.txt` demuestra un caso inválido de formato: contiene una producción con símbolo no terminal en minúscula (`c -> S`), lo que no cumple con la convención de no terminales que usa el validador del script. Al ejecutar `main-1.py -g g1_bad.txt` el programa debe reportar error de sintaxis en la producción.

Estructura de archivos
----------------------

- `main-1.py` : script principal con las funcionalidades de regex y gramática.
- `requirements.txt` : dependencias Python.
- `g1.txt`, `g2.txt`, `g1_bad.txt` : ejemplos de gramáticas.
- `g1.txt` y `g2.txt` son gramáticas corregidas y válidas; `g1_bad.txt` muestra un caso de error para pruebas.

Consejos y notas
----------------

- Si no se generan imágenes, asegúrate de tener `graphviz` instalado o el binding de Python (`graphviz` en `requirements.txt`).
- El script intenta usar primero el binding de Python para Graphviz; si falla, usa el comando `dot` si está disponible.

Cómo contribuir
---------------

1. Haz un fork del repositorio.
2. Crea una rama con tu mejora: `git checkout -b feature/nombre`.
3. Añade pruebas mínimas si modificas comportamiento crítico.
4. Abre un pull request describiendo los cambios.

Licencia
--------

Este repositorio no incluye una licencia explícita en el árbol. Para facilitar el uso educativo, puedes considerar añadir una licencia como MIT o GPL según tus preferencias. Si quieres que añada una licencia específica, indícamela y la agrego.

Contacto
-------

Si necesitas más documentación, ejemplos adicionales o que adapte el README a un formato específico (inglés, PDF, presentación), dime qué prefieres y lo preparo.


Link del video
-------

https://youtu.be/ga41CIczsIM
