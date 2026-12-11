# Copyright (c) 2026 Marcel Scherrmann

import re
from pathlib import Path
from typing import ClassVar, Literal

from pylatex import Command, Document, LongTable, NoEscape

from templates.templates_base import ReportTemplateBase

HlinesConfig = dict[Literal["top", "mid", "bottom"], int]
RowColorsConfig = dict[Literal["start_row", "colors"], int | list[str]]

DEFAULT_HLINE_CONFIG: HlinesConfig = {
    "top": 1,
    "mid": 1,
    "bottom": 1,
}

DEFAULT_ROW_COLORS: RowColorsConfig = {
    "start_row": 2,
    "colors": ["BrandBlue!20!white!80", "BrandBlue!30!white!70"],
}


class MyPyLatexTemplate(ReportTemplateBase):
    """Simple Report template for MyReports."""

    template_location = Path("templates/my_pylatex")

    jinja_header_file_name = "pylatex_template_header.tex.jinja"
    jinja_document_file_name = "pylatex_template_document.tex.jinja"

    assets_folder = "assets"

    req_packages: ClassVar = {
        "float": None,
        "array": None,
        "fontawesome5": None,
        "xcolor": ["table"],
        "tikz": None,
        "textpos": ["absolute", "overlay"],
        "geometry": None,
        "fancyhdr": None,
        "lipsum": None,
        "hyperref": ["hidelinks"],
        "booktabs": None,
    }

    render_data: ClassVar = {
        "report_title": None,
        "report_subtitle": None,
        "date": None,
        "company_name": None,
    }

    document_kw: ClassVar = {
        "default_filepath": "example",
        "documentclass": "article",
        "document_options": "a4paper",
        "fontenc": None,
        "inputenc": None,
        "lmodern": False,
        "textcomp": False,
        "page_numbers": False,
        "geometry_options": {
            "top": "2.5cm",
            "bottom": "2.5cm",
            "left": "1.75cm",
            "right": "1.75cm",
        },
    }

    # Template specific features

    def add_github_link(self, doc: Document, link: str) -> None:
        """Add github icon with hyperlink."""
        doc.append(Command("github", arguments=link))

    # Common temmplate functions which need implementation from the base class

    def _add_table_base(
        self,
        doc: Document,
        title: str,
        label: str,
        header_config: str,
        data: dict[str, str] | dict[str, list[str]],
        row_spacing: float = 1.0,
        small: bool = False,
        centering: bool = False,
        hlines_config: HlinesConfig = DEFAULT_HLINE_CONFIG,
        row_colors: RowColorsConfig = DEFAULT_ROW_COLORS,
        header_gbcolor: str = "BrandBlue",
        header_txtcolor: str = "white",
    ) -> None:
        """Add base table to report."""
        # The data needs to be consistent in terms of each key needs to have a list of the same size
        assert len({len(column) for column in data.values()}) == 1, (
            f"Columns in the data input have inconsistent number of rows {data}"
        )

        # We need to check if the header_config and the data are consistent
        clean_header = re.sub("b|m|p|cm|pt|{|}|\\|", "", header_config)
        assert len(clean_header) == len(data), (
            f"Header configuration is inconsistent with data:\n{clean_header=}\n{data=}"
        )

        # Resort the data to have rows
        num_rows = {len(value) for value in data.values()}.pop()
        rows = [[column[n] for column in data.values()] for n in range(num_rows)]

        # Add the table
        doc.append(NoEscape(rf"\renewcommand{{\arraystretch}}{{{row_spacing}}}"))
        doc.append(Command("rowcolors", arguments=[row_colors["start_row"]] + row_colors["colors"]))

        doc.append(Command("small"))

        longtable: LongTable
        with doc.create(LongTable(header_config)) as longtable:
            for _ in range(hlines_config["top"]):
                longtable.add_hline()

            longtable.append(Command("rowcolor", header_gbcolor))
            longtable.add_row([NoEscape(rf"\color{{{header_txtcolor}}}\textbf{{{header}}}") for header in data])
            longtable.append(Command("endhead"))

            for _ in range(hlines_config["mid"]):
                longtable.add_hline()

            for row in rows:
                longtable.add_row(row)

            for _ in range(hlines_config["bottom"]):
                longtable.add_hline()

            longtable.append(Command("rowcolor", "white"))
            longtable.append(Command("caption", NoEscape(rf"\textbf{{{title}}}")))

        if label:
            longtable.append(Command("label", NoEscape(label)))

        doc.append(Command("normalsize"))

    def add_table(
        self,
        doc: Document,
        title: str,
        data: dict[str, str] | dict[str, list[str]],
        label: str,
        header_config: str | None,
    ) -> None:
        """Add Table with data: value."""
        if not header_config:
            header_config = "m{4cm}m{4cm}m{4cm}m{4cm}"

        self._add_table_base(
            doc,
            title=title,
            label=label,
            header_config=header_config,
            centering=True,
            small=True,
            row_spacing=1.5,
            data=data,
            hlines_config={"top": 1, "mid": 2, "bottom": 1},
        )

    def add_table_alt(
        self,
        doc: Document,
        title: str,
        data: dict[str, str] | dict[str, list[str]],
        label: str,
        header_config: str | None,
    ) -> None:
        """Add alternative Table with data: value."""
        if not header_config:
            core = ["c" for _ in range(len(data) - 2)]
            header_config = "l" + "".join(core) + "r"

        self._add_table_base(
            doc,
            title=title,
            label=label,
            header_config=header_config,
            centering=True,
            small=True,
            row_spacing=1.5,
            data=data,
            hlines_config={"top": 1, "mid": 2, "bottom": 1},
        )
