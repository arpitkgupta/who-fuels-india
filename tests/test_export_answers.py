import json

from src import export_answers


def test_saved_answers_are_up_to_date(tables):
    """If this fails, run python -m src.export_answers and commit what it writes."""
    assert json.loads(export_answers.OUT.read_text(encoding="utf-8")) == export_answers.build()
