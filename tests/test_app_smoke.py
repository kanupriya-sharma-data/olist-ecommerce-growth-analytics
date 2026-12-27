"""Every portal page must render without exceptions on the exported data."""
import sys
from pathlib import Path
import pytest

APP = Path(__file__).resolve().parents[1] / "app"
sys.path.insert(0, str(APP))
from streamlit.testing.v1 import AppTest

VIEWS = ["overview", "metrics", "cohorts", "rfm", "delivery", "experiment", "marketing", "pipeline_quality", "sql_console", "skills"]


@pytest.mark.parametrize("view", VIEWS)
def test_view_renders(view):
    at = AppTest.from_file(str(APP / "views" / f"{view}.py"), default_timeout=60).run()
    assert not at.exception, [e.value for e in at.exception]


def test_sql_console_blocks_dangerous_queries():
    from views.sql_console import safe  # noqa
    for q in ["DROP TABLE x", "select 1; select 2", "select * from read_csv('/etc/passwd')", "copy x to 'y'", "attach 'a.db'"]:
        assert safe(q)[0] is None
    assert safe("SELECT * FROM monthly_kpis -- note")[0] == "SELECT * FROM monthly_kpis"


def test_month1_retention_is_not_distorted_by_a_tiny_cohort():
    import pandas as pd
    from lib import month1_retention
    c = pd.DataFrame({"cohort_month": ["2016-12", "2016-12", "2017-01", "2017-01"], "month_index": [0, 1, 0, 1],
                      "active_customers": [1, 1, 999, 4], "cohort_size": [1, 1, 999, 999]})
    assert month1_retention(c) == pytest.approx(5 / 1000)  # a simple average of the two cohorts gives about 50%
