#!/usr/bin/env python3
"""
Утилита для генерации диаграмм базы данных из файла models.py
Создает диаграмму в формате Mermaid на основе SQLAlchemy моделей
Простая и надежная версия
"""

import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass


@dataclass
class FieldInfo:
    """Информация о поле модели"""
    name: str
    type: str
    nullable: bool = True
    primary_key: bool = False
    foreign_key: Optional[str] = None
    default: Optional[str] = None
    unique: bool = False
    description: Optional[str] = None


@dataclass
class ModelInfo:
    """Информация о модели"""
    name: str
    table_name: str
    fields: List[FieldInfo]
    docstring: Optional[str] = None


class SimpleModelsParser:
    """Простой парсер для анализа файла models.py"""
    
    def __init__(self, models_file_path: str):
        self.models_file_path = Path(models_file_path)
        self.models: List[ModelInfo] = []
        
    def parse_models(self) -> List[ModelInfo]:
        """Парсит файл models.py и извлекает информацию о моделях"""
        if not self.models_file_path.exists():
            raise FileNotFoundError(f"Файл {self.models_file_path} не найден")
            
        with open(self.models_file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Разбиваем на строки для анализа
        lines = content.split('\n')
        
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            
            # Ищем определение класса
            class_match = re.match(r'class\s+(\w+)\s*\(\s*Base\s*\):', line)
            if class_match:
                class_name = class_match.group(1)
                model_info = self._parse_class(lines, i, class_name)
                if model_info:
                    self.models.append(model_info)
            
            i += 1
        
        return self.models
    
    def _parse_class(self, lines: List[str], start_line: int, class_name: str) -> Optional[ModelInfo]:
        """Парсит класс модели"""
        table_name = None
        docstring = None
        fields = []
        
        i = start_line + 1
        
        while i < len(lines):
            line = lines[i].strip()
            
            # Если встретили другой класс, значит этот закончился
            if line.startswith('class ') and i > start_line + 1:
                break
                
            # Ищем docstring
            if line.startswith('"""') and not docstring:
                docstring = line[3:].strip()
                if docstring.endswith('"""'):
                    docstring = docstring[:-3]
                else:
                    # Многострочный docstring
                    docstring_parts = [docstring]
                    i += 1
                    while i < len(lines):
                        doc_line = lines[i].strip()
                        if doc_line.endswith('"""'):
                            docstring_parts.append(doc_line[:-3])
                            break
                        docstring_parts.append(doc_line)
                        i += 1
                    docstring = ' '.join(docstring_parts)
            
            # Ищем __tablename__
            elif '__tablename__' in line:
                match = re.search(r'__tablename__\s*=\s*["\']([^"\']+)["\']', line)
                if match:
                    table_name = match.group(1)
            
            # Ищем поля
            elif ':' in line and 'Mapped[' in line and 'mapped_column(' in line:
                field_info = self._parse_field_line(line)
                if field_info:
                    fields.append(field_info)
            
            i += 1
        
        if table_name:
            return ModelInfo(
                name=class_name,
                table_name=table_name,
                fields=fields,
                docstring=docstring
            )
        
        return None
    
    def _parse_field_line(self, line: str) -> Optional[FieldInfo]:
        """Парсит строку с полем"""
        # Пропускаем поля отношений
        if 'relationship(' in line:
            return None
        
        # Извлекаем имя поля
        name_match = re.search(r'(\w+)\s*:', line)
        if not name_match:
            return None
        
        field_name = name_match.group(1)
        
        # Извлекаем тип - используем более сложное регулярное выражение для вложенных скобок
        # Ищем Mapped[ и соответствующий ]
        start = line.find('Mapped[')
        if start == -1:
            return None
        
        start += 6  # длина 'Mapped['
        bracket_count = 0
        end = start
        
        for j, char in enumerate(line[start:], start):
            if char == '[':
                bracket_count += 1
            elif char == ']':
                if bracket_count == 0:
                    end = j
                    break
                bracket_count -= 1
        
        field_type = line[start:end]
        
        # Если тип пустой, используем альтернативный подход
        if not field_type:
            match = re.search(r'Mapped\[(.*?)\]', line, re.DOTALL)
            if match:
                field_type = match.group(1)
                
                # Если это Optional[Type], извлекаем внутренний тип
                if field_type.startswith('Optional['):
                    optional_start = line.find('Optional[')
                    if optional_start != -1:
                        start_pos = optional_start + 9
                        bracket_count = 0
                        end_pos = start_pos
                        
                        for i, char in enumerate(line[start_pos:], start_pos):
                            if char == '[':
                                bracket_count += 1
                            elif char == ']':
                                if bracket_count == 0:
                                    end_pos = i
                                    break
                                bracket_count -= 1
                        
                        field_type = line[start_pos:end_pos]
        
        # Извлекаем параметры mapped_column
        params_match = re.search(r'mapped_column\(([^)]*)\)', line)
        params = params_match.group(1) if params_match else ""
        
        # Ищем комментарий
        comment_match = re.search(r'#\s*(.+)$', line)
        comment = comment_match.group(1).strip() if comment_match else None
        
        # Создаем объект поля
        field_info = FieldInfo(name=field_name, type="")
        
        # Проверяем, был ли исходный тип Optional
        was_optional = 'Optional[' in line
        
        # Определяем тип и nullable
        field_info.type, field_info.nullable = self._get_sql_type_and_nullable(field_type, was_optional)
        
        # Парсим параметры
        self._parse_column_params(params, field_info)
        
        # Устанавливаем комментарий
        field_info.description = comment
        
        return field_info
    
    def _get_sql_type_and_nullable(self, type_str: str, was_optional: bool = False) -> tuple[str, bool]:
        """Преобразует тип в SQL тип и определяет nullable"""
        # Проверяем, является ли тип Optional
        is_optional = was_optional or 'Optional[' in type_str
        
        # Убираем Optional и другие обертки
        if is_optional:
            # Извлекаем тип из Optional[Type]
            match = re.search(r'Optional\[([^\]]+)\]', type_str)
            if match:
                type_str = match.group(1)
            else:
                # Альтернативный подход для извлечения типа из Optional
                if type_str.startswith('Optional[') and len(type_str) > 9:
                    # Ищем закрывающую скобку для Optional
                    bracket_count = 0
                    start_pos = 9  # Длина 'Optional['
                    end_pos = start_pos
                    
                    for i, char in enumerate(type_str[start_pos:], start_pos):
                        if char == '[':
                            bracket_count += 1
                        elif char == ']':
                            if bracket_count == 0:
                                end_pos = i
                                break
                            bracket_count -= 1
                    
                    type_str = type_str[start_pos:end_pos]
        
        type_str = re.sub(r'list\[([^\]]+)\]', r'array', type_str)
        
        # Маппинг типов
        type_mapping = {
            'int': 'int',
            'str': 'varchar',
            'bool': 'boolean',
            'datetime': 'timestamp',
            'date': 'date',
            'time': 'time',
            'Decimal': 'numeric',
            'BigInteger': 'bigint',
            'String': 'varchar',
            'Integer': 'int',
            'Boolean': 'boolean',
            'TIMESTAMP': 'timestamp',
            'Text': 'text',
            'Numeric': 'numeric',
            'Date': 'date',
            'Time': 'time',
            'Interval': 'interval',
        }
        
        # Убираем кавычки
        type_str = type_str.strip('"\'')
        
        sql_type = type_mapping.get(type_str, type_str.lower())
        nullable = is_optional
        
        return sql_type, nullable
    
    def _parse_column_params(self, params: str, field_info: FieldInfo):
        """Парсит параметры mapped_column"""
        # Primary key
        if 'primary_key=True' in params:
            field_info.primary_key = True
            
        # Nullable - перезаписываем только если явно указано nullable=False
        if 'nullable=False' in params:
            field_info.nullable = False
        elif 'nullable=True' in params:
            field_info.nullable = True
            
        # Unique
        if 'unique=True' in params:
            field_info.unique = True
            
        # Foreign key
        fk_match = re.search(r'ForeignKey\("([^"]+)"', params)
        if fk_match:
            field_info.foreign_key = fk_match.group(1)


class MermaidDiagramGenerator:
    """Генератор диаграмм в формате Mermaid"""
    
    def __init__(self, models: List[ModelInfo]):
        self.models = models
        
    def generate_diagram(self) -> str:
        """Генерирует диаграмму в формате Mermaid"""
        lines = ["```mermaid", "", "erDiagram"]
        
        # Добавляем определения таблиц
        for model in self.models:
            lines.extend(self._generate_table_definition(model))
        
        # Добавляем связи между таблицами
        lines.extend(self._generate_relationships())
        
        lines.append("```")
        return "\n".join(lines)
    
    def _generate_table_definition(self, model: ModelInfo) -> List[str]:
        """Генерирует определение таблицы"""
        lines = [f"    {model.table_name} {{"]
        
        # Добавляем комментарий с описанием модели
        if model.docstring:
            lines.append(f"        %% {model.docstring}")
        
        for field in model.fields:
            field_def = self._format_field_definition(field)
            lines.append(f"        {field_def}")
        
        lines.append("    }")
        lines.append("")
        return lines
    
    def _format_field_definition(self, field: FieldInfo) -> str:
        """Форматирует определение поля"""
        # Формируем строку с ключами
        keys = []
        if field.primary_key:
            keys.append("PK")
        if field.foreign_key:
            keys.append("FK")
        if field.unique and not field.primary_key:
            keys.append("UK")
        
        # Объединяем ключи через запятую
        keys_str = ", ".join(keys) if keys else ""
        
        # Формируем описание
        description_parts = []
        if not field.nullable:
            description_parts.append("NOT NULL")
        if field.description:
            description_parts.append(field.description)
        
        description = " / ".join(description_parts) if description_parts else ""
        
        # Формат: тип имя ключи "описание"
        return f"{field.type} {field.name} {keys_str} \"{description}\""
    
    def _generate_relationships(self) -> List[str]:
        """Генерирует связи между таблицами"""
        lines = []
        
        # Создаем карту связей на основе внешних ключей
        relationships = []
        
        for model in self.models:
            for field in model.fields:
                if field.foreign_key:
                    # Извлекаем имя таблицы из foreign_key
                    table_name = self._extract_table_name_from_fk(field.foreign_key)
                    if table_name:
                        relationships.append((table_name, model.table_name, field.name))
        
        # Добавляем связи в диаграмму
        for parent_table, child_table, field_name in relationships:
            lines.append(f"    {parent_table} ||--o{{ {child_table} : \"{field_name}\"")
        
        return lines
    
    def _extract_table_name_from_fk(self, fk_string: str) -> Optional[str]:
        """Извлекает имя таблицы из строки внешнего ключа"""
        # Пример: "specialists.id" -> "specialists"
        match = re.match(r'([^"]+)\.id', fk_string)
        if match:
            return match.group(1)
        return None


def generate_db_diagram(models_file_path: str, output_file_path: str = None) -> str:
    """
    Основная функция для генерации диаграммы базы данных
    
    Args:
        models_file_path: Путь к файлу models.py
        output_file_path: Путь для сохранения результата (опционально)
    
    Returns:
        Строка с диаграммой в формате Mermaid
    """
    # Парсим модели
    parser = SimpleModelsParser(models_file_path)
    models = parser.parse_models()
    
    if not models:
        print("Предупреждение: Не найдено моделей SQLAlchemy в файле")
        return ""
    
    print(f"Найдено моделей: {len(models)}")
    for model in models:
        print(f"  - {model.name} -> {model.table_name} ({len(model.fields)} полей)")
    
    # Генерируем диаграмму
    generator = MermaidDiagramGenerator(models)
    diagram = generator.generate_diagram()
    
    # Сохраняем результат
    if output_file_path:
        output_path = Path(output_file_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(diagram)
        
        print(f"Диаграмма сохранена в файл: {output_path}")
    
    return diagram


def main():
    """Точка входа для запуска утилиты из командной строки"""
    if len(sys.argv) < 2:
        print("Использование: python db_diagram_generator_simple.py <path_to_models.py> [output_file.md]")
        sys.exit(1)
    
    models_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else "db_diagram_simple.md"
    
    try:
        diagram = generate_db_diagram(models_file, output_file)
        print("✔️Диаграмма успешно сгенерирована!")
        print("\n🔍Предварительный просмотр:")
        print(diagram[:200] + "..." if len(diagram) > 200 else diagram)
        
    except Exception as e:
        print(f"❌Ошибка при генерации диаграммы: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
