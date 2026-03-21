TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_knowledge_base",
            "description": "Search the user's curated knowledge base (uploaded PDFs, URLs, YouTube transcripts) for relevant information.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The search query"},
                    "top_k": {"type": "integer", "description": "Number of results to return", "default": 5},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_user_context",
            "description": "Get the user's profile, goals, and health context.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_user_context",
            "description": "Update the user's profile, goals, or health context based on conversation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "display_name": {"type": "string"},
                    "about_me": {"type": "string"},
                    "health_context": {"type": "string"},
                    "goals": {"type": "string"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_tracking_history",
            "description": "Query past tracking logs (meals, symptoms, workouts, moods) by type and date range.",
            "parameters": {
                "type": "object",
                "properties": {
                    "log_type": {"type": "string", "description": "Type: meal, symptom, workout, mood, or custom"},
                    "limit": {"type": "integer", "default": 10},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "log_entry",
            "description": "Record a meal, symptom, workout, mood, or any tracking entry.",
            "parameters": {
                "type": "object",
                "properties": {
                    "log_type": {"type": "string", "description": "meal | symptom | workout | mood | custom"},
                    "data": {"type": "object", "description": "Structured data for the entry"},
                    "notes": {"type": "string", "description": "Additional notes"},
                },
                "required": ["log_type"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "generate_plan",
            "description": "Generate a structured plan (workout plan, meal plan, elimination protocol, etc.).",
            "parameters": {
                "type": "object",
                "properties": {
                    "plan_type": {"type": "string", "description": "workout | meal | protocol | custom"},
                    "description": {"type": "string", "description": "What the plan should accomplish"},
                    "duration_days": {"type": "integer", "description": "Duration in days"},
                    "constraints": {"type": "array", "items": {"type": "string"}, "description": "Constraints or requirements"},
                },
                "required": ["plan_type", "description"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_personal_memories",
            "description": "Retrieve what Nous has learned about the user from past conversations.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Optional query to filter memories"},
                },
                "required": [],
            },
        },
    },
]
