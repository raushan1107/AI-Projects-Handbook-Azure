"""
setup_agent.py - create (or update) the Order Helper agent in Foundry Agent Service.

Run once:            python setup_agent.py
After editing the prompt or tools, run it again: Foundry stores a NEW VERSION of the agent.
To clean up:         python setup_agent.py --delete
"""

import sys
from pathlib import Path

from azure.ai.projects.models import FileSearchTool, PromptAgentDefinition

import tools
from agent import connect, friendly_error, get_settings

HERE = Path(__file__).parent
POLICIES = HERE / "data" / "policies"
VECTOR_STORE_NAME = "shopnest-policies"


def find_vector_store(oai):
    return next((vs for vs in oai.vector_stores.list() if vs.name == VECTOR_STORE_NAME), None)


def create_vector_store(oai) -> str:
    """Upload the policy documents. Foundry chunks and embeds them for file search."""
    store = oai.vector_stores.create(name=VECTOR_STORE_NAME)
    for path in sorted(POLICIES.glob("*.md")):
        with path.open("rb") as f:
            uploaded = oai.vector_stores.files.upload_and_poll(vector_store_id=store.id, file=f)
        print(f"  uploaded {path.name}: {uploaded.status}")
        if uploaded.status != "completed":
            raise RuntimeError(f"Indexing {path.name} failed: {uploaded.last_error}")
    return store.id


def create_agent(project, oai, settings: dict) -> None:
    existing = find_vector_store(oai)
    if existing:
        print(f"Using vector store {VECTOR_STORE_NAME} ({existing.id}). Use --delete first to re-upload policies.")
        store_id = existing.id
    else:
        print(f"Creating vector store {VECTOR_STORE_NAME}...")
        store_id = create_vector_store(oai)

    agent = project.agents.create_version(
        agent_name=settings["agent_name"],
        description="ShopNest Order Helper: order status, returns and policy questions.",
        definition=PromptAgentDefinition(
            model=settings["model"],
            instructions=(HERE / "prompts" / "agent.md").read_text(encoding="utf-8"),
            tools=[*tools.TOOLS, FileSearchTool(vector_store_ids=[store_id])],
            temperature=0.2,
        ),
    )
    print(f"Done: agent '{agent.name}' version {agent.version} is ready. Now run:  streamlit run app.py")


def delete_everything(project, oai, settings: dict) -> None:
    project.agents.delete(settings["agent_name"])
    print(f"Deleted agent '{settings['agent_name']}' (all versions).")
    store = find_vector_store(oai)
    if store:
        for f in oai.vector_stores.files.list(vector_store_id=store.id):
            oai.files.delete(f.id)          # the uploaded file itself, not just its link
        oai.vector_stores.delete(store.id)
        print(f"Deleted vector store {VECTOR_STORE_NAME} and its files.")


def main() -> None:
    delete = "--delete" in sys.argv
    settings = get_settings(need_model=not delete)
    project, oai = connect(settings)
    if delete:
        delete_everything(project, oai, settings)
    else:
        create_agent(project, oai, settings)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:   # one friendly line instead of a long traceback
        sys.exit(friendly_error(exc))
