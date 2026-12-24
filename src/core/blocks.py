import json
import re

from django.db import models
from django.utils.encoding import force_bytes
from wagtail.blocks import (
    CharBlock,
    ChoiceBlock,
    RichTextBlock,
    StreamBlock,
    StructBlock,
    StructValue,
    TextBlock,
    URLBlock,
)
from wagtail.coreutils import safe_md5

from core.markdown import markdown_text, richtext_markdown
from core.widgets import get_widget, get_widget_choices


class HeadingLevelChoices(models.TextChoices):
    H2 = "h2", "h2"
    H3 = "h3", "h3"
    H4 = "h4", "h4"


class HeadingBlock(StructBlock):
    level = ChoiceBlock(
        choices=HeadingLevelChoices.choices,
        default=HeadingLevelChoices.H2,
        help_text="The level of this heading",
        required=True,
    )
    heading = TextBlock(
        max_length=127,
        help_text="The text for this heading",
        required=True,
    )

    def render_markdown(self, value, context=None):
        prefix = "#" * int(value["level"][1:])
        return f"{prefix} {markdown_text(value['heading'])}"

    class Meta:
        icon = "title"
        template = "patterns/components/streamfield/blocks/heading.html"
        preview_value = {
            "level": HeadingLevelChoices.H2,
            "heading": "This is the Heading",
        }


class CodeLanguageChoices(models.TextChoices):
    BASH = "bash", "Bash/Shell"
    CSS = "css", "CSS"
    DIFF = "diff", "diff"
    GO = "go", "Go"
    HTML = "html", "HTML"
    JAVASCRIPT = "javascript", "JavaScript"
    JSON = "json", "JSON"
    LUA = "lua", "Lua"
    PYTHON = "python", "Python"
    SCSS = "scss", "SCSS"
    TYPESCRIPT = "typescript", "TypeScript"
    YAML = "yaml", "YAML"


CODE_BLOCK_CACHE_TIMEOUT = 60 * 60 * 24 * 7


class CodeBlockValue(StructValue):
    cache_timeout = CODE_BLOCK_CACHE_TIMEOUT

    @property
    def language_label(self):
        language = self.get("language", "")

        try:
            return CodeLanguageChoices(language).label
        except ValueError:
            return language

    def get_cache_key_components(self):
        return [
            "code-block",
            self.get("language", ""),
            self.get("filename") or "",
            self.get("code", ""),
        ]

    @property
    def cache_key(self):
        hasher = safe_md5()

        hasher.update(force_bytes(json.dumps(self.get_cache_key_components())))

        return hasher.hexdigest()


class CodeBlock(StructBlock):
    language = ChoiceBlock(
        choices=CodeLanguageChoices.choices,
        help_text="Coding language",
        label="Language",
    )
    filename = CharBlock(
        required=False, help_text="Optional filename or path to display."
    )
    code = TextBlock(label="Code")

    def render_markdown(self, value, context=None):
        code = value["code"]
        longest = max(map(len, re.findall(r"`+", code)), default=0)
        fence = "`" * max(3, longest + 1)
        if not code.endswith("\n"):
            code += "\n"
        snippet = f"{fence}{value['language']}\n{code}{fence}"
        if filename := value.get("filename"):
            return f"{markdown_text(filename)}\n\n{snippet}"
        return snippet

    class Meta:
        icon = "code"
        template = "patterns/components/streamfield/blocks/code.html"
        value_class = CodeBlockValue


class WidgetBlock(StructBlock):
    widget = ChoiceBlock(choices=get_widget_choices)
    caption = CharBlock(required=False, help_text="Shown below the widget.")

    def get_context(self, value, parent_context=None):
        context = super().get_context(value, parent_context)
        if value and (identifier := value.get("widget")):
            widget = get_widget(identifier)
            context.update(widget.get_context())
            context["widget_template"] = widget.template_name
        return context

    def render_markdown(self, value, context=None):
        widget = get_widget(value["widget"])
        label = markdown_text(value.get("caption") or widget.label)
        page = (context or {}).get("page")
        if page and page.full_url:
            return f"[{label}]({page.full_url})"
        return label

    class Meta:
        icon = "crosshairs"
        template = "patterns/components/streamfield/blocks/widget.html"


