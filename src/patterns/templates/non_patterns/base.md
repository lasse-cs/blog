{% load markdown_tags %}{% autoescape off %}{% markdown_document %}
# {{ page.title|markdown_text }}
{% block content %}{% endblock %}
{% endmarkdown_document %}{% endautoescape %}
