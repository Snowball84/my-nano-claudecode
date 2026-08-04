import io
src = open(r'G:\2026work-gwy\learn-claude-code-main\s17_autonomous_agents\code.py', encoding='utf-8').read()
lines = src.splitlines()
buf = []
for i in range(min(260, len(lines))):
    buf.append('%d %s' % (i + 1, lines[i]))
text = '\n'.join(buf)
enc = text.encode('gbk', errors='replace').decode('gbk')
io.open(r'G:\2026work-gwy\learn-claude-code-main\_s17_head.txt', 'w', encoding='gbk').write(enc)
print('done', len(lines))
