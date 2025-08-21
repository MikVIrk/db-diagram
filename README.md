# Генератор диаграмм базы данных

Утилита для автоматической генерации диаграмм базы данных в формате Mermaid на основе SQLAlchemy моделей.

## Описание

Утилита читает файл `models.py` с SQLAlchemy моделями и создает диаграмму ER (Entity-Relationship) в формате Mermaid, которая может быть отображена в Markdown файлах.

## Возможности

- ✅ Парсинг SQLAlchemy моделей с использованием `Mapped` типов
- ✅ Автоматическое определение типов полей (int, str, bool, datetime, etc.)
- ✅ Поддержка `Optional[Type]` типов (отображаются как nullable поля)
- ✅ Извлечение комментариев из `models.py` для описания полей
- ✅ Определение ключей (PK, FK, UK)
- ✅ Генерация связей между таблицами
- ✅ Поддержка docstring для описания таблиц

## Использование

### Через скрипт-обертку (рекомендуется)

```bash
python generate_db_diagram.py
```

### Прямое использование

```python
# from src.avatar_bot.utils.db_diagram_generator_simple import generate_db_diagram
from db_diagram_generator_simple import generate_db_diagram

# Генерация диаграммы
generate_db_diagram(
    input_file="src/avatar_bot/db/models.py",
    output_file="outputs/db_diagram.md"
)
```

# Простой способ
Для этого в файле должны быть прописаны пути к исходному `models.py` и генерируемому файлу с диаграммой

```shell
python generate_db_diagram.py
```

# Прямое использование
```shell
python src/avatar_bot/utils/db_diagram_generator_simple.py src/avatar_bot/db/models.py docs/my_diagram.md
```
или 

```shell
python src\db_diagram_generator_simple.py `
D:\Projects\Coding\Python\Learning\UII\Courses\Neuro_employee_on_GPT\Avatar\src\avatar_bot\db\models.py `
outputs\avatar_bot_db_diagram.md
```



## Входные данные

Файл `models.py` должен содержать SQLAlchemy модели в формате:

```python
class User(Base):
    """Пользователи системы"""
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    email: Mapped[Optional[str]] = mapped_column(String(255), unique=True)  # nullable поле
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
```

## Выходные данные

Генерируется файл `.md` с диаграммой в формате Mermaid:

```mermaid
erDiagram
    users {
        %% Пользователи системы
        int id PK "NOT NULL"
        varchar name "NOT NULL"
        varchar email UK ""
        boolean is_active "NOT NULL"
    }
```

## Особенности реализации

### Обработка Optional типов

Утилита корректно обрабатывает `Optional[Type]` типы:
- Извлекает внутренний тип (например, `str` из `Optional[str]`)
- Устанавливает `nullable = True` для таких полей
- В диаграмме такие поля отображаются без "NOT NULL"

### Извлечение комментариев

Комментарии из `models.py` используются как описания полей:
- Комментарии после `#` на той же строке
- Docstring классов используются как описания таблиц

### Определение ключей

- **PK**: `primary_key=True` в `mapped_column`
- **FK**: `ForeignKey("table.column")` в `mapped_column`
- **UK**: `unique=True` в `mapped_column`
- Если поле имеет и FK, и UK, отображается как "FK, UK"

## История изменений

### Последние исправления (текущая версия)

1. **Исправлена обработка Optional типов**: 
   - Правильное извлечение внутреннего типа из `Optional[Type]`
   - Корректная установка `nullable = True` для Optional полей
   - Отображение в диаграмме без "NOT NULL"

2. **Улучшена логика извлечения типов**:
   - Добавлен альтернативный подход для извлечения типов из `Mapped[...]`
   - Исправлена логика подсчета скобок для вложенных типов

3. **Исправлена логика nullable**:
   - `nullable = False` устанавливается только при явном указании `nullable=False`
   - Optional поля по умолчанию имеют `nullable = True`

## Файлы

- `src/db_diagram_generator_simple.py` - основная утилита
- `src/generate_db_diagram.py` - скрипт-обертка для удобного запуска
- `outputs\avatar_bot_db_diagram.md` - сгенерированная диаграмма

## Требования

- Python 3.8+
- SQLAlchemy модели с использованием `Mapped` типов
