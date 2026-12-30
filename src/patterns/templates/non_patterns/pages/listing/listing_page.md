{% extends "non_patterns/base.md" %}
{% load markdown_tags wagtailimages_tags %}
{% block content %}{% richtext_markdown page.intro as intro %}{% if intro %}
{{ intro }}
{% endif %}{% for item in items %}
## {{ item.title|markdown_text }}{% if item.first_published_at %}

{{ item.first_published_at|date:"Y-m-d" }}{% endif %}{% if item.image %}{% image item.image fill-960x192 format-webp as rendition %}

![{{ rendition.alt|markdown_text }}](<{{ rendition.url }}>){% endif %}

{% richtext_markdown item.description %}{% if item.external_url %}

[{{ item.link_text|markdown_text }}](<{{ item.external_url }}>)
{% endif %}{% empty %}
No items yet.
{% endfor %}{% endblock %}
