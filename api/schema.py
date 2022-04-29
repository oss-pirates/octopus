import strawberry


@strawberry.type
class Query:
    hello: str = strawberry.field(resolver=lambda: "Hello world!")


schema = strawberry.Schema(query=Query)
