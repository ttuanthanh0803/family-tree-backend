from enum import StrEnum


class SystemRole(StrEnum):
    ADMIN = "admin"
    USER = "user"


class ClanRole(StrEnum):
    OWNER = "owner"
    EDITOR = "editor"
    MEMBER = "member"


ASSIGNABLE_CLAN_ROLES = {ClanRole.EDITOR, ClanRole.MEMBER}
