import subprocess
from pathlib import Path

import pytest

MAIN = r'''
#include "parser.h"
int main(int argc, char **argv) {
    struct owl_tree *tree = owl_tree_create_from_string(argv[1]);
    struct parsed_statement statement = parsed_statement_get(owl_tree_get_parsed_statements(tree).statement);
    return parsed_expression_get(statement.expression).type == PARSED_OR ? 0 : 1;
}
'''


@pytest.fixture(scope='module')
def is_disjunction(tmp_path_factory: pytest.TempPathFactory) -> Path:
    directory = tmp_path_factory.mktemp('parser')
    (directory / 'main.c').write_text(MAIN, encoding='utf-8')
    main = Path(__file__).parent.parent / 'main'
    executable = directory / 'main'
    subprocess.run(['cc', '-w', f'-I{main}', directory / 'main.c', main / 'parser.c', '-o', executable], check=True)
    return executable


@pytest.mark.parametrize('expression', ['a or b and c', 'a and b or c', 'a || b && c', 'a and b or c and d'])
def test_and_binds_tighter_than_or(is_disjunction: Path, expression: str):
    assert subprocess.run([is_disjunction, expression], check=False).returncode == 0
