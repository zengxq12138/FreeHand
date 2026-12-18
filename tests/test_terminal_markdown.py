"""Exercise the same streamed Markdown blocks used for replies and replay."""
import io

import pytest
from rich.cells import cell_len
from rich.console import Console

from freehand import ui


def reply(source, width=60):
    buf = io.StringIO()
    renderer = ui.Renderer(Console(file=buf, width=width))
    for line in source.splitlines(keepends=True):
        renderer.write(line, 'text')
    renderer.close_line()
    return buf.getvalue()


@pytest.mark.parametrize('width', [22, 56, 100])
def test_table_keeps_paths_and_breaks(width):
    path = '/Users/zxq/projects/freehand/src/freehand/ui.py'
    out = reply(f'|名称|值|说明|\n|---|---:|---|\n|示例|1234|{path}<br/>下一行|', width)
    assert '…' not in out and '示例' in out and '1234' in out
    assert path in ''.join(out.replace('│', '').split())
    assert '下一行' in out and '<br' not in out
    assert max(map(cell_len, out.splitlines())) <= width


@pytest.mark.parametrize('label', ['NOTE', 'TIP', 'IMPORTANT', 'WARNING', 'CAUTION'])
def test_github_alert(label):
    out = reply(f'> [!{label}]\n> **注意**事项\n>\n> 第二段')
    assert f'─ {label} ' in out and '注意事项' in out and '第二段' in out
    assert '[!' not in out


def test_tasks_and_ordinary_markdown():
    out = reply('- [x] **完成**\n  - [ ] 待办\n- [X] 测试\n- 普通\n\n> [!OTHER]\n> 引用')
    assert '☑ 完成' in out and '☐ 待办' in out and '☑ 测试' in out
    assert '- 普通' in out and '[!OTHER]' in out


def test_code_label_does_not_rewrite_source():
    out = reply('```python\nprint("<br>")\n```\n\n```\n- [x] literal\n```')
    assert '── python ──' in out and 'print("<br>")' in out and '- [x] literal' in out


@pytest.mark.parametrize('source', ['flowchart LR\nA[用户] --> B[服务]', 'sequenceDiagram\n用户->>服务: 请求'])
def test_mermaid_diagram_and_copy(source):
    original = f'```mermaid\n{source}\n```'
    out = reply(original)
    assert '用户' in out and '服务' in out and '▶' in out and source.splitlines()[0] not in out
    assert ui.code_blocks(original) == [('mermaid', source)]


def test_mermaid_fallback(monkeypatch):
    assert 'pie' in reply('```mermaid\npie\n"yes":1\n```')

    def fail(*args, **kwargs):
        raise ValueError('invalid input')

    monkeypatch.setattr('mermaid_term.render', fail)
    assert 'A --> B' in reply('```mermaid\ngraph TD\nA --> B\n```')
