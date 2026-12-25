"""Serve a repository Finder with two tools: a keyword search and an exact lookup."""
from finder_core import FinderError, PublicError, id_help, repository_options, say, serve as serve_options


def returned_id(normalize, value):
    """Check an identifier the source sent back. A bad one is a source problem, not a bad request."""
    try:
        return normalize(value)
    except FinderError:
        raise FinderError("schema") from None


def lookup_options(provider, version):
    options = repository_options(provider)
    explain = options["errorMessage"]

    def message(error):
        if isinstance(error, PublicError) or (isinstance(error, FinderError) and error.code == "invalid"):
            return say("Use public keywords, a limit of 1–10 and page 1–25 for search, or one exact id for lookup.") + " " + id_help(provider)
        return explain(error)
    return dict(options, tools=options["tools"][:2], errorMessage=message,
                serverInfo=dict(options["serverInfo"], version=version))


def serve(provider, version):
    serve_options(lookup_options(provider, version))