class MarkdownRichTextBlock(RichTextBlock):
    def deconstruct(self):
        # Markdown rendering does not change the stored block format.
        _, args, kwargs = super().deconstruct()
        return "wagtail.blocks.RichTextBlock", args, kwargs

    def render_markdown(self, value, context=None):
        return richtext_markdown(value, features=self.features, editor=self.editor)


class MarkdownStreamBlock(StreamBlock):
    def render_markdown(self, value, context=None):
        parts = []
        for child in value:
            part = child.block.render_markdown(child.value, context=context).strip("\n")
            if part:
                parts.append(part)
        return "\n\n".join(parts)


class ContentBlock(MarkdownStreamBlock):
    text = MarkdownRichTextBlock(
        template="patterns/components/streamfield/blocks/text.html",
        preview_value="<b>Rich text</b> content",
    )
    code = CodeBlock(
        template="patterns/components/streamfield/blocks/code.html",
        preview_value={
            "language": "python",
            "code": 'if __name__ == "__main__":\n    print("Hello World!")',
        },
    )
    heading = HeadingBlock()
    widget = WidgetBlock()


class SocialMediaChoices(models.TextChoices):
    GITHUB = "github", "GitHub"
    BLUESKY = "bluesky", "BlueSky"
    LINKEDIN = "linkedin", "LinkedIn"
    FEED = "feed", "Feed"
    TWITTER = "twitter", "Twitter"


class SocialLinkBlock(StructBlock):
    display = CharBlock(
        required=True,
        help_text="The display text of this social media link",
        max_length=60,
    )
    url = URLBlock(required=True, help_text="The URL of this social media link")
    type = ChoiceBlock(
        choices=SocialMediaChoices.choices,
        default=SocialMediaChoices.GITHUB,
        help_text="The type of social media link",
        required=True,
    )


class BaseSidebarItemBlock(StructBlock):
    title = CharBlock(
        required=True,
        help_text="The title of this block.",
        max_length=60,
    )

    def render_markdown(self, value, context=None):
        content = self.render_markdown_content(value, context)
        if not content:
            return ""
        return f"## {markdown_text(value['title'])}\n\n{content}"

    def render_markdown_content(self, value, context):
        return ""


class TitledTextBlock(BaseSidebarItemBlock):
    def render_markdown_content(self, value, context):
        return richtext_markdown(value["text"])

    text = RichTextBlock(
        required=True,
        help_text="The text of this block.",
    )

    class Meta:
        template = "patterns/components/sidebar/blocks/titled_text_block.html"
        icon = "doc-full-inverse"
        preview_value = {"title": "Title", "text": "<b>Rich text</b> content."}


class SocialBlock(BaseSidebarItemBlock):
    def render_markdown_content(self, value, context):
        links = context["settings"]["core"]["SocialMediaLinks"].links
        return "\n".join(
            f"- [{markdown_text(link.value['display'])}]({link.value['url']})"
            for link in links
        )

    class Meta:
        template = "patterns/components/sidebar/blocks/social_block.html"
        icon = "link-external"
        preview_value = {"title": "Social"}


class TagBlock(BaseSidebarItemBlock):
    def render_markdown_content(self, value, context):
        from core.templatetags.tag_tags import tag_list

        return " · ".join(
            f"[{markdown_text(tag.name)}]({tag.get_absolute_url()})"
            for tag in tag_list().order_by("name")
        )

    class Meta:
        template = "patterns/components/sidebar/blocks/tag_block.html"
        preview_value = {"title": "Tags"}
