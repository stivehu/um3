import ast
import re
from pathlib import Path

SETUP_FILE = Path(__file__).resolve().parent.parent / 'setup.py'
MSI_OPTIONS_NAME = 'bdist_msi_options'
UPGRADE_CODE_KEY = 'upgrade_code'
BRACED_GUID_PATTERN = r'\{[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}\}'


def _setup_assignments():
    tree = ast.parse(SETUP_FILE.read_text(encoding='utf-8'))
    assignments = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            assignments[node.targets[0].id] = node.value
    return assignments


def _msi_option(key):
    assignments = _setup_assignments()
    options = assignments[MSI_OPTIONS_NAME]
    for key_node, value_node in zip(options.keys, options.values):
        if ast.literal_eval(key_node) != key:
            continue
        if isinstance(value_node, ast.Name):
            value_node = assignments[value_node.id]
        return ast.literal_eval(value_node)
    return None


# Fix UpgradeCode nélkül minden MSI külön termék, a régi verzió fájljai a gépen
# maradnak; vele a telepítő előbb eltávolítja a régit (az um.conf-ot nem, azt
# nem az MSI telepítette).
def test_msi_has_fixed_upgrade_code():
    upgrade_code = _msi_option(UPGRADE_CODE_KEY)

    assert upgrade_code is not None
    assert re.fullmatch(BRACED_GUID_PATTERN, upgrade_code)
