from markdown.extensions import Extension


class RestrictedProfileExtension(Extension):
    """
    Ruší nadbytečné featury Markdown, které nechceme.
    """

    def extendMarkdown(self, md):
        # https://github.com/Python-Markdown/markdown/blob/master/markdown/blockprocessors.py
        md.parser.blockprocessors.deregister("hashheader")
        md.parser.blockprocessors.deregister("setextheader")
        md.parser.blockprocessors.deregister("code")
        md.parser.blockprocessors.deregister("hr")
        # https://github.com/Python-Markdown/markdown/blob/master/markdown/inlinepatterns.py
        md.inlinePatterns.deregister("image_link")
        md.inlinePatterns.deregister("image_reference")
        md.inlinePatterns.deregister("short_image_ref")
        md.inlinePatterns.deregister("html")
        md.inlinePatterns.deregister("entity")


def makeExtension(**kwargs):
    return RestrictedProfileExtension(**kwargs)
