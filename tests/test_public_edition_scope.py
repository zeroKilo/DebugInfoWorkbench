"""The excluded optional component must not be part of the public interface."""
import importlib.util
from workbench.context import Context

def test_excluded_optional_component_has_no_public_entry_point():
    assert importlib.util.find_spec('workbench.cooked_blueprint_calls') is None
    assert not hasattr(Context, 'inspect_cooked_blueprint_calls')
