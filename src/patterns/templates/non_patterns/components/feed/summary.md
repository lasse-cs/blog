{% load markdown_tags %}### [{{ object.title|markdown_text }}]({{ object.url }}){% if object.first_published_at or object.markdown_kind %}

{{ object.first_published_at|date:"Y-m-d" }}{% if object.first_published_at and object.markdown_kind %} · {% endif %}{{ object.markdown_kind }}{% endif %}{% block details %}{% endblock %}{% richtext_markdown object.intro as intro %}{% if intro %}

{{ intro }}{% endif %}
