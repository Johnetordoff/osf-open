"""Public Python entry point for the OpenOSF client."""
from .exceptions import IntegrityError, OSFException
from .models import OSFCore, Project, _identifier, _related
from .session import OSFSession


class OSF(OSFCore):
    """One isolated OSF profile. No environment or config reads in this API."""

    def __init__(self, username=None, password=None, token=None, *,
                 session=None, profile="production", **options):
        if session is None:
            session = OSFSession(username, password, token, profile=profile, **options)
        elif options or profile != "production":
            raise ValueError("Configure the supplied session directly.")
        elif any(x is not None for x in (username, password, token)):
            if token is not None:
                session.token_auth(token)
            elif username and password:
                session.basic_auth(username, password)
            else:
                raise OSFException("Incomplete login details.")
        super().__init__({}, session)

    @property
    def can_login(self):
        """Only indicates local credential availability, never a server grant."""
        return bool(self.token or getattr(self.session, "auth", None))

    @property
    def username(self):
        return self.session.auth[0] if getattr(self.session, "auth", None) else None

    @property
    def password(self):
        return self.session.auth[1] if getattr(self.session, "auth", None) else None

    @property
    def token(self):
        return getattr(self.session, "token", None)

    def login(self, username=None, password=None, token=None):
        if token is not None:
            self.session.token_auth(token)
        elif username and password:
            self.session.basic_auth(username, password)
        else:
            raise OSFException("No login details provided.")

    def _lookup(self, guid):
        item = self._one(self._build_url("guids", _identifier(guid)))
        kind = item.get("type")
        if not isinstance(kind, str) or not kind:
            raise IntegrityError("GUID response has no record type.")
        if kind in Project._types and item.get("id", guid) != guid:
            raise IntegrityError("GUID response does not match requested project.")
        return kind, item

    def guid(self, guid):
        return self._lookup(guid)[0]

    def project(self, project_id, *, kind=None):
        """Resolve a GUID or read a known node or registration in one call."""
        _identifier(project_id)
        if kind is None:
            kind, data = self._lookup(project_id)
        else:
            data = {}
        if kind not in Project._types:
            raise OSFException("Expected a project, component or registration.")
        # Some API versions resolve GUIDs directly to a complete node.
        # Keep the second request for sparse or type-only responses.
        attrs = data.get("attributes")
        if not (data.get("id") and isinstance(attrs, dict) and "title" in attrs
                and "current_user_permissions" in attrs and _related(data)):
            data = self._one(self._build_url(kind, project_id))
        if data.get("id") != project_id or data.get("type", kind) != kind:
            raise IntegrityError("Response does not match requested project.")
        return Project({"data": data}, self.session, kind=kind)

    def close(self):
        self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
