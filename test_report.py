# Copyright (c) 2026 Marcel Scherrmann

import logging

from pylatex import NoEscape

from logger import setup_logging
from report import PyLatexReport
from templates.my_pylatex.pylatex_template import MyPyLatexTemplate
from templates.templates_base import BASE_PATH

logger = logging.getLogger(__name__)


def test_example_report():
    output_path = BASE_PATH / "output"

    report_title = "Report Title"
    report_subtitle = "Report Subtitle"

    report = PyLatexReport(
        template_class=MyPyLatexTemplate,
        report_type="ExampleReport",
        title=report_title,
        subtitle=report_subtitle,
        working_path=output_path,
    )

    ref_introduction = report.add_section("Introduction")
    report.add_text("Some regular text.")
    report._template.add_github_link(  # Ugly but works, maybe we can make it nicer
        report._doc, "https://github.com/samcarter/tikzducks"
    )

    report.add_section("Images", 2)
    ref_fig = report.add_figure("assets/cat.jpeg", "Sample Picture in a Report")

    num_rows = 100
    table_data = {
        "Header A": [f"Item A-{x + 1}" for x in range(num_rows)],
        "Header B": [f"Item B-{x + 1}" for x in range(num_rows)],
        "Header C": [f"Item C-{x + 1}" for x in range(num_rows)],
        "Header D": [f"Item D-{x + 1}" for x in range(num_rows)],
    }

    report.add_section("Tables", 2)
    ref_table_default = report.add_table("Default Table", table_data)
    report.add_table_alt("Alternative Table", table_data)

    list_data = [
        "Item 1",
        "Item 2",
        "Item 3",
    ]

    report.add_section("Lists", 2)
    report.add_list(list_data)
    report.add_list(list_data, use_numbers=True)

    report.add_section("Content")
    example_text_with_ref = rf"""This is a paragrape, here we can reference to {report.ref(ref_table_default)}
    and {report.ref(ref_fig)}. And even to section {report.ref(ref_introduction)}"""
    report._doc.append(NoEscape(example_text_with_ref))

    file_name = report.generate()

    assert file_name.exists()

    logger.debug("Test succeded.")


if __name__ == "__main__":
    setup_logging(level=logging.DEBUG)

    test_example_report()
