import pytest

from article.models import ArticleIndexPage, ArticlePage, TILIndexPage, TILPage
from core.blocks import CodeBlock


@pytest.mark.django_db
@pytest.mark.parametrize(
    "index_model,model", [(ArticleIndexPage, ArticlePage), (TILIndexPage, TILPage)]
)
def test_markdown_content(client, root_page, index_model, model):
    index = root_page.add_child(instance=index_model(title="Posts"))
    page = index.add_child(
        instance=model(
            title="A & B",
            intro="<p>Read <b>this</b> first.</p>",
            body=[
                ("heading", {"heading": "A *literal*", "level": "h3"}),
                (
                    "text",
                    f'<p><a linktype="page" id="{index.pk}">Posts</a> and <code>x</code></p>',
                ),
                (
                    "code",
                    {"language": "python", "filename": "example.py", "code": "a < b\n"},
                ),
                ("widget", {"widget": "sched-demo", "caption": "Schedule"}),
            ],
        )
    )
    response = client.get(page.url, headers={"Accept": "text/markdown"})
    assert response["Content-Type"] == "text/markdown; charset=utf-8"
    assert response.content.decode().split("---\n", 2)[2].rsplit("```json", 1)[
        0
    ].strip() == (
        "# A & B\n\nRead **this** first.\n\n"
        "### A \\*literal\\*\n\n"
        f"[Posts]({index.url}) and `x`\n\n"
        "example.py\n\n```python\na < b\n```\n\n"
        f"[Schedule]({page.full_url})"
    )
    assert client.get(page.url, {"format": "md"}).content == response.content
    assert client.get(page.url)["Content-Type"].startswith("text/html")


def test_code_fence_preserves_backticks():
    value = {"language": "bash", "code": "  echo '```'"}
    assert CodeBlock().render_markdown(value) == "````bash\n  echo '```'\n````"
