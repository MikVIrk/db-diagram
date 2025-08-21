#!/usr/bin/env python3
"""
Простой скрипт для генерации диаграммы базы данных
Использует улучшенную версию парсера
"""

import sys
from pathlib import Path

# Добавляем путь к модулям
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.db_diagram_generator_simple import generate_db_diagram


def main():
    """Основная функция"""
    models_file = "src/avatar_bot/db/models.py"
    output_file = "docs/db_diagram.md"
    
    print("Генерация диаграммы базы данных...")
    print(f"Исходный файл: {models_file}")
    print(f"Выходной файл: {output_file}")
    print("-" * 50)
    
    try:
        diagram = generate_db_diagram(models_file, output_file)
        print("\nДиаграмма успешно сгенерирована!")
        print(f"Файл сохранен: {output_file}")
        
    except Exception as e:
        print(f"Ошибка: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
