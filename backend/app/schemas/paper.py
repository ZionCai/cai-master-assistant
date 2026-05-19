from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(..., description="在已上传论文中进行全文搜索")
    max_results: int = Field(default=30, ge=1, le=100)


class PaperResponse(BaseModel):
    id: str
    title: str
    authors: list[str]
    abstract: str
    keywords: list[str]
    source: str
    file_type: str
    year: int | None
    journal: str | None
    doi: str | None
    has_file: bool
    full_text_length: int


class PaperUploadResponse(BaseModel):
    id: str
    title: str
    file_type: str
    full_text_length: int
    message: str


class ReviewRequest(BaseModel):
    paper_ids: list[str] = Field(..., min_length=1, description="要综述的论文ID列表")
    style: str = Field(default="academic", description="综述风格: academic / concise / detailed")
    focus: str = Field(default="", description="用户指定的综述重点方向，如'重点关注方法论'")
    requirements: str = Field(default="", description="用户自定义要求，如'请对比各方法的优缺点'")


class PPTGenerateRequest(BaseModel):
    review_content: str = Field(..., description="Markdown格式的综述内容")
    title: str = Field(default="文献综述报告", description="PPT标题")
    format: str = Field(default="html", description="输出格式: html / pptx")
    variant: str = Field(default="academic", description="风格变体: academic / swiss / dark")
    slide_count: int = Field(default=10, ge=5, le=30, description="幻灯片数量")
    include_charts: bool = Field(default=True, description="是否包含图表页")
    include_toc: bool = Field(default=True, description="是否包含目录页")
    include_end: bool = Field(default=True, description="是否包含结尾页")


class PPTResponse(BaseModel):
    ppt_id: str
    download_url: str
    message: str


class ModifyReviewRequest(BaseModel):
    original_content: str = Field(..., description="原始综述Markdown内容")
    instruction: str = Field(..., min_length=1, description="修改指令，如'把方法部分写得更详细'")


class ModifyPPTRequest(BaseModel):
    ppt_id: str = Field(..., description="要修改的PPT ID")
    instruction: str = Field(..., min_length=1, description="修改指令，如'合并第三页和第四页'")


class TemplateInfo(BaseModel):
    template_id: str | None
    filename: str | None
    slide_count: int
    theme_colors: list[str]
    fonts: dict


class PPTGenerateFromTopicRequest(BaseModel):
    content: str = Field(..., min_length=1, description="PPT主题(纯文本) 或 Markdown格式的内容")
    format: str = Field(default="html", description="输出格式: html / pptx")
    variant: str = Field(default="academic", description="风格变体: academic / swiss / dark")
    slide_count: int = Field(default=10, ge=5, le=30, description="幻灯片数量")
    include_charts: bool = Field(default=True)
    include_toc: bool = Field(default=True)
    include_end: bool = Field(default=True)
    deep_analysis: bool = Field(default=True, description="是否启用DeepSeek深度分析增强内容")
