"""Copyright (c) 2026 Marcel Scherrmann"""

import shutil
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader
from pylatex import Command, Document, Enumerate, Itemize

# We use special comment strings to avoid problems with LaTeX syntax.
# In '\newcommand{\command}[1]{\something{#1}}', the {#1} looks like a default start string of a comment
ALT_COMMENT_START_STRING = "{##"
ALT_COMMENT_END_STRING = "##}"

BASE_PATH = Path("./")


class ReportTemplateBase:
    """Base class for PyLatexTempaltes."""

    template_location: Path
    """Location of template folder"""

    jinja_document_file_name: str
    """Template for document section"""

    jinja_header_file_name: str
    """Template for header section"""

    req_packages: dict[str, list[str] | None] = {}  # ruff: ignore[mutable-class-default]
    """LaTex Packages required for this template"""

    render_data: dict[str, str | None] = {}  # ruff: ignore[mutable-class-default]
    """Information neded to render the template"""

    document_kw: dict[str, str | bool | dict[str, str] | None] = {}  # ruff: ignore[mutable-class-default]
    """Keywords for Latex document"""

    assets_folder: Path | str | None = None
    """Subfolders with asstes, which need to be made available"""

    def __init__(self, *args: Any, **kwarg: Any):
        # Try to map the kwargs to the render_data
        needed_kwargs: list[str] = list(self.render_data)

        for key in kwarg:
            if key in self.render_data:
                self.render_data[key] = f"{{{kwarg[key]}}}"
                needed_kwargs.remove(key)

        assert all(x is not None for x in self.render_data.values()), (
            f"Missing data to render the template! {needed_kwargs}"
        )

    def get_render_output(self, template_name: str) -> str:
        """Render the template and returns the result."""
        env = Environment(
            loader=FileSystemLoader(BASE_PATH / self.template_location),
            comment_start_string=ALT_COMMENT_START_STRING,
            comment_end_string=ALT_COMMENT_END_STRING,
        )
        template = env.get_template(template_name)

        render_data_process = {k.upper(): v for k, v in self.render_data.items()}
        return template.render(render_data_process)

    def get_req_packages(self) -> dict[str, list[str] | None]:
        """Provide a list with the required packages."""
        return self.req_packages

    def copy_assets(self, dest_path: Path) -> Path | None:
        """Copy the necessary asstes to the work folder."""
        if not self.assets_folder:
            return None

        src = BASE_PATH / self.template_location / self.assets_folder
        dest = dest_path / self.assets_folder
        if dest.exists():
            shutil.rmtree(dest)
        return shutil.copytree(src, dest)

    # Common template functions, can be overwirtten by template, but not expected

    def add_section(self, doc: Document, title: str, level: int) -> None:
        r"""Add Section.

        0	\chapter{chapter}
        1	\section{section}
        2	\subsection{subsection}
        3	\subsubsection{subsubsection}
        4	\paragraph{paragraph}
        5	\subparagraph{subparagraph}

        """
        section_dict = {
            0: r"chapter",
            1: r"section",
            2: r"subsection",
            3: r"subsubsection",
            4: r"paragraph",
            5: r"subparagraph",
        }

        doc.append(Command(section_dict[level], title))

    def add_list(self, doc: Document, items: list[str], use_numbers: bool) -> None:
        """Add List."""
        commad = Enumerate if use_numbers else Itemize

        itemize: Itemize
        with doc.create(commad()) as itemize:
            for item in items:
                itemize.add_item(item)

    # Tempaltespecific functions; to be implemented by the template

    def add_table(
        self,
        doc: Document,
        title: str,
        data: dict[str, str] | dict[str, list[str]],
        *kwargs: Any,
    ) -> None:
        """Add Table with data: value."""
        raise NotImplementedError("Not implemented in base class.")

    def add_table_alt(
        self,
        doc: Document,
        title: str,
        data: dict[str, str] | dict[str, list[str]],
        *kwargs: Any,
    ) -> None:
        """Add alternative Table with data: value."""
        raise NotImplementedError("Not implemented in base class.")
