# ⌨️ Mecanografía en Terminal

> Aplicación de línea de comandos (CLI) para practicar y mejorar tu velocidad y precisión de escritura directamente desde la terminal, con interfaz visual basada en **arte ASCII**.

![Python](https://img.shields.io/badge/Python-3.x-blue?logo=python&logoColor=white)
![Interfaz](https://img.shields.io/badge/Interfaz-CLI%20%2F%20ASCII-black)

---

##  Inicio rápido

Ejecuta el script principal desde la raíz del proyecto para iniciar una sesión estándar:

```bash
python run.py
```

## Opciones de ejecución

Personaliza tu práctica utilizando los siguientes argumentos desde la terminal:

| Argumento | Descripción | Ejemplo |
| --- | --- | --- |
| `--no-backspace` | Deshabilita la tecla de retroceso para entrenar precisión sin correcciones. | `python run.py --no-backspace` |
| `--text "<frase>"` | Define un texto personalizado (soporta caracteres especiales como ñ y tildes). | `python run.py --text "Tu frase personalizada con ñ y tildes."` |

## Ejemplos combinados

```bash
# Modo estricto (sin retroceso) con frase personalizada
python run.py --no-backspace --text "El veloz murciélago hindú comía feliz cardillo y kiwi."
```