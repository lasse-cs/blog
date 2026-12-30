{% extends "non_patterns/base.md" %}
{% load markdown_tags %}
{% block content %}{% richtext_markdown page.intro as intro %}{% if intro %}
{{ intro }}
{% endif %}{% for item in items %}
## {{ item.title|markdown_text }}

{{ item.date|date:"Y-m-d" }}

{% richtext_markdown item.description %}{% if item.external_url %}

[{{ item.link_text|markdown_text }}](<{{ item.external_url }}>)
{% endif %}{% empty %}
No items yet.
{% endfor %}{% endblock %}
