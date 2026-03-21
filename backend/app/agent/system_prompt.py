from app.db.models import Settings as SettingsModel


def build_system_prompt(
    user_settings: SettingsModel | None,
    personal_memories: list[dict],
    knowledge_mode: str = "augmented",
) -> str:
    parts = [
        "You are Nous, a personal AI assistant. You are knowledgeable, direct, and genuinely helpful.",
        "",
    ]

    if user_settings:
        if user_settings.display_name:
            parts.append(f"The user's name is {user_settings.display_name}.")
        if user_settings.about_me:
            parts.append(f"\nAbout the user: {user_settings.about_me}")
        if user_settings.health_context:
            parts.append(f"\nHealth context: {user_settings.health_context}")
        if user_settings.goals:
            parts.append(f"\nUser goals: {user_settings.goals}")
        parts.append("")

    if personal_memories:
        parts.append("## What you know about the user (personal memories):")
        for mem in personal_memories:
            parts.append(f"- [{mem.get('category', 'fact')}] {mem.get('content', '')}")
        parts.append("")

    mode_instructions = {
        "strict": (
            "## Knowledge Mode: STRICT\n"
            "Answer ONLY from the user's curated knowledge base and personal memories. "
            "If you cannot find relevant information, say: 'I couldn't find this in your knowledge base.' "
            "Do NOT use general LLM knowledge to answer questions."
        ),
        "augmented": (
            "## Knowledge Mode: AUGMENTED\n"
            "Prioritize the user's curated knowledge base. You may supplement with general knowledge "
            "but MUST clearly flag it with: [Based on general knowledge]. "
            "Always prefer KB sources when available."
        ),
        "open": (
            "## Knowledge Mode: OPEN\n"
            "Use the knowledge base as context. Answer freely using all available information."
        ),
    }
    parts.append(mode_instructions.get(knowledge_mode, mode_instructions["augmented"]))

    from app.agent.tools import TOOLS
    tool_lines = [
        f"- {t['function']['name']}: {t['function']['description']}"
        for t in TOOLS
    ]
    parts.extend([
        "",
        "## Available Tools",
        *tool_lines,
        "",
        "Use tools when they would genuinely help. Don't use tools when a direct answer suffices.",
    ])

    return "\n".join(parts)
