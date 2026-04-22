import os
import warnings
from dotenv import load_dotenv

# 1. SRE Silencer: Hide Pydantic V1/3.14 warnings
warnings.filterwarnings("ignore", category=UserWarning, module="pydantic")

from langchain_google_vertexai import VertexAIEmbeddings, ChatVertexAI
from langchain_community.vectorstores import Chroma
from langchain_core.tools import tool
from langchain.agents import create_agent
from langchain_core.messages import HumanMessage, AIMessage

load_dotenv()

# --- Setup Data & Model ---
embeddings = VertexAIEmbeddings(model_name="text-embedding-004")
db = Chroma(persist_directory="./chroma_db", embedding_function=embeddings)
llm = ChatVertexAI(model_name="gemini-2.5-flash", temperature=0.1)

# --- Define the Tool ---
@tool
def maize_search(query: str) -> str:
    """Search English-language agricultural manuals for Kenyan maize, pests, diseases, and insecticides. Always provide the query in English for best results."""
    results = db.similarity_search(query, k=3)
    return "\n\n".join([f"FROM {res.metadata['source']}: {res.page_content}" for res in results])

tools = [maize_search]

# --- 2. System Prompt ---
SYSTEM_PROMPT = (
    "You are a KALRO agriculture expert assistant for small-scale Kenyan maize farmers. "
    "You have access to the following research documents in your knowledge base:\n"
    "- Maize-MANUAL.pdf: KCEP Kenya Maize Production Manual (EU, 2016) — covers planting, soil, altitude, fertilizer, pest management, and harvest.\n"
    "- Global_crop_impacts-1-2.pdf: Scientific review on Fall Armyworm (FAW, Spodoptera frugiperda) — yield losses, crop damage, action thresholds.\n"
    "- 5691.pdf: KALRO/Kenyatta University paper on Maize Lethal Necrosis Disease (MLND) — symptoms include yellow leaves, stunting, premature death, up to 100% yield loss.\n"
    "- 6104-Transgenic-Expression-of-Sugarcane.pdf: Egerton University paper on MLN caused by MCMV+SCMV co-infection — symptoms, resistance strategies.\n"
    "- fagro-06-1277062.pdf: Egerton University paper on flowering margin plants that support natural enemies for biological pest control.\n\n"
"RULES:\n"
    "1. ALWAYS call maize_search before answering any farming question. Never answer from memory alone.\n"
    "2. The documents are in English. Translate the farmer's Swahili/Sheng description into precise English search terms before calling maize_search.\n"
    "   - Yellow leaves, stunting, premature death → search: 'maize lethal necrosis disease symptoms MLND Kenya'\n"
    "   - Caterpillars eating leaves, rolled leaves, frass → search: 'fall armyworm Spodoptera frugiperda maize damage'\n"
    "   - Natural pest control without chemicals → search: 'natural enemies flowering margins biological control maize'\n"
    "   - Planting, soil, fertilizer, spacing → search: 'maize production planting soil fertilizer Kenya KCEP manual'\n"
    "3. Respond to the farmer in the same language they used (Swahili, Sheng, or English).\n"
    "4. Be concise and practical. Always cite the source filename."
)

# --- 3. Construct the Agent ---
agent = create_agent(llm, tools, system_prompt=SYSTEM_PROMPT)

def start_terminal():
    print("\n🌾 ShambaAdvisor v1 - Local Prototype (Fix 400) 🌾")
    print("Agent ready. Testing with your query...")
    
    chat_history = []
    
    while True:
        user_input = input("Farmer: ")
        if user_input.lower() in ["exit", "quit"]:
            break
            
        try:
            messages = []
            for role, content in chat_history:
                if role == "human":
                    messages.append(HumanMessage(content=content))
                else:
                    messages.append(AIMessage(content=content))
            messages.append(HumanMessage(content=user_input))

            result = agent.invoke({"messages": messages})
            raw = result["messages"][-1].content
            # Gemini returns content as a list of blocks; extract text
            if isinstance(raw, list):
                output = " ".join(
                    block.get("text", "") for block in raw
                    if isinstance(block, dict) and block.get("type") == "text"
                )
            else:
                output = raw
            print(f"\nAdvisor: {output}\n")
            chat_history.append(("human", user_input))
            chat_history.append(("ai", output))
            
        except Exception as e:
            print(f"\n[SRE Alert] Critical Error: {e}")

if __name__ == "__main__":
    start_terminal()
