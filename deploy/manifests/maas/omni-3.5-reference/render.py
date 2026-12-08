#!/usr/bin/env python3
"""Render one reviewed JSON reference with explicit non-secret values; never apply it."""
import argparse
import json
from pathlib import Path
import re
import sys

TOKEN = re.compile(r"__([A-Z][A-Z0-9_]*?)__")


def substitute(value, values):
    if isinstance(value, dict):
        return {key: substitute(item, values) for key, item in value.items()}
    if isinstance(value, list):
        return [substitute(item, values) for item in value]
    if isinstance(value, str):
        def replace(match):
            name = match.group(1)
            item = values.get(name)
            if not isinstance(item, str) or not item or '\n' in item or TOKEN.search(item):
                raise ValueError(f"missing or invalid value: {name}")
            return item
        return TOKEN.sub(replace, value)
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('template', help='reference JSON file')
    parser.add_argument('--values', required=True, help='JSON object with placeholder values')
    parser.add_argument('--output', required=True, help='new output file; never overwritten')
    args = parser.parse_args()
    try:
        template = json.loads(Path(args.template).read_text())
        values = json.loads(Path(args.values).read_text())
        if not isinstance(values, dict):
            raise ValueError('values must be a JSON object')
        rendered = substitute(template, values)
        with open(args.output, 'x', encoding='utf-8') as output:
            json.dump(rendered, output, indent=2)
            output.write('\n')
    except (OSError, ValueError, TypeError) as error:
        print(f'Rendering failed: {error}', file=sys.stderr)
        return 2
    print(f'Rendered {args.output}; inspect before applying.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
