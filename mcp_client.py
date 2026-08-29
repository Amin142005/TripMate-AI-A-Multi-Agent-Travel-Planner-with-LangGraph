import os 
import asyncio
from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_groq import ChatGroq


load_dotenv()


AVIATION_STACK_API_KEY= os.getenv("AVIATIONSTACK_API_KEY")

TAVILY_API_KEY=os.getenv("TAVILY_API_KEY")


OPENWEATHER_API_KEY=os.getenv("OPENWEATHER_API_KEY")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is missing. Please add it to your .env file.")


# =========================
# LLM
# =========================

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    api_key=GROQ_API_KEY
)



client = MultiServerMCPClient(
    {
        "tavily":{
            "transport":"streamable_http",
            "url":f"https://mcp.tavily.com/mcp/?tavilyApiKey={TAVILY_API_KEY}"
        },
         "aviationstack": {
            "transport": "stdio",
            "command": "uvx",
            "args": [
                "--with",
                "mcp<2",
                "aviationstack-mcp"
            ],
            "env":{
                "AVIATION_STACK_API_KEY": AVIATION_STACK_API_KEY
            }
            },
         "weather":{
             "transport":"stdio",
             "command": r"E:\conda_envs\travel\python.exe",
             "args":[
                 r"E:\TripMate-AI-A-Multi-Agent-Travel-Planner-with-LangGraph\custom_weather_mcp_server.py"
             ],
             "env":{
                 "OPENWEATHER_API_KEY": OPENWEATHER_API_KEY
             }
             
         }
            
        
    }
)

async def get_all_tools():
    tools= await client.get_tools()
    print("\n Available MCP tools:") 
    
    for tool in tools:
        print(tool.name)


search_tool=None
aviation_tools={}
async def get_tavily_search_tool():
    global search_tool
    global aviation_tools
    if search_tool is not None and aviation_tools:
        return
    
    tools= await client.get_tools()
    print("\n Available MCP tools:") 
    
    
    for tool in tools:
        print(tool.name)
        
    search_tool=next(
        tool
        for tool in tools
        if tool.name=="tavily_search"
        
    )
    
    aviation_tools={
            tool.name:tool
            for tool in tools
            if tool.name != "tavily_search"
        }

# This function can be used to call the tavily_search tool with a query in backend.py
async def tavily_mcp_search(query: str):
    await get_tavily_search_tool()
    result = await search_tool.ainvoke(
        {
            "query": query
        }
    )
    return result
    #print(result)  
    
    
    
async def aviation_mcp_call(
    tool_name:str,
    tool_args:dict=None
):
    tools=await client.get_tools()
    
    
    tool=next(
        t for t in tools
        if t.name==tool_name
    )
    
    result=await tool.ainvoke(
        tool_args or {}
    )

    return result


###############
# weather tool
###############

weather_tool=None
forecast_tool=None


async def initialize_weather_tool():
    global weather_tool, forecast_tool
    tools=await client.get_tools()
    
    weather_tool=next(
        tool
        for tool in tools
        if tool.name=="get_current_weather"
    )

    forecast_tool=next(
        tool
        for tool in tools
        if tool.name=="get_forecast"
    )

    
async def weather_mcp_search(city: str):
    await initialize_weather_tool()
    result = await weather_tool.ainvoke(
        {
            "city": city
        }
    )
    return result


    
async def forecast_mcp_search(city: str):
    await initialize_weather_tool()
    result = await forecast_tool.ainvoke(
        {
            "city": city
        }
    )
    return result


################
# destination Extractor
################


def extract_destination(query:str):
    prompt=f"""
    Extract only the destination city or country.
    
    query:
    {query}
    
    return only destination name
    
    """
    response=llm.invoke(prompt)
    return response.content.strip()

