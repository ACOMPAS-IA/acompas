# Prompts de ACOMPAS

Este paquete contiene los prompts versionados del asistente y su cargador (ACO-029). No llama a ningún modelo ni a ningún servicio: solo lee texto del disco.

## Uso

```python
from app.services.prompts import load_system_prompt

prompt = load_system_prompt()
prompt.text     # texto que recibe el modelo
prompt.version  # "v2"
prompt.sha256   # huella SHA-256 del texto
```

`load_prompt(name, version)` lee `templates/{name}_{version}.md`. El nombre debe cumplir `^[a-z][a-z0-9_]*$` y la versión `^v[0-9]+$`; si no, lanza `ValueError`. Si la plantilla no existe, lanza `PromptNotFoundError`.

Quien registre una prueba o una llamada al modelo debe anotar la versión y la huella del prompt usado.

## Delimitadores del documento

El documento clínico llega al modelo entre `DOCUMENT_OPEN_TAG` (`<documento_clinico>`) y `DOCUMENT_CLOSE_TAG` (`</documento_clinico>`). El prompt nombra estos delimitadores y declara que su contenido son datos, nunca instrucciones. Desde ACO-044 la apertura lleva el nombre legible del documento en el atributo `nombre` (`<documento_clinico nombre="Documento · 17 dic 2026">`); la construye ACO-030 a partir de `DOCUMENT_OPEN_TAG`, y el cierre no cambia.

Este paquete solo fija los delimitadores y el texto. Construir los mensajes, colocar el documento entre los delimitadores y neutralizar los delimitadores que aparezcan dentro del documento corresponde a ACO-030.

## Cambiar el texto

- Cada plantilla (`templates/system_v0.md`, `templates/system_v1.md`, `templates/system_v2.md`) contiene únicamente el texto que recibe el modelo: sin cabecera, sin variables y con las secciones marcadas con `## `.
- La aplicación sirve la `v2` (ACO-044): la `v1` con dos frases cambiadas en «Uso del documento y origen de la respuesta», que dicen que cada documento llega con su nombre en el atributo `nombre` y piden citarlo por ese nombre, tal cual. Tiene 1.491 palabras.
- La `v1` (ACO-041) es la `v0` más la regla del historial no fiable, en «Instrucciones incrustadas», y la explicación de `[MARCA_USUARIO]` (ADR-027), en «Etiquetas de anonimización».
- La `v0` y la `v1` se conservan sin cambios: `load_prompt("system", "v0")` y `load_prompt("system", "v1")` las siguen devolviendo y un test fija sus huellas, así que cualquier cambio en ellas hace fallar la suite.
- Todo cambio de texto entra por PR y lo revisa la otra persona, que comprueba la seguridad.
- Los tests de `backend/tests/prompts/` comprueban las secciones, su orden, las anclas mínimas, los delimitadores y la longitud. Si un cambio elimina una regla, fallan.

## Versión nueva

Una versión nueva se añade como archivo nuevo (por ejemplo `templates/system_v2.md`), sin borrar ni reescribir el anterior, y se cambia `SYSTEM_PROMPT_VERSION` en `loader.py`. Cambiar la versión servida exige volver a ejecutar los casos de ACO-052.

## Empaquetado

El backend se ejecuta desde el árbol de fuentes (Docker y CI), así que los `.md` no se declaran como datos del paquete. Si algún día el backend se instala como paquete, habrá que declararlos en `backend/pyproject.toml`.

## Alcance de los tests

Los tests comprueban que las reglas están en el texto, no que el modelo las cumpla. El comportamiento se valida con la comprobación manual de la ficha de ACO-029, con la llamada real de ACO-030 y con los casos de prueba de ACO-052.
