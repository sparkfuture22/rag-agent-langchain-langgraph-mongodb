from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

#model="gemini-3.8-flash"
model="gemini-3.1-flash-lite"
llm = ChatGoogleGenerativeAI(
    model=model,
    temperature=0
)

#response = llm.invoke("Explain MongoDB Atlas")
response = llm.invoke("capital of Japan")

print(response.content)
#print(response.content[0]["text"])