from src.llm_client import generate_structured_response

TEST_SCHEMA = {
    "type": "object",
    "properties": {
        "is_sufficient": {"type": "boolean"},
        "relevance": {
            "type": "string",
            "enum": ["relevant", "partially_relevant", "irrelevant"],
        },
        "reason": {"type": "string"},
        "missing_information": {
            "type": "array",
            "items": {"type": "string"},
        },
        "refined_query": {"type": "string"},
    },
    "required": [
        "is_sufficient",
        "relevance",
        "reason",
        "missing_information",
        "refined_query",
    ],
    "additionalProperties": False,
}


def main():
    result = generate_structured_response(
        system_prompt=(
            "You are a retrieval evaluator. "
            "Return an assessment using the supplied JSON schema."
        ),
        user_prompt=(
            "Question: How are HTTP redirects handled?\n"
            "Evidence: The SessionRedirectMixin follows redirect "
            "responses by inspecting the Location header."
        ),
        schema=TEST_SCHEMA,
    )

    print("\nGroq structured output test:")
    print(result)


if __name__ == "__main__":
    main()