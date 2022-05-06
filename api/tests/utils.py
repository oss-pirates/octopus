from strawberry_django_plus.relay import GlobalID


def get_global_id(type_, node_id):
    return str(GlobalID(type_._type_definition.name, str(node_id)))
