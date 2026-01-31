from enum import Enum
from typing import Optional

from src.Translator import CSharpJavaTranslator


class Direction(Enum):
    JAVA_TO_CSHARP = 1
    CSHARP_TO_JAVA = 2

def translate_file(input_path: str,
                   output_path: Optional[str] = None,
                   direction: Direction = Direction.JAVA_TO_CSHARP) -> str:

    translator = CSharpJavaTranslator()

    with open(input_path, 'r', encoding='utf-8') as f:
        source = f.read()

    if direction is Direction.CSHARP_TO_JAVA:
        result = translator.csharp_to_java(source)
        ext = ".java"
    else:
        result = translator.java_to_csharp(source)
        ext = ".cs"

    if not output_path:
        output_path = input_path.rsplit('.', 1)[0] + "(translated)" + ext

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(result)

    print(f"Готово! Файл сохранен в {output_path}")
    return result