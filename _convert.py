import io, os, sys

files = {
    's08_context_compact/code.py': '_s08_code.txt',
    's08_context_compact/README.md': '_s08_readme_zh.txt',
    's08_context_compact/README.en.md': '_s08_readme_en.txt',
    's08_context_compact/README.ja.md': '_s08_readme_ja.txt',
}
log = []
for src, dst in files.items():
    try:
        with io.open(src, encoding='utf-8') as f:
            data = f.read()
        with io.open(dst, 'w', encoding='gbk', errors='replace') as f:
            f.write(data)
        log.append(dst + ' OK ' + str(len(data)))
    except Exception as e:
        log.append(src + ' ERROR ' + repr(e))

with io.open('_convert_log.txt', 'w', encoding='gbk') as f:
    f.write('\n'.join(log))
