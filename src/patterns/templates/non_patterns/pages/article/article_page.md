{% extends "non_patterns/base.md" %}
{% load markdown_tags %}
{% block content %}{% richtext_markdown page.intro as intro %}{% if intro %}
{{ intro }}
{% endif %}{% include_markdown page.body as body %}{% if body %}
{{ body }}
{% endif %}{% endblock %}
