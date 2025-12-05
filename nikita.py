#!/usr/bin/env python3
"""
nikita.py
Конвертор учебного конфигурационного языка -> YAML (stdout)
"""

import re
import sys
import argparse
import yaml
import re
from typing import List, Union

# ----------------- Ошибки -----------------
class TranslationError(Exception):
    pass

# ----------------- Лексика -----------------
_NUMBER_RE = re.compile(r'-?(?:\d+|\d+\.\d*|\.\d+)(?:[eE][-+]?\d+)?')
_NAME_RE = re.compile(r'[_a-z]+')


def split_top_level(val: str) -> list[str]:
    """Разделяет строку на элементы массива по точкам верхнего уровня"""
    parts = []
    depth = 0
    current = ""
    for c in val:
        if c == '{':
            depth += 1
            current += c
        elif c == '}':
            depth -= 1
            current += c
        elif c == '.' and depth == 0:
            parts.append(current.strip())
            current = ""
        else:
            current += c
    if current.strip():
        parts.append(current.strip())
    return parts



def split_tokens(line: str):
    """Простейший токенайзер для нашего языка"""
    tokens = []
    i = 0
    while i < len(line):
        if line[i].isspace():
            i += 1
            continue
        if line[i:i+2] == "//":
            break  # комментарий до конца строки
        if line[i] in "{}=+-$(),.":
            tokens.append(line[i])
            i += 1
            continue
        m = _NUMBER_RE.match(line[i:])
        if m:
            tokens.append(m.group(0))
            i += len(m.group(0))
            continue
        m = _NAME_RE.match(line[i:])
        if m:
            tokens.append(m.group(0))
            i += len(m.group(0))
            continue
        raise TranslationError(f"Unexpected character '{line[i]}'")
    return tokens

# ----------------- Парсер -----------------


class TranslationError(Exception):
    pass

Value = Union[float, List['Value']]

class Translator:
    _re_number = re.compile(r'-?(?:\d+|\d+\.\d*|\.\d+)(?:[eE][-+]?\d+)?')
    _re_name = re.compile(r'[_a-z]+')

    def __init__(self):
        self.consts = {}
        self.values: List[Value] = []

    def parse(self, lines):
        if isinstance(lines, str):
            lines = lines.splitlines()
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue

            if line.startswith("let "):
                key, val = self.parse_let(line)
                self.consts[key] = val
            elif line.startswith("values"):
                key, val = self.parse_top_value(line)
                if isinstance(val, list) and val:
                    if isinstance(val[0], list):
                        self.values = val[0]
                    else:
                        self.values = val
                else:
                    self.values = []
            else:
                raise TranslationError(f"Unknown syntax: {line}")

    def parse_let(self, line: str):
        # let имя = значение
        m = re.match(r'let\s+([_a-z]+)\s*=\s*(.+)', line)
        if not m:
            raise TranslationError(f"Invalid let syntax: {line}")
        key = m.group(1)
        val = self.parse_value(m.group(2))
        return key, val

    def parse_top_value(self, line):
        m = re.match(r'([_a-z]+)\s*=\s*(.+)', line)
        if not m:
            raise TranslationError(f"Invalid syntax: {line}")
        key = m.group(1)
        val = self.parse_value(m.group(2))
        return key, val

    def parse_value(self, val: str):
        val = val.strip()

        # массив
        if val.startswith('{') and val.endswith('}'):
            inner = val[1:-1].strip()
            if not inner:
                return []
            # split по точке, игнор пустые части
            parts = split_top_level(inner)

            result = []
            for p in parts:
                val_parsed = self.parse_value(p)
                if isinstance(val_parsed, list):
                    result.extend(val_parsed)  # плоский список
                else:
                    result.append(val_parsed)
            return result

        # число
        try:
            return int(val) if '.' not in val else float(val)
        except ValueError:
            pass

        # выражение с $
        if val.startswith('$') and val.endswith('$'):
            expr = val[1:-1].strip()
            try:
                safe_globals = {"pow": pow, "min": min}
                safe_locals = dict(self.consts)
                return eval(expr, safe_globals, safe_locals)
            except Exception:
                raise TranslationError(f"Cannot evaluate: {val}")


        raise TranslationError(f"Invalid value: {val}")

    def dump_yaml(self) -> str:
        lines = []
        lines.append("consts:")
        for k, v in self.consts.items():
            lines.append(f"    {k}: {v}")
        lines.append("values:")
        for v in self.values:
            lines.append(f"    - {v}")
        return "\n".join(lines)

# ----------------- CLI -----------------
def main():
    parser = argparse.ArgumentParser(description="Convert config -> YAML")
    parser.add_argument("-i", "--input", required=True, help="Input file path")
    args = parser.parse_args()

    t = Translator()
    try:
        with open(args.input, "r", encoding="utf-8") as f:
            content = f.read()
        t.parse(content)
        print(t.dump_yaml())
    except TranslationError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
