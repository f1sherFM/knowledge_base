class UnicodeSlugConverter:
    # Matches Django's UnicodeSlugValidator without allowing path separators.
    regex = r"[-\w]+"

    def to_python(self, value):
        return value

    def to_url(self, value):
        return str(value)
