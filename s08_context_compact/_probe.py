# -*- coding: utf-8 -*-
import io

def main():
    p = u's08_context_compact/_dump4.txt'
    data = io.open(p, encoding='utf-8').read()
    lines = data.splitlines()
    print('TOTAL_LINES', len(lines))
    # Search for section markers using unicode escapes (avoid source encoding issues)
    markers = [u'\u8868', 'table', 'CC', 'Compact', u'\u30b3\u30f3\u30c6\u30ad\u30b9\u30c8']  # 燕, コンテキスト
    for i, ln in enumerate(lines):
        for m in markers:
            if m in ln:
                print(i, '|', ln[:80])
                break

if __name__ == '__main__':
    main()
