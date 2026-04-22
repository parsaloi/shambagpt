from langchain.agents import AgentExecutor, create_react_agent
from langchain import hub
from langchain.tools import Tool

# Setup Retriever
retriever = vector_db.as_retriever(search_kwargs={"k": 3})

def maize_manual_lookup(query: str):
    docs = retriever.get_relevant_documents(query)
    # Combine content with sources [Borrowing idea from the video]
    return "\n\n".join([f"Source: {d.metadata['source']}\nContent: {d.page_content}" for d in docs])

tools = [
    Tool(
        name="Maize_Manual_Expert",
        func=maize_manual_lookup,
        description="Search this tool for any questions regarding Kenyan maize varieties, pests, fertilizers, and planting schedules."
    )
]