# Copyright (c) 2026 Marcel Scherrmann

import logging
import re
import shutil
import subprocess
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import ClassVar, Literal

from pylatex import Command, Document, Figure, Label, NoEscape, Package, Ref

from templates.templates_base import ReportTemplateBase

logger = logging.getLogger(__name__)

DATE_FORMAT = "%d %b %Y"
REPORT_PATH_DATE_SUFFIX_FORMAT = "%Y-%b-%d_%H:%M:%S"


HlinesConfig = dict[Literal["top", "mid", "bottom"], int]
RowColorsConfig = dict[Literal["start_column", "colors"], int | list[str]]


class RefType(StrEnum):
    SECTION = "sec"
    FIGURE = "fig"
    TABLE = "tab"
    EQUATION = "eq"
    LISTING = "lst"
    APPENDIX = "app"


# Maps RefType to standard capitalized text prefix with non-breaking space
PREFIX_TEXT: dict[RefType, str] = {
    RefType.SECTION: "Section~",
    RefType.FIGURE: "Figure~",
    RefType.TABLE: "Table~",
    RefType.EQUATION: "Equation~",
    RefType.LISTING: "Listing~",
    RefType.APPENDIX: "Appendix~",
}


class PyLatexReport:
    """Report Class for PyLatex reports."""

    report_type: str
    working_path: Path

    _doc: Document
    _template: ReportTemplateBase
    _label_register: ClassVar[dict[str, tuple[str, RefType]]] = {}

    def __init__(
        self,
        template_class: type[ReportTemplateBase],
        report_type: str,
        title: str,
        subtitle: str,
        working_path: Path,
    ):
        self.report_type = report_type

        # Make/clean folder
        self.working_path = working_path / self.report_type
        self.tmp_folder().mkdir(parents=True, exist_ok=True)

        # Create Template
        template = template_class(
            report_title=title,
            report_subtitle=subtitle,
            date=datetime.strftime(datetime.now(), DATE_FORMAT),
            company_name="My Company",
        )

        # Creating Document with template settings
        doc = Document(**template.document_kw)

        # Adding all packages needed by template
        for package, option_list in template.get_req_packages().items():
            option_str = ",".join(option_list) if option_list else None
            doc.packages.append(Package(package, options=option_str))

        # Adding header template
        doc.preamble.append(NoEscape(template.get_render_output(template.jinja_header_file_name)))

        # Empty doc data and add template data
        doc.data = []
        doc.append(NoEscape(template.get_render_output(template.jinja_document_file_name)))

        # Copy assets of template in tmp folder
        template.copy_assets(self.tmp_folder())

        self._doc = doc
        self._template = template

    def tmp_folder(self) -> Path:
        """Return tmp folder."""
        return self.working_path / "tmp"

    def generate(self) -> Path:
        """Invoces report generation."""

        report_file_path_base = self.tmp_folder() / self.report_type

        self._doc.generate_tex(str(report_file_path_base))

        try:
            subprocess.run(
                ["tectonic", str(report_file_path_base.with_suffix(".tex"))],
                check=True,
                capture_output=True,
                text=True,
            )

        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"Command failed with:\n{e}")  # ruff: ignore[raise-without-from-inside-except]

        report_target_file_name = self.working_path / self.report_type
        new_filename = (
            report_target_file_name.parent
            / f"{report_target_file_name.name}_{datetime.strftime(datetime.now(), REPORT_PATH_DATE_SUFFIX_FORMAT)}.pdf"
        )

        report_file_path_base.with_suffix(".pdf").rename(new_filename)
        logger.info(f"Report generated to {new_filename.absolute()}")

        shutil.rmtree(self.tmp_folder())

        return new_filename

    def _get_next_label_number(self) -> int:
        """Provide next number in label list"""
        return len(self._label_register)

    def _check_label(self, label_name: str) -> None:
        """Check if label already is used."""
        if label_name in self._label_register:
            raise RuntimeError(f"Label '{label_name}' already used in document.")

    @staticmethod
    def _sanitize(key: str) -> str:
        """Strip unsafe LaTeX characters (/, spaces, braces) to prevent .aux crashes."""
        clean = re.sub(r"[^a-zA-Z0-9_-]+", "_", key.strip())
        return clean.strip("_")

    # Functions to add content

    def add_new_line(self) -> None:
        """Add new line."""
        self._doc.append(Command("newline"))

    def add_text(self, text: str, no_new_line: bool = False) -> None:
        """Add text."""
        self._doc.append(text)
        if not no_new_line:
            self.add_new_line()

    def register_label(self, label_name: str, ref_type: RefType) -> Label:
        """Add Label."""
        label_num = self._get_next_label_number()
        safe_label = self._sanitize(label_name)
        label = f"{label_num}:{safe_label}"
        self._check_label(label)

        self._label_register[label] = (ref_type, safe_label)

        return label

    def add_label(self, label: str) -> str:

        if label not in self._label_register:
            raise RuntimeError(f"Unknown label ref. No label known as '{label}'")

        self._doc.append(Command("label", NoEscape(label)))

    def ref(self, label: str, include_prefix: bool = True) -> list[NoEscape | Ref]:
        """Return ref string."""
        if label not in self._label_register:
            raise KeyError(
                f"Label '{label}' was referenced before being registered. Available keys: {list(self._label_register.keys())}"
            )

        ref_type, _ = self._label_register[label]

        prefix = PREFIX_TEXT[ref_type] if include_prefix else ""
        return NoEscape(rf"{prefix}\ref{{{label}}}")

    def add_section(self, title: str, level: int = 1) -> str:
        """Add Section."""

        label = self.register_label(title, RefType.SECTION)
        self._template.add_section(self._doc, title, level)
        self.add_label(label)

        return label

    def add_list(self, items: list[str], use_numbers: bool = False) -> None:
        """Add a list."""
        self._template.add_list(self._doc, items, use_numbers)

    def add_table(
        self,
        title: str,
        data: dict[str, str] | dict[str, list[str]],
        header_config: str | None = None,
    ) -> str:
        """Add a table."""
        label_name = self.register_label(title, RefType.TABLE)

        self._template.add_table(
            self._doc,
            title,
            data,
            label_name,
            header_config,
        )
        return label_name

    def add_table_alt(
        self,
        title: str,
        data: dict[str, str] | dict[str, list[str]],
        header_config: str | None = None,
    ) -> str:
        """Add a table with alternative style."""
        label_name = self.register_label(title, RefType.TABLE)

        self._template.add_table_alt(
            self._doc,
            title,
            data,
            label_name,
            header_config,
        )
        return label_name

    def add_figure(self, fig_src: str | Path, caption: str) -> str:
        """Add Figure."""
        if isinstance(fig_src, Path):
            fig_src = str(fig_src)

        label_name = self.register_label(fig_src, RefType.FIGURE)

        figure: Figure
        with self._doc.create(Figure(position="H")) as figure:
            figure.add_image(
                fig_src,
                width=NoEscape(r"0.5\textwidth"),
                placement=NoEscape(r"\centering"),
            )
            figure.add_caption(caption)
            figure.append(Command("label", NoEscape(label_name)))

        return label_name
