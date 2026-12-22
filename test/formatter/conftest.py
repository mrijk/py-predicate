import pytest
import yaml

from predicate import to_yaml


@pytest.fixture
def parsed():
    def parse(predicate):
        """Round-trip helper: parse the YAML output back to a dict."""
        return yaml.safe_load(to_yaml(predicate))

    return parse
