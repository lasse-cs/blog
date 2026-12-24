{% extends "non_patterns/pages/index/index_page.md" %}
{% load markdown_tags %}
{% block feed_heading %}## Recent posts

{% endblock %}
{% block sidebar %}{% if pagination_page.number == 1 and page.sidebar %}{% include_markdown page.sidebar %}{% endif %}{% endblock %}
