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
                {"worker": 2, "label": "D", "duration": 4, "start": 0},
                {"worker": 3, "label": "E", "duration": 5, "start": 0},
                {"worker": 1, "label": "B", "duration": 2, "start": 3},
                {"worker": 4, "label": "G", "duration": 7, "start": 3},
                {"worker": 5, "label": "H", "duration": 8, "start": 3},
                {"worker": 2, "label": "F", "duration": 6, "start": 4},
                {"worker": 1, "label": "I", "duration": 9, "start": 5},
                {"worker": 3, "label": "J", "duration": 10, "start": 5},
                {"worker": 1, "label": "A", "duration": 1, "start": 15},
            ]
        }


class SchedDagWidget:
    identifier = "sched-dag"
    label = "sched dependencies"
    template_name = "patterns/widgets/sched_dag.html"

    @classmethod
    def get_context(cls):
        # Arrange the schedule's prerequisites in lanes to keep the arrows apart.
        return {
            "nodes": [
                {"label": "D", "column": 0, "row": 0, "requires": []},
                {"label": "C", "column": 0, "row": 2, "requires": []},
                {"label": "E", "column": 0, "row": 4, "requires": []},
                {"label": "B", "column": 1, "row": 3, "requires": ["C"]},
                {"label": "F", "column": 2, "row": 0, "requires": ["D"]},
                {"label": "G", "column": 2, "row": 1, "requires": ["C"]},
                {"label": "H", "column": 2, "row": 2, "requires": ["C"]},
                {"label": "I", "column": 2, "row": 3, "requires": ["B", "E"]},
                {"label": "J", "column": 2, "row": 4, "requires": ["E"]},
                {
                    "label": "A",
                    "column": 3,
                    "row": 2,
                    "requires": ["F", "G", "H", "I", "J"],
                },
            ]
        }


widget_registry = {w.identifier: w for w in (SchedDemoWidget, SchedDagWidget)}
