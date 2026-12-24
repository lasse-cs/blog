{% extends "non_patterns/base.md" %}
{% load markdown_tags %}
{% block content %}
{% if pagination_page.number == 1 and page.intro %}{% richtext_markdown page.intro %}

{% endif %}{% block feed_heading %}{% endblock %}{% for item in pagination_page %}{% include item.markdown_summary_template with object=item %}
{% empty %}No posts found.
{% endfor %}{% if pagination_page.has_other_pages %}{% include "non_patterns/components/pagination/pagination.md" %}{% endif %}
{% block sidebar %}{% endblock %}
{% endblock %}
