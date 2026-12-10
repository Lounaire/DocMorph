"""Request models for document rendering."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Margins(BaseModel):
    model_config = ConfigDict(extra="forbid")
    top: int = Field(20, ge=5, le=50)
    right: int = Field(18, ge=5, le=50)
    bottom: int = Field(20, ge=5, le=50)
    left: int = Field(18, ge=5, le=50)


class ConvertOptions(BaseModel):
    model_config = ConfigDict(extra="forbid")
    page_size: Literal["A4", "Letter"] = "A4"
    orientation: Literal["portrait", "landscape"] = "portrait"
    margins: Margins = Field(default_factory=Margins)
    font_family: Literal["sans", "serif", "mono"] = "sans"
    font_size_pt: int = Field(11, ge=8, le=18)
    line_height: float = Field(1.5, ge=1.1, le=2.2)
    theme: str = Field("paper", pattern=r"^[a-z0-9-]{1,32}$")
    toc: bool = False
    page_numbers: bool = True
    header_text: str = Field("", max_length=120)
    footer_text: str = Field("", max_length=120)
    title: str = Field("", max_length=200)
    author: str = Field("", max_length=120)


class ConvertRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    markdown: str
    options: ConvertOptions = Field(default_factory=ConvertOptions)
