from enum import StrEnum


class Category(StrEnum):
    CLAUDE_CODE = "claude_code"
    INTERNAL_TOOL = "internal_tool"


class AssetType(StrEnum):
    SKILL = "skill"
    SUBAGENT = "subagent"
    MCP = "mcp"
    SLASH = "slash"
    HOOK = "hook"
    PLUGIN = "plugin"
    SCRIPT = "script"
    LIBRARY = "library"
    WEBAPP = "webapp"
    PROMPT = "prompt"
    WORKFLOW = "workflow"
    DATASET = "dataset"


class SourceKind(StrEnum):
    GITHUB = "github"
    MANUAL = "manual"


class UserRole(StrEnum):
    PUBLISHER = "publisher"
    ADMIN = "admin"
