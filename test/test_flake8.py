from ament_flake8.main import main
import pytest


@pytest.mark.flake8
@pytest.mark.linter
def test_flake8():
    rc = main(argv=['--config', 'setup.cfg', '.'])
    assert rc == 0, 'Found code style errors'
