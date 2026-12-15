# Notes for AI coding assistants

Project: ShopNest Order Helper. A Foundry Agent Service prompt agent with function tools and file search. The function tools run locally against SQLite.

- SDKs: `azure-ai-projects` 2.x and `azure-identity`. Auth is Microsoft Entra ID ONLY: `AIProjectClient(endpoint=FOUNDRY_PROJECT_ENDPOINT, credential=DefaultAzureCredential())`. Never add API keys.
- Agent creation (`setup_agent.py`):
  - `project.agents.create_version(agent_name=..., definition=PromptAgentDefinition(model, instructions, tools=[...FunctionTool..., FileSearchTool(vector_store_ids=[...])], temperature=0.2))`.
  - Every run creates a new version. `--delete` removes the agent, the vector store and its files.
- Conversation (`agent.py`):
  - Uses `project.get_openai_client().responses.create(input=..., previous_response_id=..., extra_body={"agent_reference": {"name": AGENT_NAME, "type": "agent_reference"}})`.
  - Every `function_call` in a response must get a `function_call_output` with the same `call_id` in the next request.
- SECURITY RULES (keep them):
  - Tools never take a customer id. `customer_id` comes from the app session and is the first argument of every `store.py` function. Every SQL query filters by it.
  - Business rules (return window, final sale, duplicates) live in `store.return_eligibility`. `create_return` re-checks them.
  - Tools in `tools.NEEDS_APPROVAL` are never run inside the loop. They pause as `Pending` until the user confirms in the UI.
  - The approval card shows data from `store`, not the model's arguments alone.
- Tool schemas are strict: every property is required and `additionalProperties: false`.
- Streamlit: `width="stretch"`. Use `if`/`else` statements around `st.*` calls, never conditional expressions. Switching customer resets the session.
