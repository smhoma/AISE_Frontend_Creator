from pydantic import BaseModel, Field


class ScreenshotAnalysis(BaseModel):
    page_structure: str = Field(description="Main visible regions and semantic page structure.")
    typography: str = Field(description="Observed font scale, weights, alignment, and text hierarchy.")
    colors: str = Field(description="Observed color palette, backgrounds, borders, and contrast.")
    spacing_and_layout: str = Field(description="Grid/flex behavior, spacing, sizing, and alignment.")
    components: list[str] = Field(default_factory=list, description="Visible components and their hierarchy.")
    responsive_behavior: str = Field(description="Likely mobile and desktop layout behavior.")
    interactions: list[str] = Field(default_factory=list, description="Visible or strongly implied interactions.")
    missing_assets: list[str] = Field(
        default_factory=list,
        description="Images, icons, or fonts that cannot be recovered and should be approximated.",
    )


class FrontendFiles(BaseModel):
    html: str = Field(description="A complete HTML document that links style.css and script.js.")
    css: str = Field(description="CSS for the reconstructed frontend, including responsive rules.")
    js: str = Field(description="Minimal JavaScript for visible or strongly implied interactions.")
