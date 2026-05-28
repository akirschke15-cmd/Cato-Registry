from fastapi import APIRouter

from app.models.enums import AssetType, Category
from app.schemas.meta import CategoryOut, TypeOut

router = APIRouter(prefix="/meta", tags=["meta"])

_TYPE_TABLE: dict[AssetType, dict[str, str]] = {
    AssetType.SKILL: {
        "label": "Skill",
        "mono": "SK",
        "cat": Category.CLAUDE_CODE,
        "accent": "var(--t-skill)",
    },
    AssetType.SUBAGENT: {
        "label": "Subagent",
        "mono": "SA",
        "cat": Category.CLAUDE_CODE,
        "accent": "var(--t-subagent)",
    },
    AssetType.MCP: {
        "label": "MCP Server",
        "mono": "MCP",
        "cat": Category.CLAUDE_CODE,
        "accent": "var(--t-mcp)",
    },
    AssetType.SLASH: {
        "label": "Slash Command",
        "mono": "/",
        "cat": Category.CLAUDE_CODE,
        "accent": "var(--t-slash)",
    },
    AssetType.HOOK: {
        "label": "Hook",
        "mono": "HK",
        "cat": Category.CLAUDE_CODE,
        "accent": "var(--t-hook)",
    },
    AssetType.PLUGIN: {
        "label": "Plugin",
        "mono": "PL",
        "cat": Category.CLAUDE_CODE,
        "accent": "var(--t-plugin)",
    },
    AssetType.SCRIPT: {
        "label": "Script",
        "mono": "SC",
        "cat": Category.INTERNAL_TOOL,
        "accent": "var(--t-script)",
    },
    AssetType.LIBRARY: {
        "label": "Library",
        "mono": "LB",
        "cat": Category.INTERNAL_TOOL,
        "accent": "var(--t-library)",
    },
    AssetType.WEBAPP: {
        "label": "Web App",
        "mono": "WA",
        "cat": Category.INTERNAL_TOOL,
        "accent": "var(--t-webapp)",
    },
    AssetType.PROMPT: {
        "label": "Prompt",
        "mono": "PT",
        "cat": Category.INTERNAL_TOOL,
        "accent": "var(--t-prompt)",
    },
    AssetType.WORKFLOW: {
        "label": "Workflow",
        "mono": "WF",
        "cat": Category.INTERNAL_TOOL,
        "accent": "var(--t-workflow)",
    },
    AssetType.DATASET: {
        "label": "Dataset",
        "mono": "DS",
        "cat": Category.INTERNAL_TOOL,
        "accent": "var(--t-dataset)",
    },
}

_CATEGORIES: dict[Category, dict[str, str]] = {
    Category.CLAUDE_CODE: {
        "label": "Claude Code asset",
        "desc": "Skills, agents, MCP servers, hooks, slash commands, and plugins that extend Claude Code.",
    },
    Category.INTERNAL_TOOL: {
        "label": "Internal tool",
        "desc": "Scripts, libraries, web apps, prompt templates, workflows, and datasets used inside the institute.",
    },
}


@router.get("/types", response_model=list[TypeOut])
def list_types() -> list[TypeOut]:
    return [TypeOut(key=k, **v) for k, v in _TYPE_TABLE.items()]  # type: ignore[arg-type]


@router.get("/categories", response_model=list[CategoryOut])
def list_categories() -> list[CategoryOut]:
    return [CategoryOut(key=k, **v) for k, v in _CATEGORIES.items()]
