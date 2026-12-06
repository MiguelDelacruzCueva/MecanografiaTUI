"""Diccionarios en español e inglés y colección de citas para práctica."""

import random

SPANISH_WORDS: tuple[str, ...] = (
    "el", "la", "de", "que", "y", "en", "un", "ser", "se", "no",
    "haber", "por", "con", "su", "para", "como", "estar", "tener", "le", "lo",
    "todo", "pero", "más", "hacer", "poder", "decir", "este", "ir", "otro", "ese",
    "si", "me", "ya", "ver", "porque", "dar", "cuando", "muy", "sin", "vez",
    "mucho", "saber", "qué", "sobre", "mi", "alguno", "mismo", "yo", "también", "hasta",
    "año", "años", "dos", "querer", "entre", "así", "primero", "desde", "grande", "eso",
    "ni", "nos", "llegar", "pasar", "tiempo", "ella", "sí", "día", "días", "uno",
    "bien", "poco", "deber", "entonces", "poner", "cosa", "tanto", "hombre", "parecer", "nuestro",
    "tan", "donde", "ahora", "parte", "después", "vida", "quedar", "siempre", "creer", "hablar",
    "llevar", "dejar", "nada", "cada", "seguir", "menos", "nuevo", "encontrar", "algo", "solo",
    "salir", "volver", "tomar", "conocer", "vivir", "sentir", "tratar", "mirar", "contar", "empezar",
    "esperar", "buscar", "existir", "entrar", "trabajar", "escribir", "perder", "producir", "ocurrir", "entender",
    "pedir", "recibir", "recordar", "terminar", "permitir", "aparecer", "conseguir", "comenzar", "servir", "sacar",
    "necesitar", "mantener", "resultar", "leer", "caer", "cambiar", "presentar", "crear", "abrir", "considerar",
    "mañana", "español", "niño", "corazón", "música", "página", "rápido", "fácil", "difícil", "información",
    "acción", "camión", "canción", "árbol", "café", "teléfono", "último", "próximo", "número", "público",
    "sueño", "otoño", "montaña", "pequeño", "compañero", "enseñar", "diseño", "señal", "además", "quizás",
)

ENGLISH_WORDS: tuple[str, ...] = (
    "the", "be", "to", "of", "and", "a", "in", "that", "have", "it",
    "for", "not", "on", "with", "he", "as", "you", "do", "at", "this",
    "but", "his", "by", "from", "they", "we", "say", "her", "she", "or",
    "an", "will", "my", "one", "all", "would", "there", "their", "what", "so",
    "up", "out", "if", "about", "who", "get", "which", "go", "me", "when",
    "make", "can", "like", "time", "no", "just", "him", "know", "take", "people",
    "into", "year", "your", "good", "some", "could", "them", "see", "other", "than",
    "then", "now", "look", "only", "come", "its", "over", "think", "also", "back",
    "after", "use", "two", "how", "our", "work", "first", "well", "way", "even",
    "new", "want", "because", "any", "these", "give", "day", "most", "us", "write",
    "read", "learn", "build", "code", "type", "speed", "focus", "skill", "practice", "steady",
    "rhythm", "simple", "clean", "fast", "clear", "modern", "system", "screen", "window", "keyboard",
    "letter", "word", "phrase", "number", "result", "history", "progress", "memory", "always", "never",
    "small", "large", "great", "little", "world", "hand", "place", "right", "still", "should",
    "while", "found", "every", "change", "point", "study", "answer", "second", "minute", "better",
)

SPANISH_QUOTES: tuple[str, ...] = (
    "La práctica constante convierte el esfuerzo diario en un hábito natural y preciso.",
    "No importa qué tan despacio avances, siempre y cuando no te detengas en el camino.",
    "Escribir con fluidez nace de mantener un ritmo tranquilo antes de buscar mayor velocidad.",
    "Cada error detectado a tiempo es una oportunidad directa para entrenar tus dedos con precisión.",
    "La disciplina supera al talento cuando el talento decide descansar antes de terminar la tarea.",
    "En la programación y en la mecanografía, la claridad y la constancia valen más que la prisa.",
    "El rápido murciélago hindú comía feliz cardillo y kiwi mientras la cigüeña tocaba el saxofón.",
    "Aprender a escribir sin mirar el teclado libera tu mente para pensar únicamente en las ideas.",
)

ENGLISH_QUOTES: tuple[str, ...] = (
    "Slow is smooth, and smooth becomes fast once your hands learn the exact rhythm.",
    "Typing accuracy builds the foundation that lets high speed happen without tension.",
    "Simplicity is prerequisite to reliability, both in clean code and in clear writing.",
    "Small daily habits compound into remarkable results when you measure your progress.",
    "The quick brown fox jumps over the lazy dog while keeping steady posture and focus.",
    "Consistency beats intensity whenever you are training muscle memory at the keyboard.",
    "First solve the problem carefully, then write the code cleanly from start to finish.",
    "Good tools disappear beneath your fingertips so your attention stays on the work.",
)


def get_word_bank(language: str) -> tuple[str, ...]:
    """Devuelve el diccionario de palabras para el idioma indicado ('es' o 'en')."""
    if language == "en":
        return ENGLISH_WORDS
    return SPANISH_WORDS


def generate_words_text(
    language: str,
    count: int,
    rng: random.Random | None = None,
    avoid_first: str | None = None,
) -> str:
    """Genera una secuencia de palabras aleatorias sin repetir consecutivamente."""
    if count <= 0:
        return ""
    generator = rng or random
    bank = get_word_bank(language)
    chosen: list[str] = []
    prev = avoid_first
    for _ in range(count):
        word = generator.choice(bank)
        if len(bank) > 1:
            while word == prev:
                word = generator.choice(bank)
        chosen.append(word)
        prev = word
    return " ".join(chosen)


def pick_quote(
    language: str,
    rng: random.Random | None = None,
    avoid: str | None = None,
) -> str:
    """Selecciona una cita aleatoria en el idioma indicado."""
    generator = rng or random
    quotes = ENGLISH_QUOTES if language == "en" else SPANISH_QUOTES
    if len(quotes) == 1:
        return quotes[0]
    quote = generator.choice(quotes)
    while quote == avoid:
        quote = generator.choice(quotes)
    return quote
