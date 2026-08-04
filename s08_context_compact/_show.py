# -*- coding: utf-8 -*-
import io, sys

def main():
    p = u's08_context_compact/_dump4.txt'
    lines = io.open(p, encoding='utf-8').read().splitlines()
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    end = int(sys.argv[2]) if len(sys.argv) > 2 else len(lines)
    for i in range(start, min(end, len(lines))):
        out = u'%4d | %s' % (i, lines[i])
        sys.stdout.buffer.write((out + u'\n').encode('utf-8'))

if __name__ == '__main__':
    main()
