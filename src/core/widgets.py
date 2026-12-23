def get_widget_choices():
    return (
        (identifier, widget.label) for identifier, widget in widget_registry.items()
    )


def get_widget(identifier):
    return widget_registry[identifier]


class SchedDemoWidget:
    identifier = "sched-demo"
    label = "sched demo"
    template_name = "patterns/widgets/sched_demo.html"

    @classmethod
    def get_context(cls):
        return {
            "tasks": [
                {"worker": 1, "label": "C", "duration": 3, "start": 0},
                {"worker": 1, "label": "A", "duration": 1, "start": 3},
                {"worker": 2, "label": "F", "duration": 6, "start": 3},
                {"worker": 1, "label": "B", "duration": 2, "start": 4},
                {"worker": 1, "label": "D", "duration": 4, "start": 6},
                {"worker": 1, "label": "E", "duration": 5, "start": 10},
            ]
        }


widget_registry = {w.identifier: w for w in (SchedDemoWidget,)}
