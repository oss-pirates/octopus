from collections import deque

import anytree
from dal import autocomplete
from django import forms

from sync.connections import mailtrain_db

from .models import MailtrainTeamShare


class MailtrainTeamShareForm(forms.ModelForm):
    namespace_id = forms.ChoiceField(label="Mailtrain namespace")

    class Meta:
        model = MailtrainTeamShare
        fields = "__all__"
        widgets = {
            "team": autocomplete.ModelSelect2(
                url="admin:team_with_parent_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["namespace_id"].choices = self.get_namespaces_choices()

    def get_namespaces_choices(self):
        namespaces = deque(mailtrain_db.select_namespaces())
        nodes = {}
        root = None
        while namespaces:
            ns = namespaces.popleft()

            if ns.namespace is None:
                root = anytree.Node(ns.name, id=ns.id)
                nodes[ns.id] = root
                continue

            if ns.namespace and ns.namespace in nodes:
                nodes[ns.id] = anytree.Node(
                    ns.name, id=ns.id, parent=nodes[ns.namespace]
                )
                continue

            namespaces.append(ns)

        out = []
        for pre, _, node in anytree.RenderTree(root, style=anytree.AsciiStyle()):
            out.append((node.id, f"{pre}{node.name}"))
        return out
