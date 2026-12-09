"""The public edition must not silently enable a held optional component."""
import importlib.util
import pytest
from workbench.context import Context
from workbench.errors import WorkbenchError


def test_held_optional_component_is_unavailable_without_io():
    assert importlib.util.find_spec('workbench.cooked_blueprint_calls') is None
    with pytest.raises(WorkbenchError, match='PUBLIC_EDITION_OPTIONAL_COMPONENT_NOT_AVAILABLE'):
        Context.inspect_cooked_blueprint_calls(None, 'absent.uasset', 'absent.uexp',
                                              expected_uasset_sha256='0' * 64)
