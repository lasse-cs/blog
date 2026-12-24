{% extends "non_patterns/components/feed/summary.md" %}{% load markdown_tags %}
{% block details %}{% for credit in object.book_authors.all %}{% if forloop.first %} by {% else %}, {% endif %}{{ credit.author.name|markdown_text }}{% endfor %} · {{ object.progress }}% read{% endblock %}
